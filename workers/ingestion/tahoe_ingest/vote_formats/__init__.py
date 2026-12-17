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
leave, arrive, or recuse themselves, vote lines, and the record numbers an action prints.
"""
from __future__ import annotations

import importlib
import pkgutil
import re
import unicodedata
from collections.abc import Callable
from functools import lru_cache
from typing import NamedTuple

COMMON_KEYS = frozenset({"format", "note"})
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
# Block = {"key": "consent" | "item:<n>" | "region:<heading>", "kind": "consent" | "item" | "region", "number",
#          "title", "page", "position", "text", "motions": [Motion], "actions": [Action], "pulled": [numbers],
#          "voteLike": bool, "error": str or None}
# Motion = {"mover", "seconder", "votes": [{"name", "vote", "item": number or None}], "tally": None or
#           {"unanimous": True} or {"yes", "no", "abstain"}, "result": str or None, "page", "position", "quote"}
# Action = {"text", "records": [{"kind", "number"}], "page", "motion": index into the block's motions or None}


# ---- names ------------------------------------------------------------------------------------------------------

# Titles a roll call prints before members' names, longest first; plurals apply to the names that follow.
TITLES = ("Mayor Pro Tem", "Mayor Pro Tempore", "Vice Mayor", "Deputy Mayor", "Mayor", "Vice Chairperson", "Vice Chair",
          "Vice-Chair", "Chairperson", "Chairwoman", "Chairman", "Chair", "Vice President", "President", "Secretary",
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


def vote_names(label: str, text: str) -> tuple[list[dict], str | None]:
    """``[{"name", "vote", "item"}]`` for one vote line: "No: Robbins (item 6)" -> one "no" vote for item 6 only."""
    vote = VOTE_LABELS[re.sub(r"\s*\(", " (", label).casefold()]
    text = collapse(text)
    if not text or NONE.match(text):
        return [], None
    votes = []
    for part in split_names(text):
        items = [None]
        if m := _EXCEPTION.match(part):
            part = m["name"]
            items = [i.strip().rstrip(".") for i in re.split(r"\s*(?:,|and|&)\s*", m["items"]) if i.strip()]
        name = strip_title(part)[1]
        if not NAME.match(name):
            return [], f"vote name {part!r} not understood"
        votes += [{"name": name, "vote": vote, "item": item} for item in items]
    return votes, None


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


@lru_cache(maxsize=1)
def agency_formats() -> dict[str, BoundFormat]:
    """``{agency ID: BoundFormat}`` for every followed registry entry with a ``votes`` block."""
    from ..catalog import followed_agencies  # the catalog validates entries against REGISTRY, so it loads after it
    found = {}
    for agency_id, agency in followed_agencies().items():
        if config := agency.get("votes"):
            fmt = REGISTRY[config["format"]]
            found[agency_id] = BoundFormat(agency_id, config["format"], fmt.version, config, fmt.parse)
    return found
