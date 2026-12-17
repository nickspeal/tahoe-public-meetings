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

Format ``slt-commission-action-minutes``: the same template as the City's commissions fill it in (the Parks and
Recreation Commission), read by the same block parser with these differences:

- the roll call is two labelled lines with no closing period, ``Present: Chair Bindel participated remotely at above
  address, Co-Chair Gregorich Commissioners Fink and Morgan`` and ``Absent: Commissioners Costigan and Ramierz -Thomas``,
  wrapped onto following lines, with commas often missing between title groups and remote attendance written inline
  (``participated remotely``, optionally followed by ``at``/``from`` and a place up to the next comma); the staff line
  is ``Also, Present were …``;
- a space beside a hyphen inside a name or title is dropped ("Ramierz -Thomas", "Kovarik- Maxhimer", "Co- Chair"), and
  a vote line may start with ``Vote:`` (``Vote: Yes: Commissioners Bindel, …``). These line edits are made only for
  reading; the stored block and roll-call text are as printed;
- ``Requested Action / Suggested Motions: Pass a motion to …`` is the agenda's suggestion, not a result, and is not
  read. Motions print no result line (``vote_check`` infers the outcome from the votes); an ``Action:`` line under an
  item that does not begin with a result ("Passed", "Failed", …) is an action without a vote (``Action: Receive &
  File``) and ends the motion before it;
- the minutes may add an item the stored agenda lacks and renumber the rest (August 19, 2026: "3. Parks & Recreation
  Proposed Budget"). A numbered line starts an item when its number is higher than the last item's and either
  ``AgendaItems.match`` finds the agenda item it stands for (by number and title, or by title alone), or it is the next
  number after an item already read. Numbers are given as printed and ``vote_check`` matches them; an added item
  matches no agenda item, so a vote under it is logged, never stored under a neighbour.
"""
from __future__ import annotations

import re
from collections import Counter

from ..participation import loose
from ..staff_reports import norm_number, title_overlap
from . import (
    NONE,
    TITLES,
    VOTE_LABELS,
    VOTE_LINE,
    AgendaItems,
    VoteFormat,
    clean_name,
    collapse,
    member_key,
    parse_roll_call,
    presence_notes,
    read_lists,
    records,
    split_names,
)

VERSION = "slt-action-minutes-2"
COMMISSION_VERSION = "slt-commission-action-minutes-1"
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

# ---- slt-commission-action-minutes ----
COMMISSION_ALSO_PRESENT = re.compile(r"^\s*Also,?\s+present\b", re.I)
ROLL_LINE = re.compile(r"^\s*(?P<label>Present|Absent)\s*:\s*(?P<list>.*)$", re.I)
# A title starting a group of names, wherever it stands ("… Co-Chair Gregorich Commissioners Fink …"); never the
# "Chair" inside "Co-Chair" or "Vice Chair", since the longer title is matched first from its own start.
TITLE_GROUP = re.compile(r"(?<![\w-])(?:" + "|".join(re.escape(t) for t in TITLES) + r")(?=\s+[A-Z])")
REMOTE_INLINE = re.compile(r"^(?P<name>.+?)\s+participated\s+remotely(?:\s+(?:at|from)\b.*)?$", re.I)
VOTE_PREFIX = re.compile(r"^(?P<indent>\s*)Vote\s*:\s*(?=(?:" + "|".join(
    re.escape(k).replace(r"\ ", r"\s*") for k in sorted(VOTE_LABELS, key=len, reverse=True)) + r")\s*:)", re.I)
SPACED_HYPHEN = re.compile(r"(?<=[A-Za-z])(?: -|- )(?=[A-Z])")
SUGGESTED = re.compile(r"^\s*Requested Action\s*/\s*Suggested Motions?\s*:", re.I)
# An action that reports a motion's outcome; any other action under an item is an action without a vote.
RESULT = re.compile(r"(?i)^\s*(?:(?:the\s+)?motion\s+)?(?:passed|failed|approved|adopted|carried|denied|rejected|"
                    r"did not pass)\b")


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


def _read_block(block: dict, lines, start: int, end: int, agenda: _Agenda, notes: list[str], *,
                commission: bool = False) -> None:
    """Motions, actions, and pulled items in lines[start:end] of one consent or item block (``commission``: the
    differences of ``slt-commission-action-minutes``, described above)."""
    block["text"] = "\n".join(text for _, text in lines[block["position"]:end]).strip("\n")
    texts = [text for _, text in lines]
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
        if VOTE_LINE.match(stripped):
            block["voteLike"] = True
            lists = read_lists(texts, i, end, stop=STOP)
            if motion is None or not motion["_open"]:
                fail(f"vote line outside a motion: {stripped[:80]!r}")
                i = lists.end
                continue
            if lists.error:
                fail(lists.error)
            motion["votes"] += lists.votes
            motion["quote"] += "\n" + lists.quote
            i = lists.end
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
            open_motion = motion is not None and motion["_open"]
            if commission and SUGGESTED.match(text) and not (open_motion and RESULT.match(m["text"])):
                _, i = _paragraph(lines, i, end, m["text"], agenda)  # the agenda's suggested motion, not a result
                continue
            action_text, i = _paragraph(lines, i, end, m["text"], agenda)
            if open_motion and commission and not RESULT.match(action_text):
                motion["_open"], open_motion = False, False  # an action without a vote ends the motion before it
            if open_motion:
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
                and int(m["number"]) > int(block["number"]) and (commission or norm_number(m["number"]) in agenda.numbered):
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


def _comma_before_titles(text: str) -> str:
    """A comma before each title that starts a group of names without one ("Chair Bindel Co-Chair Gregorich")."""
    out, last = [], 0
    for m in TITLE_GROUP.finditer(text):
        before = text[last:m.start()]
        if before.strip() and not re.search(r"(?:,|\band|&)\s*$", before):
            before = before.rstrip() + ", "
        out += [before, m.group()]
        last = m.end()
    return "".join(out) + text[last:]


def _roll_list(label: str, text: str) -> tuple[list[dict], str | None]:
    """Members of one ``Present:`` or ``Absent:`` line; inline "participated remotely …" marks a present member remote."""
    text = collapse(text).rstrip(" .")
    if not text or NONE.match(text):
        return [], None
    parts, remote = [], set()
    for part in split_names(_comma_before_titles(text)):
        if found := REMOTE_INLINE.match(part):
            if label != "present":
                return [], f"roll call name {part!r} not understood"
            part = found["name"]
            remote.add(member_key(clean_name(part)))
        parts.append(part)
    members, error = parse_roll_call(f"{label.title()}: {', '.join(parts)}")
    if error:
        return [], error
    for member in members:
        member["remote"] = member_key(member["name"]) in remote
    return members, None


def _commission_roll_call(lines, raw, agenda) -> tuple[dict, int]:
    start = next((i for i, (_, text) in enumerate(lines) if ROLL_CALL.match(text)), None)
    if start is None:
        return {"page": lines[0][0] if lines else 1, "text": "", "attendance": None, "error": "no Roll Call heading"}, 0
    entries: list[list[str]] = []
    error, i = None, start + 1
    while i < len(lines) and i - start <= 8:
        text = lines[i][1]
        if COMMISSION_ALSO_PRESENT.match(text) or (text.strip() and agenda.heading(text)):
            break
        if text.strip():
            if m := ROLL_LINE.match(text):
                entries.append([m["label"].lower(), m["list"]])
            elif entries:
                entries[-1][1] += " " + text.strip()
            else:
                error = error or f"roll call line not understood: {collapse(text)[:120]!r}"
        i += 1
    quoted = collapse(" ".join(text.strip() for _, text in raw[start + 1:i] if text.strip()))
    roll = {"page": lines[start][0], "text": quoted, "attendance": None, "error": error}
    if error:
        return roll, i
    if not any(label == "present" for label, _ in entries):
        roll["error"] = "no Present: line"
        return roll, i
    members = []
    for label, text in entries:
        found, problem = _roll_list(label, text)
        if problem:
            roll["error"] = problem
            return roll, i
        members += found
    keys = [member_key(m["name"]) for m in members]
    if len(keys) != len(set(keys)):
        roll["error"] = "roll call names a member twice"
    elif not members:
        roll["error"] = "roll call names no member"
    else:
        roll["attendance"] = members
    return roll, i


def _commission_line(text: str) -> str:
    return SPACED_HYPHEN.sub("-", VOTE_PREFIX.sub(r"\g<indent>", text))


def parse(pages: list[dict], *, agenda: list[dict]) -> dict:
    """``slt-action-minutes``."""
    return _parse(pages, agenda, commission=False)


def parse_commission(pages: list[dict], *, agenda: list[dict]) -> dict:
    """``slt-commission-action-minutes``."""
    return _parse(pages, agenda, commission=True)


def _parse(pages: list[dict], agenda: list[dict], *, commission: bool) -> dict:
    raw = _lines(pages)
    lines = [(page, _commission_line(text)) for page, text in raw] if commission else raw
    known = _Agenda(agenda)
    items = AgendaItems(agenda)
    printed = 0  # commission: the last item number read
    if commission:
        roll_call, after = _commission_roll_call(lines, raw, known)
    else:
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
        if commission and m and m["number"].isdigit() and int(m["number"]) > printed:
            # The heading's own line, or with the lines that follow it when only the wrapped title matches (the
            # minutes often print the item's text with no blank line under its heading).
            title = m["title"].strip()
            matched = items.match(m["number"], title)[0] is not None
            if not matched:
                wrapped = _title(lines, i, len(lines), title, known)
                if items.match(m["number"], wrapped)[0] is not None:
                    title, matched = wrapped, True
            if matched or (printed and int(m["number"]) == printed + 1):
                printed = int(m["number"])
                current = _block("item", f"item:{norm_number(m['number'])}", norm_number(m["number"]), title, page, i)
                blocks.append(current)
                bounds.append([current, i + 1, None])
                i += 1
                continue
        elif not commission and m and known.order.get(norm_number(m["number"]), -1) > last:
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
            _read_block(block, lines, start, end, known, notes, commission=commission)
        if commission:  # the text as printed, not as normalised for reading
            block["text"] = "\n".join(text for _, text in raw[block["position"]:end]).strip("\n")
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


FORMATS = {"slt-action-minutes": VoteFormat(VERSION, parse),
           "slt-commission-action-minutes": VoteFormat(COMMISSION_VERSION, parse_commission)}
