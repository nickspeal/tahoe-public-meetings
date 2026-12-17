"""Format ``ivgid-yeas-nays``: the Incline Village General Improvement District Board of Trustees' minutes.

The minutes follow the agenda's lettered sections ("E. APPROVAL OF AGENDA", "H. CONSENT CALENDAR - (For possible
Action)") and numbered items, each heading printing the item's agenda number and "(For Possible Action)" or "(Not for
possible Action)" before its title: ``G.1 (For Possible Action) Review and Approve Business Impact Statements …``.
An item heard out of order keeps its agenda number in the heading, and a line below gives its new place, "Item I.1.
(Formerly consent item H.3.)" or "Item H.2 (Previously H.1.)"; only the heading's number is read. A sub-item of a
public hearing ("G.2.A (For Possible Action) Adopt Resolution No. 1930 …") is part of its item.

The roll call is item "B. ROLL CALL OF TRUSTEES", in sentences with full names: "Trustees Mick Homan, Michelle Jezycki,
Dave Noble, Ray Tulloch, and Board Chair Michaela Tonking were present at roll call." It may say who was absent ("Chair
Michaela Tonking was out of town and was not recorded as present"), who arrived late and before which item ("Trustee
Ray Tulloch was in transit at roll call and joined the meeting at 4:40 (before Item D. Approval of the Agenda)"), and
who attended remotely. Any other sentence fails the roll call. "C. ROLL CALL OF TRUSTEE CANDIDATES" is not read.

A motion is a block::

    MOTION: to Approve a Professional Service Agreement …
    Moved By Trustee Noble, Seconded by Trustee Homan
    YEAS: Trustee Chair Tonking, Trustee Jezycki, Trustee Noble,         4
    Trustee Homan
    NAYS: Trustee Tulloch                                                1
                                                              MOTION PASSED

with ``ABSTAIN:`` when used. The consent motion prints "Action: Approve, Motion by Trustee Noble, Seconded by Trustee
Homan." in place of "Moved By", and names the items it covers ("Approve Consent Calendar Items H.1.; H.2.; and H.4.");
the consent items it leaves out were pulled. Each consent item then prints "Action: Approved". The counts in the right
column drift off their lines when the YEAS list wraps ("… Trustee 5" / "Homan, Trustee Tulloch 0" / "NAYS: None"), so
they are read as a sequence, one per label in order, and must equal the names listed; a label may print no count.

Every page carries a running header ("IVGID Board of Trustees -16- Meeting Minutes September 9, 2026") and a district
footer, dropped before reading. The minutes end at "ADJOURNMENT": the pages after the one that records it are written
public comment appended for the record, never read. Minutes with no ADJOURNMENT heading are not read at all.
"""
from __future__ import annotations

import re
from collections import Counter

from ..staff_reports import norm_number
from . import NAME, AgendaItems, VoteFormat, clean_name, collapse, match_member, member_key, parse_roll_call, presence_notes
from . import read_lists, records

VERSION = "ivgid-yeas-nays-1"
MAX_TITLE_LINES = 12
MAX_MOTION_LINES = 20

HEADER = re.compile(r"^\s*IVGID Board of Trustees\s+-\s*\d+\s*-\s+Meeting Minutes\b.*$")
FOOTER = re.compile(r"^\s*(?:Incline Village General Improvement District(?:\s+is a fiscally responsible\b.*)?"
                    r"|oriented recreation programs and facilities\b.*|893 Southwood Boulevard\b.*"
                    r"|www\.yourtahoeplace\.com)\s*$")
# "H.        CONSENT CALENDAR - (For possible Action)", "B.  ROLL CALL OF TRUSTEES*"
SECTION = re.compile(r"^\s*(?P<number>[A-Z])\.\s+(?P<title>[A-Z][A-Z'’&/,]+(?![a-z])(?:[ -]+[A-Z][A-Z'’&/,]*(?![a-z]))*)\*?"
                     r"(?P<rest>.*)$")
# "G.1       (For Possible Action) Review and Approve …", "G.2.A (For Possible Action) Adopt …"
ITEM = re.compile(r"^\s*(?P<number>[A-Z]\.\d{1,2}(?:\.[A-Z])?)\.?\s*\((?i:(?:not\s+)?for\s+possible\s+action)\)\s*"
                  r"[-–]?\s*(?P<title>.*)$")
# A line that starts like an item heading but is not one ("H.3. would be renumbered as Item I.1."); a motion after it
# might belong to an item the parser did not see, so it is checked.
LOOSE_ITEM = re.compile(r"^\s*(?P<number>[A-Z]\.\d{1,2}(?:\.[A-Z])?)\.?\s+\S")
ADJOURNMENT = re.compile(r"^ADJOURNMENT\b")
ROLL_CALL = re.compile(r"^ROLL CALL OF TRUSTEES$")
CONSENT = re.compile(r"\bCONSENT\b")
MOTION = re.compile(r"^\s*MOTION\s*:\s*(?P<text>.*)$")
MOVED = re.compile(r"^\s*Moved\s+By\s+(?P<mover>[^,]+?),\s*Seconded\s+by\s+(?P<seconder>[^,]+?)\.?\s*$", re.I)
CONSENT_MOVED = re.compile(r"^\s*Action\s*:\s*(?P<what>[^,]+?),\s*Motion\s+by\s+(?P<mover>[^,]+?),\s*Seconded\s+by\s+"
                           r"(?P<seconder>[^,]+?)\.?\s*$", re.I)
RESULT = re.compile(r"^\s*(?P<result>MOTION\s+(?:PASSED|FAILED|CARRIED|DENIED))\s*$", re.I)
ACTION = re.compile(r"^\s*(?:[-–]\s*)?Action\s*:\s*(?P<text>.*)$")
INLINE_ACTION = re.compile(r"\s*(?:[-–]\s*)?\bAction\s*:\s*(?P<text>[^:]*)$")
LABELS = {"yeas": "yes", "yea": "yes", "nays": "no", "nay": "no", "abstain": "abstain", "abstained": "abstain",
          "abstentions": "abstain", "absent": "absent", "recused": "recused"}
LABEL_LINE = re.compile(r"^\s*(?:" + "|".join(sorted(LABELS, key=len, reverse=True)) + r")\s*:", re.I)
COUNT = re.compile(r"\s+(?P<count>\d{1,2})\s*$")
BARE_COUNT = re.compile(r"^\s*(?P<count>\d{1,2})\s*$")
# Vote text that outside a motion block is an exception, never passed over.
STRICT = re.compile(r"(?i)^\s*(?:MOTION\s*:|MOTION\s+(?:PASSED|FAILED|CARRIED|DENIED)\b|Moved\s+By\b|(?:yeas|nays|abstain)"
                    r"\s*:)|\bMotion\s+by\s+Trustee\b|\bSeconded\s+by\b")
# Words in a standalone action that report a vote the parser does not read.
SOFT = re.compile(r"(?i)\bunanimous(?:ly)?\b|\bcarried\b|\bmotion failed\b|\b\d\s*[-–]\s*\d\b|\bvote of \d")
ITEM_NUMBER = re.compile(r"\b[A-Z]\.\d{1,2}\b")
PULLED_WORDS = re.compile(r"(?i)\bpulled\b|\bmoved\s+(?:it\s+)?to\s+General\s+Business\b|\bremoved\s+from\b")

# Roll-call sentences.
_SENTENCE = re.compile(r"(?<=[a-z][a-z)]\.)\s+(?=[A-Z])|;\s*")
_AT_ROLL_CALL = r"(?:\s+(?:at|during)\s+(?:the\s+)?roll\s+call)?"
R_PRESENT = re.compile(r"^(?P<list>.+?),?\s+(?:was|were)\s+present" + _AT_ROLL_CALL + r"$")
R_ABSENT = re.compile(r"^(?P<list>.+?)\s+(?:was|were)\s+(?:absent|excused|(?:[a-z ]+?\s+and\s+(?:was|were)\s+)?not\s+"
                      r"(?:recorded\s+as\s+)?present)" + _AT_ROLL_CALL + r"$")
R_LATE = re.compile(r"^(?P<who>.+?)\s+was\s+[a-z ]+?\s+at\s+roll\s+call\s+and\s+(?:joined|arrived\s+at)\s+the\s+meeting"
                    r"\s+at\s+\d{1,2}:\d{2}\s*(?:[ap]\.?m\.?)?\s*\(before\s+Item\s+(?P<item>[A-Z](?:\.\d{1,2})?)\.?\s+"
                    r"[^()]*\)$", re.I)
R_REMOTE = re.compile(r"^(?P<list>.+?)\s+attended\s+(?:remotely|by\s+(?:phone|telephone|Zoom)|via\s+\w+)$")
R_IN_ROOM = re.compile(r"^(?P<list>.+?)\s+(?:was|were)\s+in\s+the\s+Boardroom$")
R_PRESIDED = re.compile(r"^(?P<list>[A-Z][\w ]+?)\s+presided$")


def _lines(pages: list[dict]) -> tuple[list[tuple[int, str]], bool]:
    """``([(page, line)], found_adjournment)``: running headers and footers dropped, ending with the page that records
    the ADJOURNMENT heading."""
    found, adjourned = [], None
    for page in pages:
        if adjourned is not None and page["page_number"] != adjourned:
            break
        for line in page["text"].splitlines():
            if HEADER.match(line) or FOOTER.match(line):
                continue
            if (m := SECTION.match(line)) and ADJOURNMENT.match(m["title"]):
                adjourned = page["page_number"]
            found.append((page["page_number"], line.rstrip()))
    return found, adjourned is not None


def _names(text: str) -> list[str] | None:
    """Names of a roll-call list ("Trustee Noble, Trustee Tulloch and Chair Tonking"), or None if one is not a name."""
    names = [clean_name(part) for part in re.split(r",\s*(?:and\s+)?|\s+and\s+", text) if part.strip(" ,.")]
    return names if names and all(NAME.match(n) for n in names) else None


def _roll_call(text: str) -> tuple[list[dict] | None, dict | None, str | None]:
    """``(attendance, late arrival, error)``: the late arrival is ``{"name", "item", "quote"}``."""
    members: list[dict] = []
    late = None
    remote: list[str] = []
    checks: list[str] = []
    for sentence in _SENTENCE.split(text):
        sentence = sentence.strip().rstrip(".").strip()
        if not sentence:
            continue
        if m := R_LATE.match(sentence):
            if late:
                return None, None, "roll call notes two late arrivals"
            found, error = parse_roll_call(f"{m['who']} was absent.")
            if error or len(found) != 1:
                return None, None, error or f"late arrival not understood: {sentence[:120]!r}"
            members += found
            late = {"name": found[0]["name"], "item": m["item"], "quote": sentence}
            continue
        if m := R_PRESENT.match(sentence):
            found, error = parse_roll_call(f"{m['list'].rstrip(',')} were present.")
        elif m := R_ABSENT.match(sentence):
            found, error = parse_roll_call(f"{m['list']} were absent.")
        elif (m := R_REMOTE.match(sentence)) or (m := R_IN_ROOM.match(sentence)) or (m := R_PRESIDED.match(sentence)):
            names = _names(m["list"])
            if names is None:
                return None, None, f"roll call sentence not understood: {sentence[:120]!r}"
            (remote if m.re is R_REMOTE else checks).extend(names)
            continue
        else:
            return None, None, f"roll call sentence not understood: {sentence[:120]!r}"
        if error:
            return None, None, error
        members += found
    if not members:
        return None, None, "roll call names no member"
    keys = [member_key(m["name"]) for m in members]
    if len(keys) != len(set(keys)):
        return None, None, "roll call names a member twice"
    by_key = dict(zip(keys, members))
    for n, name in enumerate(remote + checks):
        key = match_member(name, by_key)
        if key is None or not by_key[key]["present"]:
            return None, None, f"{name!r} is not a member present at roll call"
        if n < len(remote):
            by_key[key]["remote"] = True
    return members, late, None


def _block(kind: str, key: str, number, title, page: int, position: int) -> dict:
    return {"key": key, "kind": kind, "number": number, "title": title, "page": page, "position": position, "text": "",
            "motions": [], "actions": [], "pulled": [], "voteLike": False, "error": None}


def _heading_paragraph(lines, start: int, end: int, first: str) -> tuple[str, str | None, int]:
    """``(title, inline action, index after)`` of an item heading: its wrapped lines up to a blank line, an "Item …"
    line, a motion, or another heading; the requesting staff member and an inline "– Action: Approved" cut off."""
    parts, i = [first], start + 1
    while i < end and len(parts) < MAX_TITLE_LINES:
        text = lines[i][1]
        if (not text.strip() or re.match(r"^\s*Item\s", text) or MOTION.match(text) or ITEM.match(text)
                or SECTION.match(text) or STRICT.search(text) or ACTION.match(text)):
            break
        parts.append(text.strip())
        i += 1
    paragraph = collapse(" ".join(parts))
    action = None
    if m := INLINE_ACTION.search(paragraph):
        action, paragraph = collapse(m["text"]).strip(" ."), paragraph[:m.start()]
    title = re.split(r"\(\s*Requesting Staff Member", paragraph, maxsplit=1)[0]
    return collapse(title).strip(" -–"), action or None, i


def _vote_lists(lines, start: int, end: int):
    """The YEAS/NAYS/ABSTAIN lists from ``lines[start]``, with the right-column counts read as a sequence.
    ``(votes, tally, quote, error, index after)``."""
    cleaned: list[str] = []
    counts: list[int] = []
    i = start
    while i < end:
        text = lines[i][1]
        if not text.strip():
            j = i + 1
            while j < end and not lines[j][1].strip():
                j += 1
            if j < end and (LABEL_LINE.match(lines[j][1]) or BARE_COUNT.match(lines[j][1])):
                i = j
                continue
            break
        if RESULT.match(text) or MOTION.match(text) or MOVED.match(text) or CONSENT_MOVED.match(text) \
                or ITEM.match(text) or SECTION.match(text) or ACTION.match(text):
            break
        if m := BARE_COUNT.match(text):
            counts.append(int(m["count"]))
        else:
            if m := COUNT.search(text):
                counts.append(int(m["count"]))
                text = text[:m.start()]
            cleaned.append(text.strip())
        i += 1
    lists = read_lists(cleaned, 0, labels=LABELS)
    if lists.error:
        return [], None, lists.quote, lists.error, i
    if lists.end != len(cleaned):
        return [], None, lists.quote, f"vote list line not understood: {cleaned[lists.end][:80]!r}", i
    order = [LABELS[line.split(":", 1)[0].strip().casefold()] for line in lists.quote.splitlines()]
    if len(order) != len(set(order)):
        return [], None, lists.quote, "a vote label is printed twice", i
    if "yes" not in order:
        return [], None, lists.quote, "a motion with no YEAS list", i
    if len(counts) > len(order):
        return [], None, lists.quote, f"{len(counts)} counts printed for {len(order)} vote lists", i
    for vote, count in zip(order, counts):
        if count != len(lists.lists[vote]):
            return [], None, lists.quote, f"the printed count {count} does not match the {vote} names", i
    tally = None
    if counts and len(counts) == len(order) and set(order) <= {"yes", "no", "abstain"}:
        tally = {v: len(lists.lists.get(v, [])) for v in ("yes", "no", "abstain")}
    return lists.votes, tally, lists.quote, None, i


def _read_block(block: dict, lines, start: int, end: int, agenda: AgendaItems, consent_items: list[str],
                notes: list[str]) -> None:
    block["text"] = "\n".join(text for _, text in lines[block["position"]:end]).strip("\n")
    suspect = None  # a line that looks like a later item's heading
    standalone = 0

    def fail(reason: str) -> None:
        block["error"] = block["error"] or reason

    i = start
    while i < end:
        page, text = lines[i]
        stripped = text.strip()
        if not stripped:
            i += 1
            continue
        if m := MOTION.match(text):
            block["voteLike"] = True
            if suspect:
                fail(f"line {suspect!r} looks like an item heading the parser did not read, and a motion follows it")
            parts, j = [m["text"].strip()], i + 1
            mover = seconder = mover_line = None
            while j < end and j < i + MAX_MOTION_LINES:
                line = lines[j][1]
                if (mm := MOVED.match(line)) or (mm := CONSENT_MOVED.match(line)):
                    mover, seconder = clean_name(mm["mover"]), clean_name(mm["seconder"])
                    mover_line = collapse(line)
                    j += 1
                    break
                if LABEL_LINE.match(line) or MOTION.match(line) or RESULT.match(line) or ITEM.match(line) \
                        or SECTION.match(line) or STRICT.search(line):
                    break
                if line.strip():
                    parts.append(line.strip())
                j += 1
            statement = collapse(" ".join(parts))
            if mover is None:
                fail(f"motion with no 'Moved By' line: {statement[:80]!r}")
                i = j
                continue
            while j < end and not lines[j][1].strip():
                j += 1
            if j >= end or not LABEL_LINE.match(lines[j][1]):
                fail(f"motion with no YEAS list: {statement[:80]!r}")
                i = j
                continue
            votes, tally, quote, error, j = _vote_lists(lines, j, end)
            if error:
                fail(error)
                i = j
                continue
            k = j
            while k < end and not lines[k][1].strip():
                k += 1
            result = None
            if k < end and (r := RESULT.match(lines[k][1])):
                result, j = collapse(r["result"]).upper(), k + 1
            motion = {"mover": mover, "seconder": seconder, "votes": votes, "tally": tally, "result": result,
                      "page": page, "position": i,
                      "quote": "\n".join(x for x in (f"MOTION: {statement}", mover_line, quote, result) if x)}
            block["motions"].append(motion)
            block["actions"].append({"text": statement, "records": records(statement), "page": page,
                                     "motion": len(block["motions"]) - 1})
            if block["kind"] == "consent":
                listed = [norm_number(n) for n in ITEM_NUMBER.findall(statement)]
                if listed:
                    if stray := [n for n in listed if n not in consent_items]:
                        fail(f"the consent motion names item {stray[0]}, which is not a consent item")
                    block["pulled"] = [n for n in consent_items if n not in listed]
                elif PULLED_WORDS.search("\n".join(t for _, t in lines[block["position"]:i])):
                    fail("an item was pulled from the consent calendar but the motion does not name the items it covers")
            i = j
            continue
        if STRICT.search(text):
            block["voteLike"] = True
            fail(f"vote text outside a motion block: {stripped[:80]!r}")
            i += 1
            continue
        if m := ACTION.match(text):
            action_text = collapse(m["text"]).strip(" .")
            if SOFT.search(action_text):
                block["voteLike"] = True
                fail(f"action reports a vote the parser does not read: {action_text[:80]!r}")
            elif block["kind"] == "item":
                standalone += 1
                if standalone > 1 or any(a["motion"] is None for a in block["actions"]):
                    notes.append(f"{block['key']}: a second action without a vote was left out: {action_text[:80]!r}")
                else:
                    block["actions"].append({"text": action_text, "records": records(action_text), "page": page,
                                             "motion": None})
            i += 1
            continue
        if (m := LOOSE_ITEM.match(text)) and norm_number(m["number"]) in agenda.items \
                and norm_number(m["number"]) != norm_number(block["number"] or ""):
            suspect = stripped[:60]
        i += 1


def parse(pages: list[dict], *, agenda: list[dict]) -> dict:
    lines, adjourned = _lines(pages)
    items = AgendaItems(agenda)
    consent_items = [norm_number(a["number"]) for a in agenda
                     if a.get("number") and re.search(r"(?i)\bconsent\b", a.get("section") or "")]
    first_page = pages[0]["page_number"] if pages else 1
    roll_call = {"page": first_page, "text": "", "attendance": None, "error": None}
    if not adjourned:
        roll_call["error"] = "no ADJOURNMENT heading: where the minutes end is not known"
        return {"rollCall": roll_call, "presence": [], "blocks": [], "notes": []}

    blocks: list[dict] = []
    bounds: list[list] = []  # [block, first line after its heading, end]
    notes: list[str] = []
    roll_start = None
    i = 0
    while i < len(lines):
        page, text = lines[i]
        if m := ITEM.match(text):
            number = norm_number(m["number"])
            parent = number.rsplit(".", 1)[0] if number.count(".") == 2 else None
            if parent and blocks and blocks[-1]["kind"] == "item" and norm_number(blocks[-1]["number"]) == parent:
                notes.append(f"item:{parent}: sub-item {number} read as part of item {parent}")
                i += 1
                continue
            title, action, after = _heading_paragraph(lines, i, len(lines), m["title"].strip())
            block = _block("item", f"item:{number}", m["number"].rstrip("."), title, page, i)
            if action:
                block["actions"].append({"text": action, "records": records(action), "page": page, "motion": None})
            blocks.append(block)
            bounds.append([block, after, None])
            i = after
            continue
        if m := SECTION.match(text):
            title = collapse(m["title"])
            heading = collapse(f"{m['number']}. {title}{m['rest']}")
            if ROLL_CALL.match(title) and roll_start is None:
                roll_start = i
            if CONSENT.search(title):
                block = _block("consent", "consent", None, heading, page, i)
            elif m["number"] in items.items and items.match(m["number"], title)[0] == m["number"]:
                block = _block("item", f"item:{m['number']}", m["number"], title, page, i)
            else:
                block = _block("region", f"region:{heading[:60]}", None, heading, page, i)
            blocks.append(block)
            bounds.append([block, i + 1, None])
        i += 1
    for n, entry in enumerate(bounds):
        entry[2] = bounds[n + 1][0]["position"] if n + 1 < len(bounds) else len(lines)

    for block, start, end in bounds:
        if block["kind"] == "region":
            block["text"] = "\n".join(text for _, text in lines[block["position"]:end]).strip("\n")
            for _, text in lines[start:end]:
                if STRICT.search(text):
                    block["voteLike"] = True
                    block["error"] = f"vote text outside a numbered agenda item: {text.strip()[:80]!r}"
                    break
        else:
            _read_block(block, lines, start, end, items, consent_items, notes)
    keys = Counter(b["key"] for b in blocks)
    for key, n in keys.items():
        if n > 1 and not key.startswith("region:"):
            for block in blocks:
                if block["key"] == key:
                    block["error"] = block["error"] or f"{key} is printed more than once"

    presence = []
    if roll_start is None:
        roll_call["error"] = "no ROLL CALL OF TRUSTEES heading"
    else:
        index = next(n for n, b in enumerate(blocks) if b["position"] == roll_start)
        end = bounds[index][2]
        text = collapse(" ".join(t.strip() for _, t in lines[roll_start + 1:end] if t.strip()))
        attendance, late, error = _roll_call(text)
        roll_call = {"page": lines[roll_start][0], "text": text, "attendance": attendance, "error": error}
        if late:
            # Placed at the heading of the item the roll call says the member arrived before.
            target = next((n for n, b in enumerate(blocks) if b["kind"] == "item"
                           and norm_number(b["number"] or "") == norm_number(late["item"])), None)
            if target is None:
                roll_call.update(attendance=None, error=f"late arrival before item {late['item']}, which the minutes "
                                                        "do not print")
            else:
                presence.append({"name": late["name"], "event": "arrived", "position": blocks[target]["position"],
                                 "block": target, "quote": late["quote"]})
    for index, block in enumerate(blocks):
        if block["position"] == roll_start:
            continue
        for offset, line in enumerate(block["text"].splitlines()):
            for name, event in presence_notes(line):
                presence.append({"name": name, "event": event, "position": block["position"] + offset,
                                 "block": None if block["kind"] == "region" else index, "quote": collapse(line)})
    _absent_votes(blocks, roll_call["attendance"], presence)
    return {"rollCall": roll_call, "presence": presence, "blocks": blocks, "notes": notes}


def _absent_votes(blocks: list[dict], attendance: list[dict] | None, presence: list[dict]) -> None:
    """The minutes never print an ABSENT list: a member the roll call records as absent, and who has not arrived by
    the motion (a late arrival the roll call places before an item), is added to each motion as absent. Nothing is
    added when the minutes note any other arrival or departure; ``vote_check`` then judges the motion as printed."""
    if not attendance or any(event["event"] != "arrived" or event["block"] is None for event in presence) \
            or len(presence) > 1:
        return
    absent = {member_key(m["name"]): m for m in attendance if not m["present"]}
    if not absent:
        return
    for block in blocks:
        for motion in block["motions"]:
            away = dict(absent)
            for event in presence:
                if event["position"] < motion["position"]:
                    away.pop(member_key(event["name"]), None)
            named = {match_member(v["name"], absent) for v in motion["votes"]}
            motion["votes"] += [{"name": m["name"], "vote": "absent", "item": None}
                                for key, m in away.items() if key not in named]


FORMATS = {"ivgid-yeas-nays": VoteFormat(VERSION, parse)}
