"""Votes from the South Lake Tahoe Parks and Recreation Commission's minutes (format slt-commission-action-minutes,
IDEA-021 phase 3): parse and validation only, no database and no model."""
import copy
import json
from pathlib import Path

import pytest

from tahoe_ingest import vote_check
from tahoe_ingest.vote_formats import REGISTRY, agency_formats, check_config, slt_action

FIXTURES = Path(__file__).resolve().parents[3] / "tests/fixtures/minutes"
AUG19, OCT21, NOV18 = (f"slt-parks-recreation-commission-{d}" for d in ("2026-08-19", "2026-10-21", "2026-11-18"))
# Per fixture: attendance rows, motions, votes, item actions; no exceptions.
EXPECTED = {AUG19: (7, 4, 28, 6), OCT21: (7, 1, 7, 4), NOV18: (7, 1, 7, 3)}
AUG19_ITEM2_VOTES = ("     Action: Moved/Seconded: Fink/ Bindel\n"
                     "     Yes: Commissioners Bindel, Gregorich, Fink and Morgan\n"
                     "     Absent: Commissioner Costigan, Ramirez Thomas and Kovarik-Maxhimer\n")
NOV18_VOTES = ("    Yes: Commissioners Bindel, Cade-Baue, Fink and Kovarik-Maxhimer\n    Abstained: Commissioners Ramirez Thomas\n"
               "    Absent: Co- Chair Gregorich and Commissioner Morgan")


def load(name: str) -> dict:
    return json.loads((FIXTURES / f"{name}.json").read_text())


def variant(data: dict, old: str, new: str) -> dict:
    """A copy of a fixture with one passage of its text changed (it must occur exactly once)."""
    data = copy.deepcopy(data)
    hits = [p for p in data["pages"] if old in p["text"]]
    assert len(hits) == 1 and hits[0]["text"].count(old) == 1, old
    hits[0]["text"] = hits[0]["text"].replace(old, new)
    return data


def check(data: dict) -> dict:
    return vote_check.check(slt_action.parse_commission(data["pages"], agenda=data["agenda_items"]), data["agenda_items"])


def by_item(result: dict) -> dict:
    found = {}
    for motion in result["motions"]:
        found.setdefault(motion["itemNumber"], []).append(motion)
    return found


def votes(motion: dict) -> dict:
    return {v["key"]: v["vote"] for v in motion["votes"]}


def test_the_format_is_registered_beside_south_lake_tahoe_s():
    assert REGISTRY["slt-commission-action-minutes"].version == slt_action.COMMISSION_VERSION
    assert REGISTRY["slt-commission-action-minutes"].parse is slt_action.parse_commission
    assert REGISTRY["slt-action-minutes"].version == "slt-action-minutes-2"


@pytest.mark.parametrize("name", EXPECTED)
def test_each_fixture_parses_and_validates_without_exceptions(name):
    data = load(name)
    result = check(data)
    assert result["exceptions"] == []
    found = (len(result["attendance"]), len(result["motions"]), sum(len(m["votes"]) for m in result["motions"]),
             len(result["actions"]))
    assert found == EXPECTED[name]
    for motion in result["motions"]:
        assert motion["method"] == "parser" and not motion["derived"]
        assert motion["mover"] and motion["seconder"] and motion["mover"]["key"] != motion["seconder"]["key"]
        # The template prints no result line: the outcome comes from the votes (the maintainer's decision of 2026-12-17).
        assert motion["result"] is None and motion["outcome"] == "passed" and motion["outcomeInferred"]


def test_present_and_absent_lines_without_periods_co_chair_and_inline_remote_attendance():
    """August 19: "Present: Chair Bindel participated remotely at above address, Co-Chair Gregorich Commissioners /
    Fink and Morgan", then "Absent: …" and "Also, Present were …" (staff, not read)."""
    result = check(load(AUG19))
    assert {a["key"]: (a["name"], a["title"], a["present"], a["remote"]) for a in result["attendance"]} == {
        "bindel": ("Bindel", "Chair", True, True), "gregorich": ("Gregorich", "Co-Chair", True, False),
        "fink": ("Fink", "Commissioner", True, False), "morgan": ("Morgan", "Commissioner", True, False),
        "costigan": ("Costigan", "Commissioner", False, False),
        "kovarikmaxhimer": ("Kovarik-Maxhimer", "Commissioner", False, False),
        "ramierzthomas": ("Ramierz-Thomas", "Commissioner", False, False)}
    roll = slt_action.parse_commission(load(AUG19)["pages"], agenda=load(AUG19)["agenda_items"])["rollCall"]
    assert "Ramierz -Thomas" in roll["text"] and "Stark" not in roll["text"]  # the roll call as printed


def test_titles_run_together_without_commas():
    """October 21: "Present: Chair Bindel Co-Chair Gregorich Commissioners Cade-Bauer, Kovarik-Maxhimer, Fink and"."""
    result = check(load(OCT21))
    assert [(a["name"], a["title"], a["present"]) for a in result["attendance"]] == [
        ("Bindel", "Chair", True), ("Gregorich", "Co-Chair", True), ("Cade-Bauer", "Commissioner", True),
        ("Kovarik-Maxhimer", "Commissioner", True), ("Fink", "Commissioner", True), ("Morgan", "Commissioner", True),
        ("Ramierz-Thomas", "Commissioner", False)]


def test_misspelt_names_resolve_only_where_the_shared_rules_place_them():
    """The roll calls print "Ramierz -Thomas"; the vote lines "Ramirez Thomas" (November 18) and "Ramirez -Thomas"
    (October 21). Both resolve to the roll call's member because no other member's name ends in "Thomas"; "Cade-Baue"
    is one letter from Cade-Bauer. The printed spelling is kept."""
    nov = by_item(check(load(NOV18)))["1"][0]
    assert {(v["name"], v["key"], v["vote"]) for v in nov["votes"]} >= {
        ("Ramirez Thomas", "ramierzthomas", "abstain"), ("Cade-Baue", "cadebauer", "yes")}
    oct_ = by_item(check(load(OCT21)))["1"][0]
    assert ("Ramirez-Thomas", "ramierzthomas", "absent") in {(v["name"], v["key"], v["vote"]) for v in oct_["votes"]}


def test_a_misspelling_the_shared_rules_cannot_place_is_an_exception_not_a_guess():
    # A second member whose name ends in "Thomas": "Ramirez Thomas" no longer points at one member.
    data = variant(load(NOV18), "Absent: Commissioners Morgan and Co-Chair Gregorich",
                   "Absent: Commissioners Morgan, Le-Thomas and Co-Chair Gregorich")
    data = variant(data, "Absent: Co- Chair Gregorich and Commissioner Morgan",
                   "Absent: Co- Chair Gregorich and Commissioners Morgan and Le-Thomas")
    result = check(data)
    assert result["motions"] == []
    assert [(e["block"], e["reason"]) for e in result["exceptions"]] == [
        ("item:1", "'Ramirez Thomas' is not in the roll call")]
    # Half the surname alone is not matched either.
    result = check(variant(load(NOV18), "Abstained: Commissioners Ramirez Thomas", "Abstained: Commissioner Ramirez"))
    assert result["motions"] == [] and [e["reason"] for e in result["exceptions"]] == ["'Ramirez' is not in the roll call"]


def test_vote_prefixed_lines_and_two_motions_under_one_renumbered_item():
    """August 19, item 4 in the minutes ("Vote: Yes: …", two motions) is item 3 on the stored agenda: the minutes add
    "3. Parks & Recreation Proposed Budget" and renumber the rest."""
    data = load(AUG19)
    result = check(data)
    items = by_item(result)
    assert sorted(items) == ["1", "2", "3"] and len(items["3"]) == 2
    assert [m["mover"]["name"] + "/" + m["seconder"]["name"] for m in items["3"]] == ["Fink/Morgan", "Bindel/Fink"]
    for motion in items["3"]:
        assert votes(motion) == {"bindel": "yes", "gregorich": "yes", "fink": "yes", "morgan": "yes",
                                 "costigan": "absent", "ramierzthomas": "absent", "kovarikmaxhimer": "absent"}
    assert {(a["itemNumber"], a["text"]) for a in result["actions"]} == {
        ("1", None), ("2", None), ("3", None), ("4", "Receive & File"), ("5", "Receive & File")}
    assert next(a for a in result["actions"] if a["itemNumber"] == "4")["title"] == "Parks Foundation Update"
    assert result["notes"] == ["item:4: item printed as 4 matched to agenda item 3 by its title",
                               "item:5: item printed as 5 matched to agenda item 4 by its title",
                               "item:6: item printed as 6 matched to agenda item 5 by its title",
                               "item:3: an action under a heading that matches no single agenda item was left out"]
    # The block text is stored as printed, with its "Vote:" labels.
    parsed = slt_action.parse_commission(data["pages"], agenda=data["agenda_items"])
    assert "Vote: Yes: Commissioners Bindel" in next(b for b in parsed["blocks"] if b["key"] == "item:4")["text"]


def test_a_vote_under_the_added_item_is_logged_never_stored_under_its_neighbour():
    data = variant(load(AUG19), "     Action: Receive & File\n     Public Comment: No Public Comment",
                   "     Action: Moved/Seconded: Fink/Morgan\n     Yes: Commissioners Bindel, Gregorich, Fink and Morgan\n"
                   "     Absent: Commissioner Costigan, Ramirez Thomas and Kovarik-Maxhimer\n"
                   "     Public Comment: No Public Comment")
    result = check(data)
    assert [(e["block"], e["kind"], e["reason"]) for e in result["exceptions"]] == [
        ("item:3", "region", "item 3 does not match a stored agenda item")]
    items = by_item(result)
    assert len(items["2"]) == 1 and len(items["3"]) == 2  # agenda item 3 keeps only the minutes' item 4 motions


def test_an_added_item_with_a_skipped_number_makes_the_item_before_it_an_exception():
    data = variant(load(AUG19), "3.   Parks & Recreation Proposed Budget", "9.   Parks & Recreation Proposed Budget")
    result = check(data)
    assert [(e["block"], e["reason"]) for e in result["exceptions"]] == [
        ("item:2", "line '9.   Parks & Recreation Proposed Budget' looks like item 9 but its title does not match the agenda")]
    assert sorted(by_item(result)) == ["1", "3"]


def test_abstentions_joined_by_an_ampersand():
    result = check(load(OCT21))
    assert votes(by_item(result)["1"][0]) == {"bindel": "yes", "gregorich": "yes", "fink": "yes", "morgan": "yes",
                                              "kovarikmaxhimer": "abstain", "cadebauer": "abstain",
                                              "ramierzthomas": "absent"}


def test_the_suggested_motion_is_not_an_action_or_a_result():
    result = check(load(NOV18))
    item1 = [a for a in result["actions"] if a["itemNumber"] == "1"]
    assert len(item1) == 1 and item1[0]["text"] is None and item1[0]["motion"] == 1
    motion = result["motions"][0]
    assert motion["result"] is None and "Pass a motion" not in motion["quote"]
    assert votes(motion) == {"bindel": "yes", "cadebauer": "yes", "fink": "yes", "kovarikmaxhimer": "yes",
                             "ramierzthomas": "abstain", "gregorich": "absent", "morgan": "absent"}


def test_a_printed_result_after_the_votes_is_read():
    result = check(variant(load(NOV18), NOV18_VOTES, NOV18_VOTES + "\n    Action: Motion passed."))
    motion = result["motions"][0]
    assert result["exceptions"] == [] and motion["result"] == "Motion passed." and not motion["outcomeInferred"]


def test_a_vote_line_after_an_action_is_an_exception():
    data = variant(load(NOV18), NOV18_VOTES, NOV18_VOTES.replace("\n    Absent:", "\n    Action: Receive & File\n    Absent:"))
    result = check(data)
    assert result["motions"] == [] and [(e["block"], e["reason"]) for e in result["exceptions"]] == [
        ("item:1", "vote line outside a motion: 'Absent: Co-Chair Gregorich and Commissioner Morgan'")]


def test_a_present_member_without_a_vote_is_an_exception():
    result = check(variant(load(AUG19), AUG19_ITEM2_VOTES, AUG19_ITEM2_VOTES.replace("Gregorich, ", "")))
    assert [(e["block"], e["reason"]) for e in result["exceptions"]] == [("item:2", "Gregorich was present but has no vote on item 2")]
    assert "2" not in by_item(result)


def test_a_roll_call_phrase_the_parser_does_not_know_stores_nothing():
    data = variant(load(AUG19), "Chair Bindel participated remotely at above address,", "Chair Bindel attended by phone,")
    result = check(data)
    assert result["motions"] == [] and [e["block"] for e in result["exceptions"]] == ["roll-call"]
    assert "not understood" in result["exceptions"][0]["reason"]
    # An absent member cannot have participated remotely.
    data = variant(load(AUG19), "Absent: Commissioners Costigan, Kovarik-Maxhimer",
                   "Absent: Commissioners Costigan participated remotely, Kovarik-Maxhimer")
    assert [e["block"] for e in check(data)["exceptions"]] == ["roll-call"]


def test_south_lake_tahoe_s_own_format_does_not_read_these_minutes():
    """The two formats stay separate: slt-action-minutes fails these roll calls rather than misreading them."""
    for name in EXPECTED:
        data = load(name)
        result = vote_check.check(slt_action.parse(data["pages"], agenda=data["agenda_items"]), data["agenda_items"])
        assert result["motions"] == [] and [e["block"] for e in result["exceptions"]] == ["roll-call"]


# ---- the body's names list ("votes.names") ---------------------------------------------------------------------------

def test_the_registry_spells_a_misprinted_commissioner_as_she_is_named():
    """The roll calls print "Ramierz -Thomas"; the registry's ``names`` puts Ramirez-Thomas in the roster, so a later
    correct spelling is the same member, and the vote lines' "Ramirez Thomas" still find her."""
    bound = agency_formats()["slt-parks-recreation-commission"]
    assert bound.version.startswith(slt_action.COMMISSION_VERSION + "+names-")
    for name in EXPECTED:
        data = load(name)
        result = vote_check.check(bound.parse(data["pages"], agenda=data["agenda_items"]), data["agenda_items"])
        assert result["exceptions"] == []
        assert (len(result["attendance"]), len(result["motions"]), sum(len(m["votes"]) for m in result["motions"]),
                len(result["actions"])) == EXPECTED[name]
        keys = {a["key"]: a["name"] for a in result["attendance"]}
        assert keys.get("ramirezthomas") == "Ramirez-Thomas" and "ramierzthomas" not in keys
        assert all(v["key"] != "ramierzthomas" for m in result["motions"] for v in m["votes"])
    nov = vote_check.check(bound.parse(load(NOV18)["pages"], agenda=load(NOV18)["agenda_items"]),
                           load(NOV18)["agenda_items"])
    assert votes(nov["motions"][0])["ramirezthomas"] == "abstain"
    # The text stays as printed.
    assert "Ramierz -Thomas" in bound.parse(load(NOV18)["pages"], agenda=load(NOV18)["agenda_items"])["rollCall"]["text"]


def test_names_must_map_a_printed_spelling_to_a_name():
    base = {"id": "x", "votes": {"format": "slt-commission-action-minutes"}}
    check_config({**base, "votes": {**base["votes"], "names": {"Ramierz-Thomas": "Ramirez-Thomas"}}})
    for bad in ({"Ramierz-Thomas": ""}, ["Ramierz-Thomas"], {" ": "Ramirez-Thomas"}):
        with pytest.raises(ValueError, match="names must map"):
            check_config({**base, "votes": {**base["votes"], "names": bad}})
