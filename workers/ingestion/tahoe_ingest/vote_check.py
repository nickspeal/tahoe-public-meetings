"""Validating votes read from minutes, however they were read (IDEA-021).

A wrong vote attributed to a named official is the worst failure this feature can have, so every motion, from the
deterministic parser or from Claude, passes the same checks before anything of it is stored:

- every name in the motion is a member the meeting's roll call names (a one-letter misspelling of a member's name,
  "Jinkins" for "Jinkens", resolves to that member when no other member is that close; the printed spelling is kept);
- every member present when the motion was taken has exactly one vote (yes, no, abstain, or recused), and the members
  listed absent are exactly those the roll call, and any departure or arrival noted earlier, says were absent;
- the item number is a stored agenda item's and the title the minutes print agrees with it (checked by the format
  when it recognises the heading, and again here);
- a consent motion's per-item exceptions name items it covers, and a "passed" result has more yes votes than no.

A block whose motions fail any check stores nothing of them and becomes an exception (``tahoe_ingest.votes``).

A motion that prints a tally instead of names ("carried unanimously", "Vote: 4-0") becomes a yes vote for each member
present, marked derived, only when the roll call parsed, the printed count (if any) equals the members present, and
no arrival, departure, or recusal is noted that cannot be placed before or after the motion. Otherwise the motion keeps
its outcome and tally and no per-member votes.

Nothing here reads the database or the network; ``check`` takes a format's parse and the meeting's agenda.
"""
from __future__ import annotations

import re

from .staff_reports import norm_number, title_overlap
from .vote_formats import VOTES, edit_distance, member_key

TITLE_AGREEMENT = 0.6
CONSENT_SECTION = re.compile(r"(?i)\bconsent\b")
PASSED = re.compile(r"(?i)^\s*(?:\d\)\s*)?(?:passed|approved|adopted|carried)\b")
FAILED = re.compile(r"(?i)^\s*(?:failed|denied|rejected|did not pass)\b")
CAST = ("yes", "no", "abstain", "recused")


class Invalid(Exception):
    pass


def outcome(result: str | None) -> str | None:
    if not result:
        return None
    return "passed" if PASSED.match(result) else "failed" if FAILED.match(result) else None


def resolve(printed: str, members: dict[str, dict]) -> str | None:
    """The attendance key a printed name stands for, or None.

    Exact key first; then, for a printed name with initials or a first name ("J. Smith"), a unique member with that
    surname; then a unique member within one letter of it (five letters or more), for a misspelling."""
    key = member_key(printed)
    if key in members:
        return key
    tokens = key.split()
    if len(tokens) > 1:
        same = [k for k in members if k.split()[-1] == tokens[-1]]
        if len(same) == 1:
            return same[0]
    if len(key) >= 5:
        close = [k for k in members if len(k) >= 5 and edit_distance(k, key, 1) <= 1]
        if len(close) == 1:
            return close[0]
    return None


def title_agrees(agenda_titles: list[str], printed: str | None) -> bool:
    if not printed:
        return False
    return any(max(title_overlap(t, printed), title_overlap(printed, t)) >= TITLE_AGREEMENT for t in agenda_titles if t)


class _Agenda:
    def __init__(self, agenda: list[dict]):
        self.items: dict[str, dict] = {}
        for item in agenda:
            if item.get("number"):
                self.items.setdefault(norm_number(item["number"]), item)
        self.consent = [n for n, item in self.items.items() if CONSENT_SECTION.search(item.get("section") or "")]

    def titles(self, number: str) -> list[str]:
        item = self.items.get(number) or {}
        return [t for t in (item.get("title"), item.get("full_title")) if t]


def _attendance(members: list[dict], page: int | None) -> dict[str, dict]:
    found = {}
    for member in members:
        key = member_key(member["name"])
        found[key] = {"key": key, "name": member["name"], "title": member.get("title"), "present": bool(member["present"]),
                      "remote": bool(member.get("remote")), "satFor": member.get("satFor"), "page": page}
    return found


def _presence(parsed: dict, members: dict[str, dict]) -> list[dict]:
    events = []
    for event in parsed.get("presence", []):
        key = resolve(event["name"], members)
        if key is not None:
            events.append({**event, "key": key})
    return sorted(events, key=lambda e: e["position"])


def _state(events: list[dict], members: dict[str, dict], block_index: int, position: int) -> tuple[set, set, bool]:
    """``(present, uncertain, recusal noted)`` when a motion at ``position`` in block ``block_index`` was taken."""
    present = {k for k, m in members.items() if m["present"]}
    uncertain = set()
    recusal = False
    for event in events:
        if event["event"] == "recused":
            recusal |= event["block"] == block_index
            continue
        if event["block"] is None or (event["block"] == block_index and event["position"] > position):
            uncertain.add(event["key"])  # cannot be placed before or after this motion
        elif event["position"] < position:
            (present.discard if event["event"] == "left" else present.add)(event["key"])
    return present, uncertain, recusal


def _check_motion(motion: dict, covers: list[str], members: dict[str, dict], present: set, uncertain: set,
                  recusal: bool) -> dict:
    """The motion as stored, or Invalid with the reason."""
    resolved_votes = []
    for vote in motion.get("votes") or []:
        if vote.get("vote") not in VOTES:
            raise Invalid(f"unknown vote {vote.get('vote')!r}")
        key = resolve(vote["name"], members)
        if key is None:
            raise Invalid(f"{vote['name']!r} is not in the roll call")
        item = norm_number(vote["item"]) if vote.get("item") else None
        if item is not None and item not in covers:
            raise Invalid(f"vote for item {item}, which the motion does not cover")
        resolved_votes.append({"key": key, "name": vote["name"], "vote": vote["vote"], "item": item, "derived": False})
    people = {}
    for role in ("mover", "seconder"):
        printed = motion.get(role)
        if not printed:
            people[role] = None
            continue
        key = resolve(printed, members)
        if key is None:
            raise Invalid(f"{role} {printed!r} is not in the roll call")
        if key not in present and key not in uncertain:
            raise Invalid(f"{role} {printed!r} was not present")
        people[role] = {"key": key, "name": printed}
    if people["mover"] and people["seconder"] and people["mover"]["key"] == people["seconder"]["key"]:
        raise Invalid("the mover also seconded")
    tally = motion.get("tally")
    certain = present - uncertain
    absent = set(members) - present - uncertain
    derived = False
    if not resolved_votes:
        if not tally:
            raise Invalid("a motion with no votes")
        if not tally.get("unanimous"):
            # A count with no names must at least add up: never more votes than members who may have been present.
            if (tally.get("yes") or 0) + (tally.get("no") or 0) + (tally.get("abstain") or 0) > len(present | uncertain):
                raise Invalid("the printed count is more than the members present")
            if outcome(motion.get("result")) == "passed" and (tally.get("yes") or 0) <= (tally.get("no") or 0):
                raise Invalid("a passed motion with no more yes votes than no votes")
        # Otherwise the motion keeps its outcome; per-member votes only when the spec's conditions hold (IDEA-021).
        unanimous = tally.get("unanimous") or (tally.get("yes") == len(present) and not tally.get("no")
                                              and not tally.get("abstain"))
        if not uncertain and not recusal and unanimous:
            resolved_votes = [{"key": k, "name": members[k]["name"], "vote": "yes", "item": None, "derived": True}
                              for k in sorted(present)]
            resolved_votes += [{"key": k, "name": members[k]["name"], "vote": "absent", "item": None, "derived": True}
                               for k in sorted(absent)]
            derived = True
    if resolved_votes and not derived:
        base: dict[str, str] = {}
        exceptions: dict[str, dict[str, str]] = {}
        for vote in resolved_votes:
            target = base if vote["item"] is None else exceptions.setdefault(vote["item"], {})
            if vote["key"] in target:
                raise Invalid(f"{vote['name']!r} is listed twice")
            target[vote["key"]] = vote["vote"]
        for item in covers or [None]:
            votes = {**base, **exceptions.get(item, {})}
            for key in members:
                vote = votes.get(key)
                name = members[key]["name"]
                if key in certain and vote not in CAST:
                    raise Invalid(f"{name} was present but has no vote" + (f" on item {item}" if item else ""))
                if key in absent and vote != "absent":
                    raise Invalid(f"{name} was absent but is " + ("not listed absent" if vote is None else f"listed {vote}"))
            counts = {v: sum(1 for x in votes.values() if x == v) for v in VOTES}
            if tally and not tally.get("unanimous") and (counts["yes"], counts["no"], counts["abstain"]) != (
                    tally.get("yes"), tally.get("no"), tally.get("abstain", 0)):
                raise Invalid("the printed tally does not match the names")
            if outcome(motion.get("result")) == "passed" and counts["yes"] <= counts["no"]:
                raise Invalid("a passed motion with no more yes votes than no votes")
    base_counts = {v: sum(1 for x in resolved_votes if x["item"] is None and x["vote"] == v) for v in VOTES}
    return {"mover": people["mover"], "seconder": people["seconder"], "votes": resolved_votes, "derived": derived,
            "tally": {**base_counts, **({"printed": tally} if tally else {})}, "result": motion.get("result"),
            "outcome": outcome(motion.get("result")), "page": motion.get("page"), "quote": motion.get("quote"),
            "position": motion.get("position")}


def check(parsed: dict, agenda: list[dict], *, replacements: dict | None = None, attendance: list[dict] | None = None,
          methods: dict | None = None) -> dict:
    """Validate a format's parse against its own roll call and the meeting's agenda.

    ``replacements`` maps a block key to motions read another way (Claude's answer for that block), checked the same
    way; ``attendance`` replaces the roll call the parser read; ``methods`` maps block keys (and "roll-call") to the
    method stored with them (default ``parser``). Returns ``{"attendance", "motions", "actions", "exceptions",
    "notes"}``, where each exception is ``{"block", "kind", "page", "text", "reason"}``.
    """
    replacements = replacements or {}
    methods = methods or {}
    roll = parsed["rollCall"]
    result = {"attendance": [], "motions": [], "actions": [], "exceptions": [], "notes": list(parsed.get("notes", []))}
    members_list = attendance if attendance is not None else roll.get("attendance")
    if not members_list:
        result["exceptions"].append({"block": "roll-call", "kind": "roll-call", "page": roll.get("page"),
                                     "text": roll.get("text") or "", "reason": roll.get("error") or "no roll call"})
        return result
    members = _attendance(members_list, roll.get("page"))
    result["attendance"] = list(members.values())
    result["attendanceMethod"] = methods.get("roll-call", "parser")
    events = _presence(parsed, members)
    agenda_index = _Agenda(agenda)
    blocks = parsed["blocks"]
    own = {b["number"] for b in blocks if b["kind"] == "item" and (b["motions"] or b["key"] in replacements)}
    checked: dict[int, list[dict]] = {}
    consent_covers: list[str] = []
    consent_index = None

    def exception(index: int, block: dict, reason: str) -> None:
        result["exceptions"].append({"block": block["key"], "kind": block["kind"], "page": block["page"],
                                     "text": block["text"], "reason": reason, "index": index})

    for index, block in enumerate(blocks):
        motions = replacements.get(block["key"], block["motions"])
        if block["kind"] == "region":
            if block.get("error"):
                exception(index, block, block["error"])
            continue
        try:
            if block.get("error") and block["key"] not in replacements:
                raise Invalid(block["error"])
            if block["kind"] == "item":
                if block["number"] not in agenda_index.items or not title_agrees(agenda_index.titles(block["number"]),
                                                                                block["title"]):
                    raise Invalid(f"item {block['number']} does not match a stored agenda item")
                covers = [block["number"]]
            else:
                if not motions:
                    if block.get("voteLike") or block["key"] in replacements:
                        raise Invalid("the consent agenda looks voted on but no motion was read")
                    continue
                if len(motions) != 1:
                    raise Invalid(f"the consent agenda has {len(motions)} motions")
                if not agenda_index.consent:
                    raise Invalid("the agenda lists no consent items")
                pulled = {norm_number(n) for n in block.get("pulled", [])}
                if stray := pulled - set(agenda_index.consent):
                    raise Invalid(f"pulled item {sorted(stray)[0]} is not a consent item")
                covers = [n for n in agenda_index.consent if n not in pulled and n not in own]
                printed = {b["number"] for b in blocks if b["kind"] == "item"}
                if missing := [n for n in covers if n not in printed]:
                    raise Invalid(f"consent item {missing[0]} is not in the minutes")
            if block.get("voteLike") and not motions:
                raise Invalid("the item looks voted on but no motion was read")
            stored = []
            for motion in motions:
                present, uncertain, recusal = _state(events, members, index, motion.get("position", block["position"]))
                stored.append(_check_motion(motion, covers, members, present, uncertain, recusal))
        except Invalid as exc:
            exception(index, block, str(exc))
            continue
        checked[index] = stored
        if block["kind"] == "consent":
            consent_covers, consent_index = covers, index

    ordinal = {}
    for index in sorted(checked):
        block = blocks[index]
        for n, motion in enumerate(checked[index]):
            ordinal[(index, n)] = len(result["motions"]) + 1
            result["motions"].append({**motion, "ordinal": ordinal[(index, n)], "scope": block["kind"],
                                      "itemNumber": block["number"], "block": block["key"],
                                      "method": methods.get(block["key"], "parser")})
    consent_ordinal = ordinal.get((consent_index, 0)) if consent_index is not None else None
    for index, block in enumerate(blocks):
        if block["kind"] != "item":
            continue
        item = agenda_index.items.get(block["number"])
        item_id = item["id"] if item and title_agrees(agenda_index.titles(block["number"]), block["title"]) else None
        linked = set()
        actions = [] if block["key"] in replacements else block["actions"]
        if block["key"] in replacements:  # Claude's motions carry their own results
            actions = [{"text": m.get("result"), "records": m.get("records", []), "page": m.get("page"), "motion": n}
                       for n, m in enumerate(replacements[block["key"]]) if m.get("result")]
        for action in actions:
            motion = None
            if action["motion"] is not None and index in checked:
                motion = ordinal[(index, action["motion"])]
                linked.add(action["motion"])
            elif action["motion"] is None and consent_ordinal and block["number"] in consent_covers:
                motion = consent_ordinal
            result["actions"].append({"itemNumber": block["number"], "agendaItemId": item_id, "title": block["title"],
                                      "text": action["text"], "records": action["records"], "page": action["page"],
                                      "motion": motion})
        for n in range(len(checked.get(index, []))):
            if n not in linked:  # a motion printed without a result still applies to its item
                result["actions"].append({"itemNumber": block["number"], "agendaItemId": item_id, "title": block["title"],
                                          "text": None, "records": [], "page": checked[index][n]["page"],
                                          "motion": ordinal[(index, n)]})
        if consent_ordinal and block["number"] in consent_covers and not any(
                a["motion"] == consent_ordinal and a["itemNumber"] == block["number"] for a in result["actions"]):
            result["actions"].append({"itemNumber": block["number"], "agendaItemId": item_id, "title": block["title"],
                                      "text": None, "records": [], "page": block["page"], "motion": consent_ordinal})
    for n, action in enumerate(result["actions"], 1):
        action["ordinal"] = n
    return result


def resolved_item_votes(votes: list[dict], item_number: str | None) -> list[dict]:
    """The votes of one motion as they apply to one item: the whole motion's, with that item's exceptions applied."""
    base = {v["key"]: v for v in votes if not v.get("item")}
    for vote in votes:
        if vote.get("item") and item_number and norm_number(vote["item"]) == norm_number(item_number):
            base[vote["key"]] = vote
    return list(base.values())
