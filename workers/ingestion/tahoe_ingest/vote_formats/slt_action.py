"""Format ``slt-action-minutes``: South Lake Tahoe's action minutes (City Council and Planning Commission).

The minutes follow the agenda. A "Roll Call" heading is followed by sentences naming the members present and absent
("Present were Mayor Pro Tem Roberts, and Councilmembers Robbins, Jinkens, and Horgan. Mayor Bass was absent.") and
then "Also present were …" for staff, which is not read. Section headings print the agenda's section names ("Consent
Agenda", "Regular-New Business", "Adjournment"). Each item prints its agenda number and title, then any of:

- ``Note: …`` (an item pulled from the consent agenda, a member who left the meeting or recused themselves);
- a motion: ``Action: Moved/Seconded: Horgan/Jinkens``, then ``Yes:``, ``No:``, ``Abstain:``, ``Recused:``, and
  ``Absent:`` lines of surnames, then its result, ``Action: Passed Motion 2026-148 …`` (sometimes
  ``Requested Action / Suggested Motions: Passed Motion …``). An item may have two motions;
- an action without a vote, ``Action: Received and Filed`` or ``Action: Passed Resolution 2026-090 …``: on a consent
  item, what the consent motion did for that item.

The consent agenda's one motion sits under its heading, before its items. Its vote lines name per-item exceptions,
``No: Robbins (item 6)`` and ``Recused: Horgan (item 12)``, while the same member also appears under ``Yes:``; its
result says which items were pulled ("Passed the Consent Agenda, excluding item 7"), and a pulled item carries its own
motion. A motion number may be printed blank ("Passed Motion 2026- directing …").

Item headings are recognised against the stored agenda: a numbered line starts an item only when its number is an
agenda item's and its title agrees with that item's, so the numbered lists of speakers under an item never start one.
Text after a heading that is not a numbered item (Public Communications, Updates and Announcements, Adjournment) is a
region, which holds no votes. A footer printed at the bottom of several pages ("09 17 2026 PC Minutes 1") is dropped.

A motion may also print a tally instead of names: ``Motion carried unanimously`` or ``Vote: 4-0``. ``vote_check``
derives per-member votes from it only when the roll call allows (IDEA-021).
"""
from __future__ import annotations

import re
from collections import Counter

from ..participation import loose
from ..staff_reports import norm_number, title_overlap
from . import VOTE_LINE, VoteFormat, collapse, parse_roll_call, presence_notes, records, vote_names

VERSION = "slt-action-minutes-1"
TITLE_AGREEMENT = 0.6  # share of distinctive title words one title must find in the other
MAX_TITLE_LINES = 4

ITEM = re.compile(r"^\s*(?P<number>\d{1,3})\.\s+(?P<title>\S.*)$")
ROLL_CALL = re.compile(r"^\s*Roll Call\s*$", re.I)
ALSO_PRESENT = re.compile(r"^\s*Also present\b", re.I)
MOVED = re.compile(r"^\s*(?:Action:?\s*)?Moved\s*/\s*Seconded\s*:\s*(?P<mover>[^/]+?)\s*/\s*(?P<seconder>.+?)\s*$", re.I)
ACTION = re.compile(r"^\s*(?:Action|Requested Action\s*/\s*Suggested Motions?)\s*:\s*(?P<text>.*)$", re.I)
NOTE = re.compile(r"^\s*Note\s*:\s*(?P<text>.*)$", re.I)
UNANIMOUS = re.compile(r"^\s*(?:Vote\s*:\s*)?(?:(?:The\s+)?Motion\s+)?(?:carried|passed|approved)\s+unanimously\b.*$", re.I)
COUNT = re.compile(r"^\s*Vote\s*:\s*(?P<yes>\d+)\s*[-–]\s*(?P<no>\d+)(?:\s*[-–]\s*(?P<abstain>\d+))?\b.*$", re.I)
# Lines that end a wrapped action or note: another label, a list of speakers, a numbered line.
STOP = re.compile(r"^\s*(?:(?:Action|Note|Vote|Requested Action\s*/\s*Suggested Motions?)\s*:|Moved\s*/|"
                  r"(?:General\s+)?(?:Public|Written)\s+(?:public\s+)?comments?\b|The following\b|\d+\.\s)", re.I)
# A line that looks like part of a vote; outside a motion it is an exception, never silently passed over.
STRICT = re.compile(r"(?i)^\s*(?:action:\s*)?moved\b|\bmoved\s*/\s*seconded\b")
# Words in an action that report a vote the parser does not read ("Passed unanimously", "carried 4-1").
SOFT = re.compile(r"(?i)\bunanimous(?:ly)?\b|\bcarried\b|\bmotion failed\b|\b\d\s*[-–]\s*\d\s+vote\b|\bvote of \d")
HEADINGS = re.compile(
    r"(?i)^(?:Land Acknowledge?ment|Call to Order.*|Roll Call|Closed Session.*|Proclamations?|Presentations?|"
    r"Public Communications?|City Commission Reports|Consent(?: Agenda| Calendar)?|(?:Regular\s*-\s*)?(?:New|Unfinished|Old) "
    r"Business|Public Hearings?|Agenda Planning Calendar|Updates and Announcements.*|.*Reports and Comments.*|"
    r"Adjournment)$")
CONSENT = re.compile(r"(?i)\bconsent\b")
_NUMBERS = r"(?P<numbers>#?\d+(?:\s*(?:,|and|&)\s*(?:items?\s+)?#?\d+)*)"
PULLED = re.compile(r"(?i)\bitems?\s+" + _NUMBERS + r"\s+(?:was|were)\s+pulled\b|\bpulled\s+items?\s+" + _NUMBERS.replace("numbers", "numbers2"))
EXCLUDING = re.compile(r"(?i)\b(?:excluding|without|except(?: for)?)\s+items?\s+" + _NUMBERS)


def _numbers(text: str) -> list[str]:
    return [n for n in re.split(r"\s*(?:,|and|&)\s*(?:items?\s+)?", re.sub(r"[#]", "", text), flags=re.I) if n]


def _lines(pages: list[dict]) -> list[tuple[int, str]]:
    """``[(page, line)]`` for the whole document, with a footer repeated at the bottom of pages removed."""
    split = [(p["page_number"], p["text"].splitlines()) for p in pages]
    lasts = Counter()
    for _, lines in split:
        filled = [line for line in lines if line.strip()]
        if filled:
            lasts[re.sub(r"\s+\d+\s*$", "", filled[-1].strip())] += 1
    footers = {text for text, n in lasts.items() if n >= 2 and text}
    found = []
    for page, lines in split:
        for line in lines:
            if footers and re.sub(r"\s+\d+\s*$", "", line.strip()) in footers:
                continue
            found.append((page, line.rstrip()))
    return found


class _Agenda:
    def __init__(self, agenda: list[dict]):
        self.numbered, self.order = {}, {}
        self.headings = set()
        for position, item in enumerate(agenda):
            titles = [t for t in (item.get("title"), item.get("full_title")) if t]
            if item.get("number"):
                self.numbered.setdefault(norm_number(item["number"]), titles)
                self.order.setdefault(norm_number(item["number"]), position)
            else:
                self.headings.update(loose(t) for t in titles)
            if item.get("section"):
                self.headings.add(loose(item["section"]))
        self.headings.discard("")

    def heading(self, text: str) -> bool:
        if ITEM.match(text) or not text.strip():
            return False
        key = loose(text)
        if not key:
            return False
        if HEADINGS.match(collapse(text)):
            return True
        return any(key == h or (len(key.split()) >= 2 and (h.startswith(key + " ") or key.startswith(h + " ")))
                   for h in self.headings)

    def agrees(self, number: str, printed: str) -> bool:
        titles = self.numbered.get(norm_number(number))
        if not titles:
            return False
        return any(max(title_overlap(t, printed), title_overlap(printed, t)) >= TITLE_AGREEMENT for t in titles)


def _paragraph(lines: list[tuple[int, str]], start: int, end: int, first: str, agenda: _Agenda) -> tuple[str, int]:
    """The text of a labelled paragraph starting at ``start`` (its first line's text given), and the index after it.
    Blank lines (page breaks) do not end it; a label, a list of speakers, a numbered line, or a heading does."""
    parts, i = [first], start + 1
    while i < end:
        text = lines[i][1]
        if text.strip() and (STOP.match(text) or VOTE_LINE.match(text.strip()) or agenda.heading(text)
                             or UNANIMOUS.match(text) or COUNT.match(text)):
            break
        if text.strip():
            parts.append(text.strip())
        i += 1
    while i > start + 1 and not lines[i - 1][1].strip():
        i -= 1
    return collapse(" ".join(parts)), i


def _title(lines, start, end, first, agenda) -> str:
    parts, i = [first], start + 1
    while i < end and len(parts) < MAX_TITLE_LINES:
        text = lines[i][1]
        if not text.strip() or STOP.match(text) or VOTE_LINE.match(text.strip()) or agenda.heading(text) or ITEM.match(text):
            break
        parts.append(text.strip())
        i += 1
    return collapse(" ".join(parts))


def _roll_call(lines, agenda) -> tuple[dict, int]:
    start = next((i for i, (_, text) in enumerate(lines) if ROLL_CALL.match(text)), None)
    if start is None:
        return {"page": lines[0][0] if lines else 1, "text": "", "attendance": None, "error": "no Roll Call heading"}, 0
    parts, i = [], start + 1
    while i < len(lines) and len(parts) < 8:
        text = lines[i][1]
        if ALSO_PRESENT.match(text) or (text.strip() and agenda.heading(text)):
            break
        if text.strip():
            parts.append(text.strip())
        i += 1
    text = collapse(" ".join(parts))
    attendance, error = parse_roll_call(text)
    return {"page": lines[start][0], "text": text, "attendance": attendance, "error": error}, i


def _block(kind: str, key: str, number, title, page: int, position: int) -> dict:
    return {"key": key, "kind": kind, "number": number, "title": title, "page": page, "position": position, "text": "",
            "motions": [], "actions": [], "pulled": [], "voteLike": False, "error": None, "_lines": (position, position)}


def _read_block(block: dict, lines, start: int, end: int, agenda: _Agenda, notes: list[str]) -> None:
    """Motions, actions, and pulled items in lines[start:end] of one consent or item block."""
    block["text"] = "\n".join(text for _, text in lines[block["position"]:end]).strip("\n")
    motion, i = None, start
    standalone = 0

    def fail(reason: str) -> None:
        block["error"] = block["error"] or reason

    while i < end:
        page, text = lines[i]
        stripped = text.strip()
        if not stripped:
            i += 1
            continue
        if m := MOVED.match(text):
            block["voteLike"] = True
            motion = {"mover": collapse(m["mover"]), "seconder": collapse(m["seconder"]), "votes": [], "tally": None,
                      "result": None, "page": page, "position": i, "quote": stripped, "_open": True}
            block["motions"].append(motion)
            i += 1
            continue
        if m := VOTE_LINE.match(stripped):
            block["voteLike"] = True
            names_text, j = m["names"], i + 1
            while (names_text.rstrip().endswith(",") or re.search(r"\band$", names_text.rstrip())) and j < end \
                    and lines[j][1].strip() and not STOP.match(lines[j][1]) and not VOTE_LINE.match(lines[j][1].strip()):
                names_text += " " + lines[j][1].strip()
                j += 1
            if motion is None or not motion["_open"]:
                fail(f"vote line outside a motion: {stripped[:80]!r}")
                i = j
                continue
            votes, error = vote_names(m["label"], names_text)
            if error:
                fail(error)
            motion["votes"] += votes
            motion["quote"] += "\n" + collapse(f"{m['label']}: {names_text}")
            i = j
            continue
        if UNANIMOUS.match(text) or (m := COUNT.match(text)):
            block["voteLike"] = True
            if motion is None or not motion["_open"]:
                fail(f"vote tally outside a motion: {stripped[:80]!r}")
            else:
                count = COUNT.match(text)
                motion["tally"] = {"unanimous": True} if not count else {
                    "yes": int(count["yes"]), "no": int(count["no"]), "abstain": int(count["abstain"] or 0)}
                motion["quote"] += "\n" + stripped
            i += 1
            continue
        if m := NOTE.match(text):
            note, i = _paragraph(lines, i, end, m["text"], agenda)
            if block["kind"] == "consent":
                for found in PULLED.finditer(note):
                    numbers = found["numbers"] or found["numbers2"]
                    block["pulled"] += [n for n in _numbers(numbers) if n not in block["pulled"]]
            if SOFT.search(note) and re.search(r"(?i)\bvot", note):
                block["voteLike"] = True
            continue
        if m := ACTION.match(text):
            action_text, i = _paragraph(lines, i, end, m["text"], agenda)
            if motion is not None and motion["_open"]:
                motion["result"], motion["_open"] = action_text, False
                motion["resultPage"] = page
                block["actions"].append({"text": action_text, "records": records(action_text), "page": page,
                                         "motion": len(block["motions"]) - 1})
                if block["kind"] == "consent":
                    for found in EXCLUDING.finditer(action_text):
                        block["pulled"] += [n for n in _numbers(found["numbers"]) if n not in block["pulled"]]
                continue
            if SOFT.search(action_text):
                block["voteLike"] = True
                fail(f"action reports a vote the parser does not read: {action_text[:80]!r}")
            standalone += 1
            if standalone > 1:
                notes.append(f"{block['key']}: a second action without a vote was left out: {action_text[:80]!r}")
                continue
            block["actions"].append({"text": action_text, "records": records(action_text), "page": page, "motion": None})
            continue
        if STRICT.search(text):
            block["voteLike"] = True
            fail(f"vote text the parser does not read: {stripped[:80]!r}")
        elif block["kind"] == "item" and (m := ITEM.match(text)) and m["number"].isdigit() and block["number"].isdigit() \
                and int(m["number"]) > int(block["number"]) and norm_number(m["number"]) in agenda.numbered:
            # A numbered line with a later agenda number whose title does not agree: if an action follows it, the
            # action may belong to that item, so nothing in this block is trusted.
            j = i + 1
            while j < end and not ITEM.match(lines[j][1]) and not agenda.heading(lines[j][1]):
                if ACTION.match(lines[j][1]) or MOVED.match(lines[j][1]):
                    fail(f"line {stripped[:60]!r} looks like item {m['number']} but its title does not match the agenda")
                    break
                j += 1
        i += 1
    for motion in block["motions"]:
        motion.pop("_open", None)


def parse(pages: list[dict], *, agenda: list[dict]) -> dict:
    lines = _lines(pages)
    known = _Agenda(agenda)
    roll_call, after = _roll_call(lines, known)
    blocks: list[dict] = []
    notes: list[str] = []
    current = None
    bounds = []  # (block, start line, end line)
    last = -1  # agenda position of the last item heading: headings follow the agenda's order
    i = after
    while i < len(lines):
        page, text = lines[i]
        m = ITEM.match(text)
        if m and known.order.get(norm_number(m["number"]), -1) > last:
            title = _title(lines, i, len(lines), m["title"].strip(), known)
            if known.agrees(m["number"], title):
                last = known.order[norm_number(m["number"])]
                current = _block("item", f"item:{norm_number(m['number'])}", norm_number(m["number"]), title, page, i)
                blocks.append(current)
                bounds.append([current, i + 1, None])
                i += 1
                continue
        if known.heading(text):
            heading = collapse(text)
            kind = "consent" if CONSENT.search(heading) else "region"
            key = "consent" if kind == "consent" else f"region:{heading[:60]}"
            current = _block(kind, key, None, heading, page, i)
            blocks.append(current)
            bounds.append([current, i + 1, None])
        i += 1
    for n, entry in enumerate(bounds):
        entry[2] = bounds[n + 1][0]["position"] if n + 1 < len(bounds) else len(lines)
    for block, start, end in bounds:
        if block["kind"] == "region":
            block["text"] = "\n".join(text for _, text in lines[block["position"]:end]).strip("\n")
            for page, text in lines[start:end]:
                if STRICT.search(text) or VOTE_LINE.match(text.strip()):
                    block["voteLike"] = True
                    block["error"] = f"vote text outside a numbered agenda item: {text.strip()[:80]!r}"
                    break
        else:
            _read_block(block, lines, start, end, known, notes)
    keys = Counter(b["key"] for b in blocks)
    for key, n in keys.items():
        if n > 1 and not key.startswith("region:"):
            # The same item or a second consent heading printed twice: the parser cannot tell which motion is whose.
            for block in blocks:
                if block["key"] == key:
                    block["error"] = block["error"] or f"{key} is printed more than once"
    presence = []
    for index, block in enumerate(blocks):
        for offset, line in enumerate(block["text"].splitlines()):
            for name, event in presence_notes(line):
                presence.append({"name": name, "event": event, "position": block["position"] + offset,
                                 "block": None if block["kind"] == "region" else index, "quote": collapse(line)})
    for block in blocks:
        block.pop("_lines", None)
    return {"rollCall": roll_call, "presence": presence, "blocks": blocks, "notes": notes}


FORMATS = {"slt-action-minutes": VoteFormat(VERSION, parse)}
