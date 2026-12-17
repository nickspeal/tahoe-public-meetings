"""Formats ``ayes-noes-lists`` and ``upon-motion-ayes-noes``: minutes that print a mover-and-seconder sentence and then
one labelled list of names per vote (IDEA-021).

``ayes-noes-lists`` (Truckee Donner PUD, Tahoe-Truckee Sanitation Agency, Tahoe Forest Hospital District). The roll
call is a labelled list of the members present, with any absent members on their own labelled line:

- "Directors Present: Jeff Bender, Steve Randall, …, Board President Tony Laliotis", wrapped over lines, and later,
  after the staff list, "Absent: Director Jeff Bender, Vice President Courtney Murrell";
- a vertical list, one member per line: "Directors Present:  President Wilson / Director Clement (via
  teleconference) / …" and "Directors Absent:  Director Wilkins";
- "Board in Attendance: Mary Brown, Treasurer (zoom); Alyce Wong, Secretary; Dr. Robert Darzynkiewicz, Vice Chair; …"
  (name, then office, separated by semicolons).

Each motion is a sentence naming the mover and seconder, then the vote:

- ``ACTION: Motion made by Director Bender to approve …, seconded by Director Murrell.`` (the motion's text may also
  follow the seconder, as indented paragraphs) or ``MOTION by Director Cox, SECOND by Director Hansford, to approve
  …; unanimously approved.`` then "The Board approved the motion by the following (roll call) vote:";
- labelled lists, ``AYES:``/``NAYS:``/``NOES:``/``ABSTAIN:``/``Abstention:``/``ABSENT:``, read with ``read_lists``
  (a label printed with a semicolon, "ABSENT; None", and a label run into the line before, "Wilson NOES: None",
  as optical character recognition leaves them, are read as labels), or after "Roll Call Vote:" one line per member,
  "Director Brown – AYE";
- a result line, "Motion passed." or "Motion approved.", or none (the outcome is then inferred from the votes).

``upon-motion-ayes-noes`` (North Tahoe Fire). The roll call names only the directors present ("Board Present /
Directors Baffone (via telephonic), Doyle, Kromydas, and Ragan. A quorum was established."), with a late arrival in
parentheses ("Ragan (arrived at 3:16 p.m.)"). Each motion reads "Upon motion by Director Ragan, seconded by Director
Fielding, the Board adopted …. A roll call vote was taken. The vote was four in favor:" then ``Ayes:``, ``Noes:``,
``Abstain:``, ``Absent:`` lists. A director named only in an ``Absent:`` list is a member who was absent at the roll
call (the roll call does not name absent directors); a director who arrived late was not present at the roll call
and, because the arrival cannot be placed before or after any motion, may be listed either way. The number word
("four in favor") must equal the names under ``Ayes:``.

Item headings print the agenda's numbers and titles: "13. Adopt Resolution 2026-16 …", sub-items "15.1. True North
Governance …", letters under a numbered group ("9. Public Hearing … / a. Consider the Final Budget …"), and arabic
numbers that restart under Roman sections ("V. CONSENT CALENDAR / 1. … / 2. …"). A heading is an item when its number
and title agree with an agenda item, or its title agrees both ways with exactly one item's (a stale number such as
"8.1" for item 13.1), so headings printed out of agenda order ("Item 14 was heard after Closed Session.") keep their
items. A numbered line that matches no item, when its number is an agenda item's or later than any heading so far,
starts a section rather than passing its motion to the item before it: a vote under it is logged, never stored (an
item added to the meeting, "18. Discussion and Possible Action on the Employment Agreement …"). Capitalised section
headings ("CONSENT CALENDAR", "ACTION ITEMS") and numbered groups of sub-items ("14. CONSENT CALENDAR", "12. Finance
Reports") start sections.

An agenda that repeats item numbers (T-TSA's, whose numbering restarts in each section) cannot yet be stored:
``vote_check`` tells items apart by number alone, so those items and the consent agenda are logged, never stored,
until it can tell them apart by section.

A motion belongs to the item heading before it, except:

- in the consent section, the motion that names the consent calendar is the consent motion. When it names the items
  it covers ("Consent Calendar items 9, 10, and 11") the other consent items are pulled; a note "requested to pull
  item 12" pulls one too. A later motion there that names one pulled item ("Consent Calendar item 12 – …") is that
  item's own motion. Any other motion in the consent section is an exception;
- after a run of sub-item headings of one group with no motion between them ("11.1 … 11.17", "12.1 … 12.4"), the
  motion belongs to the one item whose title its text agrees with; when none or several agree (a motion covering
  "the supporting items 12.1-12.4") it is logged, never stored, as a vote outside any single agenda item.

A recusal note that names its items ("Director Bender recused himself for financial interest from items 14 and 15
and departed the meeting") records a recused vote for that member on those items' later motions when the vote lists
do not name the member, and is an exception when they name the member otherwise. A vote reported in narrative (a
closed-session report, "was approved with a roll call vote of 5-0", "Directors Finn, Randall, and Laliotis voted to
approve a motion …") is logged, never stored. Running page headers and footers, packet page numbers, the clerk's
initials, and the letters of a diagonal "DRAFT" watermark are dropped; reading stops at the line that records the
adjournment, so later packet pages are never read.
"""
from __future__ import annotations

import re
from collections import Counter

from ..staff_reports import norm_number, title_overlap
from . import (
    NAME,
    NONE,
    REMOTE,
    TITLES,
    VOTE_LINE,
    VoteFormat,
    clean_name,
    collapse,
    match_member,
    member_key,
    presence_notes,
    read_lists,
    records,
    singular,
    split_names,
    strip_title,
    title_agrees,
)

VERSION = "ayes-noes-lists-1"
UPON_VERSION = "upon-motion-ayes-noes-1"
TITLE_AGREEMENT = 0.6  # share of an agenda title's distinctive words a motion's text must contain to name that item
MAX_TITLE_LINES = 3
MAX_MOTION_LINES = 45

_TITLE_WORDS = "|".join(re.escape(t) for t in TITLES)
# The letters of a diagonal "DRAFT" watermark, alone on a line.
WATERMARK = re.compile(r"^(?:D|R|A|F|T|DR|RA|AF|FT|DRA|RAF|AFT|DRAF|RAFT)$")
PAGE_MARK = re.compile(r"(?i)^(?:page\s+\d+(?:\s+of\s+\d+)?|\d{1,3}|-[a-z]{2,4}-)$")
END = re.compile(r"(?i)(?:\bmeetings?\b.{0,40}?\badjourned\b|\badjourned\s+at\b)(?!\s+(?:to|into)\s+closed)")

NUMBERED = re.compile(r"^\s*(?:(?P<sub>\d{1,3}\.\d{1,3})\.?|(?P<top>\d{1,3})\.)\s+(?P<title>[A-Z0-9(\"“'‘].*)$")
SUB_SUB_ITEM = re.compile(r"^\s*\d{1,3}(?:\.\d{1,3}){2,}\.?\s")
PRIVATE_USE = re.compile("[\ue000-\uf8ff]")  # symbol-font bullets that pdftotext prints as private-use characters
LETTERED = re.compile(r"^\s*(?P<letter>[a-z])[.)]\s+(?P<title>[A-Z].*)$")
ROMAN = re.compile(r"^\s*(?:[IVX]{1,5}|!)\.\s+(?P<title>[A-Z][^a-z]*)$")
CAPS = re.compile(r"^\s*(?P<title>[A-Z][A-Z&/,'’ –-]*[A-Z])\s*$")
CONSENT_HEADING = re.compile(r"(?i)^consent\s+(?:calendar|agenda)\b")
CONSENT_SECTION = re.compile(r"(?i)\bconsent\b")
CONSENT_MENTION = re.compile(r"(?i)\bconsent\s+(?:calendar|agenda)\b")

# Where a motion starts, per format.
MOTION_LISTS = re.compile(r"^\s*(?:ACTION\s*:\s*)?Motion\s+made\s+by\b|^\s*MOTION\s+by\b")
MOTION_UPON = re.compile(r"^\s*Upon\s+motion\s+by\b", re.I)
MOVER = re.compile(r"(?i)\b(?:motion\s+made\s+by|motion\s+by)\s+(?P<name>[^,.;]+?)(?=\s+to\b|\s*[,.;]|\s+and\b|\s*$)")
SECONDER = re.compile(r"(?i)\bsecond(?:ed)?\s+by\s+(?P<name>[^,.;]+?)(?=\s*[,.;]|\s*$)")
COUNT_WORD = re.compile(r"(?i)\bThe\s+vote\s+was\s+(?P<count>\w+)\s+in\s+favor\b")
BOARD_ACTION = re.compile(r"(?i),\s*(?P<action>the\s+Board\s+.+?)\.\s+A\s+roll\s+call\s+vote\s+was\s+taken\b")
NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
                "ten": 10, "eleven": 11}
UNANIMOUS = re.compile(r"(?i)\bunanimous(?:ly)?\b")

# Lines between a motion's sentence and its lists that say how the vote was taken.
VOTE_INTRO = re.compile(r"(?i)^\s*(?:roll\s+call\s+vote\s*:?|the\s+board\s+approved\s+the\s+motion\s+by\s+the\s+following"
                        r"(?:\s+roll\s+call)?\s+vote\s*[:;.]?)\s*$")
RESULT = re.compile(r"(?i)^\s*(?:the\s+)?motion\s+(?:passed|approved|carried|failed|denied|did\s+not\s+pass)\b.*$")
PER_MEMBER = re.compile(r"^\s*(?P<name>(?:(?:" + _TITLE_WORDS + r")\s+)?(?:(?:Mr|Mrs|Ms|Dr)\.?\s+)?[A-Z][\w'’.-]+"
                        r"(?:\s+[A-Z][\w'’.-]+)*)\s*[–—-]+\s*(?P<vote>AYE|YES|YEA|NAY|NO|ABSTAIN(?:ED)?|ABSENT|RECUSED)"
                        r"\.?\s*$")
# A line shaped like one member's vote, "Director Brown – Present", whatever its last word.
MEMBER_VOTE_SHAPE = re.compile(r"^\s*(?:(?:" + _TITLE_WORDS + r")\s+)?[A-Z][\w'’.-]+(?:\s+[A-Z][\w'’.-]+)*\s*[–—-]+\s*\w+\.?\s*$")
PER_MEMBER_VOTES = {"AYE": "yes", "YES": "yes", "YEA": "yes", "NAY": "no", "NO": "no", "ABSTAIN": "abstain",
                    "ABSTAINED": "abstain", "ABSENT": "absent", "RECUSED": "recused"}
_LABELS = r"(?:AYES|NOES|NAYS|ABSENT|ABSTAIN|ABSTENTIONS?)"
SEMICOLON_LABEL = re.compile(r"^(?P<indent>\s*)(?P<label>" + _LABELS + r")\s*;", re.I)
INNER_LABEL = re.compile(r"^(?P<before>.*\S)\s+(?P<after>(?:NOES|NAYS|ABSENT|ABSTAIN)\s*:.*)$")

# A vote reported in a sentence rather than as a motion with lists.
NARRATIVE = re.compile(r"(?i)\bvoted\b|\bvote\s+of\s+\d|\b\d\s*[-–]\s*\d\s+vote\b|\bunanimous(?:ly)?\b|\broll\s+call\s+vote\b")
PULL = re.compile(r"(?i)\b(?:requested\s+to\s+pull|pulled)\s+(?:(?:the\s+)?consent\s+(?:calendar\s+|agenda\s+)?)?"
                  r"items?\s+#?(?P<numbers>\d[\d.]*(?:\s*(?:,|and|&)\s*(?:items?\s+)?#?\d[\d.]*)*)"
                  r"|\bitems?\s+#?(?P<numbers2>\d[\d.]*(?:\s*(?:,|and|&)\s*#?\d[\d.]*)*)\s+(?:was|were)\s+pulled\b")
NAMED_ITEMS = re.compile(r"(?i)\bitems?\s+#?(?P<numbers>\d[\d.]*(?:\s*(?:,\s*and|,|and|&|through|to|-|–)\s*(?:items?\s+)?#?\d[\d.]*)*)")
RECUSAL = re.compile(r"(?P<who>(?:(?:" + _TITLE_WORDS + r")\s+)?[A-Z][\w'’-]+)\s+recused\s+"
                     r"(?:himself|herself|themselves|themself)\b(?P<rest>[^.]*)")
RECUSAL_ITEMS = re.compile(r"(?i)\bfrom\s+(?:agenda\s+)?items?\s+#?(?P<numbers>\d[\d.]*(?:\s*(?:,|and|&)\s*#?\d[\d.]*)*)")

# Roll calls.
PRESENT_LABEL = re.compile(r"(?i)^\s*(?:Directors|Board(?:\s+Members)?|Members|Trustees)\s+Present\s*:\s*(?P<rest>.*)$")
ATTENDANCE_LABEL = re.compile(r"(?i)^\s*Board\s+in\s+Attendance\s*:\s*(?P<rest>.*)$")
ABSENT_LABEL = re.compile(r"(?i)^\s*(?:(?:Directors|Board(?:\s+Members)?|Members|Trustees)\s+)?Absent\s*:\s*(?P<rest>.*)$")
OTHER_LABEL = re.compile(r"(?i)^\s*(?:Staff|Consultants?|Public|Others?|Also|Guests?)\b[^:]{0,40}:")
BOARD_PRESENT = re.compile(r"(?i)^\s*Board\s+Present\s*$")
MEMBER_LINE = re.compile(r"^(?:(?:" + _TITLE_WORDS + r")\s+)+[A-Z][\w'’.-]+(?:\s+[A-Z][\w'’.-]+){0,2}"
                         r"(?:\s*\([^)]*\))?$")
ARRIVED = re.compile(r"\s*\(\s*arrived\b[^)]*\)", re.I)
QUORUM = re.compile(r"(?i)\.?\s*A\s+quorum\s+was\s+established\.?\s*$")


# ---- lines ----------------------------------------------------------------------------------------------------------

def _shape(line: str) -> str:
    return re.sub(r"\d+", "#", collapse(line))


def _protected(text: str) -> bool:
    return bool(VOTE_LINE.match(text) or RESULT.match(text) or MOTION_LISTS.match(text) or MOTION_UPON.match(text)
                or PER_MEMBER.match(text) or NUMBERED.match(text))


def _normalize(line: str) -> list[str]:
    """A line as the vote lists read it: "ABSENT; None" -> "ABSENT: None"; "Wilson NOES: None" -> two lines."""
    line = SEMICOLON_LABEL.sub(lambda m: f"{m['indent']}{m['label']}:", line)
    if m := INNER_LABEL.match(line):
        return [m["before"], re.match(r"\s*", line).group(0) + m["after"]]
    return [line]


def _lines(pages: list[dict]) -> list[tuple[int, str]]:
    """``[(page, line)]``: running headers and footers (a line printed near the top or bottom of at least half the
    pages), page numbers, the clerk's initials, and watermark letters become blank lines."""
    split = [(p["page_number"], (p.get("text") or "").splitlines()) for p in pages]
    zones = Counter()
    for _, lines in split:
        filled = [n for n, line in enumerate(lines) if line.strip()]
        zones.update({_shape(lines[n]) for n in filled[:5] + filled[-5:]})
    repeated = {shape for shape, n in zones.items() if n >= 2 and n * 2 >= len(split)}
    found = []
    for page, lines in split:
        filled = [n for n, line in enumerate(lines) if line.strip()]
        zone = set(filled[:5] + filled[-5:])
        for n, line in enumerate(lines):
            text = collapse(line)
            if text and (WATERMARK.match(text) or PAGE_MARK.match(text)
                         or (n in zone and _shape(line) in repeated and not _protected(text))):
                found.append((page, ""))
                continue
            for part in _normalize(line.rstrip()):
                found.append((page, part))
    return found


# ---- the agenda -----------------------------------------------------------------------------------------------------

def _titles(item: dict) -> list[str]:
    return [t for t in (item.get("title"), item.get("full_title")) if t]


class _Agenda:
    """The meeting's numbered agenda items; a number may repeat (sections that restart their numbering)."""

    def __init__(self, agenda: list[dict]):
        self.by_number: dict[str, list[dict]] = {}
        for item in agenda:
            if item.get("number"):
                self.by_number.setdefault(norm_number(item["number"]), []).append(item)
        self.parents = {n.rsplit(".", 1)[0] for n in self.by_number if "." in n}
        self.top = max((int(n) for n in self.by_number if n.isdigit()), default=0)

    def match(self, number: str | None, title: str) -> dict | None:
        """The one agenda item a heading stands for: its number and a title that agrees with that item's; otherwise a
        title that agrees both ways with exactly one item's (a stale number). A short agenda title found inside a
        longer heading ("Fire Chief" in "Action on the Employment Agreement for the Fire Chief") is not enough."""
        if number:
            same = [i for i in self.by_number.get(norm_number(number), []) if title_agrees(_titles(i), title)]
            if len(same) == 1:
                return same[0]
            if same:
                return None
        found = [i for items in self.by_number.values() for i in items
                 if any(min(title_overlap(t, title), title_overlap(title, t)) >= TITLE_AGREEMENT for t in _titles(i))]
        return found[0] if len(found) == 1 else None

    def consent(self) -> list[dict]:
        return [i for items in self.by_number.values() for i in items if CONSENT_SECTION.search(i.get("section") or "")]


def _is_consent(item: dict | None) -> bool:
    return bool(item and CONSENT_SECTION.search(item.get("section") or ""))


def _numbers(text: str) -> list[str]:
    """Item numbers a phrase names: "9, 10, and 11" -> ["9", "10", "11"]; "6.1 through 6.4" -> 6.1 … 6.4."""
    found: list[str] = []
    parts = re.split(r"\s*(?:,|\band\b|&)\s*(?:items?\s+)?", re.sub(r"#", "", text), flags=re.I)
    for part in parts:
        part = part.strip().rstrip(".")
        if not part:
            continue
        if m := re.fullmatch(r"(?i)(?P<a>[\d.]+)\s*(?:through|to|-|–)\s*(?P<b>[\d.]+)", part):
            a, b = m["a"].rstrip("."), m["b"].rstrip(".")
            head_a, _, tail_a = a.rpartition(".")
            head_b, _, tail_b = b.rpartition(".")
            if head_a != head_b or not tail_a.isdigit() or not tail_b.isdigit() or int(tail_b) < int(tail_a):
                return []
            found += [f"{head_a}.{k}" if head_a else str(k) for k in range(int(tail_a), int(tail_b) + 1)]
        elif re.fullmatch(r"\d+(?:\.\d+)*", part):
            found.append(part)
        else:
            return []
    return [norm_number(n) for n in found]


# ---- the roll call --------------------------------------------------------------------------------------------------

def _member(part: str, *, present: bool, title: str | None) -> tuple[dict | None, str | None, str | None]:
    """``(member, title carried to the next name, error)`` for one name of a present or absent list."""
    remote = bool(REMOTE.search(part))
    text = collapse(REMOTE.sub("", part)).strip(" .;,")
    found = None
    while True:
        t, rest = strip_title(text)
        if t is None:
            break
        found, text = t, rest
    name = clean_name(text)
    if not NAME.match(name or ""):
        return None, title, f"roll call name {part!r} not understood"
    carried = found if found and found != singular(found) else (None if found else title)
    return ({"name": name, "title": singular(found) or (singular(title) if title else None), "present": present,
             "remote": remote, "satFor": None}, carried, None)


def _members(text: str, *, present: bool) -> tuple[list[dict], str | None]:
    members, title = [], None
    if NONE.match(collapse(text).strip(" .")):
        return [], None
    for part in split_names(collapse(text.replace(";", ","))):
        member, title, error = _member(part, present=present, title=title)
        if error:
            return [], error
        members.append(member)
    return members, None


def _attendance_pairs(text: str) -> tuple[list[dict], str | None]:
    """ "Mary Brown, Treasurer (zoom); Alyce Wong, Secretary; …": a name, then the office."""
    members = []
    for part in [p for p in collapse(text).split(";") if p.strip(" .")]:
        remote = bool(REMOTE.search(part))
        part = collapse(REMOTE.sub("", part)).strip(" .,")
        name, _, office = part.rpartition(",")
        name, office = clean_name(name.strip()), office.strip()
        if not name or not NAME.match(name) or not re.fullmatch(r"[A-Z][A-Za-z]*(?:[ -][A-Z][A-Za-z]*){0,3}", office):
            return [], f"roll call entry {part!r} not understood"
        members.append({"name": name, "title": office, "present": True, "remote": remote, "satFor": None})
    if not members:
        return [], "roll call names no member"
    return members, None


def _gather(lines: list[tuple[int, str]], start: int, first: str, end: int) -> tuple[str, int]:
    """A labelled roll-call list from ``first`` (the text after its label) on: wrapped lines, or a vertical list of
    "Title Name" lines across blank lines, until the next label, a heading, or a line that is not a member's."""
    parts, i, blank, vertical = ([first] if first.strip() else []), start + 1, False, True
    while i < end:
        text = lines[i][1].strip()
        if not text:
            blank = True
            i += 1
            continue
        if (OTHER_LABEL.match(text) or ABSENT_LABEL.match(text) or PRESENT_LABEL.match(text) or NUMBERED.match(text)
                or CAPS.match(text) or (blank and not MEMBER_LINE.match(text))):
            break
        vertical = vertical and bool(MEMBER_LINE.match(text))
        parts.append(text)
        i += 1
    joint = ", " if vertical and len(parts) > 1 and MEMBER_LINE.match(parts[0].strip()) else " "
    return joint.join(parts), i


def _roll_call(lines: list[tuple[int, str]], dialect: str) -> tuple[dict, int, list[dict]]:
    """``(rollCall, index after it, presence events)``."""
    end = len(lines)
    events: list[dict] = []
    if dialect == "upon":
        start = next((i for i, (_, t) in enumerate(lines) if BOARD_PRESENT.match(t)), None)
        if start is None:
            return {"page": lines[0][0] if lines else 1, "text": "", "attendance": None,
                    "error": "no Board Present list"}, 0, events
        parts, i = [], start + 1
        while i < end and len(parts) < 6:
            text = lines[i][1].strip()
            if not text:
                if parts:
                    break
                i += 1
                continue
            parts.append(text)
            i += 1
        text = collapse(" ".join(parts))
        roll = {"page": lines[start][0], "text": text, "attendance": None, "error": None}
        names = QUORUM.sub("", text)
        members, error = [], None
        title = None
        for part in split_names(names):
            arrived = bool(ARRIVED.search(part))
            member, title, error = _member(ARRIVED.sub("", part), present=not arrived, title=title)
            if error:
                break
            members.append(member)
            if arrived:
                # The arrival cannot be placed before or after any motion: vote_check accepts either for it.
                events.append({"name": member["name"], "event": "arrived", "position": start, "block": None,
                               "quote": collapse(part)})
        if not error and not members:
            error = "roll call names no member"
        if not error and not re.match(r"(?i)^(?:Directors?|Board Members?|Trustees?)\b", names):
            error = f"roll call sentence not understood: {names[:100]!r}"
        roll.update(attendance=None if error else members, error=error)
        return roll, i, events if not error else []

    start = next((i for i, (_, t) in enumerate(lines) if PRESENT_LABEL.match(t) or ATTENDANCE_LABEL.match(t)), None)
    if start is None:
        return {"page": lines[0][0] if lines else 1, "text": "", "attendance": None,
                "error": "no roll call (Directors Present or Board in Attendance)"}, 0, events
    label = PRESENT_LABEL.match(lines[start][1]) or ATTENDANCE_LABEL.match(lines[start][1])
    present_text, i = _gather(lines, start, label["rest"], end)
    if ATTENDANCE_LABEL.match(lines[start][1]):
        members, error = _attendance_pairs(present_text)
    else:
        members, error = _members(present_text, present=True)
    quote = [collapse(lines[start][1].strip().split(":", 1)[0]) + ": " + present_text]
    # Absent members: a labelled line before the first item after the roll call.
    j = i
    while not error and j < end:
        text = lines[j][1]
        if NUMBERED.match(text) or MOTION_LISTS.match(text) or CAPS.match(text):
            break
        if m := ABSENT_LABEL.match(text):
            absent_text, after = _gather(lines, j, m["rest"], end)
            if ATTENDANCE_LABEL.match(lines[start][1]) and not NONE.match(collapse(absent_text).strip(" .")):
                absent, error = _attendance_pairs(absent_text)
                absent = [{**member, "present": False, "remote": False} for member in absent]
            else:
                absent, error = _members(absent_text, present=False)
            members += absent
            quote.append("Absent: " + absent_text)
            i = max(i, after)
            break
        j += 1
    roll = {"page": lines[start][0], "text": "\n".join(collapse(q) for q in quote), "attendance": None, "error": error}
    if not error:
        keys = [member_key(m["name"]) for m in members]
        if len(keys) != len(set(keys)):
            roll["error"] = "roll call names a member twice"
        else:
            roll["attendance"] = members
    return roll, i, events


# ---- blocks and motions ---------------------------------------------------------------------------------------------

def _block(kind: str, key: str, number, title, page: int, position: int) -> dict:
    return {"key": key, "kind": kind, "number": number, "title": title, "page": page, "position": position, "text": "",
            "motions": [], "actions": [], "pulled": [], "voteLike": False, "error": None,
            "_end": None, "_agenda": None, "_parent": None}


def _fail(block: dict, reason: str) -> None:
    block["voteLike"] = True
    block["error"] = block["error"] or reason


def _titles_from(lines, start: int, end: int, first: str, column: int) -> list[str]:
    """A heading's possible titles, shortest first: its first line, then with each line that continues it at the
    title's own indentation (not an indented description, nor narrative at the margin)."""
    parts, i = [first], start + 1
    while i < end and len(parts) < MAX_TITLE_LINES:
        text = lines[i][1]
        indent = len(text) - len(text.lstrip())
        if (not text.strip() or not column - 2 <= indent <= column + 1 or NUMBERED.match(text) or LETTERED.match(text)
                or SUB_SUB_ITEM.match(text)
                or CAPS.match(text) or ROMAN.match(text) or MOTION_LISTS.match(text) or MOTION_UPON.match(text)
                or VOTE_LINE.match(text.strip())):
            break
        parts.append(text.strip())
        i += 1
    return [collapse(PRIVATE_USE.sub("", " ".join(parts[:n]))) for n in range(1, len(parts) + 1)]


def _read_motion(lines, start: int, end: int, dialect: str, starts: re.Pattern) -> tuple[dict, int, str | None]:
    """One motion from its first line: the sentence, the vote lists, and the result. ``(motion, next index, error)``."""
    page = lines[start][0]
    sentence, i = [lines[start][1].strip()], start + 1
    texts = [t for _, t in lines]
    # The sentence, then anything printed before the lists (the motion's text, "Roll Call Vote:").
    while i < end and i - start < MAX_MOTION_LINES:
        text = texts[i].strip()
        if text and (VOTE_LINE.match(text) or MEMBER_VOTE_SHAPE.match(text) or starts.match(texts[i])
                     or RESULT.match(text) or NUMBERED.match(texts[i]) or ROMAN.match(texts[i]) or CAPS.match(texts[i])):
            break
        if text and not VOTE_INTRO.match(text):
            sentence.append(text)
        i += 1
    joined = re.sub(r"\b(\d{4})-\s+(\d+)\b", r"\1-\2", collapse(" ".join(sentence)))  # "Resolution 2026-" / "17 …"
    motion = {"mover": None, "seconder": None, "votes": [], "tally": None, "result": None, "page": page,
              "position": start, "quote": joined, "_text": joined, "_action": None}
    error = None
    mover = MOVER.search(joined)
    seconder = SECONDER.search(joined)
    if not mover:
        error = f"mover not found in {joined[:80]!r}"
    elif not seconder:
        error = f"seconder not found in {joined[:80]!r}"
    else:
        for role, m in (("mover", mover), ("seconder", seconder)):
            name = clean_name(m["name"])
            if NONE.match(name) or not NAME.match(name or ""):
                error = error or f"{role} printed as {collapse(m['name'])!r}"
            motion[role] = name
    if dialect == "upon" and (m := BOARD_ACTION.search(joined)):
        motion["_action"] = m["action"][0].upper() + m["action"][1:] + "."
    text = texts[i].strip() if i < end else ""
    if i < end and MEMBER_VOTE_SHAPE.match(text) and not PER_MEMBER.match(text):
        return motion, i + 1, error or f"vote line not understood: {text[:80]!r}"
    if i >= end or not (VOTE_LINE.match(text) or PER_MEMBER.match(text)):
        return motion, i, error or "no vote lists after the motion"
    if VOTE_LINE.match(text):
        lists = read_lists(texts, i, end)
        motion["votes"], i = lists.votes, lists.end
        motion["quote"] += "\n" + lists.quote
        error = error or lists.error
    else:
        quote = []
        while i < end:
            text = texts[i].strip()
            if not text:
                i += 1
                continue
            m = PER_MEMBER.match(text)
            if not m:
                if MEMBER_VOTE_SHAPE.match(text):
                    error = error or f"vote line not understood: {text[:80]!r}"
                break
            motion["votes"].append({"name": clean_name(m["name"]), "vote": PER_MEMBER_VOTES[m["vote"]], "item": None})
            quote.append(collapse(text))
            i += 1
        motion["quote"] += "\n" + "\n".join(quote)
    # The result line, if printed next.
    j = i
    while j < end and not texts[j].strip():
        j += 1
    if j < end and RESULT.match(texts[j]):
        motion["result"] = collapse(texts[j])
        motion["resultPage"] = lines[j][0]
        motion["quote"] += "\n" + motion["result"]
        i = j + 1
    yes = [v for v in motion["votes"] if v["vote"] == "yes"]
    if not error and dialect == "upon":
        count = COUNT_WORD.search(joined)
        if not count or NUMBER_WORDS.get(count["count"].casefold()) is None:
            error = "the vote count (\"The vote was … in favor\") is missing or not understood"
        elif NUMBER_WORDS[count["count"].casefold()] != len(yes):
            error = f"the vote was {count['count']} in favor, but {len(yes)} names are listed under Ayes"
    if not error and UNANIMOUS.search(joined) and any(v["vote"] == "no" for v in motion["votes"]):
        error = "the motion says it passed unanimously but lists a no vote"
    return motion, i, error


def _place_text(block: dict, lines, end: int) -> None:
    block["text"] = "\n".join(t for _, t in lines[block["position"]:end]).strip("\n")


def parse_with(pages: list[dict], agenda: list[dict], dialect: str) -> dict:
    lines = _lines(pages)
    known = _Agenda(agenda)
    roll_call, after, presence = _roll_call(lines, dialect)
    # Reading stops at the adjournment; a packet page may begin with the end of the minutes before these.
    cut = next((i for i, (_, t) in enumerate(lines) if i >= after and END.search(t)), None)
    if cut is not None:
        lines = lines[:cut + 1]
    starts = MOTION_UPON if dialect == "upon" else MOTION_LISTS
    blocks: list[dict] = []
    notes: list[str] = []
    narrative: list[dict] = []
    current: dict | None = None
    consent: dict | None = None
    in_consent = False
    run: list[dict] = []
    group: str | None = None  # the printed number of the group heading the current sub-items belong to
    last_top = 0
    keys: Counter = Counter()
    pulled_by_note: list[str] = []
    recusals: list[dict] = []
    consent_named: list[str] | None = None

    def start_block(kind, number, title, page, position, item=None) -> dict:
        nonlocal current
        if kind == "item":
            base = f"item:{norm_number(number)}" if number else f"title:{title[:60]}"
        else:
            base = "consent" if kind == "consent" else f"region:{collapse(title)[:60]}"
        keys[base] += 1
        key = base if keys[base] == 1 or kind == "region" else f"{base}#{keys[base]}"
        block = _block(kind, key, norm_number(number) if number else None, title, page, position)
        block["_agenda"] = item
        blocks.append(block)
        current = block
        return block

    def region_error(position: int, title: str, reason: str) -> None:
        block = _block("region", f"region:{collapse(title)[:60]}", None, title, lines[position][0], position)
        _fail(block, reason)
        narrative.append(block)

    i = after
    end = len(lines)
    while i < end:
        page, text = lines[i]
        stripped = text.strip()
        if not stripped:
            i += 1
            continue
        if starts.match(text):
            motion, j, error = _read_motion(lines, i, end, dialect, starts)
            target = current
            if in_consent and consent is not None:
                if CONSENT_MENTION.search(motion["_text"]) and not consent["motions"]:
                    target = consent
                    named = [n for m in NAMED_ITEMS.finditer(motion["_text"]) for n in _numbers(m["numbers"])]
                    consent_named = named or None
                else:
                    named = [n for m in NAMED_ITEMS.finditer(motion["_text"]) for n in _numbers(m["numbers"])]
                    owner = [b for b in blocks if b["kind"] == "item" and _is_consent(b["_agenda"])
                             and named and norm_number(b["_agenda"]["number"]) == named[0]]
                    if len(set(named)) == 1 and len(owner) == 1:
                        target = owner[0]
                        target["_own"] = True
                    else:
                        target = consent
                        error = error or ("a motion in the consent section that is neither the consent motion nor "
                                          "one naming a single pulled item")
            elif current is not None and current["kind"] == "item" and len(run) > 1:
                agreeing = [b for b in run if b["_agenda"] and any(
                    title_overlap(t, motion["_text"]) >= TITLE_AGREEMENT for t in _titles(b["_agenda"]))]
                if len(agreeing) == 1:
                    target = agreeing[0]
                else:
                    region_error(i, f"motion after items {', '.join(b['number'] for b in run)}",
                                 f"the motion follows items {', '.join(b['number'] for b in run)} and names "
                                 + ("none of them alone" if not agreeing else "more than one of them"))
                    target = None
            if target is None and current is None:
                region_error(i, "motion before any heading", "a motion before any agenda heading")
            elif target is not None:
                if target["kind"] == "region":
                    _fail(target, f"a motion under a heading that is not an agenda item: {motion['_text'][:80]!r}")
                else:
                    target["voteLike"] = True
                    if error:
                        _fail(target, error)
                    target["motions"].append(motion)
            run = []
            i = j
            continue
        m = NUMBERED.match(text)
        lettered = LETTERED.match(text) if group else None
        if m or lettered:
            found = m or lettered
            number = (m["sub"] or m["top"]) if m else f"{group}.{lettered['letter']}"
            raw_title = found["title"]
            candidates = _titles_from(lines, i, end, raw_title.strip(), found.start("title"))
            title, item = candidates[-1], None
            top = m["top"] if m else None
            if not (top and norm_number(top) in known.parents and norm_number(top) not in known.by_number) and (
                    m or norm_number(number) in known.by_number):
                # The shortest title that matches (a numbered group of sub-items matches nothing: below).
                for candidate in candidates:
                    if (item := known.match(number, candidate)) is not None:
                        title = candidate
                        break
            if item is not None:
                block = start_block("item", number, title, page, i, item)
                parent = number.rsplit(".", 1)[0] if "." in number else None
                block["_parent"] = parent
                if parent and run and run[-1]["_parent"] == parent:
                    run.append(block)
                else:
                    run = [block]
                if top:
                    last_top = max(last_top, int(top))
                    group = None
                if _is_consent(item):
                    if not in_consent:
                        if consent is None:
                            consent = _block("consent", "consent", None, "Consent", page, i)
                            blocks.insert(len(blocks) - 1, consent)
                        in_consent = True
                elif in_consent:
                    in_consent = False
                i += 1
                continue
            if top and norm_number(top) in known.parents:
                # A numbered group of sub-items: "14. CONSENT CALENDAR", "12. Finance Reports".
                group, run, last_top = norm_number(top), [], max(last_top, int(top))
                if CONSENT_HEADING.match(raw_title.strip()):
                    if consent is None:
                        consent = start_block("consent", None, collapse(text), page, i)
                    else:
                        _fail(consent, "the consent section is printed twice")
                    in_consent = True
                else:
                    start_block("region", None, collapse(text), page, i)
                    in_consent = False
                i += 1
                continue
            if norm_number(number) in known.by_number or (top and last_top < int(top) <= known.top + 5):
                # A numbered line that matches no agenda item although its number is an agenda item's, or a later
                # heading (an item added to the meeting): a region, so a vote after it is logged and never stored
                # under the item before it or under some other item.
                start_block("region", None, collapse(text), page, i)
                run, group, in_consent = [], None, False
                last_top = max(last_top, int(top)) if top else last_top
                i += 1
                continue
        roman = ROMAN.match(text)
        caps = CAPS.match(text) if not roman else None
        if roman or (caps and len(caps["title"].split()) <= 8):
            title = collapse((roman or caps)["title"])
            run, group = [], None
            if CONSENT_HEADING.match(title):
                if consent is None:
                    consent = start_block("consent", None, title, page, i)
                else:
                    _fail(consent, "the consent section is printed twice")
                in_consent = True
            else:
                start_block("region", None, title, page, i)
                in_consent = False
            i += 1
            continue
        # Any other line: notes about the consent calendar and recusals, and votes that are not a motion's.
        for found in PULL.finditer(text):
            pulled_by_note += [n for n in _numbers(found["numbers"] or found["numbers2"]) if n not in pulled_by_note]
        for found in RECUSAL.finditer(text):
            sentence = collapse(" ".join(t for _, t in lines[i:i + 3]))
            rest = RECUSAL.search(sentence)
            items = RECUSAL_ITEMS.search(rest["rest"]) if rest else None
            if items:
                recusals.append({"who": strip_title(found["who"])[1], "items": _numbers(items["numbers"]),
                                 "position": i, "quote": collapse(sentence)})
        if VOTE_LINE.match(stripped) or PER_MEMBER.match(stripped) or RESULT.match(stripped):
            target = current or _block("region", "region:before any heading", None, "", page, i)
            if current is None:
                narrative.append(target)
            _fail(target, f"vote text outside a motion: {stripped[:80]!r}")
        elif NARRATIVE.search(text):
            paragraph, j = [stripped], i + 1
            while j < end and lines[j][1].strip() and not NUMBERED.match(lines[j][1]) and not starts.match(lines[j][1]):
                paragraph.append(lines[j][1].strip())
                j += 1
            k = i
            while k > after and lines[k - 1][1].strip() and not NUMBERED.match(lines[k - 1][1]):
                k -= 1
                paragraph.insert(0, lines[k][1].strip())
            quote = collapse(" ".join(paragraph))
            region_error(i, "vote reported in narrative",
                         f"a vote reported in narrative, not a motion with its votes: {quote[:100]!r}")
            narrative[-1]["text"] = quote
            i = j
            continue
        i += 1

    # Block ends and text.
    ordered = sorted(blocks, key=lambda b: b["position"])
    for n, block in enumerate(ordered):
        block["_end"] = ordered[n + 1]["position"] if n + 1 < len(ordered) else end
        _place_text(block, lines, block["_end"])
    if consent is not None:
        last = max([m["position"] for m in consent["motions"]] + [consent["position"]])
        later = [b["position"] for b in ordered if b["position"] > last and not _is_consent(b["_agenda"])]
        _place_text(consent, lines, min(later) if later else end)
        consent_items = {norm_number(i["number"]) for i in known.consent()}
        pulled = list(pulled_by_note)
        if consent_named is not None:
            if stray := [n for n in consent_named if n not in consent_items]:
                _fail(consent, f"the consent motion names item {stray[0]}, which is not a consent item")
            if both := [n for n in pulled_by_note if n in consent_named]:
                _fail(consent, f"item {both[0]} is noted as pulled but the consent motion names it")
            pulled += [n for n in sorted(consent_items) if n not in consent_named and n not in pulled]
        if stray := [n for n in pulled if n not in consent_items]:
            _fail(consent, f"pulled item {stray[0]} is not a consent item")
        consent["pulled"] = pulled
        for block in blocks:
            if block.get("_own") and norm_number(block["_agenda"]["number"]) not in pulled:
                _fail(consent, f"item {block['number']} has its own motion in the consent section but was not pulled")

    # Recusals noted with their items: a recused vote for the member on those items' later motions; on the consent
    # motion, a recused vote for that item only (the member's listed vote stands for the other items).
    members = {member_key(m["name"]): m for m in (roll_call.get("attendance") or [])}
    consent_numbers = {norm_number(i["number"]) for i in known.consent()}
    for recusal in recusals:
        key = match_member(recusal["who"], members) if members else None
        for block in blocks:
            if block["kind"] == "consent":
                items = [n for n in recusal["items"] if n in consent_numbers and n not in block["pulled"]]
            elif block["kind"] == "item" and block["_agenda"] \
                    and norm_number(block["_agenda"]["number"]) in recusal["items"]:
                items = [None]
            else:
                continue
            for motion in block["motions"]:
                if motion["position"] < recusal["position"] or not items:
                    continue
                if key is None:
                    _fail(block, f"recusal note names {recusal['who']!r}, who is not in the roll call")
                    continue
                listed = [v for v in motion["votes"] if match_member(v["name"], members) == key]
                if items == [None] and listed:
                    if any(v["vote"] != "recused" for v in listed):
                        _fail(block, f"{recusal['who']} is noted as recused from item {block['number']} but is "
                                     f"listed {listed[0]['vote']}")
                    continue
                motion["votes"] += [{"name": recusal["who"], "vote": "recused", "item": item} for item in items]
                motion["quote"] += "\n" + recusal["quote"]

    # An agenda that repeats item numbers (sections that restart their numbering, "V. 1." and "VI. 1."): vote_check
    # tells items apart by number, so a vote under such a number could be stored under another item with it. Until it
    # can tell them apart by section, those items and the consent agenda are logged, never stored.
    repeated = {n for n, items in known.by_number.items() if len(items) > 1}
    for block in blocks:
        number = norm_number(block["_agenda"]["number"]) if block["_agenda"] else None
        covers_repeated = block["kind"] == "consent" and bool(consent_numbers & repeated)
        if (block["kind"] == "item" and number in repeated) or covers_repeated:
            what = "the consent agenda's items share" if block["kind"] == "consent" else f"item {number} shares"
            if block["motions"] or block["voteLike"]:
                block["error"] = (f"{what} a number with another item of this agenda (numbering restarts in "
                                  "each section); votes are not stored until items are told apart by section")
            block.update(kind="region", key=f"region:{block['key']}", motions=[], actions=[])

    # A director named only in an Absent list was absent at the roll call (North Tahoe Fire prints only those present).
    if dialect == "upon" and roll_call.get("attendance"):
        attendance = roll_call["attendance"]
        for block in blocks:
            for motion in block["motions"]:
                for vote in motion["votes"]:
                    known_members = {member_key(m["name"]): m for m in attendance}
                    if vote["vote"] == "absent" and match_member(vote["name"], known_members) is None:
                        attendance.append({"name": vote["name"], "title": "Director", "present": False,
                                           "remote": False, "satFor": None})

    # Actions: the printed result, or the Board's action in the motion's sentence.
    for block in blocks:
        for n, motion in enumerate(block["motions"]):
            text = motion["result"] or motion.get("_action")
            if text and block["kind"] == "item":
                block["actions"].append({"text": text, "records": records(motion["_text"] + " " + text),
                                         "page": motion.get("resultPage", motion["page"]), "motion": n})
            motion.pop("_text", None)
            motion.pop("_action", None)
            motion.pop("resultPage", None)

    blocks = sorted(blocks + narrative, key=lambda b: b["position"])
    for block in blocks:
        if block["kind"] == "region" and not block["text"]:
            _place_text(block, lines, block["position"] + 1)
    # Notes of members who left, arrived, or recused themselves, in the block where they are printed.
    spans = [(b["position"], b["_end"] or end, n) for n, b in enumerate(blocks) if b["_end"] is not None]
    for position in range(after, end):
        line = lines[position][1]
        for name, event in presence_notes(line):
            holder = [n for s, e, n in spans if s <= position < e and blocks[n]["kind"] != "region"]
            presence.append({"name": name, "event": event, "position": position,
                             "block": holder[-1] if holder else None, "quote": collapse(line)})
    for block in blocks:
        for key in ("_end", "_agenda", "_parent", "_own"):
            block.pop(key, None)
    return {"rollCall": roll_call, "presence": presence, "blocks": blocks, "notes": notes}


def parse(pages: list[dict], *, agenda: list[dict]) -> dict:
    return parse_with(pages, agenda, "lists")


def parse_upon(pages: list[dict], *, agenda: list[dict]) -> dict:
    return parse_with(pages, agenda, "upon")


FORMATS = {"ayes-noes-lists": VoteFormat(VERSION, parse),
           "upon-motion-ayes-noes": VoteFormat(UPON_VERSION, parse_upon)}
