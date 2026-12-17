"""Minutes formats that record votes, one module per publishing format (see README.md; IDEA-021).

Every module in this package exposes ``FORMATS = {"format-name": VoteFormat(version, parse)}``; the name describes the
document's layout, not an agency. The modules are discovered and merged into ``REGISTRY`` here; two modules registering
the same name is an error. An agency picks a format in ``packages/domain/agencies.json``::

    "votes": {"format": "slt-action-minutes"}

A format is one deterministic callable (no model, no network, no database):

``parse(pages, *, agenda) -> dict`` reads a whole minutes document. ``pages`` are ``[{"page_number", "text"}]`` as
``staff_reports.read_pdf`` extracts them; ``agenda`` is the meeting's stored items (``[{"id", "number", "title",
"full_title", "section", "order"}]``), used to tell an item heading from a numbered list of speakers. The result is a
``Parsed`` dict (below) of blocks: the roll call, the consent agenda, and each numbered item, each with the motions,
votes, and actions the parser read from it, or the reason it could not. The parser never decides whether a vote is
right; ``tahoe_ingest.vote_check`` validates every motion against the roll call and the agenda, however it was read.

``version`` names the parser's behaviour. A new version re-reads stored minutes that left exceptions, from their stored
text, without downloading them again (``tahoe_ingest.votes``).

The helpers below are shared by formats: names and titles of members, the roll call's sentences, notes of members who
leave, arrive, or recuse themselves, vote lines and labelled name lists (``read_lists``), matching a printed name to a
roll-call member (``match_member``), matching an item heading to the agenda (``AgendaItems``), and the record numbers
an action prints.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import pkgutil
import re
import unicodedata
from collections.abc import Callable
from functools import lru_cache
from typing import NamedTuple

from ..staff_reports import norm_number, title_overlap

COMMON_KEYS = frozenset({"format", "note", "names"})
VOTES = ("yes", "no", "abstain", "recused", "absent")


class VoteFormat(NamedTuple):
    version: str
    parse: Callable


class BoundFormat(NamedTuple):
    agency_id: str
    format: str
    version: str
    config: dict
    parse: Callable


# ---- what a parse returns ----------------------------------------------------------------------------------------
#
# Parsed = {
#   "rollCall": {"page", "text", "attendance": [Member] or None, "error": str or None},
#   "presence": [{"name", "event": "left" | "arrived" | "recused", "position", "block": index or None, "quote"}],
#   "blocks": [Block],
#   "notes": [str],            # things the parser passed over that are not votes (a second action under one item)
# }
# Member = {"name", "title", "present": bool, "remote": bool, "satFor": str or None}
# Block = {"key": "consent" | "item:<n>" | "title:<heading>" | "region:<heading>", "kind": "consent" | "item" | "region",
#          "number", "title", "page", "position", "text", "motions": [Motion], "actions": [Action], "pulled": [numbers],
#          "voteLike": bool, "error": str or None}
#   An item block's "number" is the number as printed, or None when the heading prints none; vote_check matches it to an
#   agenda item by number and title, or by title alone (AgendaItems.match). Its key must be unique within the parse.
# Motion = {"mover", "seconder", "votes": [{"name", "vote", "item": number or None}], "tally": None or
#           {"unanimous": True} or {"yes", "no", "abstain"}, "result": str or None, "page", "position", "quote"}
# Action = {"text", "records": [{"kind", "number"}], "page", "motion": index into the block's motions or None}


# ---- names ------------------------------------------------------------------------------------------------------

# Titles a roll call prints before members' names, longest first; plurals apply to the names that follow.
TITLES = ("Mayor Pro Tem", "Mayor Pro Tempore", "Vice Mayor", "Deputy Mayor", "Mayor", "Vice Chairperson", "Vice Chair",
          "Vice-Chair", "Co-Chair", "Board Chair", "Chairperson", "Chairwoman", "Chairman", "Chair",
          "Board Vice President", "Board President", "Vice President", "President", "Secretary",
          "Treasurer", "Councilmembers", "Councilmember", "Council Members", "Council Member", "Councilors", "Councilor",
          "Commissioners", "Commissioner", "Board Members", "Board Member", "Boardmembers", "Boardmember", "Directors",
          "Director", "Trustees", "Trustee", "Supervisors", "Supervisor", "Members", "Member", "Alternates", "Alternate")
_SINGULAR = {"Councilmembers": "Councilmember", "Council Members": "Council Member", "Councilors": "Councilor",
             "Commissioners": "Commissioner", "Board Members": "Board Member", "Boardmembers": "Boardmember",
             "Directors": "Director", "Trustees": "Trustee", "Supervisors": "Supervisor", "Members": "Member",
             "Alternates": "Alternate", "Vice-Chair": "Vice Chair", "Mayor Pro Tempore": "Mayor Pro Tem"}
# Misprints of a title seen in minutes ("Mayor Po Tem"), read as the title they stand for.
_TITLE_VARIANTS = ((re.compile(r"^Mayor\s+Pr?o\.?[\s-]*Tem(?:pore)?\b\.?"), "Mayor Pro Tem"),)
_TITLE = re.compile(r"^(?P<title>" + "|".join(re.escape(t) for t in TITLES) + r")\b\.?\s*")
NAME = re.compile(r"[A-Z][\w'’.-]*(?:\s+(?:[A-Z][\w'’.-]*|de|del|la|van|von|der))*\Z")
_LIST_SPLIT = re.compile(r",\s*(?:and\s+|&\s+)?|\s+and\s+|\s+&\s+")


def collapse(text: str) -> str:
    return " ".join(text.split())


def member_key(name: str) -> str:
    """A member as the roster keys them within one body: the printed name, case-folded, accents and punctuation
    removed ("O’Brien" -> "obrien", "Jinkens" -> "jinkens")."""
    text = unicodedata.normalize("NFKD", name)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^\w\s]+", "", text.casefold().replace("’", "'")).split())


def strip_title(text: str) -> tuple[str | None, str]:
    """``(title, rest)``: a leading title from TITLES ("Councilmembers Robbins" -> ("Councilmembers", "Robbins"))."""
    text = collapse(text)
    for variant, title in _TITLE_VARIANTS:
        if found := variant.match(text):
            return title, text[found.end():].strip()
    match = _TITLE.match(text)
    if not match:
        return None, text
    return match["title"], text[match.end():].strip()


def singular(title: str | None) -> str | None:
    return _SINGULAR.get(title, title) if title else None


def plurals(title: str) -> list[str]:
    """The printed forms whose singular is ``title`` ("Councilmember" -> ["Councilmembers"])."""
    return [plural for plural, one in _SINGULAR.items() if one == title]


def split_names(text: str) -> list[str]:
    """The names of a printed list ("Roberts, Robbins, Jinkens, and Horgan"), never splitting inside parentheses."""
    parts, depth, current = [], 0, ""
    i = 0
    while i < len(text):
        c = text[i]
        if c == "(":
            depth += 1
        elif c == ")":
            depth = max(0, depth - 1)
        if depth == 0:
            m = _LIST_SPLIT.match(text, i)
            if m and m.end() > i:
                parts.append(current)
                current, i = "", m.end()
                continue
        current += c
        i += 1
    parts.append(current)
    return [collapse(p).strip(" .;") for p in parts if collapse(p).strip(" .;")]


# Courtesy titles and remote-attendance markers printed around a name in vote lists: "Ms. Lee", "Dr. Robert Smith",
# "Wong (via Zoom)", "Clement (via teleconference)", "Brown (zoom)".
HONORIFIC = re.compile(r"^(?:Mr|Mrs|Ms|Mx|Dr)\.?\s+")
REMOTE = re.compile(r"\s*\((?:(?:via|by|over)\s+[^)]*|remote(?:ly)?|zoom|teleconference|telephonic(?:ally)?|virtual(?:ly)?)\)",
                    re.I)


def clean_name(text: str) -> str:
    """A printed name without its titles, courtesy title, or remote marker: "Vice Chair Dr. Lee (via Zoom)" -> "Lee"."""
    text = collapse(REMOTE.sub("", text)).strip(" .;")
    while True:
        title, rest = strip_title(text)
        if title is None and (m := HONORIFIC.match(rest)):
            rest = rest[m.end():]
        if rest == text:
            return text
        text = rest


def _words(name: str) -> list[str]:
    """A name's words for matching, a hyphen counting as a space ("Ramirez-Thomas" -> ["ramirez", "thomas"])."""
    return member_key(re.sub(r"[-‐‑–]", " ", name)).split()


def match_member(printed: str, members: dict[str, dict]) -> str | None:
    """The key of the roll-call member a printed name stands for, or None; never a guess between two members.

    ``members`` maps member keys to ``{"name", ...}``. In order: the same key; the only member whose name ends with the
    printed words or whose words end the printed name ("Smith" or "J. Smith" for "Jane Smith", "Ramirez Thomas" or
    "Ramirez -Thomas" for "Maria Ramirez-Thomas", "Jane Smith" for "Smith"); the only member with the printed surname
    and first name or initial ("Dave Smith" for "David Smith" when no other Smith is present); the only member within
    one letter of it (five letters or more), for a misspelling ("Jinkins" for Jinkens), or a surname one letter from
    the only full name ending in one like it ("Darzykiewicz" for "Robert Darzynkiewicz")."""
    key = member_key(printed)
    if key in members:
        return key
    words = _words(printed)
    if not words:
        return None
    named = {k: _words(m.get("name") or k) for k, m in members.items()}

    def ends(theirs: list[str]) -> bool:
        n = min(len(theirs), len(words))
        return bool(theirs) and theirs[-n:] == words[-n:]
    found = [k for k, theirs in named.items() if ends(theirs)]
    if len(found) == 1:
        return found[0]
    if len(words) > 1:
        same = [k for k, theirs in named.items() if theirs and theirs[-1] == words[-1]]
        if len(same) > 1:  # two members share the surname: only the first name or its initial tells them apart
            first = words[0]
            same = [k for k in same if len(named[k]) > 1 and (named[k][0] == first or (len(first) == 1
                                                                                         and named[k][0][0] == first))]
        if len(same) == 1:
            return same[0]
    if len(key) >= 5:
        close = [k for k in members if len(k) >= 5 and edit_distance(k, key, 1) <= 1]
        if len(close) == 1:
            return close[0]
    if len(words) == 1 and len(words[0]) >= 5:  # a misspelt surname against full names ("Darzykiewicz")
        close = [k for k, theirs in named.items() if len(theirs) > 1 and edit_distance(theirs[-1], words[0], 1) <= 1]
        if len(close) == 1:
            return close[0]
    return None


def edit_distance(a: str, b: str, limit: int = 2) -> int:
    """Levenshtein distance, stopping early once it exceeds ``limit``."""
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        current = [i]
        for j, cb in enumerate(b, 1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (ca != cb)))
        if min(current) > limit:
            return limit + 1
        previous = current
    return previous[-1]


# ---- the roll call ------------------------------------------------------------------------------------------------

_SENTENCE = re.compile(r"(?<=[a-z]{2}\.)\s+(?=[A-Z])")
# A sentence whose period was left off after a name and before "<Title> <Name> was present|absent" (the September 8,
# 2026 South Lake Tahoe minutes: "… Jinkens, and Horgan Mayor Bass was present over Zoom …").
_MISSING_PERIOD = re.compile(r"(?<=\b[A-Z][a-z])(?P<end>[a-z]+)\s+(?=(?:" + "|".join(re.escape(t) for t in TITLES) +
                             r")\s+[A-Z][\w'’-]+\s+(?:was|were)\s+(?:present|absent|excused)\b)")
_ALTERNATE = re.compile(r"^(?P<name>.+?)\s*\((?:alternate|sitting|sat)\s+(?:in\s+)?for\s+(?P<for>.+?)\)$", re.I)


def _members(text: str, *, present: bool, remote: bool = False) -> tuple[list[dict], str | None]:
    members, title = [], None
    for part in split_names(text):
        found, rest = strip_title(part)
        if found:
            title = found
        sat_for = None
        if alt := _ALTERNATE.match(rest):
            rest, sat_for = alt["name"].strip(), strip_title(alt["for"])[1]
            found = found or "Alternate"
        if not NAME.match(rest):
            return [], f"roll call name {part!r} not understood"
        members.append({"name": rest, "title": singular(found or title), "present": present, "remote": remote,
                        "satFor": sat_for})
    if not members:
        return [], "roll call names no member"
    return members, None


def parse_roll_call(text: str) -> tuple[list[dict] | None, str | None]:
    """Members a roll call names, present or absent: "Present were Mayor Pro Tem Roberts, and Councilmembers Robbins,
    Jinkens, and Horgan. Mayor Bass was absent." Any sentence it does not understand fails the whole roll call."""
    text = collapse(text)
    if not text:
        return None, "no roll call text"
    members: list[dict] = []
    text = _MISSING_PERIOD.sub(r"\g<end>. ", text)
    for sentence in _SENTENCE.split(text):
        sentence = sentence.strip().rstrip(".")
        if m := re.fullmatch(r"(?:Present (?:were|was)|Members present(?: were)?|Present):?\s+(?P<list>.+)", sentence, re.I):
            found, error = _members(m["list"], present=True)
        elif m := re.fullmatch(r"(?:Absent (?:were|was)|Members absent(?: were)?|Absent):?\s+(?P<list>.+)", sentence, re.I):
            found, error = _members(m["list"], present=False)
        elif m := re.fullmatch(r"(?P<list>.+?)\s+(?:was|were)\s+(?:absent|excused)(?:\s*\(excused\))?", sentence):
            found, error = _members(m["list"], present=False)
        elif m := re.fullmatch(r"(?P<list>.+?)\s+(?:was|were)\s+present(?P<how>\s+(?:over|via|by)\s+[\w ]+|\s+remotely)?",
                               sentence):
            found, error = _members(m["list"], present=True, remote=bool(m["how"]))
        else:
            return None, f"roll call sentence not understood: {sentence[:120]!r}"
        if error:
            return None, error
        members += found
    keys = [member_key(m["name"]) for m in members]
    if len(keys) != len(set(keys)):
        return None, "roll call names a member twice"
    return members, None


# ---- notes about members during the meeting ------------------------------------------------------------------------

_WHO = r"(?P<who>(?:(?:" + "|".join(re.escape(t) for t in TITLES) + r")\s+)?[A-Z][\w'’-]+)"
PRESENCE = re.compile(_WHO + r"\s+(?P<event>left the meeting|left the dais|departed|arrived|returned|joined the meeting"
                      r"|recused (?:himself|herself|themselves|themself))")
EVENTS = {"left": "left", "departed": "left", "arrived": "arrived", "returned": "arrived", "joined": "arrived",
          "recused": "recused"}


def presence_notes(text: str) -> list[tuple[str, str]]:
    """``[(name, event)]`` for each "Councilmember Jinkens left the meeting at 1:31pm." in ``text``."""
    found = []
    for m in PRESENCE.finditer(text):
        found.append((strip_title(m["who"])[1], EVENTS[m["event"].split()[0]]))
    return found


# ---- votes and actions ---------------------------------------------------------------------------------------------

VOTE_LABELS = {"yes": "yes", "yeas": "yes", "aye": "yes", "ayes": "yes", "no": "no", "noes": "no", "nay": "no",
               "nays": "no", "abstain": "abstain", "abstained": "abstain", "abstention": "abstain",
               "abstentions": "abstain", "recused": "recused", "recusal": "recused", "recusals": "recused",
               "absent": "absent",
               # "Absent (Recused): Bass" for a member who recused (South Lake Tahoe, September 8, 2026)
               "absent (recused)": "recused"}
VOTE_LINE = re.compile(r"^(?P<label>" + "|".join(re.escape(k).replace(r"\ ", r"\s*")
                                                  for k in sorted(VOTE_LABELS, key=len, reverse=True))
                       + r")\s*:\s*(?P<names>.*)$", re.I)
_EXCEPTION = re.compile(r"^(?P<name>.+?)\s*\((?:on\s+)?items?\s+(?P<items>[\w.]+(?:\s*(?:,|and|&)\s*[\w.]+)*)\)$", re.I)
NONE = re.compile(r"^(?:none|n/a|-+|—)$", re.I)


def _label_key(label: str) -> str:
    return collapse(re.sub(r"\s*\(", " (", label)).casefold()


def vote_names(label: str, text: str, labels: dict[str, str] = VOTE_LABELS) -> tuple[list[dict], str | None]:
    """``[{"name", "vote", "item"}]`` for one vote line: "No: Robbins (item 6)" -> one "no" vote for item 6 only.

    Names may carry titles, a courtesy title, or a remote marker ("Director Wong (via Zoom)"), and be separated by
    commas, "and", or semicolons; "None" is no name."""
    vote = labels[_label_key(label)]
    text = collapse(text.replace(";", ","))
    if not text or NONE.match(text.strip(" .")):
        return [], None
    votes = []
    for part in split_names(text):
        items = [None]
        part = collapse(REMOTE.sub("", part))
        if m := _EXCEPTION.match(part):
            part = m["name"]
            items = [i.strip().rstrip(".") for i in re.split(r"\s*(?:,|and|&)\s*", m["items"]) if i.strip()]
        name = clean_name(part)
        if not NAME.match(name):
            return [], f"vote name {part!r} not understood"
        votes += [{"name": name, "vote": vote, "item": item} for item in items]
    return votes, None


class Lists(NamedTuple):
    """Labelled name lists as ``read_lists`` reads them."""
    lists: dict[str, list[str]]  # {vote: [names]} for each vote printed, a "None" list as []
    votes: list[dict]            # [{"name", "vote", "item"}], in printed order
    error: str | None
    end: int                     # index of the first line after the lists
    quote: str                   # one line per label, "AYES: Bender, Randall, Finn", whitespace collapsed


@lru_cache(maxsize=16)
def _label_pattern(keys: tuple[str, ...]) -> re.Pattern:
    alternatives = "|".join(re.escape(k).replace(r"\ ", r"\s*") for k in sorted(keys, key=len, reverse=True))
    return re.compile(r"(?<![\w(])(?P<label>" + alternatives + r")\s*:", re.I)


def _continues(previous: str, line: str) -> str | None:
    """How ``line`` continues a name list wrapped after ``previous``, or None: joined with a space when the list broke
    after a comma, "and", or a title ("Vice Mayor" / "Henderson"); with a comma when the line is itself only names."""
    previous = previous.rstrip()
    last = split_names(collapse(previous.replace(";", ",")))
    if not previous or re.search(r"(?:[,;]|\band|&)$", previous) or (last and strip_title(last[-1])[1] == ""):
        return " "
    parts = split_names(collapse(line.replace(";", ",")))
    if parts and all(NAME.match(clean_name(p)) or NONE.match(p) for p in parts):
        return ", "
    return None


def read_lists(lines: list[str], start: int = 0, end: int | None = None, *, labels: dict[str, str] = VOTE_LABELS,
               stop: re.Pattern | None = None) -> Lists:
    """The labelled name lists that begin at ``lines[start]``: ``AYES: …``, ``NOES: …``, ``ABSENT: …``.

    ``labels`` maps each printed label, case-folded, to a vote (``VOTE_LABELS`` by default). A label may follow
    another on the same line ("ABSENT: Wilson ABSTAIN: None"). A list wrapped onto the next line continues there when
    the line before ended on a comma, "and", or a title, or the line is only names; a blank line ends the lists unless
    the next line starts with a label; a line matching ``stop`` always ends them. Names are read as ``vote_names``
    reads them. Nothing is read (``error`` set, ``end == start``) when ``lines[start]`` does not start with a label.
    Reading stops before ``lines[end]`` when ``end`` is given."""
    pattern = _label_pattern(tuple(labels))
    segments: list[list[str]] = []
    limit = len(lines) if end is None else min(end, len(lines))
    i = start
    while i < limit:
        line = lines[i].strip()
        if not line:
            j = i + 1
            while j < limit and not lines[j].strip():
                j += 1
            if segments and j < limit and pattern.match(lines[j].strip()):
                i = j
                continue
            break
        found = list(pattern.finditer(line))
        if found and found[0].start() == 0:
            for n, m in enumerate(found):
                end = found[n + 1].start() if n + 1 < len(found) else len(line)
                segments.append([m["label"], line[m.end():end].strip()])
        elif not segments or (stop is not None and stop.search(line)) or not (joint := _continues(segments[-1][1], line)):
            break
        else:
            segments[-1][1] += joint + line
        i += 1
    if not segments:
        return Lists({}, [], "no labelled list", start, "")
    votes, lists, error = [], {}, None
    for label, text in segments:
        found, problem = vote_names(label, text, labels)
        error = error or problem
        votes += found
        names = lists.setdefault(labels[_label_key(label)], [])
        names += [v["name"] for v in found if v["name"] not in names]
    quote = "\n".join(collapse(f"{label}: {text}") for label, text in segments)
    return Lists({} if error else lists, [] if error else votes, error, i, quote)


_RECORD = re.compile(r"\b(?P<kind>Motion|Resolution|Ordinance)\s+(?:No\.\s*)?(?P<number>\d{4}-\d*)")


def records(text: str) -> list[dict]:
    """Record numbers an action prints: "Passed Resolution 2026-104" -> [{"kind": "Resolution", "number": "2026-104"}];
    a blank number ("Passed Motion 2026- directing") has number None."""
    found = []
    for m in _RECORD.finditer(text):
        number = m["number"] if not m["number"].endswith("-") else None
        entry = {"kind": m["kind"], "number": number}
        if entry not in found:
            found.append(entry)
    return found


# ---- agenda items ---------------------------------------------------------------------------------------------------

TITLE_AGREEMENT = 0.6  # share of distinctive title words one title must find in the other


def title_agrees(agenda_titles: list[str], printed: str | None) -> bool:
    """Whether a title printed in the minutes agrees with one of an agenda item's titles (either way round)."""
    if not printed:
        return False
    return any(max(title_overlap(t, printed), title_overlap(printed, t)) >= TITLE_AGREEMENT for t in agenda_titles if t)


class AgendaItems:
    """A meeting's numbered agenda items, for matching an item heading the minutes print.

    A heading always needs a title that agrees with an agenda item's, so a numbered list of speakers or announcements
    is never read as an item. ``match`` takes the heading's number and title:

    - a number that is an agenda item's whose title agrees is that item, wherever the minutes print it (items heard
      out of agenda order keep their numbers);
    - otherwise, a title that agrees with exactly one numbered agenda item is that item: a heading with no number (the
      maintainer's decision of 2026-12-17), or one printed with a stale or wrong number;
    - when several agree, the one whose whole title is the printed title, if only one is;
    - otherwise nothing: no agenda item, or several, agree.
    """

    def __init__(self, agenda: list[dict]):
        self.items: dict[str, dict] = {}
        for item in agenda:
            if item.get("number"):
                self.items.setdefault(norm_number(item["number"]), item)

    def titles(self, number: str) -> list[str]:
        item = self.items.get(number) or {}
        return [t for t in (item.get("title"), item.get("full_title")) if t]

    def by_title(self, printed: str | None) -> list[str]:
        """The numbers of the agenda items whose titles agree with ``printed``."""
        return [n for n in self.items if title_agrees(self.titles(n), printed)]

    def match(self, number: str | None, title: str | None) -> tuple[str | None, str | None]:
        """``(agenda number, None)``; ``(agenda number, note)`` when matched by title alone despite a printed number;
        ``(None, reason)`` when no single agenda item agrees."""
        printed = norm_number(number) if number else None
        if printed and printed in self.items and title_agrees(self.titles(printed), title):
            return printed, None
        found = self.by_title(title)
        if len(found) > 1:
            # "APPROVAL OF AGENDA" shares its one distinctive word with "Items pulled from the consent agenda": an item
            # whose whole title is the printed one is the item meant, when only one is.
            from ..participation import loose
            exact = [n for n in found if any(loose(t) == loose(title or "") for t in self.titles(n))]
            found = exact if len(exact) == 1 else found
        if len(found) == 1:
            return found[0], (f"item printed as {number} matched to agenda item {found[0]} by its title" if printed
                              else None)
        what = f"item {number}" if printed else f"heading {collapse(title or '')[:80]!r}"
        if not found:
            return None, f"{what} does not match a stored agenda item"
        return None, f"{what} agrees with more than one agenda item ({', '.join(found[:4])})"


# ---- registry -------------------------------------------------------------------------------------------------------

def _discover() -> dict[str, VoteFormat]:
    merged: dict[str, VoteFormat] = {}
    for info in sorted(pkgutil.iter_modules(__path__), key=lambda m: m.name):
        if info.name.startswith("_"):
            continue
        module = importlib.import_module(f"{__name__}.{info.name}")
        for name, fmt in getattr(module, "FORMATS", {}).items():
            if name in merged:
                raise RuntimeError(f"votes format {name} is defined in more than one module ({info.name})")
            if not isinstance(fmt, VoteFormat) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
                raise TypeError(f"{info.name}.FORMATS[{name!r}] is not a VoteFormat with a lower-case hyphenated name")
            if not isinstance(fmt.version, str) or not fmt.version.strip():
                raise TypeError(f"votes format {name} needs a version")
            merged[name] = fmt
    return merged


REGISTRY = _discover()


def check_config(agency: dict) -> None:
    """Raise ValueError when an agency's ``votes`` names no known format or carries unknown keys."""
    config = agency.get("votes")
    if config is None:
        return
    where = f"votes of {agency.get('id')}"
    if not isinstance(config, dict):
        raise ValueError(f"invalid {where}")
    if config.get("format") not in REGISTRY:
        raise ValueError(f"unknown votes format {config.get('format')!r} in {where} (known: {', '.join(sorted(REGISTRY))})")
    if unknown := set(config) - COMMON_KEYS:
        raise ValueError(f"{where}: format {config['format']} takes no {', '.join(sorted(unknown))}")
    if "note" in config and not (isinstance(config["note"], str) and config["note"].strip()):
        raise ValueError(f"{where}: note must be non-empty text")
    names = config.get("names", {})
    if not isinstance(names, dict) or not all(isinstance(k, str) and k.strip() and isinstance(v, str) and v.strip()
                                              for k, v in names.items()):
        raise ValueError(f"{where}: names must map a printed spelling to the member's name")


def _name_key(name: str) -> str:
    return member_key(name).replace(" ", "")  # "Ramierz -Thomas", "Ramierz-Thomas", and "Ramierz Thomas" alike


def apply_names(parsed: dict, names: dict[str, str]) -> dict:
    """The parse with each printed spelling in ``names`` (a body's ``votes.names``) replaced by the member's name.

    A roll call that misprints a name ("Ramierz-Thomas" for Ramirez-Thomas) would otherwise key the roster under the
    misprint, and a later correct spelling would become a second member. Applies to the roll call (members and whom an
    alternate sat for), presence notes, movers, seconders, and vote names; the text and quotes stay as printed."""
    if not names:
        return parsed
    wanted = {_name_key(printed): name for printed, name in names.items()}

    def fix(name):
        return wanted.get(_name_key(name), name) if isinstance(name, str) and name else name

    for member in parsed.get("rollCall", {}).get("attendance") or []:
        member["name"], member["satFor"] = fix(member["name"]), fix(member.get("satFor"))
    for event in parsed.get("presence", []):
        event["name"] = fix(event["name"])
    for block in parsed.get("blocks", []):
        for motion in block.get("motions", []):
            motion["mover"], motion["seconder"] = fix(motion.get("mover")), fix(motion.get("seconder"))
            for vote in motion.get("votes", []):
                vote["name"] = fix(vote["name"])
    return parsed


def _bind(config: dict, fmt: VoteFormat) -> tuple[str, Callable]:
    """The version and parse an agency uses: the format's own, or with its ``names`` applied (and named in the
    version, so a changed list is recorded with what it read)."""
    names = config.get("names")
    if not names:
        return fmt.version, fmt.parse
    digest = hashlib.sha256(json.dumps(names, sort_keys=True).encode()).hexdigest()[:8]
    return f"{fmt.version}+names-{digest}", lambda pages, **kw: apply_names(fmt.parse(pages, **kw), names)


@lru_cache(maxsize=1)
def agency_formats() -> dict[str, BoundFormat]:
    """``{agency ID: BoundFormat}`` for every followed registry entry with a ``votes`` block."""
    from ..catalog import followed_agencies  # the catalog validates entries against REGISTRY, so it loads after it
    found = {}
    for agency_id, agency in followed_agencies().items():
        if config := agency.get("votes"):
            version, parse = _bind(config, REGISTRY[config["format"]])
            found[agency_id] = BoundFormat(agency_id, config["format"], version, config, parse)
    return found
