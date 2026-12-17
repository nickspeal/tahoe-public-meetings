"""Formats ``granicus-vote-table`` and ``granicus-vote-table-rtc``: Douglas County's Granicus minutes (Board of County
Commissioners, Planning Commission, and the Regional Transportation Commission when it sits with the Board).

The minutes are a near-verbatim transcript ("When applicable, the minutes below have been transcribed") that reprints
the agenda's numbers and text. Every page repeats a header ("DOUGLAS COUNTY BOARD OF COMMISSIONERS" / "MEETING OF
NOVEMBER 19, 2026") and a date footer, which are dropped. The parser never reads the transcript's speech for votes:
every action is a fixed table printed after the item's discussion::

    MOTION TO: Approve the agenda; carried.
         RESULT:     APPROVED [UNANIMOUS]
         MOVER:      Sharla Hales, Commissioner
         SECONDER:   Wesley Rice, Commissioner
         AYES:       Wesley Rice, Sharla Hales, Danny Tarkanian, Nathan
                     E Tolbert
         NAYES:      ...            (ABSTAIN:, RECUSED:, ABSENT: when printed)

- ``RESULT`` gives the outcome; the motion text's "; carried." is not trusted (a tie printed "; carried." has
  ``RESULT: DENIED``). "[UNANIMOUS]" means no one voted no, not that every member voted.
- A name list wraps onto an indented line, which is joined with a space ("Nathan" / "E Tolbert"); pdftotext sometimes
  prints the first line of names above the label and the rest on the label's line, which is read the same way. When a
  wrapped line could belong to the list above or the list below, the one reading whose every name is on a roll call
  is taken; if both or neither are, the table is an exception.
- An item with no vote prints a lone ``RESULT: PRESENTATION HELD.`` or ``RESULT: CONTINUED``: an action, no motion.
- Absent members are not printed. The parser adds an absent vote for each member the roll call lists under
  ``COMMISSIONERS ABSENT:``, and for a member a stand-alone note places outside the meeting when the motion was taken
  ("Commissioner Hales joined the meeting via Zoom."). A member the roll call lists present whose arrival is noted
  later is read as absent at the roll call (``present: false``), so the votes before the note list her absent. A member
  who stepped out with no such note is missing from the table and the motion is an exception: the transcript's
  "he's out right now" is never read as an absence.
- A printed name must be the roll call's member by first name and surname ("Kenneth W Miller" for Kenneth Miller,
  "McLKalip" one letter off), not only by surname: "Dan Rice" is never Wesley Rice.
- The action stored for a motion is its text without "MOTION TO:" and the closing "; carried." ("Approve the agenda");
  the outcome is the motion's ``RESULT``. A block that fails keeps no action, so a motion's text never stands alone as
  if it were what happened.

Roll call: ``COMMISSIONERS PRESENT:`` and ``COMMISSIONERS ABSENT:``, one "Full Name, Title" per line, "- via Zoom" for
remote attendance; ``STAFF PRESENT:`` follows. A joint meeting with the Regional Transportation Commission prints a
second list, ``REGIONAL TRANSPORTATION COMMISSIONERS PRESENT:``. The two formats differ only in which list is the body's
roll call: ``granicus-vote-table`` reads the unqualified ``COMMISSIONERS`` list (the Board, the Planning Commission),
``granicus-vote-table-rtc`` the transportation commission's. A motion whose names are all on another body's list (the
Board's motions in a joint meeting stored for the RTC, or the reverse) is that body's and is left out with a note; so
is a result without a vote ("PRESENTATION HELD") under an item where this body did not vote. A motion naming anyone on
neither list is an exception: the Sheriff votes on Liquor Board items but is listed only under ``STAFF PRESENT``, and
his vote is never dropped or guessed into the Board's roll call, and the block is marked ``noClaude`` so it is logged
and never sent to Claude (whose only way to pass validation would be to drop his vote).

Items: a numbered line ("4.    APPROVAL OF AGENDA", "11.1 For presentation only. …") starts an item only when its
number is a stored agenda item's and its title agrees with that item's, so the transcript's numbered sentences never
start one. A line printed like an item ("13.7 For possible action. …") whose number is not the agenda's starts the
item its title agrees with when exactly one does (``vote_check`` matches it by title and notes the printed number);
otherwise a vote table after it in the same block is an exception, never the previous item's. The consent motion sits
under ``CONSENT CALENDAR``, before "9. CONSENT ITEMS" and the lettered items ("A.    For possible action. …", stored as
``9.A``); its text says what it covers ("Approve the Consent Calendar Items
A-H", or "with the notation of the omission of Item E listed on the agenda and Items L and N pulled from the agenda"),
and anything else in it is an exception. Section headings in capitals (the agenda's section names, "APPROVAL OF
AGENDA", "CLOSING PUBLIC COMMENT (NO ACTION)", "ADJOURNMENT") end an item; "PUBLIC COMMENT" inside an item does not.
The Planning Commission's unnumbered "APPROVAL OF AGENDA" and "APPROVAL OF MINUTES" become item blocks with no number,
so ``vote_check`` stores their votes only when the agenda lists the item, and otherwise logs them (the maintainer's
decision of 2026-12-17). Reading ends at "Respectfully submitted", so a packet page that runs on into the next
document adds nothing.
"""
from __future__ import annotations

import re
from collections import Counter
from functools import partial

from ..participation import loose
from ..staff_reports import norm_number
from . import (
    NAME,
    NONE,
    AgendaItems,
    VoteFormat,
    clean_name,
    collapse,
    edit_distance,
    match_member,
    member_key,
    presence_notes,
    records,
    title_agrees,
    vote_names,
)

VERSION = "granicus-vote-table-2"
RTC_VERSION = "granicus-vote-table-rtc-2"
BOARD = "COMMISSIONERS"
RTC = "REGIONAL TRANSPORTATION COMMISSIONERS"

MAX_TITLE_LINES = 4
MAX_MOTION_LINES = 14
INDENT = 10  # a wrapped name list is indented to the value column

# Roll call lists: "COMMISSIONERS PRESENT:", "REGIONAL TRANSPORTATION COMMISSIONERS ABSENT:", "STAFF PRESENT:".
LIST = re.compile(r"^\s*(?P<body>[A-Z][A-Z ]*?)\s+(?P<state>PRESENT|ABSENT)\s*:\s*$")
REMOTE_SUFFIX = re.compile(r"\s*(?:[-–—]|\()\s*(?:via|by)\s+(?:zoom|telephone|phone|teleconference)\s*\)?\s*$", re.I)
MOTION = re.compile(r"^\s*MOTION\s+TO\s*:\s*(?P<text>.*)$")
LABEL = re.compile(r"^\s*(?P<label>[A-Z][A-Z ]{1,24}?)\s*:\s*(?P<value>.*)$")
VOTE_FIELDS = {"AYES": "yes", "AYE": "yes", "YEAS": "yes", "NAYES": "no", "NAYS": "no", "NAY": "no", "NOES": "no",
               "ABSTAIN": "abstain", "ABSTAINED": "abstain", "ABSTENTIONS": "abstain", "ABSTENTION": "abstain",
               "RECUSED": "recused", "RECUSAL": "recused", "RECUSE": "recused", "ABSENT": "absent",
               "EXCUSED": "absent"}
TABLE_FIELDS = {"RESULT", "MOVER", "SECONDER", *VOTE_FIELDS}
_VOTE_LABELS = {k.casefold(): v for k, v in VOTE_FIELDS.items()}  # vote_names reads labels case-folded
RESULT = re.compile(r"^(?P<word>APPROVED|ADOPTED|CARRIED|PASSED|DENIED|FAILED|REJECTED)\s*(?:\[\s*(?P<unanimous>"
                    r"UNANIMOUS)\s*\])?\.?$", re.I)
FAILED_WORDS = {"DENIED", "FAILED", "REJECTED"}
CARRIED = re.compile(r"[;,]\s*(?:carried|denied|failed|passed)\.?\s*$", re.I)

ITEM = re.compile(r"^\s{0,3}(?P<number>\d{1,2}(?:\.\d{1,2})?)\.?\s+(?P<title>\S.*)$")
LETTER = re.compile(r"^\s{0,3}(?P<letter>[A-Z])\.\s+(?P<title>\S.*)$")
ACTION_PREFIX = re.compile(r"^For\s+(?:possible\s+action|presentation\s+only|presentation|discussion(?:\s+only)?|"
                           r"information(?:\s+only)?)\s*[.:]?\s*", re.I)
CONSENT_CALENDAR = re.compile(r"^\s*CONSENT\s+CALENDAR\s*$")
CONSENT_ITEMS = re.compile(r"^\s{0,3}(?P<number>\d{1,2})\.\s+CONSENT\s+ITEMS\s*$")
PULLED_ITEM = re.compile(r"(?i)\bpulled\s+from\s+the\s+consent\b")
# Capitalised headings that end an item, besides the agenda's own section names. Not a bare "PUBLIC COMMENT": the
# transcript prints it inside an item, before the item's motion.
HEADINGS = re.compile(r"^(?:CALL TO ORDER|PLEDGE OF ALLEGIANCE|(?:OPENING|CLOSING) PUBLIC COMMENT\b.*|"
                      r"APPROVAL OF (?:THE )?"
                      r"AGENDA|APPROVAL OF (?:THE )?(?:PREVIOUS |DRAFT )?MINUTES|PUBLIC HEARINGS?|ADJOURNMENT|"
                      r"ADMINISTRATIVE AGENDA|PRESENTATIONS?|CONSENT CALENDAR|CONSENT ITEMS)$")
PROCEDURAL = re.compile(r"^APPROVAL OF (?:THE )?(?:AGENDA|(?:PREVIOUS |DRAFT )?MINUTES)$")
END = re.compile(r"^\s*Respectfully\s+submitted\b", re.I)
# A note on its own line that a member came or went: "Commissioner Hales joined the meeting via Zoom."
NOTE = re.compile(r"^(?:[A-Z][\w'’.-]*\s+){1,4}(?:joined|rejoined|left|returned to|arrived at|departed|recused "
                  r"(?:himself|herself|themselves|themself)(?: from)?)\b[^.]{0,80}\.?$")
HEADER_LINES = 2  # lines at the top and bottom of a page that may be a running header or footer
FOOTER = re.compile(r"\d{1,3}|(?:Page \d+ of \d+)|[A-Z][a-z]+ \d{1,2}, \d{4}")

# The consent motion's text: "Approve the Consent Calendar Items A-H", then what it leaves out.
CONSENT_MOTION = re.compile(r"^(?i:approve\s+the\s+consent\s+(?:calendar|agenda))(?:\s+(?i:items?)\s+(?P<first>[A-Z])"
                            r"(?:\s*[-–]\s*(?P<last>[A-Z]))?\b)?(?P<rest>.*)$")
ITEM_LETTERS = re.compile(r"\b(?i:items?)\s+(?P<letters>[A-Z](?:\s*(?:,\s*(?:and\s+)?|and\s+|&\s*)[A-Z])*)\b")
CONSENT_WORDS = {"with", "the", "notation", "of", "omission", "omitted", "listed", "on", "agenda", "and", "pulled",
                 "from", "removal", "removed", "excluding", "except", "for", "without", "as", "presented", "noted",
                 "exclusion", "which", "was", "were", "is", "are", "items", "item", "a", "an", "consent", "calendar"}
EXCLUDE_WORDS = {"omission", "omitted", "pulled", "removal", "removed", "excluding", "except", "without", "exclusion"}


def _caps(text: str) -> bool:
    letters = [c for c in text if c.isalpha()]
    return len(letters) >= 4 and all(c.isupper() for c in letters)


def _lines(pages: list[dict]) -> list[tuple[int, str]]:
    """``[(page, line)]`` with running headers and footers removed: lines in capitals among the first two of a page
    that recur there on two pages or more, and a page number or date alone among the last two. (A recurring last
    line is not enough: "E Tolbert", a wrapped name list, ends many pages.)"""
    split = [(p["page_number"], (p.get("text") or "").splitlines()) for p in pages]
    tops = Counter()
    for _, lines in split:
        filled = [collapse(line) for line in lines if line.strip()]
        tops.update(set(filled[:HEADER_LINES]))
    found = []
    for page, lines in split:
        filled = [i for i, line in enumerate(lines) if line.strip()]
        top, bottom = set(filled[:HEADER_LINES]), set(filled[-HEADER_LINES:])
        for i, line in enumerate(lines):
            text = collapse(line)
            if i in top and tops[text] >= 2 and _caps(text):
                continue
            if i in bottom and FOOTER.fullmatch(text):
                continue
            found.append((page, line.rstrip()))
    return found


# ---- roll call --------------------------------------------------------------------------------------------------

def _roster(lines, end) -> dict[str, dict]:
    """``{body: {"present": [(name, title, remote)], "absent": [...], "start": i, "end": j, "page", "errors"}}`` for
    every "<BODY> PRESENT:" / "<BODY> ABSENT:" list before the first item table."""
    bodies: dict[str, dict] = {}
    i = 0
    while i < end:
        page, text = lines[i]
        if MOTION.match(text) or re.match(r"^\s*RESULT\s*:", text):
            break
        m = LIST.match(text)
        if not m:
            i += 1
            continue
        body = collapse(m["body"])
        entry = bodies.setdefault(body, {"present": [], "absent": [], "start": i, "end": i, "page": page, "errors": [],
                                         "lines": []})
        state = m["state"].lower()
        if entry[state]:
            entry["errors"].append(f"{body} {m['state']} is printed twice")
        entry["lines"].append(collapse(text))
        j = i + 1
        while j < end and lines[j][1].strip() and not LIST.match(lines[j][1]):
            raw = collapse(lines[j][1])
            entry["lines"].append(raw)
            j += 1
            if NONE.match(raw.strip(" .")):
                continue
            remote = bool(REMOTE_SUFFIX.search(raw))
            raw = REMOTE_SUFFIX.sub("", raw)
            name, _, title = raw.partition(",")
            name, title = collapse(name), collapse(title).strip(" .-–") or None
            if not NAME.match(name) or not title:
                entry["errors"].append(f"roll call line {raw!r} not understood")
            entry[state].append((name, title, remote))
        entry["end"] = j
        i = j
    return bodies


def _roll_call(bodies: dict[str, dict], body: str, page: int) -> dict:
    entry = bodies.get(body)
    if entry is None:
        return {"page": page, "text": "", "attendance": None, "error": f"no {body} PRESENT list"}
    text = "\n".join(entry["lines"])
    if entry["errors"]:
        return {"page": entry["page"], "text": text, "attendance": None, "error": entry["errors"][0]}
    members = [{"name": name, "title": title, "present": state == "present", "remote": remote, "satFor": None}
               for state in ("present", "absent") for name, title, remote in entry[state]]
    if not entry["present"]:
        return {"page": entry["page"], "text": text, "attendance": None, "error": f"{body} PRESENT names no member"}
    keys = [member_key(m["name"]) for m in members]
    if len(keys) != len(set(keys)):
        return {"page": entry["page"], "text": text, "attendance": None, "error": "roll call names a member twice"}
    return {"page": entry["page"], "text": text, "attendance": members, "error": None}


# ---- vote tables ------------------------------------------------------------------------------------------------

def _label(text: str) -> tuple[str, str] | None:
    m = LABEL.match(text)
    if not m:
        return None
    return collapse(m["label"]), m["value"].strip()


def _person(value: str) -> str:
    """"Kenneth W Miller , Regional Transportation Commission Vice Chair" -> "Kenneth W Miller"."""
    return clean_name(collapse(value.partition(",")[0]))


def _same_person(printed: str, member: str) -> bool:
    """Whether a full name printed in a vote table is the roll call's member, beyond ``match_member``'s surname match:
    the first names agree (or one is the other's initial) and the surnames are equal or one letter apart ("McLKalip"
    for McKalip). A middle initial may be printed or not ("Kenneth W Miller" for Kenneth Miller). A different first
    name with the same surname ("Dan Rice" for Wesley Rice) is not the member."""
    theirs, mine = _words(member), _words(printed)
    if len(mine) < 2:
        return True  # a surname alone: match_member's rules
    if theirs[-1] != mine[-1] and edit_distance(theirs[-1], mine[-1], 1) > 1:
        return False
    first, other = mine[0], theirs[0]
    return first == other or (len(first) == 1 and other.startswith(first)) or (len(other) == 1 and
                                                                                 first.startswith(other))


def _words(name: str) -> list[str]:
    return [w for w in member_key(re.sub(r"[-‐‑–.]", " ", name)).split() if w]


def _names_known(text: str, rosters: list[dict]) -> bool:
    """Whether every name in a printed list is a name on one of the meeting's lists, with at most one more word (a
    middle initial): "James R McKalip Paul A. Bruno" is two names run together, not Paul A. Bruno."""
    votes, error = vote_names("AYES", text, _VOTE_LABELS)
    if error or not votes:
        return False
    for vote in votes:
        found = [r[k]["name"] for r in rosters if (k := match_member(vote["name"], r))]
        if not found or len(vote["name"].split()) > len(found[0].split()) + 1:
            return False
    return True


def _read_table(lines, start: int, end: int, rosters: list[dict]) -> dict:
    """The table at ``lines[start]`` (a ``MOTION TO:`` or ``RESULT:`` line): ``{"motion", "fields": {label: value},
    "end", "error", "quote", "page"}``."""
    table = {"motion": None, "fields": {}, "end": start + 1, "error": None, "quote": "", "page": lines[start][0],
             "start": start}
    quote = []
    i = start
    if m := MOTION.match(lines[start][1]):
        parts, i = [m["text"].strip()], start + 1
        quote.append(collapse(lines[start][1]))
        while i < end and not (lines[i][1].strip() and _label(lines[i][1]) and _label(lines[i][1])[0] in TABLE_FIELDS):
            text = lines[i][1].strip()
            if text:
                if MOTION.match(text) or len(parts) >= MAX_MOTION_LINES:
                    table["error"] = "a MOTION TO with no RESULT"
                    table["end"] = i
                    return table
                parts.append(text)
                quote.append(collapse(text))
            i += 1
        if i >= end:
            table["error"] = "a MOTION TO with no RESULT"
            table["end"] = i
            return table
        table["motion"] = collapse(" ".join(parts))
    rows: list[list] = []  # ["label", name, value, line] or ["wrap", None, text, line]
    while i < end:
        text = lines[i][1]
        if not text.strip():
            j = i + 1
            while j < end and not lines[j][1].strip():
                j += 1
            found = _label(lines[j][1]) if j < end else None
            if found and found[0] in TABLE_FIELDS and found[0] not in {r[1] for r in rows if r[0] == "label"}:
                i = j
                continue
            break
        found = _label(text)
        if found and found[0] in TABLE_FIELDS:
            rows.append(["label", found[0], found[1], i])
        elif found and _caps(found[0]) and rows and rows[-1][0] == "label" and not MOTION.match(text) \
                and not LIST.match(text):
            table["error"] = f"a vote table line not understood: {collapse(text)[:80]!r}"
            rows.append(["wrap", None, collapse(text), i])
        elif len(text) - len(text.lstrip()) >= INDENT and rows and not MOTION.match(text):
            rows.append(["wrap", None, collapse(text), i])
        else:
            break
        i += 1
    table["end"] = i
    quote += [collapse(lines[r[3]][1]) for r in rows]
    table["quote"] = "\n".join(quote)
    if table["error"]:
        return table
    # Wrapped lines: after a name list they continue it; before a name list (after RESULT, MOVER, SECONDER) they are
    # its first line printed above the label. Between two name lists, the reading whose names are all known is taken.
    fields: dict[str, str] = {}
    order: list[str] = []
    n = 0
    pending: list[str] = []
    while n < len(rows):
        kind, label, value, _ = rows[n]
        if kind == "label":
            if label in fields:
                table["error"] = f"{label} is printed twice in one vote table"
                return table
            fields[label] = collapse(" ".join([*pending, value]))
            pending = []
            order.append(label)
            n += 1
            continue
        wraps = []
        while n < len(rows) and rows[n][0] == "wrap":
            wraps.append(rows[n][2])
            n += 1
        before = order[-1] if order else None
        after = rows[n][1] if n < len(rows) else None
        joined = " ".join(wraps)
        if before in VOTE_FIELDS and after in VOTE_FIELDS and fields[before].endswith(","):
            fields[before] = collapse(fields[before] + " " + joined)  # the list above broke after a comma
        elif before in VOTE_FIELDS and after in VOTE_FIELDS:
            down = _names_known(fields[before] + " " + joined, rosters) and _names_known(rows[n][2], rosters)
            up = _names_known(fields[before], rosters) and _names_known(joined + " " + rows[n][2], rosters)
            if down == up:
                table["error"] = f"a wrapped line between {before} and {after} could belong to either"
                return table
            if down:
                fields[before] = collapse(fields[before] + " " + joined)
            else:
                pending = wraps
        elif before in VOTE_FIELDS:
            fields[before] = collapse(fields[before] + " " + joined)
        elif after in VOTE_FIELDS:
            pending = wraps
        else:
            table["error"] = f"a vote table line not understood: {joined[:80]!r}"
            return table
    if "RESULT" not in fields:
        table["error"] = "a vote table with no RESULT"
        return table
    table["fields"] = fields
    return table


def _motion(table: dict) -> tuple[dict | None, str | None]:
    """A Motion from a table with a ``MOTION TO`` line, or the reason it cannot be read."""
    fields = table["fields"]
    result = fields["RESULT"]
    m = RESULT.match(result)
    if not m:
        return None, f"result {result!r} not understood"
    votes = []
    for label in VOTE_FIELDS:
        if label in fields:
            found, error = vote_names(label, fields[label], _VOTE_LABELS)
            if error:
                return None, error
            votes += found
    if not any(v["vote"] in ("yes", "no") for v in votes):
        return None, "a vote table with no AYES or NAYES"
    yes = sum(v["vote"] == "yes" for v in votes)
    no = sum(v["vote"] == "no" for v in votes)
    if m["unanimous"] and no:
        return None, f"RESULT says {result!r} but NAYES names {no}"
    if m["word"].upper() in FAILED_WORDS and yes > no:
        return None, f"RESULT says {result!r} with more AYES than NAYES"
    mover = _person(fields["MOVER"]) if fields.get("MOVER") else None
    seconder = _person(fields["SECONDER"]) if fields.get("SECONDER") else None
    for role, name in (("MOVER", mover), ("SECONDER", seconder)):
        if name is not None and not NAME.match(name):
            return None, f"{role} {fields[role]!r} not understood"
    return {"mover": mover, "seconder": seconder, "votes": votes, "tally": None, "result": result,
            "page": table["page"], "position": table["start"], "quote": table["quote"],
            "text": CARRIED.sub("", table["motion"]).strip()}, None


# ---- the agenda and headings --------------------------------------------------------------------------------------

class _Agenda(AgendaItems):
    def __init__(self, agenda: list[dict]):
        super().__init__(agenda)
        self.sections = {loose(item["section"]) for item in agenda if item.get("section")}
        self.sections |= {loose(item["title"]) for item in agenda if not item.get("number") and item.get("title")}
        self.sections.discard("")

    def agrees(self, number: str, title: str) -> bool:
        return number in self.items and title_agrees(self.titles(number), title)

    def heading(self, text: str) -> bool:
        """A capitalised section heading that ends an item."""
        text = collapse(text)
        if not _caps(text) or len(text) > 90 or ITEM.match(text) or LIST.match(text) or _label(text):
            return False
        return bool(HEADINGS.match(text)) or loose(text) in self.sections


def _title(lines, start: int, end: int, first: str, agenda: _Agenda) -> str:
    parts, i = [first], start + 1
    while i < end and len(parts) < MAX_TITLE_LINES:
        text = lines[i][1]
        if not text.strip() or MOTION.match(text) or _label(text) or agenda.heading(text) or ITEM.match(text) \
                or LETTER.match(text):
            break
        parts.append(text.strip())
        i += 1
    return ACTION_PREFIX.sub("", collapse(" ".join(parts)))


def _block(kind: str, key: str, number, title, page: int, position: int) -> dict:
    return {"key": key, "kind": kind, "number": number, "title": title, "page": page, "position": position, "text": "",
            "motions": [], "actions": [], "pulled": [], "voteLike": False, "error": None}


def _consent_pulled(text: str, parent: str, letters: list[str]) -> tuple[list[str], str | None]:
    """The consent items a consent motion leaves out, from its text, or the reason the text is not understood."""
    m = CONSENT_MOTION.match(text)
    if not m:
        return [], f"consent motion {text[:80]!r} not understood"
    rest = m["rest"].strip(" ;,.")
    named = []
    for found in ITEM_LETTERS.finditer(rest):
        named += re.findall(r"[A-Z]", found["letters"])
    words = set(re.findall(r"[a-z]+", ITEM_LETTERS.sub(" ", rest).lower()))
    if rest and (words - CONSENT_WORDS or (named and not words & EXCLUDE_WORDS)
                 or (not named and words - {"as", "presented"})):
        return [], f"consent motion {text[:80]!r} not understood"
    excluded = [f"{parent}.{x}" for x in dict.fromkeys(named)]
    if m["first"]:
        first, last = m["first"], m["last"] or m["first"]
        if first > last:
            return [], f"consent motion {text[:80]!r} not understood"
        covered = {f"{parent}.{chr(c)}" for c in range(ord(first), ord(last) + 1)}
        expected = {f"{parent}.{x}" for x in letters} - set(excluded)
        covered -= set(excluded)
        if covered != expected:
            extra = sorted(expected - covered) or sorted(covered - expected)
            return [], f"consent motion covers items {first}-{last}, the agenda's consent items differ ({extra[0]})"
    return excluded, None


# ---- the parse ----------------------------------------------------------------------------------------------------

def _known_rosters(bodies: dict[str, dict]) -> dict[str, dict[str, dict]]:
    return {body: {member_key(name): {"name": name} for state in ("present", "absent") for name, _, _ in entry[state]}
            for body, entry in bodies.items()}


def parse(pages: list[dict], *, agenda: list[dict], body: str = BOARD) -> dict:
    lines = _lines(pages)
    end = next((i for i, (_, text) in enumerate(lines) if END.match(text)), len(lines))
    known = _Agenda(agenda)
    bodies = _roster(lines, end)
    roll_call = _roll_call(bodies, body, lines[0][0] if lines else 1)
    rosters = _known_rosters(bodies)
    ours = rosters.get(body, {})
    others = {b: r for b, r in rosters.items() if b != body and b != "STAFF"}
    staff = rosters.get("STAFF", {})
    roll_end = max((e["end"] for e in bodies.values()), default=0)
    consent_letters = {}
    for number in known.items:
        if "." in number and re.fullmatch(r"[A-Z]", number.rsplit(".", 1)[1]):
            consent_letters.setdefault(number.rsplit(".", 1)[0], []).append(number.rsplit(".", 1)[1])

    # 1. Headings: numbered items, consent letters, the consent calendar, and section headings.
    blocks: list[dict] = []
    starts: list[int] = []
    consent_parent = None  # inside "9. CONSENT ITEMS": lettered lines are items 9.A, 9.B, …
    seen_consent = False
    suspects: list[tuple[int, str]] = []  # lines printed like an item heading that match no agenda item
    notes: list[str] = []
    i = 0
    while i < end:
        page, text = lines[i]
        block = None
        if m := CONSENT_ITEMS.match(text):
            consent_parent = m["number"]
            if seen_consent:
                block = _block("region", f"region:consent items {consent_parent}", None, collapse(text), page, i)
            else:
                block = _block("consent", "consent", None, collapse(text), page, i)
                seen_consent = True
        elif consent_parent and (m := LETTER.match(text)) and known.agrees(
                f"{consent_parent}.{m['letter']}", title := _title(lines, i, end, m["title"].strip(), known)):
            number = f"{consent_parent}.{m['letter']}"
            block = _block("item", f"item:{number}", number, title, page, i)
        elif (m := ITEM.match(text)) and known.agrees(norm_number(m["number"]),
                                                      title := _title(lines, i, end, m["title"].strip(), known)):
            number = norm_number(m["number"])
            block = _block("item", f"item:{number}", number, title, page, i)
            consent_parent = None
        elif (m := ITEM.match(text)) and (ACTION_PREFIX.match(m["title"].strip()) or _caps(m["title"])):
            # Printed like an agenda item but its number and title do not agree: an item whose number is misprinted
            # when its title agrees with exactly one agenda item (vote_check matches it by title); otherwise a
            # motion after it in the block cannot be placed.
            title = _title(lines, i, end, m["title"].strip(), known)
            if len(known.by_title(title)) == 1:
                block = _block("item", f"title:{title[:60]}", norm_number(m["number"]), title, page, i)
                consent_parent = None
            else:
                suspects.append((i, collapse(text)))
        elif CONSENT_CALENDAR.match(text):
            block = _block("consent", "consent", None, collapse(text), page, i)
            seen_consent = True
        elif known.heading(text):
            heading = collapse(text)
            block = _block("region", f"region:{heading[:60]}", None, heading, page, i)
            consent_parent = None
        if block is not None:
            blocks.append(block)
            starts.append(i)
        i += 1
    bounds = [(s, starts[n + 1] if n + 1 < len(starts) else end) for n, s in enumerate(starts)]

    # 2. Tables, each read once, in order.
    tables: list[dict] = []
    i = max(roll_end, 0)
    while i < end:
        text = lines[i][1]
        if MOTION.match(text) or re.match(r"^\s*RESULT\s*:", text):
            table = _read_table(lines, i, end, [ours, *others.values(), staff])
            tables.append(table)
            i = max(table["end"], i + 1)
            continue
        i += 1

    def block_at(position: int) -> int | None:
        found = None
        for n, (s, e) in enumerate(bounds):
            if s <= position < e:
                found = n
        return found

    # 3. Each table into its block: a motion, an action without a vote, or the reason it cannot be read.
    for table in tables:
        index = block_at(table["start"])
        if index is None:
            blocks.insert(0, _block("region", "region:before the first heading", None, "", table["page"], 0))
            starts.insert(0, 0)
            bounds.insert(0, (0, starts[1] if len(starts) > 1 else end))
            index = 0
        block = blocks[index]

        def fail(reason: str, block=block) -> None:
            block["voteLike"] = True
            block["error"] = block["error"] or reason

        if table["error"]:
            fail(table["error"])
            continue
        if suspect := next((t for s, t in suspects if bounds[index][0] < s < table["start"]), None):
            fail(f"{suspect[:60]!r} is printed like an agenda item but matches none; the table after it may be its")
            continue
        if table["motion"] is None:
            if set(table["fields"]) != {"RESULT"}:
                fail("a vote table with no MOTION TO")
            elif RESULT.match(table["fields"]["RESULT"]):
                fail(f"a vote result with no MOTION TO: {table['fields']['RESULT']!r}")
            elif block["kind"] == "item":
                if block["actions"]:
                    notes.append(f"{block['key']}: a second result without a vote was left out: "
                                 f"{table['fields']['RESULT'][:80]!r}")
                else:
                    block["actions"].append({"text": table["fields"]["RESULT"].rstrip("."), "records": [],
                                             "page": table["page"], "motion": None})
            continue
        if block["kind"] == "region" and PROCEDURAL.match(block["title"]) and not block["motions"]:
            # "APPROVAL OF AGENDA" with no number: vote_check stores it only if the agenda lists it (by title).
            block.update(kind="item", key=f"title:{block['title'][:60]}", number=None)
        if block["kind"] == "region":
            fail(f"a vote outside a numbered agenda item: {table['motion'][:80]!r}")
            continue
        motion, error = _motion(table)
        if error:
            fail(error)
            continue
        # Whose motion: every name on this body's roll call, or every name on one other body's list.
        names = [motion["mover"], motion["seconder"], *(v["name"] for v in motion["votes"])]
        names = [n for n in names if n]
        if not all(match_member(n, ours) for n in names):
            other = next((b for b, r in others.items() if all(match_member(n, r) for n in names)), None)
            if other is not None:
                notes.append(f"{block['key']}: a motion of the {other} (page {table['page']}) was left out: "
                             f"{motion['text'][:80]!r}")
                continue
            strangers = [n for n in names if not match_member(n, ours)]
            listed = [n for n in strangers if match_member(n, staff)]
            fail(f"{strangers[0]!r} votes but is not on the {body} roll call"
                 + (" (listed under STAFF PRESENT)" if listed and listed[0] == strangers[0] else ""))
            block["noClaude"] = True  # Claude could only drop his vote, which would misstate the tally
            continue
        block["voteLike"] = True
        if differs := next((n for n in names if not _same_person(n, ours[match_member(n, ours)]["name"])), None):
            fail(f"{differs!r} is printed where the roll call names "
                 f"{ours[match_member(differs, ours)]['name']!r}")
            continue
        if block["kind"] == "item" and PULLED_ITEM.search(block["title"] or ""):
            fail("a motion under the heading for items pulled from the consent agenda: which item it decides is not "
                 "printed")
            continue
        if block["kind"] == "consent":
            if consent_parent_for(blocks, index) is None:
                fail("the consent motion is not followed by numbered consent items")
                continue
            parent = consent_parent_for(blocks, index)
            pulled, error = _consent_pulled(motion["text"], parent, consent_letters.get(parent, []))
            if error:
                fail(error)
                continue
            block["pulled"] += [p for p in pulled if p not in block["pulled"]]
        text = motion.pop("text")
        block["motions"].append(motion)
        block["actions"].append({"text": text, "records": records(text), "page": table["page"],
                                 "motion": len(block["motions"]) - 1})

    # In minutes of two bodies sitting jointly, an action without a vote cannot be told to be this body's: it is kept
    # only under an item where this body voted.
    if others:
        for block in blocks:
            if not block["motions"] and block["actions"]:
                notes.append(f"{block['key']}: a result without a vote in joint minutes was left out: "
                             f"{block['actions'][0]['text'][:60]!r}")
                block["actions"] = []
    # Items heard together whose one motion is printed under each (the Planning Commission, October 13, 2026).
    printed: dict[str, str] = {}
    for block in blocks:
        for motion in block["motions"]:
            if printed.get(motion["quote"], block["key"]) != block["key"]:
                notes.append(f"{block['key']}: the motion printed under {printed[motion['quote']]} is printed again "
                             "here (items heard together); stored under each")
            printed.setdefault(motion["quote"], block["key"])

    # 4. Block text and duplicate headings. A block that fails keeps no action: its motion text says what was moved,
    # not what happened.
    for n, block in enumerate(blocks):
        s, e = bounds[n]
        block["text"] = "\n".join(text for _, text in lines[s:e]).strip("\n")
    keys = Counter(b["key"] for b in blocks)
    for block in blocks:
        if keys[block["key"]] > 1 and block["voteLike"] and not block["key"].startswith("region:"):
            block["error"] = block["error"] or f"{block['key']} is printed more than once"
        if block["error"]:
            block["actions"] = []

    # 5. Notes that a member came or went, each on its own line.
    presence = []
    for position in range(roll_end, end):
        text = collapse(lines[position][1])
        before = lines[position - 1][1].strip() if position else ""
        after = lines[position + 1][1].strip() if position + 1 < len(lines) else ""
        if before or after or not NOTE.match(text):
            continue
        for name, event in presence_notes(text):
            index = block_at(position)
            presence.append({"name": name, "event": event, "position": position,
                             "block": None if index is None or blocks[index]["kind"] == "region" else index,
                             "quote": text})

    _absences(roll_call, presence, blocks, notes)
    return {"rollCall": roll_call, "presence": presence, "blocks": blocks, "notes": notes}


def consent_parent_for(blocks: list[dict], index: int) -> str | None:
    """The number printed on "N. CONSENT ITEMS" for the consent block at ``index``: its own heading, or the next."""
    for block in blocks[index:]:
        if m := CONSENT_ITEMS.match(block["title"] or ""):
            return m["number"]
        if block["kind"] == "item":
            parent, _, letter = (block["number"] or "").rpartition(".")
            return parent if parent and re.fullmatch(r"[A-Z]", letter) else None
    return None


def _absences(roll_call: dict, presence: list[dict], blocks: list[dict], notes: list[str]) -> None:
    """Absent votes for the members the roll call or a note places outside the meeting when each motion was taken,
    as ``vote_check`` will expect them; a member present at the roll call whose arrival is noted later is read as
    absent until then."""
    members = roll_call.get("attendance")
    if not members:
        return
    keyed = {member_key(m["name"]): m for m in members}
    events = []
    for event in presence:
        key = match_member(event["name"], keyed)
        if key is not None:
            events.append({**event, "key": key})
    events.sort(key=lambda e: e["position"])
    for key, member in keyed.items():
        mine = [e for e in events if e["key"] == key and e["event"] != "recused"]
        if member["present"] and mine and mine[0]["event"] == "arrived":
            member["present"] = False
            notes.append(f"{member['name']}: listed present at the roll call, joined the meeting later "
                         f"({mine[0]['quote']!r}); absent until then")
    for index, block in enumerate(blocks):
        for motion in block["motions"]:
            present = {k for k, m in keyed.items() if m["present"]}
            uncertain = set()
            for event in events:
                if event["event"] == "recused":
                    continue
                if event["block"] is None or (event["block"] == index and event["position"] > motion["position"]):
                    uncertain.add(event["key"])
                elif event["position"] < motion["position"]:
                    (present.discard if event["event"] == "left" else present.add)(event["key"])
            named = {match_member(v["name"], keyed) for v in motion["votes"]}
            if missing := sorted(present - uncertain - named):
                # Stepped out with no note, or left off the table: never read as absent. vote_check would reject the
                # motion too; failing here also keeps the block's motion text from standing as an action alone.
                block["error"] = block["error"] or (f"{keyed[missing[0]]['name']} was present but is not named in "
                                                    f"the vote table on page {motion['page']}")
                block["actions"] = []
            for key in sorted(set(keyed) - present - uncertain - named):
                motion["votes"].append({"name": keyed[key]["name"], "vote": "absent", "item": None})


FORMATS = {
    "granicus-vote-table": VoteFormat(VERSION, partial(parse, body=BOARD)),
    "granicus-vote-table-rtc": VoteFormat(RTC_VERSION, partial(parse, body=RTC)),
}
