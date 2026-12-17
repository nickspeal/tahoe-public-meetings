"""Format ``trpa-ayes-nays``: the Tahoe Regional Planning Agency's narrative minutes (Governing Board and Advisory
Planning Commission).

The minutes are near-verbatim narrative; the votes sit in short labelled blocks. Item 1 ("CALL TO ORDER AND
DETERMINATION OF QUORUM") prints two lists of courtesy title and surname::

    Members present: Ms. Aldean, Mr. Rodriguez (for Mr. Aguilar), Mr. Bass, ..., Ms. Laine (Mr. Ferry for Ms.
    Laine, 11:00 a.m.), Mr. Altman (arr. 9:42 a.m.), Chairman Smokey
    Members absent: Ms. Hays, Mr. Tolbert (for Mr. Rice)

"(for Mr. X)" marks an alternate sitting for a member; "(arr. 9:42 a.m.)" a late arrival and "(Mr. Ferry for Ms.
Laine, 11:00 a.m.)" a substitution part way through. Neither time can be placed against the motions, which print no
time, so both members are uncertain for every motion: a vote naming them is read, but none is required of them.

Sections print the agenda's section numbers (Arabic, or Roman on the Advisory Planning Commission: "I.", "II."), with
upper-case titles ("6. TRPA CONSENT CALENDAR"). Items under a section print a letter ("A. August Financials", so item
6.A), a number on some consent calendars ("1. Quagga/Zebra Mussel ...", matched by title), a file name ("Best in
Basin Awards.pdf", matched by title), or "Agenda Item No. 4.B. <title>" (the Advisory Planning Commission). A section
with no items is itself the item ("13. ADJOURNMENT").

A motion is a block::

    Motion:                                   (or "Motion 1:", or nothing)
    Ms. Laine made a motion to approve ...    (or "Mr. Teshara moved to recommend ...")
    Mr. Young seconded the motion.            (the Advisory Planning Commission only)
    Ayes: Ms. Aldean, Mr. Rodriguez, ...
    Nays: ...      Abstentions: ...      Absent: ...
    Motion carried.                           (or "Motion passed.", "Motion Failed.")

Narrative may stand between the motion and its lists; "Ms. Laine withdrew her motion." drops an open motion. A motion
"carried by voice vote" names nobody: it is kept as an action without a vote (or a note, for minutes approvals and the
switches between the TRPA and the TMPO), never as votes. The lists leave out members absent from the whole meeting
inconsistently (the non-voting Presidential appointee never appears), so a member the roll call lists absent, with
no arrival noted, is read as absent when no list names them; a member the roll call lists present must still be named.

The Governing Board meets as the TRPA and then as the TMPO, each with its own consent calendar. The first consent
section is the meeting's consent agenda; the other consent calendar's items are excluded from it ("pulled"), and its
motion is stored under its item when it has exactly one (otherwise it is an exception).

Draft watermark letters that leak into the text as short lines ("FT", "DR A") and the running page header
("GOVERNING BOARD" and the date) are dropped.
"""
from __future__ import annotations

import re
from collections import Counter

from ..staff_reports import norm_number
from . import (NAME, VOTE_LINE, AgendaItems, VoteFormat, clean_name, collapse, match_member, member_key,
               presence_notes, read_lists, records, split_names)

VERSION = "trpa-ayes-nays-1"

ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10, "XI": 11,
         "XII": 12, "XIII": 13, "XIV": 14, "XV": 15}
WATERMARK = re.compile(r"^\s*(?:[DRAFT]{1,3}(?:\s[DRAFT]{1,3})?)\s*$")
HONORIFIC_END = re.compile(r"\b(?:Mr|Ms|Mrs|Dr)\.$|\b(?:Chief|Chairman|Chairwoman)$")
SECTION = re.compile(r"^\s*(?P<num>\d{1,2}|[IVX]{1,4})\.(?:[A-Z]\.)?\s+(?P<title>[A-Z][^a-z]*)$")
LETTER = re.compile(r"^\s*(?P<letter>[A-Z])\.\s+(?P<title>\S.*)$")
NUMBERED = re.compile(r"^\s*(?P<n>\d{1,2})\.\s+(?P<title>\S.*[a-z].*)$")
FILE = re.compile(r"^\s*(?:(?P<letter>[A-Z])\.\s+)?(?P<title>\S.*?)\.pdf\s*$", re.I)
ANCHOR = re.compile(r"^\s*(?:[\dIVX]+\.[A-Z]\.?\s+)?Agenda Item No\.?\s*(?P<sec>\d{1,2}|[IVX]{1,4})\."
                    r"(?P<letter>[A-Z])\.?\s+(?P<title>\S.*)$")
PRESENT = re.compile(r"^\s*Members present\s*:\s*(?P<list>.*)$", re.I)
ABSENT = re.compile(r"^\s*Members absent\s*:\s*(?P<list>.*)$", re.I)
CONSENT = re.compile(r"(?i)\bconsent\b")

_PERSON = (r"(?:Mr|Ms|Mrs|Dr)\.?\s+[A-Z][\w'’-]+|(?:Chair|Vice[- ]?[Cc]hair|Chief|Chairman|Chairwoman)\s+"
           r"(?:(?:Mr|Ms|Mrs|Dr)\.?\s+)?[A-Z][\w'’-]+")
MOTION_LABEL = re.compile(r"^\s*Motion(?:\s+\d+)?\s*:\s*$")
# "Ms. Laine made a motion to …", "Mr. Young moved approval of …", "Mr. Teshara moved to recommend …"; not "Chair
# Ferry moved the discussion to …" or "moved to the final policy concept".
MOVER = re.compile(r"^\s*(?P<who>" + _PERSON + r")\s+(?:made a motion\b|moved(?=\s+(?:approval|adoption|that)\b"
                   r"|\s+to\s+(?!the\b)))")
# "Ms. Aldean said she provided Ms. Ambler with one clerical edit and moved approval of the …" (minutes approvals)
SAID_MOVED = re.compile(r"^\s*(?P<who>" + _PERSON + r")\s+(?:said|stated)\b.*\band\s+moved\s+"
                        r"(?:approval\b|to\s+(?!the\b))")
SECONDER = re.compile(r"^\s*(?P<who>" + _PERSON + r")\s+seconded the motion\b")
WITHDREW = re.compile(r"\bwithdrew (?:his|her|their|the) motion\b", re.I)
RESULT = re.compile(r"^\s*(?:The\s+)?Motion\s+(?P<word>carried|passed|failed|approved|denied)\b(?P<rest>.*)$", re.I)
VOICE = re.compile(r"(?i)voice\s+vote")
ADJOURN = re.compile(r"(?i)\badjourn")
STOP = re.compile(r"^\s*(?:(?:The\s+)?Motion\b|(?:" + _PERSON + r")\s+(?:said|seconded|made|moved|asked|withdrew)\b)")
ALTERNATE = re.compile(r"\s*\(for\s+(?P<principal>(?:Mr|Ms|Mrs|Dr)\.?\s+[A-Z][\w'’-]+)\)")
_ROLL_NAME = re.compile(r"^(?P<hon>Mr|Ms|Mrs|Dr|Chief|Chairman|Chairwoman)\.?\s+(?P<name>[A-Z][\w'’.-]*)"
                        r"\s*(?P<paren>\(.*\))?$")
_ARRIVED = re.compile(r"^\(arr(?:ived)?\.?\s+[\d:.]+\s*[ap]\.?\s*m\.?\)$", re.I)
_FOR = re.compile(r"^\(for\s+(?:Mr|Ms|Mrs|Dr)\.?\s+(?P<name>[A-Z][\w'’-]+)\)$")
_SUBSTITUTE = re.compile(r"^\((?:Mr|Ms|Mrs|Dr)\.?\s+(?P<sub>[A-Z][\w'’-]+)\s+for\s+(?:Mr|Ms|Mrs|Dr)\.?\s+"
                         r"(?P<for>[A-Z][\w'’-]+),\s*[\d:.]+\s*[ap]\.?\s*m\.?\)$")
TITLE_LINES = 3
NUMBERED_GAP = 6  # non-blank lines allowed between a section heading and its numbered item, or between those items


def _section_number(text: str) -> int:
    return ROMAN[text] if text in ROMAN else int(text)


def _lines(pages: list[dict]) -> list[tuple[int, str]]:
    """``[(page, line)]`` with the running page header, watermark letters, and a name wrapped after its courtesy
    title ("Ms." / "Faustinos") joined onto one line."""
    tops = Counter()
    split = []
    for page in pages:
        lines = page["text"].splitlines()
        split.append((page["page_number"], lines))
        for text in [line.strip() for line in lines if line.strip()][:3]:
            tops[text] += 1
    header = {text for text, n in tops.items() if n >= 2}
    found: list[tuple[int, str]] = []
    for page, lines in split:
        filled = 0
        for line in lines:
            stripped = line.strip()
            if stripped:
                filled += 1
                if (filled <= 3 and stripped in header) or WATERMARK.match(line):
                    continue
            found.append((page, line.rstrip()))
    joined: list[tuple[int, str]] = []
    i = 0
    while i < len(found):
        page, text = found[i]
        while HONORIFIC_END.search(text.strip()) and i + 1 < len(found) and found[i + 1][1].strip():
            i += 1
            text = text.rstrip() + " " + found[i][1].strip()
        joined.append((page, text))
        i += 1
    return joined


# ---- the roll call ---------------------------------------------------------------------------------------------------

def _gather(lines, start: int, first: str) -> tuple[str, int]:
    parts, i = [first], start + 1
    while i < len(lines) and lines[i][1].strip() and not ABSENT.match(lines[i][1]):
        parts.append(lines[i][1].strip())
        i += 1
    return collapse(" ".join(parts)), i


def _roll_members(text: str, present: bool, position: int, quote: str) -> tuple[list[dict], list[dict], str | None]:
    members, events = [], []
    for part in split_names(text):
        m = _ROLL_NAME.match(part)
        if not m or not NAME.match(m["name"]):
            return [], [], f"roll call name {part!r} not understood"
        title = m["hon"] if m["hon"] in ("Chief", "Chairman", "Chairwoman") else None
        member = {"name": m["name"], "title": title, "present": present, "remote": False, "satFor": None}
        paren = m["paren"]
        if paren:
            if found := _FOR.match(paren):
                member["satFor"] = found["name"]
            elif _ARRIVED.match(paren) and present:
                events.append({"name": m["name"], "event": "arrived", "position": position, "block": None,
                               "quote": quote})
            elif (found := _SUBSTITUTE.match(paren)) and present and member_key(found["for"]) == member_key(m["name"]):
                events.append({"name": m["name"], "event": "left", "position": position, "block": None, "quote": quote})
                members.append(member)
                member = {"name": found["sub"], "title": None, "present": True, "remote": False, "satFor": m["name"]}
                events.append({"name": found["sub"], "event": "arrived", "position": position, "block": None,
                               "quote": quote})
            else:
                return [], [], f"roll call note {paren!r} not understood"
        members.append(member)
    if not members:
        return [], [], "roll call names no member"
    return members, events, None


def _roll_call(lines) -> tuple[dict, list[dict]]:
    start = next((i for i, (_, text) in enumerate(lines) if PRESENT.match(text)), None)
    if start is None:
        page = lines[0][0] if lines else 1
        return {"page": page, "text": "", "attendance": None, "error": "no \"Members present\" list"}, []
    present_text, i = _gather(lines, start, PRESENT.match(lines[start][1])["list"])
    absent_text = ""
    # The absent list follows, sometimes after stray section numbers or watermark letters ("2.", "3.").
    for j in range(i, min(i + 12, len(lines))):
        text = lines[j][1].strip()
        if m := ABSENT.match(text):
            absent_text, _ = _gather(lines, j, m["list"])
            break
        if text and not re.fullmatch(r"\d{1,2}\.", text):
            break
    quote = f"Members present: {present_text}" + (f"\nMembers absent: {absent_text}" if absent_text else "")
    roll = {"page": lines[start][0], "text": quote, "attendance": None, "error": None}
    members, events, error = _roll_members(present_text, True, start, collapse(quote))
    if not error and absent_text:
        absent, more, error = _roll_members(absent_text, False, start, collapse(quote))
        members, events = members + absent, events + more
    if not error:
        keys = [member_key(m["name"]) for m in members]
        if len(keys) != len(set(keys)):
            error = "roll call names a member twice"
    if error:
        roll["error"] = error
        return roll, []
    roll["attendance"] = members
    return roll, events


# ---- structure -------------------------------------------------------------------------------------------------------

def _block(kind: str, key: str, number, title, page: int, position: int) -> dict:
    return {"key": key, "kind": kind, "number": number, "title": title, "page": page, "position": position, "text": "",
            "motions": [], "actions": [], "pulled": [], "voteLike": False, "error": None}


def _title(lines, start: int, first: str) -> str:
    parts, i = [first], start + 1
    while i < len(lines) and len(parts) < TITLE_LINES:
        text = lines[i][1]
        if (not text.strip() or SECTION.match(text) or LETTER.match(text) or NUMBERED.match(text) or MOVER.match(text)
                or MOTION_LABEL.match(text) or VOTE_LINE.match(text.strip())):
            break
        parts.append(text.strip())
        i += 1
    return re.sub(r"\.pdf$", "", collapse(" ".join(parts)), flags=re.I).rstrip(" .")


def _sections(lines, start: int) -> list[dict]:
    """``[{"number", "title", "start", "end", "items": [(number or None, title, line)]}]`` from ``start`` on."""
    sections: list[dict] = []
    last = 0
    for i in range(start, len(lines)):
        m = SECTION.match(lines[i][1])
        if not m or not re.search(r"[A-Z]{3}", m["title"]):
            continue
        number = _section_number(m["num"])
        if last < number <= last + 4:
            sections.append({"number": number, "title": collapse(m["title"]), "start": i, "items": []})
            last = number
    for n, section in enumerate(sections):
        section["end"] = sections[n + 1]["start"] if n + 1 < len(sections) else len(lines)
    return sections


def _items(lines, section: dict, agenda: AgendaItems) -> None:
    """The item headings under a section, in printed order."""
    letter, numbered, gap = "A", 1, 0
    sec = section["number"]
    for i in range(section["start"] + 1, section["end"]):
        text = lines[i][1]
        if not text.strip():
            continue
        gap += 1
        if m := ANCHOR.match(text):
            number = f"{_section_number(m['sec'])}.{m['letter']}"
            if not any(n == number for n, _, _ in section["items"]):
                section["items"].append((number, _title(lines, i, m["title"].strip()), i))
            continue
        if (m := FILE.match(text)) and (m["letter"] or not section["items"]) and len(text.split()) <= 20:
            number = f"{sec}.{m['letter']}" if m["letter"] else None
            section["items"].append((number, _title(lines, i, m["title"].strip()), i))
            if m["letter"]:
                letter = chr(ord(m["letter"]) + 1)
            continue
        if (m := LETTER.match(text)) and m["letter"] == letter:
            title = _title(lines, i, m["title"].strip())
            if f"{sec}.{letter}" in agenda.items or agenda.by_title(title):
                section["items"].append((f"{sec}.{letter}", title, i))
                letter = chr(ord(letter) + 1)
            continue
        if (m := NUMBERED.match(text)) and int(m["n"]) == numbered and letter == "A" and gap <= NUMBERED_GAP:
            section["items"].append((None, _title(lines, i, m["title"].strip()), i))
            numbered, gap = numbered + 1, 0


# ---- motions ---------------------------------------------------------------------------------------------------------

def _paragraph(lines, start: int, end: int) -> tuple[str, int]:
    parts, i = [lines[start][1].strip()], start + 1
    while i < end:
        text = lines[i][1]
        if (not text.strip() or VOTE_LINE.match(text.strip()) or RESULT.match(text) or MOTION_LABEL.match(text)
                or SECONDER.match(text) or MOVER.match(text)):
            break
        parts.append(text.strip())
        i += 1
    return collapse(" ".join(parts)), i


def _alternates(lines, start: int, end: int) -> tuple[list[str], list[tuple[str, str]]]:
    """The lines' text with each "(for Mr. Rice)" taken out of the vote lists, and the (alternate, member) pairs."""
    texts = [text for _, text in lines]
    pairs = []
    for i in range(start, end):
        def take(m, i=i):
            before = re.split(r"[,:]", texts[i][:m.start()])[-1]
            pairs.append((clean_name(before), clean_name(m["principal"])))
            return ""
        texts[i] = ALTERNATE.sub(take, texts[i])
    return texts, pairs


def _read(lines, start: int, end: int, roll: dict, block: dict, notes: list[str], *, item: bool) -> None:
    """Motions, voice votes, and actions in lines[start:end] into ``block``."""
    members = {member_key(m["name"]): m for m in roll.get("attendance") or []}
    motion = None  # the open motion: {"motion": dict, "text", "lists": bool, "label": bool}

    def fail(reason: str) -> None:
        block["error"] = block["error"] or reason

    def close_unvoted(reason: str) -> None:
        if motion and not motion["lists"]:
            if motion["text"] and ADJOURN.search(motion["text"]):
                notes.append(f"{block['key']}: a motion to adjourn without a vote list was left out")
            else:
                block["voteLike"] = True
                fail(reason)

    i = start
    while i < end:
        page, text = lines[i]
        stripped = text.strip()
        if not stripped:
            i += 1
            continue
        if MOTION_LABEL.match(text):
            if motion and not motion["lists"] and not motion["text"] and motion["label"]:
                i += 1
                continue
            close_unvoted("a motion with no recorded vote before the next motion")
            motion = {"motion": None, "text": None, "lists": False, "label": True, "page": page, "position": i}
            i += 1
            continue
        if m := MOVER.match(text) or SAID_MOVED.match(text):
            paragraph, after = _paragraph(lines, i, end)
            if motion and motion["label"] and not motion["text"] and not motion["lists"]:
                motion.update(text=paragraph, who=m["who"], page=page)
            else:
                close_unvoted("a motion with no recorded vote before the next motion")
                motion = {"motion": None, "text": paragraph, "who": m["who"], "lists": False, "label": False,
                          "page": page, "position": i}
            i = after
            continue
        if m := SECONDER.match(text):
            if not motion or motion["lists"] or motion.get("seconder"):
                block["voteLike"] = True
                fail(f"a seconder outside an open motion: {stripped[:80]!r}")
            else:
                motion["seconder"], motion["seconderLines"] = clean_name(m["who"]), [stripped]
            i += 1
            continue
        if WITHDREW.search(text):
            if motion and not motion["lists"]:
                notes.append(f"{block['key']}: a withdrawn motion was left out: {(motion['text'] or '')[:80]!r}")
                motion = None
            else:
                block["voteLike"] = True
                fail(f"a withdrawal the parser cannot place: {stripped[:80]!r}")
            i += 1
            continue
        if VOTE_LINE.match(stripped):
            block["voteLike"] = True
            texts, _ = _alternates(lines, i, end)
            lists = read_lists(texts, i, end, stop=STOP)
            texts, pairs = _alternates(lines, i, max(lists.end, i + 1))
            printed = read_lists([t for _, t in lines], i, lists.end, stop=STOP).quote if pairs else lists.quote
            if not motion or motion["lists"] or not motion["text"]:
                fail(f"a vote list outside a motion: {stripped[:80]!r}")
            elif lists.error:
                fail(lists.error)
            else:
                for alternate, principal in pairs:
                    member = members.get(match_member(alternate, members) or "")
                    if not member or member_key(member.get("satFor") or "") != member_key(principal):
                        fail(f"{alternate} is listed for {principal}, which the roll call does not say")
                votes = list(lists.votes)
                named = {match_member(v["name"], members) for v in votes}
                noted = {member_key(e["name"]) for e in roll.get("_events", [])}
                for key, member in members.items():
                    if not member["present"] and key not in named and key not in noted:
                        votes.append({"name": member["name"], "vote": "absent", "item": None})
                record = {"mover": clean_name(motion["who"]) if motion.get("who") else None,
                          "seconder": motion.get("seconder"), "votes": votes, "tally": None, "result": None,
                          "page": motion["page"], "position": motion["position"],
                          "quote": "\n".join([collapse(motion["text"])] + motion.get("seconderLines", []) + [printed])}
                motion["motion"] = record
                block["motions"].append(record)
                if item:  # the motion as printed, and its result once read
                    motion["action"] = {"text": collapse(motion["text"]), "records": records(motion["text"]),
                                        "page": motion["page"], "motion": len(block["motions"]) - 1}
                    block["actions"].append(motion["action"])
            if motion:
                motion["lists"] = True
            i = max(lists.end, i + 1)
            continue
        if m := RESULT.match(text):
            if VOICE.search(text):
                if motion and motion["lists"]:
                    block["voteLike"] = True
                    fail(f"a voice vote after named vote lists: {stripped[:80]!r}")
                else:
                    said = collapse((motion or {}).get("text") or "")
                    if item and said and not ADJOURN.search(said):
                        block["actions"].append({"text": collapse(f"{said} {stripped}"), "records": records(said),
                                                 "page": page, "motion": None})
                    else:
                        notes.append(f"{block['key']}: a voice vote names nobody and was left out: "
                                     f"{collapse(said + ' ' + stripped)[:100]!r}")
                motion = None
            elif motion and motion["lists"]:
                if motion["motion"] is not None:
                    motion["motion"]["result"] = stripped
                    motion["motion"]["quote"] += "\n" + stripped
                if motion.get("action"):
                    motion["action"]["text"] += " " + stripped
                motion = None
            else:
                block["voteLike"] = True
                fail(f"a motion result with no vote list: {stripped[:80]!r}")
                motion = None
            i += 1
            continue
        i += 1
    close_unvoted("a motion with no recorded vote")


# ---- the document ----------------------------------------------------------------------------------------------------

def parse(pages: list[dict], *, agenda: list[dict]) -> dict:
    lines = _lines(pages)
    known = AgendaItems(agenda)
    roll, events = _roll_call(lines)
    roll_view = {**roll, "_events": events}
    sections = _sections(lines, 0)
    blocks: list[dict] = []
    notes: list[str] = []
    consent_numbers = [norm_number(item["number"]) for item in agenda
                       if item.get("number") and CONSENT.search(item.get("section") or "")]
    main_consent = None
    for section in sections:
        _items(lines, section, known)
    for section in sections:
        page = lines[section["start"]][0]
        title = section["title"]
        consent = bool(CONSENT.search(title))
        items = section["items"]
        if consent and main_consent is None:
            main_consent = section
            head = _block("consent", "consent", None, title, page, section["start"])
            prefix = f"{section['number']}."
            mine = [n for n in consent_numbers if n.startswith(prefix)]
            head["pulled"] = [n for n in consent_numbers if not n.startswith(prefix)]
            head["text"] = "\n".join(t for _, t in lines[section["start"]:section["end"]]).strip("\n")
            _read(lines, section["start"] + 1, section["end"], roll_view, head, notes, item=False)
            if consent_numbers and not mine and head["motions"]:
                head["error"] = head["error"] or f"consent section {section['number']} matches no agenda consent item"
            blocks.append(head)
            item_blocks = []
            for n, (number, item_title, line) in enumerate(items):
                block = _item_block(number, item_title, lines, line)
                block["text"] = "\n".join(t for _, t in lines[line:_next(items, n, section)]).strip("\n")
                item_blocks.append(block)
            blocks += item_blocks
            continue
        if not items:
            block = _block("item", f"item:{section['number']}", str(section["number"]), title, page, section["start"])
            block["text"] = "\n".join(t for _, t in lines[section["start"]:section["end"]]).strip("\n")
            _read(lines, section["start"] + 1, section["end"], roll_view, block, notes, item=True)
            blocks.append(block)
            continue
        if consent:
            # A second consent calendar (the TMPO's): its motion is stored under its item when it has only one.
            if len(items) != 1:
                for n, (number, item_title, line) in enumerate(items):
                    block = _item_block(number, item_title, lines, line)
                    block["text"] = "\n".join(t for _, t in lines[line:_next(items, n, section)]).strip("\n")
                    block["voteLike"] = True
                    block["error"] = f"a second consent calendar ({title}) with {len(items)} items"
                    blocks.append(block)
                continue
            number, item_title, line = items[0]
            block = _item_block(number, item_title, lines, line)
            block["text"] = "\n".join(t for _, t in lines[section["start"]:section["end"]]).strip("\n")
            _read(lines, section["start"] + 1, section["end"], roll_view, block, notes, item=True)
            blocks.append(block)
            continue
        head = _block("region", f"region:{title[:60]}", None, title, page, section["start"])
        head["text"] = "\n".join(t for _, t in lines[section["start"]:items[0][2]]).strip("\n")
        _read(lines, section["start"] + 1, items[0][2], roll_view, head, notes, item=False)
        if head["motions"] or head["voteLike"]:
            head["voteLike"] = True
            head["error"] = head["error"] or "vote text outside an agenda item"
            head["motions"] = []
        blocks.append(head)
        for n, (number, item_title, line) in enumerate(items):
            end = _next(items, n, section)
            block = _item_block(number, item_title, lines, line)
            block["text"] = "\n".join(t for _, t in lines[line:end]).strip("\n")
            _read(lines, line + 1, end, roll_view, block, notes, item=True)
            blocks.append(block)
    keys = Counter(b["key"] for b in blocks)
    for block in blocks:
        if keys[block["key"]] > 1 and not block["key"].startswith("region:"):
            block["error"] = block["error"] or f"{block['key']} is printed more than once"
    presence = list(events)
    for index, block in enumerate(blocks):
        for offset, line in enumerate(block["text"].splitlines()):
            for name, event in presence_notes(line):
                presence.append({"name": name, "event": event, "position": block["position"] + offset,
                                 "block": None if block["kind"] == "region" else index, "quote": collapse(line)})
    return {"rollCall": roll, "presence": presence, "blocks": blocks, "notes": notes}


def _next(items, n: int, section: dict) -> int:
    return items[n + 1][2] if n + 1 < len(items) else section["end"]


def _item_block(number, title, lines, line) -> dict:
    key = f"item:{norm_number(number)}" if number else f"title:{title[:60]}"
    return _block("item", key, number, title, lines[line][0], line)


FORMATS = {"trpa-ayes-nays": VoteFormat(VERSION, parse)}
