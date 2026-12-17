"""Format ``stpud-slash-votes``: South Tahoe Public Utility District Board of Directors minutes.

The minutes open with a masthead and a ``ROLL CALL:`` line naming the whole board ("ROLL CALL: Board of Directors:
President Romsos, Directors Haven, Sheehan, Henderson and Exline"), then, when someone is absent, an ``Absent:`` line
("Absent: Director Haven"), then ``Staff:`` and ``Guests:`` lists, which are not read. A member listed absent may also
be printed in the ``ROLL CALL:`` line (August 6, 2026: the board's five names, then "Absent: Joel Henderson"); the
``Absent:`` line decides.

Items follow the agenda template: numbered sections ("4. ADOPTION OF CONSENT CALENDAR:", "6. ITEMS FOR BOARD
ACTION:", "12. BREAK AND ADJOURN TO CLOSED SESSION: 2:25 p.m.") with lettered items ("a. Cash Rounding Authorization
(Sara Nelson, Customer Service Supervisor) – Sara Nelson provided …"). A heading's number is given as printed
("6.a"); the stored agenda often numbers the same items differently (the consent items as 4.a-4.f while the minutes
print 5.a-5.c), so ``vote_check`` matches them by title when the numbers disagree.

Every motion is one slash-separated chain naming every member with their vote, then the motion's text:

    Moved Sheehan/Second Exline/Haven Yes/Romsos Yes/Henderson Recused/Sheehan Yes/Exline No to approve …

The chain wraps across lines anywhere, even between a name and its vote, so a motion's lines are joined before it is
read. No result is printed; ``vote_check`` infers the outcome from the votes. The motion's text ("to approve
Resolution No. 3351-26 …") is stored as the item's action.

The consent calendar's one motion sits under its heading, before its lettered items; each item prints what the
consent motion did ("Received and filed Payment of Claims …", "Approved November 5, 2026, Minutes."), stored as the
item's action. An item pulled from the consent calendar is printed in the list as "This item was moved to Item 6a" and
gets its own motion later; it is recorded as pulled (matched to the agenda by its title) and gets no block of its own.

Reading stops at the adjournment ("ADJOURNMENT: 3:46 p.m.", also numbered "5. ADJOURNMENT: 6:38 p.m."), at a second
roll call, or at a second masthead (draft minutes are read from the next meeting's agenda packet, where other packet
text or the next minutes may follow). The page header "REGULAR BOARD MEETING MINUTES: December 3, 2026 PAGE – 2" is
dropped. Any line that looks like part of a vote chain but cannot be read fails its block.
"""
from __future__ import annotations

import re

from . import NAME, NONE, PRESENCE, REMOTE, AgendaItems, VoteFormat, clean_name, collapse, match_member, member_key, \
    presence_notes, records, singular, split_names, strip_title

VERSION = "stpud-slash-votes-1"
MAX_TITLE_LINES = 3

# "REGULAR BOARD MEETING MINUTES: December 3, 2026      PAGE – 2" at the top of every page after the first.
PAGE_HEADER = re.compile(r"(?i)^\s*[A-Z][A-Z ]*MINUTES\s*:.*\bPAGE\s*[-–—]\s*\d+\s*$")
MASTHEAD = re.compile(r"^\s*MINUTES\s*$")
ROLL_CALL = re.compile(r"^\s*ROLL CALL\s*:\s*(?:Board of Directors\s*:\s*)?(?P<list>.*)$", re.I)
ABSENT = re.compile(r"^\s*Absent\s*:\s*(?P<list>.*)$", re.I)
ROLL_END = re.compile(r"^\s*(?:Staff|Guests?|Also present|Absent)\s*:|^\s*\d{1,2}\.\s", re.I)
END = re.compile(r"^\s*(?:\d{1,2}\.\s*)?ADJOURNMENT\s*:", re.I)
TOP = re.compile(r"^\s{0,8}(?P<number>\d{1,2})\.\s+(?P<rest>[A-Z].*)$")
SUB = re.compile(r"^\s*(?P<letter>[a-z])\.\s+(?P<rest>\S.*)$")
CONSENT = re.compile(r"(?i)^adoption\s+of\s+(?:the\s+)?consent\s+calendar\b")
PULLED = re.compile(r"(?i)\bthis\s+item\s+was\s+(?:moved|pulled)\b|\bpulled\s+from\s+(?:the\s+)?consent\b")
MOVED_LINE = re.compile(r"^\s*Moved\b")
# A vote chain's pieces anywhere in a line: "Haven Yes/", "Exline No/". Outside a motion that was read, a failure.
CHAIN_LIKE = re.compile(r"\b(?:Moved\s+[A-Z][\w'’-]*\s*/|Second(?:ed)?\s+[A-Z][\w'’-]*\s*/|"
                        r"[A-Z][\w'’-]+\s+(?:Yes|No|Absent|Abstain(?:ed)?|Recused?)\s*/)")
MOVED = re.compile(r"^Moved\s+(?:by\s+)?(?P<mover>[^/]+?)\s*/\s*Second(?:ed)?(?:\s+by)?\s+(?P<seconder>[^/]+?)\s*/\s*"
                   r"(?P<chain>.*)$", re.I)
_VOTE_WORDS = {"yes": "yes", "aye": "yes", "no": "no", "nay": "no", "abstain": "abstain", "abstained": "abstain",
               "abstention": "abstain", "absent": "absent", "recused": "recused", "recuse": "recused",
               "recusal": "recused"}
PAIR = re.compile(r"\s*(?P<name>[A-Z][\w'’.-]*(?:\s+[A-Z][\w'’.-]*){0,2})\s+(?P<vote>"
                  + "|".join(sorted(_VOTE_WORDS, key=len, reverse=True)) + r")\b\s*(?P<slash>/)?", re.I)
# The end of an item heading's title: a presenter in parentheses, a spaced dash before the narrative, or (on a
# section heading) a colon.
_DASH = re.compile(r"\s+[-–—]\s+(?=(?P<next>\S+))")


def _lines(pages: list[dict]) -> list[tuple[int, str]]:
    found = []
    for page in pages:
        for line in page["text"].splitlines():
            if PAGE_HEADER.match(line):
                continue
            found.append((page["page_number"], line.rstrip()))
    return found


def _title(text: str, *, section: bool) -> tuple[str, bool]:
    """``(title, ended)``: the heading's title, and whether its end was found on this text."""
    ends = []
    if (paren := text.find(" (")) >= 0:
        ends.append(paren)
    for m in _DASH.finditer(text):
        # A dash inside an upper-case title ("PROJECT – REBID") is part of it; one before narrative is not.
        if re.search(r"[a-z]", m["next"]) or m["next"].startswith("("):
            ends.append(m.start())
            break
    if section and (colon := re.search(r":(?:\s|$)", text)):
        ends.append(colon.start())
    if not ends:
        return collapse(text).rstrip(" :.-–"), False
    return collapse(text[:min(ends)]).rstrip(" :.-–"), True


def _heading_title(lines, start: int, end: int, first: str, *, section: bool) -> str:
    """The title of the heading at lines[start] (its text after the number given), wrapped over a few lines when no
    end was found. A heading that opens with a note about a member ("a. Director Henderson recused himself at 2:01
    p.m. … contract.") takes its title from the line after that sentence."""
    parts, i = [first], start + 1
    if PRESENCE.match(first):
        while not parts[-1].rstrip().endswith(".") and i < end and lines[i][1].strip():
            parts.append(lines[i][1].strip())
            i += 1
        while i < end and not lines[i][1].strip():
            i += 1
        if i < end and not MOVED_LINE.match(lines[i][1]) and not TOP.match(lines[i][1]) and not SUB.match(lines[i][1]):
            parts, i = [lines[i][1].strip()], i + 1
    title, ended = _title(" ".join(parts), section=section)
    while not ended and i < end and len(parts) < MAX_TITLE_LINES:
        text = lines[i][1].strip()
        if not text or MOVED_LINE.match(text) or text.startswith("(") or TOP.match(lines[i][1]) or SUB.match(text):
            break
        parts.append(text)
        title, ended = _title(" ".join(parts), section=section)
        i += 1
    return title


def _members(text: str, *, present: bool) -> tuple[list[dict], str | None]:
    members, title = [], None
    for part in split_names(text):
        remote = bool(REMOTE.search(part))
        found, rest = strip_title(collapse(REMOTE.sub("", part)))
        if found:
            title = found
        if not NAME.match(rest):
            return [], f"roll call name {part!r} not understood"
        members.append({"name": rest, "title": singular(found or title), "present": present, "remote": remote,
                        "satFor": None})
    if not members:
        return [], "roll call names no member"
    return members, None


def _roll_call(lines) -> tuple[dict, int]:
    start = next((i for i, (_, text) in enumerate(lines) if ROLL_CALL.match(text)), None)
    if start is None:
        return {"page": lines[0][0] if lines else 1, "text": "", "attendance": None, "error": "no ROLL CALL line"}, 0
    board, absent, current, quoted = [ROLL_CALL.match(lines[start][1])["list"]], [], None, [lines[start][1].strip()]
    current = board
    i = start + 1
    while i < len(lines):
        text = lines[i][1].strip()
        if not text:
            break
        if m := ABSENT.match(text):
            current = absent
            absent.append(m["list"])
        elif ROLL_END.match(text) or END.match(text):
            break
        else:
            current.append(text)
        quoted.append(text)
        i += 1
    roll = {"page": lines[start][0], "text": "\n".join(quoted), "attendance": None, "error": None}
    members, error = _members(collapse(" ".join(board)), present=True)
    if error:
        roll["error"] = error
        return roll, i
    absent_text = collapse(" ".join(absent))
    if absent_text and not NONE.match(absent_text.strip(" .")):
        away, error = _members(absent_text, present=False)
        if error:
            roll["error"] = error
            return roll, i
        keyed = {member_key(m["name"]): m for m in members}
        for member in away:
            key = match_member(member["name"], keyed)
            if key is None:
                members.append(member)
            elif keyed[key]["present"]:
                keyed[key]["present"] = False  # named in the board's list and again as absent: absent
            else:
                roll["error"] = "the roll call names an absent member twice"
                return roll, i
    keys = [member_key(m["name"]) for m in members]
    if len(keys) != len(set(keys)):
        roll["error"] = "roll call names a member twice"
        return roll, i
    roll["attendance"] = members
    return roll, i


def _block(kind: str, key: str, number, title, page: int, position: int) -> dict:
    return {"key": key, "kind": kind, "number": number, "title": title, "page": page, "position": position, "text": "",
            "motions": [], "actions": [], "pulled": [], "voteLike": False, "error": None}


def _motion(text: str, page: int, position: int) -> tuple[dict | None, str | None, str | None]:
    """``(motion, motion text, error)`` for one joined "Moved …/Second …/<Name> <Vote>/… to …" paragraph."""
    m = MOVED.match(text)
    if not m:
        return None, None, f"motion not understood: {text[:100]!r}"
    mover, seconder = clean_name(m["mover"]), clean_name(m["seconder"])
    for role, name in (("mover", mover), ("seconder", seconder)):
        if not NAME.match(name):
            return None, None, f"{role} {name!r} not understood"
    votes, rest, slash = [], m["chain"], True
    while slash:
        pair = PAIR.match(rest)
        if not pair:
            return None, None, f"vote chain not understood at {rest[:60]!r}"
        name = clean_name(pair["name"])
        if not NAME.match(name):
            return None, None, f"vote name {pair['name']!r} not understood"
        votes.append({"name": name, "vote": _VOTE_WORDS[pair["vote"].casefold()], "item": None})
        rest, slash = rest[pair.end():], bool(pair["slash"])
    if CHAIN_LIKE.search(rest):
        return None, None, f"vote text after the chain: {rest[:60]!r}"
    chain = text[:len(text) - len(rest)].strip()
    motion = {"mover": mover, "seconder": seconder, "votes": votes, "tally": None, "result": None, "page": page,
              "position": position, "quote": chain}
    return motion, _sentences(rest.strip()), None


def _sentences(text: str) -> str:
    """The motion's text without a dangling unfinished sentence after it ("… principal amount. There will be a")."""
    if text and not re.search(r"[.)\]]$", text) and (cut := text.rfind(". ")) > 0:
        return text[:cut + 1]
    return text


def _read_block(block: dict, lines, start: int, end: int, *, consent_item: bool) -> None:
    """Motions and actions in lines[start:end] (the lines after the heading) of one consent or item block."""
    block["text"] = "\n".join(text for _, text in lines[block["position"]:end]).strip("\n")

    def fail(reason: str) -> None:
        block["error"] = block["error"] or reason

    i = start
    narrative = []
    while i < end:
        page, text = lines[i]
        if MOVED_LINE.match(text):
            block["voteLike"] = True
            parts, j = [text.strip()], i + 1
            while j < end:
                if not lines[j][1].strip():
                    # A blank line ends the motion, unless the motion runs on over a page break.
                    k = j
                    while k < end and not lines[k][1].strip():
                        k += 1
                    if k < end and lines[k][0] != lines[j - 1][0]:
                        j = k
                        continue
                    break
                if MOVED_LINE.match(lines[j][1]) or PRESENCE.match(lines[j][1].strip()):
                    break
                parts.append(lines[j][1].strip())
                j += 1
            motion, action, error = _motion(collapse(" ".join(parts)), page, i)
            if error:
                fail(error)
            else:
                block["motions"].append(motion)
                if action:
                    block["actions"].append({"text": action, "records": records(action), "page": page,
                                             "motion": len(block["motions"]) - 1})
            i = j
            continue
        if CHAIN_LIKE.search(text):
            block["voteLike"] = True
            fail(f"vote text outside a motion: {text.strip()[:80]!r}")
        elif text.strip():
            narrative.append((page, text.strip()))
        i += 1
    if consent_item and not block["motions"] and narrative:
        # What the consent motion did for this item: the text after its title and presenter.
        lines_after = [t for _, t in narrative]
        k = 0
        while k < len(lines_after) and _title_line(lines_after[k]):
            k += 1
        if k < len(lines_after) and lines_after[k].startswith("("):
            while k < len(lines_after) and ")" not in lines_after[k]:
                k += 1
            k += 1
        action = collapse(" ".join(lines_after[k:]))
        if action:
            block["actions"].append({"text": action, "records": records(action), "page": narrative[min(k, len(
                narrative) - 1)][0], "motion": None})


def _title_line(text: str) -> bool:
    """A continued upper-case consent item title ("NO. 3 PUMP UPGRADE"), not its presenter or its action."""
    return not text.startswith("(") and not re.search(r"[a-z]", re.sub(r"\([^)]*\)?", "", text))


def parse(pages: list[dict], *, agenda: list[dict]) -> dict:
    lines = _lines(pages)
    roll_call, after = _roll_call(lines)
    known = AgendaItems(agenda)
    stop = len(lines)
    for i in range(after, len(lines)):
        text = lines[i][1]
        if END.match(text) or ROLL_CALL.match(text) or MASTHEAD.match(text):
            stop = i
            break
    blocks: list[dict] = []
    bounds: list[list] = []  # [block, first line after its heading, end line, consent item]
    notes: list[str] = []
    top, in_consent = 0, False
    consent_block = None
    preamble_end = stop
    i = after
    while i < stop:
        page, text = lines[i]
        m = TOP.match(text)
        # Section numbers only increase (a special meeting may skip some: "3." then "6."). A real heading missed would
        # put its motion under the item before, so any later number starts a section; a stray one starts a block
        # whose title agrees with no agenda item, and its votes become an exception.
        if m and int(m["number"]) > top:
            if not blocks:
                preamble_end = i
            top = int(m["number"])
            title = _heading_title(lines, i, stop, m["rest"].strip(), section=True)
            in_consent = bool(CONSENT.match(title))
            if in_consent:
                block = _block("consent", "consent", None, title, page, i)
                if consent_block is not None:
                    block["key"] = f"consent:{top}"
                    block["error"] = "a second consent calendar heading"
                consent_block = consent_block or block
            else:
                block = _block("item", f"item:{top}", str(top), title, page, i)
            blocks.append(block)
            bounds.append([block, i + 1, None, False])
            i += 1
            continue
        s = SUB.match(text)
        if s and top:
            # Every lettered line starts an item, even one whose letter repeats (closed session lists restart at "a."
            # on September 3, 2026), so a motion is never read under the item printed before it.
            number = f"{top}.{s['letter']}"
            title = _heading_title(lines, i, stop, s["rest"].strip(), section=False)
            heading = collapse(" ".join(t for _, t in lines[i:i + MAX_TITLE_LINES]))
            if in_consent and consent_block is not None and PULLED.search(heading):
                found, _ = known.match(number, title)
                if found is None:
                    consent_block["error"] = consent_block["error"] or (
                        f"pulled consent item {number} ({title[:60]!r}) matches no single agenda item")
                elif found not in consent_block["pulled"]:
                    consent_block["pulled"].append(found)
                # The pulled item has no block of its own here: its own motion comes under the later heading.
                block = _block("region", f"region:pulled {number}", None, title, page, i)
                blocks.append(block)
                bounds.append([block, i + 1, None, False])
                i += 1
                continue
            block = _block("item", f"item:{number}", number, title, page, i)
            blocks.append(block)
            bounds.append([block, i + 1, None, in_consent])
            i += 1
            continue
        i += 1
    for n, entry in enumerate(bounds):
        entry[2] = bounds[n + 1][0]["position"] if n + 1 < len(bounds) else stop
    for block, start, end, consent_item in bounds:
        if block["kind"] == "region":
            block["text"] = "\n".join(text for _, text in lines[block["position"]:end]).strip("\n")
            if any(CHAIN_LIKE.search(t) or MOVED_LINE.match(t) for _, t in lines[start:end]):
                block["voteLike"] = True
                block["error"] = "vote text under a consent item that was moved"
            continue
        _read_block(block, lines, start, end, consent_item=consent_item)
    # Text between the roll call and the first heading holds no votes; a vote there is an exception, never dropped.
    preamble = lines[after:preamble_end if blocks else stop]
    if any(CHAIN_LIKE.search(t) or MOVED_LINE.match(t) for _, t in preamble):
        region = _block("region", "region:before the first item", None, "before the first item",
                        preamble[0][0], after)
        region["text"] = "\n".join(t for _, t in preamble).strip("\n")
        region["voteLike"] = True
        region["error"] = "vote text before the first agenda item"
        blocks.insert(0, region)
    seen: dict[str, int] = {}
    for block in blocks:
        key = block["key"]
        seen[key] = seen.get(key, 0) + 1
        if seen[key] > 1:  # keys are unique within a parse; the same heading twice cannot say whose motion is whose
            block["key"] = f"{key}#{seen[key]}"
            if block["motions"] or block["voteLike"]:
                block["error"] = block["error"] or f"{key} is printed more than once"
    presence = []
    for index, block in enumerate(blocks):
        for offset, line in enumerate(block["text"].splitlines()):
            for name, event in presence_notes(line):
                presence.append({"name": name, "event": event, "position": block["position"] + offset,
                                 "block": None if block["kind"] == "region" else index, "quote": collapse(line)})
    if stop == len(lines) and lines:
        notes.append("no adjournment line was found; read to the end of the pages given")
    return {"rollCall": roll_call, "presence": presence, "blocks": blocks, "notes": notes}


FORMATS = {"stpud-slash-votes": VoteFormat(VERSION, parse)}
