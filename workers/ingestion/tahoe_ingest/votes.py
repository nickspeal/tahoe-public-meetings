"""Voting records from minutes (IDEA-021): attendance, motions, and each member's vote, stored per meeting.

The ``votes`` step reads the minutes of each meeting whose agency names a votes format in the registry
(``"votes": {"format": "slt-action-minutes"}``, see ``vote_formats``) and whose ``minutes_url`` is set:

1. **Which documents.** A meeting's minutes are read when no scan exists, when ``minutes_url`` changed (an approved
   copy replacing the draft), after a failed download (once a day), and, for draft minutes, once a week for up to
   120 days in case the draft at the same URL is revised. Meetings with no numbered agenda items wait until their
   agenda is parsed, since every motion must match a stored item. A run downloads at most ``max_documents`` and
   stops before the next download once the run's time budget passes.

   Draft minutes found in a later meeting's agenda packet (``draft_minutes``: "In the ... agenda packet, page N") are
   read from that packet's stored page text, from page N through the page that records the adjournment, with no
   download. A draft link to an agenda item rather than to the minutes' own pages is not read.

   An approved copy at a new URL replaces the draft's rows unless it reads worse (the maintainer's decision of
   2026-12-17): it has no text (a scan: fewer than ``MIN_TEXT_LETTERS`` letters), or the parser alone reads fewer
   motions from it than are stored from the draft, or cannot read its roll call where the draft's was read. Then the
   draft's rows, page text, and links stay, the scan records the approved copy's URL and hash with the reason
   (``keptDraft`` in its report, counted in the run summary), and that copy is not downloaded again unless the
   minutes link changes.
2. **Stored text.** The PDF is downloaded temporarily and its page text is kept in ``minutes_pages`` (decision 0004).
   When the format's parser version changes, minutes that left exceptions are read again from that text, with no
   download; ``force`` re-reads every stored document the same way. A downloaded copy whose hash is unchanged is not
   parsed again.
3. **Deterministic first.** The format's parser reads the roll call and each block (the consent agenda, each item).
   ``vote_check`` validates every motion against the roll call and the agenda. Blocks that fail are exceptions.
4. **Claude for deviations.** Each exception in the roll call, the consent agenda, or an item goes to Claude Haiku 5.5
   (Sonnet 5.5 fallback) with the block's text, the attendance, and the item list. The answer is kept only if every
   quote is verbatim in the block and the result passes the same validation; it is stored with method ``ai``.
   Calls stop at ``max_cost`` per run ($0.50 by default), the shared monthly budget, and the run's time budget; an
   exception that could not be sent leaves the scan ``pending-ai``, read again from stored text once Claude can be
   called. Without Claude credentials nothing is sent and nothing of the block is stored.
5. **Records.** Every exception is logged in ``vote_exceptions`` with its block text, the parser's reason, the parser
   version, whether Claude was called, and whether its answer was accepted (``tahoe-ingest vote-exceptions`` lists
   them). A block with nothing stored leaves a review note on the meeting (decision 0041). A later read that no longer
   raises an exception closes it.
6. **Roster.** ``body_roster`` is recomputed from stored attendance for the agencies whose attendance changed: one row
   per body and printed name, with titles, first and last meeting seen, and counts. Names close to another member's
   are flagged in ``near_duplicates``, never merged.

Writes happen once per run, in bulk, for every document read (decision 0020): a re-run that finds nothing new sends
two queries and writes nothing. ``votes_by_item`` is the bulk reader the export uses.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from . import vote_check
from .ai_topics import DEFAULT_MONTHLY_BUDGET, month_to_date_spend, out_of_time, time_budget_stop
from .evaluate_topics import AnthropicTopicModel, ModelError, USAGE_FIELDS, cost_usd, estimate_tokens, has_credentials
from .http import EndpointSkipped
from .participation import loose
from .staff_reports import FetchFailed, Uncertain, norm_number, read_pdf
from .vote_formats import VOTES, agency_formats, edit_distance, member_key, plurals, records, singular

PURPOSE = "votes"
PROMPT = Path(__file__).with_name("prompts") / "vote_extraction.md"
CHAIN = (("claude-haiku-5-5", "low"), ("claude-sonnet-5-5", "medium"))
ATTEMPTS_PER_MODEL = 2
MAX_TOKENS = 4096
EST_OUTPUT_TOKENS = 700
DEFAULT_MAX_RUN_COST = 0.50  # the maintainer's per-run cap for this step (IDEA-021)
DEFAULT_MAX_DOCUMENTS = 6    # downloads per scheduled run; South Lake Tahoe posts a few minutes a month
RETRY_HOURS = 24
DRAFT_RECHECK_DAYS = 7
DRAFT_RECHECK_WINDOW_DAYS = 120
NOTE_PREFIX = "Minutes votes"
PACKET_NOTE = re.compile(r"(?i)\bagenda packet, page \d+")
PACKET_URL = re.compile(r"^(?P<url>[^#]+)#page=(?P<page>\d+)$")
MAX_PACKET_PAGES = 40  # Douglas County transcribes its meetings: a draft runs to 21 pages
# "adjourned" anywhere, or an ADJOURNMENT heading with its time ("ADJOURNMENT: 3:46 p.m."; South Tahoe PUD prints no
# "adjourned"). "ADJOURN TO CLOSED SESSION" matches neither.
ADJOURNED = re.compile(r"(?i)\badjourned\b|^\s*(?:\d{1,2}\.\s*)?ADJOURNMENT\s*:\s*\d", re.M)
AI_KINDS = ("roll-call", "consent", "item")
MIN_TEXT_LETTERS = 200  # fewer letters than this in a whole minutes document: a scan with no text layer


# ---- Claude ---------------------------------------------------------------------------------------------------------

def response_schema() -> dict:
    text = {"type": "string"}
    nullable = {"anyOf": [{"type": "string"}, {"type": "null"}]}
    vote = {"type": "object", "properties": {"name": text, "vote": {"type": "string", "enum": list(VOTES)},
                                             "itemNumber": nullable, "quote": text},
            "required": ["name", "vote", "itemNumber", "quote"], "additionalProperties": False}
    motion = {"type": "object", "properties": {"mover": nullable, "seconder": nullable,
                                               "votes": {"type": "array", "items": vote}, "unanimous": {"type": "boolean"},
                                               "result": nullable, "quote": text},
              "required": ["mover", "seconder", "votes", "unanimous", "result", "quote"], "additionalProperties": False}
    member = {"type": "object", "properties": {"name": text, "title": nullable, "present": {"type": "boolean"}, "quote": text},
              "required": ["name", "title", "present", "quote"], "additionalProperties": False}
    return {"type": "object", "properties": {"attendance": {"type": "array", "items": member},
                                             "motions": {"type": "array", "items": motion}},
            "required": ["attendance", "motions"], "additionalProperties": False}


def prompt_sha256(system: str) -> str:
    return hashlib.sha256((system + json.dumps(response_schema(), sort_keys=True)).encode()).hexdigest()


def _verbatim(value: str | None, block_loose: str) -> bool:
    words = loose(value or "")
    return bool(words) and f" {words} " in f" {block_loose} "


def render_request(kind: str, block_text: str, *, body: str, day: date | None, attendance: list[dict],
                   items: list[dict]) -> str:
    """The user message for one exception: the meeting, the roll call, the items in question, and the passage."""
    lines = [f"Body: {body}", f"Meeting date: {day.isoformat() if day else 'unknown'}"]
    if kind == "roll-call":
        lines.append("This passage is the roll call. List the members it names in `attendance` and leave `motions` empty.")
    else:
        roll = ", ".join(f"{(m.get('title') + ' ') if m.get('title') else ''}{m['name']} "
                         f"({'present' if m['present'] else 'absent'})" for m in attendance)
        lines.append(f"Roll call: {roll}")
        what = "the consent agenda" if kind == "consent" else "one agenda item"
        lines.append(f"This passage is {what}. List its motions in `motions` and leave `attendance` empty.")
        lines.append("Agenda items: " + "; ".join(f"{i['number']}. {i['title']}" for i in items))
    return "\n".join(lines) + f"\n\n<passage>\n{block_text.strip()}\n</passage>"


def _parse_reply(reply) -> tuple[dict, str | None]:
    if reply.stop_reason == "refusal":
        return {}, "model declined the request (refusal)"
    if reply.stop_reason == "max_tokens":
        return {}, "response truncated at max_tokens"
    try:
        parsed = json.loads(reply.text)
    except json.JSONDecodeError:
        return {}, "response was not the expected JSON object"
    if not isinstance(parsed, dict) or not isinstance(parsed.get("motions"), list) \
            or not isinstance(parsed.get("attendance"), list):
        return {}, "response was not the expected JSON object"
    return parsed, None


def ai_attendance(answer: dict, block_text: str) -> tuple[list[dict] | None, str | None]:
    """Claude's roll call as parser members, or the reason it is rejected: every quote verbatim, every name in its quote."""
    block = loose(block_text)
    members = []
    for entry in answer.get("attendance") or []:
        if not isinstance(entry, dict) or not isinstance(entry.get("name"), str) or not isinstance(entry.get("present"), bool):
            return None, "an attendance entry is malformed"
        if not _verbatim(entry.get("quote"), block):
            return None, f"quote for {entry['name']!r} is not in the roll call"
        if not _verbatim(entry["name"], loose(entry["quote"])):
            return None, f"{entry['name']!r} is not in its quote"
        title = " ".join(entry["title"].split()) if isinstance(entry.get("title"), str) and entry["title"].strip() else None
        # The singular of a plural the roll call prints counts ("Councilmember" for "Councilmembers Robbins, …").
        if title and not any(_verbatim(t, block) for t in [title, *plurals(title)]):
            return None, f"title {entry['title']!r} is not in the roll call"
        members.append({"name": " ".join(entry["name"].split()), "title": singular(title), "present": entry["present"],
                        "remote": False, "satFor": None})
    if not members:
        return None, "no members"
    keys = [member_key(m["name"]) for m in members]
    if len(keys) != len(set(keys)):
        return None, "a member is listed twice"
    return members, None


def ai_motions(answer: dict, block: dict) -> tuple[list[dict] | None, str | None]:
    """Claude's motions for one block as parser motions, or the reason they are rejected."""
    text = block["text"]
    source = loose(text)
    lines = text.splitlines()
    motions = []
    for entry in answer.get("motions") or []:
        if not isinstance(entry, dict) or not isinstance(entry.get("votes"), list):
            return None, "a motion is malformed"
        quote = entry.get("quote") or ""
        if not _verbatim(quote, source):
            return None, "a motion's quote is not in the passage"
        for role in ("mover", "seconder"):
            if entry.get(role) and not _verbatim(entry[role], loose(quote)):
                return None, f"{role} {entry[role]!r} is not in the motion's quote"
        if entry.get("result") and not _verbatim(entry["result"], source):
            return None, "the result is not in the passage"
        votes = []
        for vote in entry["votes"]:
            if not isinstance(vote, dict) or vote.get("vote") not in VOTES or not isinstance(vote.get("name"), str):
                return None, "a vote is malformed"
            if not _verbatim(vote.get("quote"), source):
                return None, f"quote for {vote['name']!r} is not in the passage"
            if not _verbatim(vote["name"], loose(vote["quote"])):
                return None, f"{vote['name']!r} is not in its quote"
            if vote.get("itemNumber") and not _verbatim(vote["itemNumber"], loose(vote["quote"])):
                return None, f"item {vote['itemNumber']!r} is not in the quote for {vote['name']!r}"
            votes.append({"name": " ".join(vote["name"].split()), "vote": vote["vote"], "item": vote.get("itemNumber")})
        unanimous = bool(entry.get("unanimous"))
        if unanimous and (votes or not re.search(r"(?i)\bunanimous", quote)):
            return None, "unanimous without the word in the quote, or with named votes"
        # The motion's place in the block, for members who left or arrived during the item: its first quoted line.
        offset = 0
        for n, line in enumerate(lines):
            words = loose(line)
            if words and f" {words} " in f" {loose(quote)} ":
                offset = n
                break
        motions.append({"mover": entry.get("mover"), "seconder": entry.get("seconder"), "votes": votes,
                        "tally": {"unanimous": True} if unanimous else None, "result": entry.get("result"),
                        "records": records(entry.get("result") or ""), "page": block["page"],
                        "position": block["position"] + offset, "quote": " ".join(quote.split())})
    if not motions:
        return None, "no motion"
    return motions, None


class _Claude:
    """One run's model calls for this step, with its cost guards."""

    def __init__(self, conn, *, max_cost: float, monthly_budget: float, clients: dict | None, deadline: float | None):
        self.conn, self.max_cost, self.monthly_budget, self.deadline = conn, max_cost, monthly_budget, deadline
        self.off = max_cost <= 0  # parsers only, by choice
        self.available = not self.off and (clients is not None or has_credentials())
        self.clients = clients if clients is not None else {}
        self.system = PROMPT.read_text().strip()
        self.schema = response_schema()
        self.cost, self.calls, self.spent_before = 0.0, 0, None
        self.stopped: str | None = None

    def can_call(self, user: str) -> bool:
        if not self.available:
            self.stopped = self.stopped or ("Claude is off for this step (cost limit 0)" if self.off else
                                            "no Claude credentials (API key or workload identity federation)")
            return False
        if out_of_time(self.deadline):
            self.stopped = "time budget reached"
            return False
        if self.spent_before is None:
            self.spent_before = month_to_date_spend(self.conn)
        estimate = cost_usd(CHAIN[0][0], uncached_input=estimate_tokens(self.system) + estimate_tokens(user)
                            + estimate_tokens(json.dumps(self.schema)), output=EST_OUTPUT_TOKENS)
        if self.cost + estimate > self.max_cost:
            self.stopped = f"per-run cost limit ${self.max_cost:.2f} reached"
            return False
        if self.spent_before + self.cost + estimate > self.monthly_budget:
            self.stopped = f"monthly AI budget ${self.monthly_budget:.2f} reached"
            return False
        return True

    def ask(self, user: str, meeting_id: str) -> tuple[dict | None, str | None, str | None]:
        """``(answer, model, problem)``."""
        clients = self.clients
        problem = None
        for model, effort in CHAIN:
            client = clients.get(model) or clients.setdefault(model, AnthropicTopicModel(model, effort))
            for _ in range(ATTEMPTS_PER_MODEL):
                try:
                    reply = client.complete(system=self.system, user=user, schema=self.schema, max_tokens=MAX_TOKENS)
                except ModelError as exc:
                    if exc.fatal:
                        raise SystemExit(f"Votes stopped: {exc}") from exc
                    self._usage(model, {}, meeting_id, ok=False, error=str(exc))
                    problem = str(exc)
                    continue
                self.calls += 1
                answer, problem = _parse_reply(reply)
                self.cost += self._usage(model, reply.usage, meeting_id, ok=problem is None, error=problem)
                if problem is None:
                    return answer, reply.model or model, None
        return None, None, problem or "no answer"

    def _usage(self, model: str, usage: dict, meeting_id: str, *, ok: bool, error: str | None) -> float:
        counts = {name: int(usage.get(name, 0) or 0) for name in USAGE_FIELDS}
        cost = cost_usd(model, uncached_input=counts["input_tokens"], output=counts["output_tokens"],
                        cache_write=counts["cache_creation_input_tokens"], cache_read=counts["cache_read_input_tokens"])
        self.conn.execute("""INSERT INTO ai_usage(purpose,model,meeting_id,ok,input_tokens,output_tokens,
            cache_creation_input_tokens,cache_read_input_tokens,cost_usd,error) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (PURPOSE, model, meeting_id, ok, *(counts[name] for name in USAGE_FIELDS), cost, error))
        self.conn.commit()  # usage stays recorded even if the run fails before its bulk write
        return cost


# ---- reading one document -------------------------------------------------------------------------------------------

def _block_by_key(parsed: dict, key: str) -> dict | None:
    return next((b for b in parsed["blocks"] if b["key"] == key), None)


def _items_for(kind: str, block: dict | None, agenda: list[dict]) -> list[dict]:
    numbered = [i for i in agenda if i.get("number")]
    if kind == "consent":
        return [i for i in numbered if vote_check.CONSENT_SECTION.search(i.get("section") or "")]
    if block is not None:
        number = vote_check.AgendaItems(agenda).match(block.get("number"), block.get("title"))[0]
        return [i for i in numbered if norm_number(i["number"]) == number]
    return []


def read_document(parsed: dict, agenda: list[dict], *, claude: _Claude | None, meeting: dict, body: str) -> dict:
    """Validate one parse, ask Claude about its exceptions when allowed, and return what to store.

    ``{"result": vote_check.check(...) with Claude's accepted answers, "exceptions": [exception rows], "pendingAi":
    bool}``; each exception row says whether Claude was called and whether its answer was accepted.
    """
    replacements, methods, attendance = {}, {}, None
    logged: dict[str, dict] = {}
    pending = False
    tried: set[str] = set()
    while True:
        result = vote_check.check(parsed, agenda, replacements=replacements, attendance=attendance, methods=methods)
        for exc in result["exceptions"]:
            logged.setdefault(exc["block"], {**exc, "claudeCalled": False, "model": None, "accepted": False,
                                             "aiReason": None})
        # A format marks a block Claude cannot fix (``noClaude``): a voter outside the roll call can only be dropped.
        todo = [e for e in result["exceptions"] if e["kind"] in AI_KINDS and not e.get("noClaude")
                and e["block"] not in tried]
        if not todo or claude is None:
            break
        exc = todo[0]
        tried.add(exc["block"])
        block = _block_by_key(parsed, exc["block"])
        kind = exc["kind"]
        user = render_request(kind, exc["text"], body=body, day=meeting.get("local_date"),
                              attendance=result["attendance"], items=_items_for(kind, block, agenda))
        if not claude.can_call(user):
            pending = True
            continue
        answer, model, problem = claude.ask(user, meeting["id"])
        entry = logged[exc["block"]]
        entry.update(claudeCalled=True, model=model)
        if answer is None:
            entry["aiReason"] = problem
            continue
        if kind == "roll-call":
            members, problem = ai_attendance(answer, exc["text"])
            if members is None:
                entry["aiReason"] = problem
                continue
            trial = vote_check.check(parsed, agenda, replacements=replacements, attendance=members,
                                     methods={**methods, "roll-call": "ai"})
            if any(e["block"] == "roll-call" for e in trial["exceptions"]):
                entry["aiReason"] = "the roll call still does not validate"
                continue
            attendance, methods = members, {**methods, "roll-call": "ai"}
            entry["accepted"] = True
            continue
        motions, problem = ai_motions(answer, block)
        if motions is None:
            entry["aiReason"] = problem
            continue
        trial = vote_check.check(parsed, agenda, replacements={**replacements, exc["block"]: motions},
                                 attendance=attendance, methods={**methods, exc["block"]: "ai"})
        failed = next((e for e in trial["exceptions"] if e["block"] == exc["block"]), None)
        if failed:
            entry["aiReason"] = f"failed validation: {failed['reason']}"
            continue
        replacements[exc["block"]] = motions
        methods[exc["block"]] = "ai"
        entry["accepted"] = True
    # A roll call Claude read makes the items checkable; their exceptions from the first pass no longer apply.
    current = {e["block"] for e in result["exceptions"]}
    rows = [e for e in logged.values() if e["block"] in current or e["accepted"]]
    return {"result": result, "exceptions": rows, "pendingAi": pending}


def review_notes(exceptions: list[dict]) -> list[str]:
    """One review note per block that stored nothing (decision 0041)."""
    notes = []
    for exc in exceptions:
        if exc["accepted"]:
            continue
        if exc["kind"] == "roll-call":
            notes.append(f"{NOTE_PREFIX}: the roll call could not be read reliably, so no votes were stored; review required.")
        elif exc["kind"] == "consent":
            notes.append(f"{NOTE_PREFIX}: the consent agenda's vote could not be read reliably; review required.")
        elif exc["kind"] == "item":
            notes.append(f"{NOTE_PREFIX}: item {exc['block'].split(':', 1)[1]}'s vote could not be read reliably; review required.")
        else:
            notes.append(f"{NOTE_PREFIX}: a vote outside any agenda item ({exc['block'].split(':', 1)[1]}) "
                         "was not stored; review required.")
    return list(dict.fromkeys(notes))


def _rows(meeting_id: str, result: dict, *, version: str, sha256: str) -> dict:
    """Database rows for one meeting's validated result."""
    motion_id = {m["ordinal"]: f"{meeting_id}:motion-{m['ordinal']}" for m in result["motions"]}
    attendance = [{"meeting_id": meeting_id, "member_key": a["key"], "name": a["name"], "title": a["title"],
                   "present": a["present"], "remote": a["remote"], "sat_for": a["satFor"], "page": a["page"],
                   "method": result.get("attendanceMethod", "parser")} for a in result["attendance"]]
    motions, votes = [], []
    for m in result["motions"]:
        mid = motion_id[m["ordinal"]]
        motions.append({"id": mid, "meeting_id": meeting_id, "ordinal": m["ordinal"], "scope": m["scope"],
                        "item_number": m["itemNumber"], "mover_key": (m["mover"] or {}).get("key"),
                        "mover_name": (m["mover"] or {}).get("name"), "seconder_key": (m["seconder"] or {}).get("key"),
                        "seconder_name": (m["seconder"] or {}).get("name"), "result_text": m["result"],
                        "outcome": m["outcome"], "outcome_inferred": bool(m.get("outcomeInferred")),
                        "tally": m["tally"], "derived": m["derived"], "method": m["method"],
                        "parser_version": version, "minutes_sha256": sha256, "page": m["page"], "quote": m["quote"]})
        for v in m["votes"]:
            votes.append({"motion_id": mid, "item_number": v["item"] or "", "member_key": v["key"], "name": v["name"],
                          "vote": v["vote"], "derived": v["derived"]})
    actions = [{"meeting_id": meeting_id, "ordinal": a["ordinal"], "item_number": a["itemNumber"],
                "agenda_item_id": a["agendaItemId"], "printed_title": a["title"], "text": a["text"],
                "records": a["records"], "page": a["page"], "motion_id": motion_id.get(a["motion"])}
               for a in result["actions"]]
    return {"attendance": attendance, "motions": motions, "votes": votes, "actions": actions}


def result_sha256(rows: dict) -> str:
    return hashlib.sha256(json.dumps(rows, sort_keys=True, default=str).encode()).hexdigest()


# ---- the step ---------------------------------------------------------------------------------------------------------

def _candidates(conn, agencies: list[str], *, since: date | None, meeting: str | None) -> list[dict]:
    return conn.execute("""SELECT m.id,m.agency_id,m.local_date,m.minutes_url,m.minutes_status,m.minutes_note,
            s.url AS scan_url,s.sha256 AS scan_sha256,s.minutes_status AS scan_minutes_status,s.parser_version,
            s.status AS scan_status,s.open_exceptions,s.result_sha256,s.scanned_at,s.report AS scan_report,
            EXISTS(SELECT 1 FROM agenda_items i WHERE i.meeting_id=m.id AND i.active AND i.number<>'') AS has_items
        FROM meetings m LEFT JOIN minutes_scans s ON s.meeting_id=m.id
        WHERE m.agency_id=ANY(%s) AND m.minutes_url IS NOT NULL AND m.quarantine_reason IS NULL AND m.status<>'canceled'
          AND (%s::date IS NULL OR m.local_date>=%s::date) AND (%s::text IS NULL OR m.id=%s::text)
        ORDER BY m.local_date DESC NULLS LAST,m.id""", (agencies, since, since, meeting, meeting)).fetchall()


def minutes_source(row: dict) -> tuple[str, int] | None | bool:
    """``(packet URL, first page)`` for draft minutes inside a stored agenda packet, True for a minutes document of
    its own, False for a link that is not the minutes' own pages (an agenda item)."""
    url = row["minutes_url"] or ""
    from .draft_minutes import agenda_item_link  # an agenda item, even an HTML page with no "#page=", is not minutes
    if agenda_item_link(row):
        return False
    if "#" not in url:
        return True
    m = PACKET_URL.match(url)
    if m and PACKET_NOTE.search(row.get("minutes_note") or ""):
        return m["url"], int(m["page"])
    return False


def _packet_pages(conn, wanted: dict[str, tuple[str, int]]) -> dict[str, dict]:
    """Stored packet text for each meeting's draft minutes, in one query: from the first page through the page that
    records the adjournment (at most ``MAX_PACKET_PAGES``). ``{"sha256", "pages", "complete"}`` per meeting."""
    if not wanted:
        return {}
    rows = conn.execute("""SELECT w.meeting_id,p.page_number,p.text FROM jsonb_to_recordset(%s::jsonb)
            AS w(meeting_id text,url text,first integer)
        JOIN LATERAL (SELECT v.id FROM document_versions v WHERE v.url=w.url ORDER BY v.fetched_at DESC,v.id LIMIT 1) v ON true
        JOIN document_pages p ON p.document_version_id=v.id AND p.page_number BETWEEN w.first AND w.first+%s
        ORDER BY w.meeting_id,p.page_number""",
                        (json.dumps([{"meeting_id": mid, "url": url, "first": page} for mid, (url, page) in wanted.items()]),
                         MAX_PACKET_PAGES - 1)).fetchall()
    found: dict[str, dict] = {}
    for r in rows:
        entry = found.setdefault(r["meeting_id"], {"pages": [], "complete": False})
        if entry["complete"]:
            continue
        entry["pages"].append({"page_number": r["page_number"], "text": r["text"]})
        entry["complete"] = bool(ADJOURNED.search(r["text"]))
    for entry in found.values():
        entry["sha256"] = hashlib.sha256(json.dumps(entry["pages"], sort_keys=True).encode()).hexdigest()
    return found


def _plan(row: dict, fmt, *, force: bool, ai_ready: bool, now: datetime, today: date) -> str | None:
    """``download``, ``reread`` (stored text), or None (nothing to do) for one meeting."""
    if row["scan_url"] is None or row["scan_url"] != row["minutes_url"]:
        return "download"
    age = now - row["scanned_at"] if row["scanned_at"] else timedelta.max
    if row["scan_status"] == "failed":
        return "download" if age >= timedelta(hours=RETRY_HOURS) or force else None
    if row["scan_minutes_status"] == "draft" and age >= timedelta(days=DRAFT_RECHECK_DAYS) and row["local_date"] \
            and row["local_date"] >= today - timedelta(days=DRAFT_RECHECK_WINDOW_DAYS):
        return "download"
    if force:
        return "reread"
    if row["parser_version"] != fmt.version and row["open_exceptions"]:
        return "reread"
    if row["scan_status"] == "pending-ai" and ai_ready:
        return "reread"
    return None


def _agendas(conn, meeting_ids: list[str]) -> dict[str, list[dict]]:
    found: dict[str, list[dict]] = {m: [] for m in meeting_ids}
    for r in conn.execute("""SELECT id,meeting_id,number,title,full_title,section,item_order FROM agenda_items
            WHERE meeting_id=ANY(%s) AND active ORDER BY meeting_id,item_order,id""", (meeting_ids,)):
        found[r["meeting_id"]].append({"id": r["id"], "number": r["number"], "title": r["title"],
                                       "full_title": r["full_title"], "section": r["section"], "order": r["item_order"]})
    return found


def _stored_pages(conn, meeting_ids: list[str]) -> dict[str, dict]:
    found: dict[str, dict] = {}
    if not meeting_ids:
        return found
    for r in conn.execute("""SELECT meeting_id,page_number,sha256,text FROM minutes_pages WHERE meeting_id=ANY(%s)
            ORDER BY meeting_id,page_number""", (meeting_ids,)):
        entry = found.setdefault(r["meeting_id"], {"sha256": r["sha256"], "pages": []})
        entry["pages"].append({"page_number": r["page_number"], "text": r["text"]})
    return found


def _body_names() -> dict[str, str]:
    from .catalog import followed_agencies
    return {aid: (a.get("page") or {}).get("name") or a["name"] for aid, a in followed_agencies().items()}


def read_votes(conn, *, agency: str | None = None, meeting: str | None = None, since: date | None = None,
               dry_run: bool = False, force: bool = False, reader=read_pdf, max_documents: int | None = DEFAULT_MAX_DOCUMENTS,
               max_cost: float = DEFAULT_MAX_RUN_COST, monthly_budget: float = DEFAULT_MONTHLY_BUDGET,
               clients: dict | None = None, today: date | None = None, deadline: float | None = None,
               delay: float = 0.0) -> dict:
    """Read new or changed minutes of every agency with a votes format (see the module docstring)."""
    today = today or date.today()
    now = datetime.now(timezone.utc)
    formats = agency_formats()
    if agency is not None:
        if agency not in formats:
            raise SystemExit(f"{agency}: no votes format in the registry (configured: {', '.join(sorted(formats)) or 'none'})")
        formats = {agency: formats[agency]}
    report = {"dryRun": dry_run, "force": force, "documentsFound": 0, "downloaded": 0, "fromPacket": 0, "reread": 0,
              "unchanged": 0, "waitingForAgenda": 0, "notMinutesText": 0, "deferred": 0, "failed": [], "packetUnread": [], "keptDraft": [], "meetingsStored": 0, "motionsStored": {"parser": 0, "ai": 0},
              "votesStored": 0, "exceptions": [], "claudeCalls": 0, "costUsd": 0.0, "pendingAi": 0, "notes": []}
    if not formats:
        return report
    claude = None if dry_run else _Claude(conn, max_cost=max_cost, monthly_budget=monthly_budget, clients=clients,
                                          deadline=deadline)
    ai_ready = claude is not None and claude.available
    plans = []
    for row in _candidates(conn, sorted(formats), since=since, meeting=meeting):
        report["documentsFound"] += 1
        if not row["has_items"]:
            report["waitingForAgenda"] += 1
            continue
        if minutes_source(row) is False:
            report["notMinutesText"] += 1
            continue
        plan = _plan(row, formats[row["agency_id"]], force=force, ai_ready=ai_ready, now=now, today=today)
        if plan is None:
            report["unchanged"] += 1
            continue
        plans.append((row, plan))
    if dry_run:
        report["wouldRead"] = [{"meeting": r["id"], "how": plan, "url": r["minutes_url"]} for r, plan in plans]
        return report
    if not plans:
        _totals(conn, report)
        return report
    ids = [r["id"] for r, _ in plans]
    agendas = _agendas(conn, ids)
    stored = _stored_pages(conn, [r["id"] for r, plan in plans if plan == "reread"])
    packets = _packet_pages(conn, {r["id"]: src for r, plan in plans if plan == "download"
                                   and isinstance(src := minutes_source(r), tuple)})
    conn.commit()  # no transaction stays open while minutes download
    bodies = _body_names()
    writes = {"rows": {}, "pages": {}, "scans": [], "exceptions": [], "notes": {}, "keep": {}}
    downloads = 0
    for row, plan in plans:
        fmt = formats[row["agency_id"]]
        mid = row["id"]
        source = stored.get(mid) if plan == "reread" else None
        if plan == "reread" and source is None:
            plan = "download"  # stored text missing: read it from the source
        packet = minutes_source(row) if plan == "download" else None
        if isinstance(packet, tuple):
            # Draft minutes in a stored agenda packet: no download.
            source = packets.get(mid)
            if source is None or not source["complete"]:
                reason = ("the packet's text is not stored" if source is None else
                          f"no adjournment within {MAX_PACKET_PAGES} packet pages from page {packet[1]}")
                # Not a source failure: listed, tried again a day later, and the run is not degraded for it.
                report["packetUnread"].append({"meeting": mid, "url": row["minutes_url"], "reason": reason})
                writes["scans"].append(_scan(row, fmt, sha256=row["scan_sha256"], status="failed", open_exceptions=0,
                                             result_hash=row["result_sha256"], detail={"error": reason}))
                continue
            report["fromPacket"] += 1
            if source["sha256"] != row["scan_sha256"]:
                writes["pages"][mid] = source
            elif row["parser_version"] == fmt.version and row["scan_status"] == "done" and not force:
                writes["scans"].append(_scan(row, fmt, sha256=source["sha256"], status="done",
                                             open_exceptions=row["open_exceptions"], result_hash=row["result_sha256"],
                                             detail={**_carried(row), "unchangedText": True}))
                report["unchanged"] += 1
                continue
        elif plan == "download":
            if max_documents is not None and downloads >= max_documents:
                report["deferred"] += 1
                continue
            if out_of_time(deadline):
                report["deferred"] += 1
                time_budget_stop(report, "minutes are read")
                continue
            if downloads and delay:
                time.sleep(delay)
            downloads += 1
            try:
                pdf = reader(row["minutes_url"], columns=False)  # the formats read pdftotext's own layout
            except (FetchFailed, EndpointSkipped, Uncertain, subprocess.SubprocessError) as exc:
                report["failed"].append({"meeting": mid, "url": row["minutes_url"], "reason": str(exc)[:300]})
                writes["scans"].append(_scan(row, fmt, sha256=row["scan_sha256"], status="failed", open_exceptions=0,
                                             result_hash=row["result_sha256"], detail={"error": str(exc)[:300]}))
                continue
            report["downloaded"] += 1
            source = {"sha256": pdf["sha256"], "pages": pdf["pages"]}
            if source["sha256"] != row["scan_sha256"]:
                writes["pages"][mid] = source
            elif row["parser_version"] == fmt.version and row["scan_status"] == "done" and not force:
                # The same text at a new URL or a re-checked draft: the stored reading stands.
                writes["scans"].append(_scan(row, fmt, sha256=source["sha256"], status="done",
                                             open_exceptions=row["open_exceptions"], result_hash=row["result_sha256"],
                                             detail={**_carried(row), "unchangedText": True}))
                report["unchanged"] += 1
                continue
        else:
            report["reread"] += 1
        if plan == "download" and (reason := _reads_worse(row, fmt, source, agendas[mid])):
            # An approved copy that reads worse than the draft: the draft's rows, pages, and links stay.
            writes["pages"].pop(mid, None)
            report["keptDraft"].append({"meeting": mid, "url": row["minutes_url"], "reason": reason})
            carried = _carried(row)
            kept = {"draftUrl": row["scan_url"], "draftSha256": row["scan_sha256"], "draftStatus": "draft",
                    **carried.get("keptDraft", {}), "reason": reason}  # a second worse copy keeps the first draft's
            writes["scans"].append(_scan(row, fmt, sha256=source["sha256"], status=row["scan_status"],
                                         open_exceptions=row["open_exceptions"], result_hash=row["result_sha256"],
                                         detail={**carried, "keptDraft": kept}))
            continue
        try:
            parsed = fmt.parse(source["pages"], agenda=agendas[mid])
        except Exception as exc:  # a parser bug: nothing is stored and the document is an exception
            parsed = None
            outcome = {"result": {"attendance": [], "motions": [], "actions": [], "exceptions": [], "notes": []},
                       "exceptions": [{"block": "document", "kind": "document", "page": None, "text": "",
                                       "reason": f"parser error: {type(exc).__name__}: {exc}"[:500], "claudeCalled": False,
                                       "model": None, "accepted": False, "aiReason": None}], "pendingAi": False}
        if parsed is not None:
            outcome = read_document(parsed, agendas[mid], claude=claude, meeting=row,
                                    body=bodies.get(row["agency_id"], row["agency_id"]))
        result = outcome["result"]
        rows = _rows(mid, result, version=fmt.version, sha256=source["sha256"])
        digest = result_sha256(rows)
        if digest != row["result_sha256"] or mid in writes["pages"]:
            writes["rows"][mid] = rows
            report["meetingsStored"] += 1
            for m in rows["motions"]:
                report["motionsStored"][m["method"]] += 1
            report["votesStored"] += len(rows["votes"])
        open_rows = outcome["exceptions"]
        for exc in open_rows:
            writes["exceptions"].append({"meeting_id": mid, "minutes_sha256": source["sha256"], "format": fmt.format,
                                         "parser_version": fmt.version, "block": exc["block"], "page": exc["page"],
                                         "block_text": exc["text"] or "", "reason": exc["reason"],
                                         "claude_called": exc["claudeCalled"], "model": exc["model"],
                                         "accepted": exc["accepted"], "ai_reason": exc["aiReason"]})
            report["exceptions"].append({"meeting": mid, "block": exc["block"], "reason": exc["reason"],
                                         "claudeCalled": exc["claudeCalled"], "accepted": exc["accepted"]})
        writes["keep"][mid] = [[source["sha256"], fmt.version, e["block"]] for e in open_rows]
        writes["notes"][mid] = review_notes(outcome["exceptions"])
        status = "pending-ai" if outcome["pendingAi"] else "done"
        report["pendingAi"] += status == "pending-ai"
        report["notes"] += [f"{mid}: {note}" for note in result.get("notes", [])]
        detail = {"motions": len(rows["motions"]), "exceptions": len(open_rows), "rollCall": bool(rows["attendance"])}
        if plan == "reread" and (kept := (row["scan_report"] or {}).get("keptDraft")):
            detail["keptDraft"] = kept  # the stored text is still the draft's
        writes["scans"].append(_scan(row, fmt, sha256=source["sha256"], status=status, open_exceptions=len(open_rows),
                                     result_hash=digest, detail=detail))
    if claude is not None:
        report["claudeCalls"], report["costUsd"] = claude.calls, round(claude.cost, 6)
        if claude.stopped and report["pendingAi"]:
            if claude.available:
                report["stoppedEarly"] = f"{claude.stopped}; remaining exceptions are sent to Claude on a later run"
            else:
                report["claudeUnavailable"] = f"{claude.stopped}; exceptions stay open and store nothing"
    _write(conn, writes)
    affected = sorted({r["agency_id"] for r, _ in plans if r["id"] in writes["rows"]})
    report["roster"] = update_roster(conn, affected) if affected else {"changed": 0, "nearDuplicates": []}
    conn.commit()
    _totals(conn, report)
    return report


def _carried(row: dict) -> dict:
    """What a scan's report says about the rows stored, kept when a new scan leaves those rows as they are."""
    prior = row["scan_report"] or {}
    return {k: prior[k] for k in ("motions", "exceptions", "rollCall", "keptDraft") if k in prior}


def _reads_worse(row: dict, fmt, source: dict, agenda: list[dict]) -> str | None:
    """Why a newly downloaded approved copy should not replace the draft whose rows are stored, or None.

    Only a copy at a new URL, not itself a draft, replacing rows read from a draft is compared (the draft's scan, or
    an approved copy already set aside for it). It reads worse when it has no text
    (fewer than ``MIN_TEXT_LETTERS`` letters), or when the parser alone (no Claude) reads fewer motions from it than
    the draft stored, or cannot read its roll call where the draft's was read. Deterministic, and decided before any
    model call."""
    prior = row["scan_report"] or {}
    from_draft = row["scan_minutes_status"] == "draft" or bool(prior.get("keptDraft"))
    if not (from_draft and row["minutes_status"] != "draft" and row["scan_url"] and row["scan_url"] != row["minutes_url"]
            and row["scan_status"] in ("done", "pending-ai")):
        return None
    if sum(c.isalpha() for page in source["pages"] for c in page["text"] or "") < MIN_TEXT_LETTERS:
        return "the approved copy has no text"
    draft_motions = int(prior.get("motions") or 0)
    draft_roll_call = prior.get("rollCall", draft_motions > 0)  # scans from before rollCall was recorded
    try:
        trial = vote_check.check(fmt.parse(source["pages"], agenda=agenda), agenda)
    except Exception as exc:  # a parser bug on the approved copy: the draft's reading stands
        return f"the parser failed on the approved copy ({type(exc).__name__})"
    if draft_roll_call and not trial["attendance"]:
        return "the approved copy's roll call could not be read and the draft's was"
    if len(trial["motions"]) < draft_motions:
        return f"the approved copy gives {len(trial['motions'])} motions where the draft gave {draft_motions}"
    return None


def _scan(row: dict, fmt, *, sha256, status: str, open_exceptions: int, result_hash, detail: dict) -> dict:
    return {"meeting_id": row["id"], "agency_id": row["agency_id"], "format": fmt.format, "url": row["minutes_url"],
            "sha256": sha256, "minutes_status": row["minutes_status"], "parser_version": fmt.version, "status": status,
            "open_exceptions": open_exceptions, "result_sha256": result_hash, "report": detail}


def _write(conn, writes: dict) -> None:
    """Every row of the run in a fixed number of statements (decision 0020)."""
    changed = sorted(writes["rows"])
    if changed:
        conn.execute("DELETE FROM minutes_item_actions WHERE meeting_id=ANY(%s)", (changed,))
        conn.execute("DELETE FROM minutes_motions WHERE meeting_id=ANY(%s)", (changed,))
        conn.execute("DELETE FROM meeting_attendance WHERE meeting_id=ANY(%s)", (changed,))
        rows = {kind: [r for mid in changed for r in writes["rows"][mid][kind]]
                for kind in ("attendance", "motions", "votes", "actions")}
        if rows["attendance"]:
            conn.execute("""INSERT INTO meeting_attendance(meeting_id,member_key,name,title,present,remote,sat_for,page,method)
                SELECT meeting_id,member_key,name,title,present,remote,sat_for,page,method FROM jsonb_to_recordset(%s::jsonb)
                AS r(meeting_id text,member_key text,name text,title text,present boolean,remote boolean,sat_for text,
                     page integer,method text)""", (json.dumps(rows["attendance"]),))
        if rows["motions"]:
            conn.execute("""INSERT INTO minutes_motions(id,meeting_id,ordinal,scope,item_number,mover_key,mover_name,
                    seconder_key,seconder_name,result_text,outcome,outcome_inferred,tally,derived,method,parser_version,
                    minutes_sha256,page,quote)
                SELECT id,meeting_id,ordinal,scope,item_number,mover_key,mover_name,seconder_key,seconder_name,result_text,
                    outcome,outcome_inferred,tally,derived,method,parser_version,minutes_sha256,page,quote
                FROM jsonb_to_recordset(%s::jsonb)
                AS r(id text,meeting_id text,ordinal integer,scope text,item_number text,mover_key text,mover_name text,
                     seconder_key text,seconder_name text,result_text text,outcome text,outcome_inferred boolean,
                     tally jsonb,derived boolean,method text,parser_version text,minutes_sha256 text,page integer,
                     quote text)""",
                         (json.dumps(rows["motions"]),))
        if rows["votes"]:
            conn.execute("""INSERT INTO minutes_votes(motion_id,item_number,member_key,name,vote,derived)
                SELECT motion_id,item_number,member_key,name,vote,derived FROM jsonb_to_recordset(%s::jsonb)
                AS r(motion_id text,item_number text,member_key text,name text,vote text,derived boolean)""",
                         (json.dumps(rows["votes"]),))
        if rows["actions"]:
            conn.execute("""INSERT INTO minutes_item_actions(meeting_id,ordinal,item_number,agenda_item_id,printed_title,
                    text,records,page,motion_id)
                SELECT meeting_id,ordinal,item_number,agenda_item_id,printed_title,text,records,page,motion_id
                FROM jsonb_to_recordset(%s::jsonb) AS r(meeting_id text,ordinal integer,item_number text,
                     agenda_item_id text,printed_title text,text text,records jsonb,page integer,motion_id text)""",
                         (json.dumps(rows["actions"]),))
    if writes["pages"]:
        ids = sorted(writes["pages"])
        conn.execute("DELETE FROM minutes_pages WHERE meeting_id=ANY(%s)", (ids,))
        pages = [{"meeting_id": mid, "page_number": p["page_number"], "sha256": writes["pages"][mid]["sha256"],
                  "text": p["text"]} for mid in ids for p in writes["pages"][mid]["pages"]]
        conn.execute("""INSERT INTO minutes_pages(meeting_id,page_number,sha256,text)
            SELECT meeting_id,page_number,sha256,text FROM jsonb_to_recordset(%s::jsonb)
            AS r(meeting_id text,page_number integer,sha256 text,text text)""", (json.dumps(pages),))
    if writes["exceptions"]:
        conn.execute("""INSERT INTO vote_exceptions(meeting_id,minutes_sha256,format,parser_version,block,page,block_text,
                reason,claude_called,model,accepted,ai_reason)
            SELECT meeting_id,minutes_sha256,format,parser_version,block,page,block_text,reason,claude_called,model,
                accepted,ai_reason FROM jsonb_to_recordset(%s::jsonb) AS r(meeting_id text,minutes_sha256 text,
                format text,parser_version text,block text,page integer,block_text text,reason text,claude_called boolean,
                model text,accepted boolean,ai_reason text)
            ON CONFLICT(meeting_id,minutes_sha256,parser_version,block) DO UPDATE SET reason=excluded.reason,
                block_text=excluded.block_text,page=excluded.page,
                claude_called=vote_exceptions.claude_called OR excluded.claude_called,
                model=COALESCE(excluded.model,vote_exceptions.model),
                accepted=CASE WHEN excluded.claude_called THEN excluded.accepted ELSE vote_exceptions.accepted END,
                ai_reason=COALESCE(excluded.ai_reason,vote_exceptions.ai_reason),status='open',closed_at=NULL
            WHERE (vote_exceptions.reason,vote_exceptions.claude_called,vote_exceptions.accepted,vote_exceptions.status)
                IS DISTINCT FROM (excluded.reason,vote_exceptions.claude_called OR excluded.claude_called,
                CASE WHEN excluded.claude_called THEN excluded.accepted ELSE vote_exceptions.accepted END,'open')""",
                     (json.dumps(writes["exceptions"]),))
    if writes["keep"]:
        # Exceptions of these meetings that this read did not raise again are closed: a better parser reads them now.
        conn.execute("""UPDATE vote_exceptions e SET status='closed',closed_at=now()
            FROM jsonb_each(%s::jsonb) AS k(meeting_id,keep)
            WHERE e.meeting_id=k.meeting_id AND e.status='open'
              AND NOT k.keep @> jsonb_build_array(jsonb_build_array(e.minutes_sha256,e.parser_version,e.block))""",
                     (json.dumps(writes["keep"]),))
    if writes["notes"]:
        conn.execute("""UPDATE meetings m SET review_notes=n.kept || n.notes
            FROM (SELECT r.meeting_id,r.notes,COALESCE((SELECT jsonb_agg(x) FROM jsonb_array_elements(m2.review_notes) x
                         WHERE NOT (x #>> '{}') LIKE %s),'[]'::jsonb) AS kept
                  FROM jsonb_to_recordset(%s::jsonb) AS r(meeting_id text,notes jsonb) JOIN meetings m2 ON m2.id=r.meeting_id) n
            WHERE m.id=n.meeting_id AND m.review_notes IS DISTINCT FROM n.kept || n.notes""",
                     (NOTE_PREFIX + "%", json.dumps([{"meeting_id": k, "notes": v} for k, v in writes["notes"].items()])))
    if writes["scans"]:
        conn.execute("""INSERT INTO minutes_scans(meeting_id,agency_id,format,url,sha256,minutes_status,parser_version,status,
                open_exceptions,result_sha256,report)
            SELECT meeting_id,agency_id,format,url,sha256,minutes_status,parser_version,status,open_exceptions,
                result_sha256,report FROM jsonb_to_recordset(%s::jsonb) AS r(meeting_id text,agency_id text,format text,
                url text,sha256 text,minutes_status text,parser_version text,status text,open_exceptions integer,
                result_sha256 text,report jsonb)
            ON CONFLICT(meeting_id) DO UPDATE SET agency_id=excluded.agency_id,format=excluded.format,url=excluded.url,
                sha256=excluded.sha256,minutes_status=excluded.minutes_status,parser_version=excluded.parser_version,
                status=excluded.status,open_exceptions=excluded.open_exceptions,result_sha256=excluded.result_sha256,
                report=excluded.report,scanned_at=now()""", (json.dumps(writes["scans"]),))


# ---- roster --------------------------------------------------------------------------------------------------------------

def near(a: str, b: str) -> bool:
    """Two member keys of one body that may name the same person: a misspelling, or a surname with and without initials."""
    if a == b:
        return False
    ta, tb = a.split(), b.split()
    if ta[-1] == tb[-1] and (len(ta) > 1 or len(tb) > 1):
        return True
    shortest = min(len(a), len(b))
    return shortest >= 5 and edit_distance(a, b, 2) <= (1 if shortest < 8 else 2)


def update_roster(conn, agencies: list[str]) -> dict:
    """Recompute ``body_roster`` for ``agencies`` from stored attendance; three statements."""
    observed: dict[tuple[str, str], dict] = {}
    for r in conn.execute("""SELECT m.agency_id,m.local_date,a.member_key,a.name,a.title,a.present
            FROM meeting_attendance a JOIN meetings m ON m.id=a.meeting_id WHERE m.agency_id=ANY(%s)
            ORDER BY m.local_date,m.id""", (agencies,)):
        entry = observed.setdefault((r["agency_id"], r["member_key"]), {
            "agency_id": r["agency_id"], "member_key": r["member_key"], "name": r["name"], "titles": set(),
            "first_seen": r["local_date"], "last_seen": r["local_date"], "meetings_seen": 0, "meetings_present": 0})
        entry["name"] = r["name"]  # the latest printing
        if r["title"]:
            entry["titles"].add(r["title"])
        entry["last_seen"] = r["local_date"] or entry["last_seen"]
        entry["meetings_seen"] += 1
        entry["meetings_present"] += bool(r["present"])
    by_agency: dict[str, list[str]] = {}
    for agency_id, key in observed:
        by_agency.setdefault(agency_id, []).append(key)
    rows, flagged = [], []
    for (agency_id, key), entry in sorted(observed.items()):
        similar = sorted(observed[(agency_id, other)]["name"] for other in by_agency[agency_id] if near(key, other))
        if similar:
            flagged.append({"agency": agency_id, "name": entry["name"], "similarTo": similar})
        rows.append({**entry, "titles": sorted(entry["titles"]), "near_duplicates": similar,
                     "first_seen": entry["first_seen"].isoformat() if entry["first_seen"] else None,
                     "last_seen": entry["last_seen"].isoformat() if entry["last_seen"] else None})
    changed = conn.execute("""INSERT INTO body_roster(agency_id,member_key,name,titles,first_seen,last_seen,meetings_seen,
            meetings_present,near_duplicates)
        SELECT agency_id,member_key,name,titles,first_seen,last_seen,meetings_seen,meetings_present,near_duplicates
        FROM jsonb_to_recordset(%s::jsonb) AS r(agency_id text,member_key text,name text,titles jsonb,first_seen date,
             last_seen date,meetings_seen integer,meetings_present integer,near_duplicates jsonb)
        ON CONFLICT(agency_id,member_key) DO UPDATE SET name=excluded.name,titles=excluded.titles,
            first_seen=excluded.first_seen,last_seen=excluded.last_seen,meetings_seen=excluded.meetings_seen,
            meetings_present=excluded.meetings_present,near_duplicates=excluded.near_duplicates,updated_at=now()
        WHERE (body_roster.name,body_roster.titles,body_roster.first_seen,body_roster.last_seen,body_roster.meetings_seen,
               body_roster.meetings_present,body_roster.near_duplicates)
          IS DISTINCT FROM (excluded.name,excluded.titles,excluded.first_seen,excluded.last_seen,excluded.meetings_seen,
               excluded.meetings_present,excluded.near_duplicates)""", (json.dumps(rows),)).rowcount
    removed = conn.execute("""DELETE FROM body_roster b WHERE b.agency_id=ANY(%s)
        AND NOT EXISTS (SELECT 1 FROM jsonb_to_recordset(%s::jsonb) AS r(agency_id text,member_key text)
                        WHERE r.agency_id=b.agency_id AND r.member_key=b.member_key)""",
                           (agencies, json.dumps([{"agency_id": r["agency_id"], "member_key": r["member_key"]}
                                                  for r in rows]))).rowcount
    return {"changed": changed + removed, "nearDuplicates": flagged}


def _totals(conn, report: dict) -> None:
    """Archive-wide counts for the run summary, in one query."""
    row = conn.execute("""SELECT
        (SELECT COALESCE(jsonb_object_agg(method,n),'{}'::jsonb) FROM (SELECT method,count(*) AS n FROM minutes_motions
            GROUP BY method) x) AS motions,
        (SELECT count(*) FROM vote_exceptions WHERE status='open') AS open_exceptions,
        (SELECT count(*) FROM body_roster WHERE near_duplicates<>'[]'::jsonb) AS near_duplicates""").fetchone()
    conn.commit()
    report["totals"] = {"motionsByMethod": {"parser": row["motions"].get("parser", 0), "ai": row["motions"].get("ai", 0)},
                        "openExceptions": row["open_exceptions"], "rosterNearDuplicates": row["near_duplicates"]}


# ---- operator listing and the export's bulk reader --------------------------------------------------------------------

def _reason_group(reason: str) -> str:
    """A reason without the names and numbers that vary between documents, for grouping."""
    text = re.sub(r"(['\"‘“]).*?(['\"’”])", "…", reason)
    return re.sub(r"\d+", "N", text)


def list_exceptions(conn, *, include_closed: bool = False) -> dict:
    """Exceptions grouped by format and reason, newest first within each group."""
    rows = conn.execute("""SELECT id,meeting_id,format,parser_version,block,page,reason,claude_called,model,accepted,
            ai_reason,status,created_at,left(block_text,400) AS excerpt FROM vote_exceptions
        WHERE %s OR status='open' ORDER BY format,created_at DESC,id DESC""", (include_closed,)).fetchall()
    groups: dict[tuple[str, str], list[dict]] = {}
    for r in rows:
        groups.setdefault((r["format"], _reason_group(r["reason"])), []).append(r)
    return {"count": len(rows), "groups": [
        {"format": fmt, "reason": reason, "count": len(found),
         "claudeAccepted": sum(1 for r in found if r["accepted"]),
         "exceptions": [{"id": r["id"], "meeting": r["meeting_id"], "block": r["block"], "page": r["page"],
                         "reason": r["reason"], "parserVersion": r["parser_version"], "claudeCalled": r["claude_called"],
                         "accepted": r["accepted"], "aiReason": r["ai_reason"], "status": r["status"],
                         "excerpt": r["excerpt"]} for r in found]}
        for (fmt, reason), found in sorted(groups.items(), key=lambda g: (-len(g[1]), g[0]))]}


def votes_by_item(conn, meeting_ids: list[str] | None = None) -> dict[str, list[dict]]:
    """``{agenda item ID: [record]}`` for every stored action, in four queries whatever the archive's size.

    Each record is one thing the minutes say about the item, in order: ``{"text", "records", "page", "minutesUrl",
    "minutesStatus", "motion"}``, where ``motion`` is None for an action without a vote, or ``{"scope", "mover",
    "seconder", "result", "outcome", "outcomeInferred", "method", "derived", "votes": [{"name", "vote", "derived"}],
    "counts"}`` with the
    votes as they apply to this item (a consent motion's per-item exceptions applied). An action is attached to the
    agenda item it was stored with while that item is active and its number and title still agree; otherwise to the
    meeting's active item with the same number and an agreeing title; otherwise it is left out (stored, not shown).
    """
    where = "WHERE a.meeting_id=ANY(%s)" if meeting_ids is not None else ""
    params = (meeting_ids,) if meeting_ids is not None else ()
    # Rows read from a draft that was kept over a worse approved copy link to the draft (minutes_scans.report).
    actions = conn.execute(f"""SELECT a.meeting_id,a.ordinal,a.item_number,a.agenda_item_id,a.printed_title,a.text,
            a.records,a.page,a.motion_id,
            COALESCE(s.report#>>'{{keptDraft,draftUrl}}',m.minutes_url) AS minutes_url,
            CASE WHEN s.report ? 'keptDraft' THEN 'draft' ELSE m.minutes_status END AS minutes_status
        FROM minutes_item_actions a JOIN meetings m ON m.id=a.meeting_id
        LEFT JOIN minutes_scans s ON s.meeting_id=a.meeting_id {where} ORDER BY a.meeting_id,a.ordinal""", params).fetchall()
    motions = {r["id"]: r for r in conn.execute(f"""SELECT o.id,o.scope,o.mover_name,o.seconder_name,o.result_text,
            o.outcome,o.outcome_inferred,o.method,o.derived,o.tally FROM minutes_motions o
        {where.replace('a.meeting_id', 'o.meeting_id')}""", params)}
    votes: dict[str, list[dict]] = {}
    for r in conn.execute(f"""SELECT v.motion_id,v.item_number,v.member_key,v.name,v.vote,v.derived FROM minutes_votes v
            JOIN minutes_motions o ON o.id=v.motion_id {where.replace('a.meeting_id', 'o.meeting_id')}
            ORDER BY v.motion_id,v.item_number,v.member_key""", params):
        votes.setdefault(r["motion_id"], []).append({"key": r["member_key"], "name": r["name"], "vote": r["vote"],
                                                     "derived": r["derived"], "item": r["item_number"] or None})
    items: dict[str, list[dict]] = {}
    for r in conn.execute(f"""SELECT i.id,i.meeting_id,i.number,i.title,i.full_title FROM agenda_items i
            WHERE i.active AND i.meeting_id IN (SELECT DISTINCT a.meeting_id FROM minutes_item_actions a {where})""", params):
        items.setdefault(r["meeting_id"], []).append(r)
    found: dict[str, list[dict]] = {}
    for a in actions:
        candidates = items.get(a["meeting_id"], [])

        def agrees(item) -> bool:
            return norm_number(item["number"] or "") == norm_number(a["item_number"]) and vote_check.title_agrees(
                [t for t in (item["title"], item["full_title"]) if t], a["printed_title"])
        target = next((i for i in candidates if i["id"] == a["agenda_item_id"] and agrees(i)), None) \
            or next((i for i in candidates if agrees(i)), None)
        if target is None:
            continue
        motion = None
        if a["motion_id"] and a["motion_id"] in motions:
            o = motions[a["motion_id"]]
            applied = vote_check.resolved_item_votes(votes.get(o["id"], []), a["item_number"])
            counts = {v: sum(1 for x in applied if x["vote"] == v) for v in VOTES}
            motion = {"scope": o["scope"], "mover": o["mover_name"], "seconder": o["seconder_name"],
                      "result": o["result_text"], "outcome": o["outcome"], "outcomeInferred": o["outcome_inferred"],
                      "method": o["method"], "derived": o["derived"],
                      "votes": [{"name": v["name"], "vote": v["vote"], "derived": v["derived"]} for v in applied],
                      "counts": counts, "tally": o["tally"]}
        found.setdefault(target["id"], []).append({"text": a["text"], "records": a["records"], "page": a["page"],
                                                   "minutesUrl": a["minutes_url"], "minutesStatus": a["minutes_status"],
                                                   "motion": motion})
    return found


def minutes_page_url(url: str, page: int | None) -> str:
    """The minutes link opened at ``page``: minutes are always read from a PDF, so ``#page=N`` applies. A page already in
    the fragment (draft minutes inside an agenda packet link to the page where they begin) is replaced, not repeated."""
    if not page:
        return url
    base, _, fragment = url.partition("#")
    kept = [part for part in fragment.split("&") if part and not part.startswith("page=")]
    return f"{base}#{'&'.join([*kept, f'page={int(page)}'])}"


def public_actions(conn, meeting_ids: list[str] | None = None) -> dict[str, list[dict]]:
    """``{agenda item ID: [action]}`` as the public export carries it (``AgendaItem.minutesActions`` in
    ``packages/domain/public.ts``), from ``votes_by_item`` in the same four queries. Items with nothing recorded are
    absent. Each action: ``text`` (verbatim, or null for an item a motion covers without printing one), ``records``,
    ``page``, ``url`` (the minutes at that page), ``minutesStatus``, and ``motion`` (null for an action without a vote).
    A motion carries the minutes' printed tally as ``printed`` only when the minutes printed one ("carried unanimously",
    "Vote: 4-1"), so the website can say the votes were derived from it, as the minutes put it, and
    ``outcomeInferred: true`` only when the minutes print no result line and the outcome was read from the votes.
    Rows kept from a draft over a worse approved copy link to the draft and are labelled draft."""
    found: dict[str, list[dict]] = {}
    for item_id, records_ in votes_by_item(conn, meeting_ids).items():
        for r in records_:
            action = {"text": r["text"], "records": [{"kind": x.get("kind"), "number": x.get("number")} for x in r["records"] or []],
                      "page": r["page"], "url": minutes_page_url(r["minutesUrl"], r["page"]),
                      "minutesStatus": r["minutesStatus"] or "approved", "motion": None}
            if (m := r["motion"]) is not None:
                tally = m.get("tally") or {}
                action["motion"] = {key: m[key] for key in ("scope", "mover", "seconder", "result", "outcome", "method",
                                                             "derived", "votes", "counts")}
                if m.get("outcomeInferred"):
                    action["motion"]["outcomeInferred"] = True
                if printed := tally.get("printed"):
                    action["motion"]["printed"] = printed
            if action["text"] or action["motion"]:
                found.setdefault(item_id, []).append(action)
    return found
