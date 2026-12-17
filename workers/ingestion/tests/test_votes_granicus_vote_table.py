"""Format ``granicus-vote-table`` (and ``-rtc``): Douglas County's transcribed Granicus minutes (IDEA-021).

Parse-level only: no database, no model. Each fixture is a real minutes document; deviations are made with ``variant``
and must become exceptions, never guessed votes.
"""
import copy
import json
from pathlib import Path

import pytest

from tahoe_ingest import vote_check
from tahoe_ingest import votes as votes_step
from tahoe_ingest.vote_formats import REGISTRY, check_config, granicus_vote_table

FIXTURES = Path(__file__).resolve().parents[3] / "tests/fixtures/minutes"
NOV5, OCT1, OCT15, NOV19 = ("douglas-commissioners-2026-11-05", "douglas-commissioners-2026-10-01",
                            "douglas-commissioners-2026-10-15", "douglas-commissioners-2026-11-19")
PC_OCT13, JOINT = "douglas-planning-2026-10-13", "douglas-transportation-2026-05-21"
BOARD, RTC = "granicus-vote-table", "granicus-vote-table-rtc"
SHERIFF = "'Dan Coverley' votes but is not on the COMMISSIONERS roll call (listed under STAFF PRESENT)"
# Per fixture and format: attendance rows, motions, votes, item actions, and the exceptions expected ({block: reason}).
EXPECTED = {
    (NOV5, BOARD): ((5, 7, 35, 27), {}),
    (OCT1, BOARD): ((5, 6, 30, 17), {"item:7": SHERIFF}),
    (OCT15, BOARD): ((5, 5, 25, 23), {
        "item:7.1": SHERIFF, "item:7.2": SHERIFF,
        "item:13": "Wesley Rice was present but is not named in the vote table on page 63"}),
    (NOV19, BOARD): ((5, 5, 25, 15), {"item:7": SHERIFF}),
    (PC_OCT13, BOARD): ((6, 4, 24, 5), {
        "title:APPROVAL OF AGENDA": "heading 'APPROVAL OF AGENDA' does not match a stored agenda item",
        "title:APPROVAL OF MINUTES": "heading 'APPROVAL OF MINUTES' does not match a stored agenda item"}),
    (JOINT, RTC): ((3, 4, 12, 4), {}),
    (JOINT, BOARD): ((5, 5, 25, 23), {
        "item:12": "Danny Tarkanian was present but is not named in the vote table on page 38"}),
}


def load(name: str) -> dict:
    return json.loads((FIXTURES / f"{name}.json").read_text())


def variant(data: dict, old: str, new: str) -> dict:
    """A copy of a fixture with one passage of its text changed (it must occur exactly once)."""
    data = copy.deepcopy(data)
    hits = [p for p in data["pages"] if old in p["text"]]
    assert len(hits) == 1 and hits[0]["text"].count(old) == 1, old
    hits[0]["text"] = hits[0]["text"].replace(old, new)
    return data


def check(data: dict, fmt: str = BOARD) -> dict:
    return vote_check.check(REGISTRY[fmt].parse(data["pages"], agenda=data["agenda_items"]), data["agenda_items"])


def counts(result: dict) -> tuple:
    return (len(result["attendance"]), len(result["motions"]), sum(len(m["votes"]) for m in result["motions"]),
            len(result["actions"]))


def votes(motion: dict) -> dict:
    return {v["key"]: v["vote"] for v in motion["votes"]}


def motions(result: dict, number: str | None) -> list[dict]:
    return [m for m in result["motions"] if m["itemNumber"] == number]


def exceptions(result: dict) -> dict:
    return {e["block"]: e["reason"] for e in result["exceptions"]}


# ---- every fixture --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize(("name", "fmt"), EXPECTED)
def test_each_fixture_gives_its_counts_and_only_the_expected_exceptions(name, fmt):
    result = check(load(name), fmt)
    found, expected = EXPECTED[(name, fmt)]
    assert counts(result) == found
    assert exceptions(result) == expected
    for motion in result["motions"]:
        assert motion["method"] == "parser" and not motion["derived"] and not motion["outcomeInferred"]
        assert motion["mover"] and motion["seconder"] and motion["mover"]["key"] != motion["seconder"]["key"]
        assert motion["outcome"] in ("passed", "failed")


def test_registry_names_both_formats_and_the_agency_entries_validate():
    assert REGISTRY[BOARD].version == granicus_vote_table.VERSION
    assert REGISTRY[RTC].version == granicus_vote_table.RTC_VERSION
    for fmt in (BOARD, RTC):
        check_config({"id": "douglas-commissioners", "votes": {"format": fmt}})


# ---- the Board of County Commissioners -----------------------------------------------------------------------------

def test_split_vote_and_vote_tables_wrapped_onto_a_second_line():
    result = check(load(NOV5))
    (split,) = motions(result, "13.1")
    assert votes(split) == {"wesley rice": "no", "sharla hales": "yes", "mark gardner": "yes",
                            "danny tarkanian": "yes", "nathan e tolbert": "yes"}
    assert split["result"] == "APPROVED" and split["outcome"] == "passed"
    assert split["mover"]["name"] == "Nathan E Tolbert" and split["seconder"]["name"] == "Danny Tarkanian"
    # "AYES: … Nathan" / "E Tolbert": the wrapped name is one member, not "Nathan" and "E Tolbert".
    (agenda,) = motions(result, "4")
    assert votes(agenda)["nathan e tolbert"] == "yes" and len(agenda["votes"]) == 5
    assert [a["text"] for a in result["actions"] if a["itemNumber"] == "4"] == ["Approve the agenda"]


def test_consent_motion_leaves_out_the_items_its_text_names():
    result = check(load(NOV5))
    (consent,) = [m for m in result["motions"] if m["scope"] == "consent"]
    covered = {a["itemNumber"] for a in result["actions"] if a["motion"] == consent["ordinal"]}
    # "with the notation of the omission of Item E listed on the agenda and Items L and N pulled from the agenda"
    assert covered == {f"9.{x}" for x in "ABCDFGHIJKMOPQRSTU"}
    assert not any(a["itemNumber"] in ("9.E", "9.L", "9.N") for a in result["actions"])
    # The Liquor Board item without the Sheriff present is the five commissioners' vote.
    (liquor,) = motions(result, "7")
    assert set(votes(liquor).values()) == {"yes"} and len(liquor["votes"]) == 5


def test_presentations_are_actions_without_a_vote():
    result = check(load(NOV5))
    held = [a for a in result["actions"] if a["text"] == "PRESENTATION HELD"]
    assert [a["itemNumber"] for a in held] == ["11.1", "11.2", "14"] and all(a["motion"] is None for a in held)


def test_a_member_absent_at_the_roll_call_is_absent_on_every_motion():
    result = check(load(NOV19))
    present = {a["key"]: (a["present"], a["remote"]) for a in result["attendance"]}
    assert present == {"nathan e tolbert": (True, False), "wesley rice": (True, True), "danny tarkanian": (True, True),
                       "sharla hales": (True, False), "mark gardner": (False, False)}
    assert all(votes(m)["mark gardner"] == "absent" for m in result["motions"])


def test_a_noted_late_arrival_is_absent_until_the_note():
    result = check(load(OCT1))
    hales = next(a for a in result["attendance"] if a["key"] == "sharla hales")
    assert hales["present"] is False and hales["remote"] is True
    assert [votes(m)["sharla hales"] for m in result["motions"]] == ["absent"] * 3 + ["yes"] * 3
    assert any("Sharla Hales: listed present at the roll call, joined the meeting later" in n for n in result["notes"])


def test_a_late_arrival_without_its_note_is_an_exception():
    data = variant(load(OCT1), "Commissioner Hales joined the meeting via Zoom.", "")
    result = check(data)
    assert "Sharla Hales was present but is not named" in exceptions(result)["item:4"]
    assert not motions(result, "4") and not any(a["itemNumber"] == "4" for a in result["actions"])


def test_the_sheriff_voting_on_the_liquor_board_is_an_exception_not_a_dropped_vote():
    result = check(load(OCT1))
    assert exceptions(result) == {"item:7": SHERIFF}
    assert not motions(result, "7") and not any(a["itemNumber"] == "7" for a in result["actions"])
    assert "Dan Coverley" not in {v["name"] for m in result["motions"] for v in m["votes"]}


def test_the_sheriffs_vote_is_never_sent_to_claude():
    # Claude's only way to make the motion validate would be to drop his vote, which would misstate the tally (it did,
    # once, in production on 2026-12-17).
    class NoClaude:
        def __getattr__(self, name):
            raise AssertionError("a voter outside the roll call is never sent to Claude")
    data = load(OCT1)
    parsed = REGISTRY[BOARD].parse(data["pages"], agenda=data["agenda_items"])
    read = votes_step.read_document(parsed, data["agenda_items"], claude=NoClaude(),
                               meeting={"id": data["meeting"]["id"], "local_date": None}, body="Board")
    assert [(e["block"], e["claudeCalled"], e["accepted"]) for e in read["exceptions"]] == [("item:7", False, False)]


def test_a_member_who_stepped_out_without_a_note_is_an_exception():
    # October 15, item 13: "[UNANIMOUS]" with four AYES; only the transcript says Commissioner Rice was "out".
    result = check(load(OCT15))
    assert exceptions(result)["item:13"] == "Wesley Rice was present but is not named in the vote table on page 63"
    assert not motions(result, "13") and not any(a["itemNumber"] == "13" for a in result["actions"])


def test_an_unnumbered_approval_of_the_agenda_is_stored_under_the_item_whose_whole_title_it_prints():
    # "APPROVAL OF AGENDA" also agrees with items 10 ("pulled from the consent agenda") and 14; only item 4 is titled
    # exactly so, which tells them apart.
    result = check(load(OCT15))
    assert not any(e["block"] == "title:APPROVAL OF AGENDA" for e in result["exceptions"])
    (motion,) = motions(result, "4")
    assert motion["mover"]["name"] == "Nathan E Tolbert" and len(motion["votes"]) == 5


# ---- the Planning Commission -----------------------------------------------------------------------------------------

def test_result_line_overrides_the_motion_texts_carried():
    result = check(load(PC_OCT13))
    tie, amendment = motions(result, "4")
    assert tie["result"] == "DENIED" and tie["outcome"] == "failed"
    assert (tie["tally"]["yes"], tie["tally"]["no"]) == (3, 3)
    assert votes(tie) == {"maureen casey": "yes", "kirk e walder": "yes", "james r mckalip": "yes",
                          "paul a bruno": "no", "laurie k lile": "no", "daniel m st john": "no"}
    assert (amendment["tally"]["yes"], amendment["tally"]["no"], amendment["outcome"]) == (2, 4, "failed")
    texts = [a["text"] for a in result["actions"] if a["itemNumber"] == "4"]
    assert texts[0].startswith("Approve Major Design Review") and not texts[0].endswith("carried.")


def test_items_heard_together_keep_the_motion_printed_under_each():
    result = check(load(PC_OCT13))
    (first,), (second,) = motions(result, "1"), motions(result, "2")
    assert first["quote"] == second["quote"] and votes(first) == votes(second)
    assert "item:2: the motion printed under item:1 is printed again here (items heard together); stored under each" \
        in result["notes"]
    assert [a["text"] for a in result["actions"] if a["itemNumber"] == "3"] == ["CONTINUED"]


def test_unnumbered_procedural_votes_are_logged_and_not_stored():
    result = check(load(PC_OCT13))
    logged = {e["block"]: e["kind"] for e in result["exceptions"]}
    assert logged == {"title:APPROVAL OF AGENDA": "region", "title:APPROVAL OF MINUTES": "region"}
    assert all(m["itemNumber"] in ("1", "2", "4") for m in result["motions"])


# ---- the Regional Transportation Commission in joint minutes ---------------------------------------------------------

def test_joint_minutes_store_only_the_transportation_commissions_motions():
    result = check(load(JOINT), RTC)
    assert {a["key"]: a["name"] for a in result["attendance"]} == {
        "mark gardner": "Mark Gardner", "kenneth miller": "Kenneth Miller", "wesley rice": "Wesley Rice"}
    assert [m["itemNumber"] for m in result["motions"]] == ["6.1", "6.2", "6.2", "7"]
    for motion in result["motions"]:
        assert votes(motion) == {"mark gardner": "yes", "wesley rice": "yes", "kenneth miller": "yes"}
    # Item 7 was voted once by each body; the Board's motion (Commissioners Hales, Tarkanian, Tolbert) is left out.
    (change_order,) = motions(result, "7")
    assert change_order["mover"]["name"] == "Kenneth W Miller"  # "Kenneth W Miller , Regional Transportation …"
    assert any(n.startswith("item:7: a motion of the COMMISSIONERS") for n in result["notes"])
    assert any(n.startswith("consent: a motion of the COMMISSIONERS") for n in result["notes"])
    assert not any(a["itemNumber"].startswith("10.") for a in result["actions"])  # the Board's consent calendar


def test_joint_minutes_read_for_the_board_leave_out_the_transportation_commission():
    result = check(load(JOINT), BOARD)
    assert [m["itemNumber"] for m in result["motions"]] == ["4", "7", "9", None, "13.1"]
    # "Wesley Rice, …, Nathan E" printed above "AYES:" and "Tolbert" on the label's line.
    for motion in motions(result, "4") + motions(result, "7"):
        assert set(votes(motion).values()) == {"yes"} and "nathan e tolbert" in votes(motion)
    assert sum(n.startswith("item:6.2: a motion of the REGIONAL TRANSPORTATION COMMISSIONERS")
               for n in result["notes"]) == 2


def test_the_rtc_format_needs_its_own_roll_call_list():
    data = variant(load(JOINT), "REGIONAL TRANSPORTATION COMMISSIONERS PRESENT:", "")
    result = check(data, RTC)
    assert result["motions"] == []
    assert result["exceptions"][0]["kind"] == "roll-call"


# ---- deviations become exceptions ------------------------------------------------------------------------------------

def test_a_wrapped_line_is_read_only_when_one_reading_names_known_members():
    nayes = "  AYES:                     Sharla Hales, Mark Gardner, Danny Tarkanian, Nathan E Tolbert"
    wrapped = variant(load(NOV5), nayes, "  AYES:                     Sharla Hales, Mark Gardner, Danny Tarkanian, "
                                         "Nathan\n                            E Tolbert")
    (split,) = motions(check(wrapped), "13.1")
    assert votes(split)["nathan e tolbert"] == "yes" and votes(split)["wesley rice"] == "no"
    unclear = variant(load(NOV5), nayes, "  AYES:                     Sharla Hales, Mark Gardner, Danny Tarkanian\n"
                                         "                            Nathan E Tolbert")
    result = check(unclear)
    assert exceptions(result) == {"item:13.1": "a wrapped line between AYES and NAYES could belong to either"}


def test_a_different_first_name_with_a_members_surname_is_an_exception():
    data = variant(load(NOV5), "  NAYES:                    Wesley Rice", "  NAYES:                    Dan Rice")
    result = check(data)
    assert exceptions(result) == {"item:13.1": "'Dan Rice' is printed where the roll call names 'Wesley Rice'"}


def test_a_voter_on_no_list_is_an_exception():
    data = variant(load(NOV5), "  NAYES:                    Wesley Rice", "  NAYES:                    John Smith")
    assert exceptions(check(data)) == {"item:13.1": "'John Smith' votes but is not on the COMMISSIONERS roll call"}


@pytest.mark.parametrize(("old", "new", "reason"), [
    ("  RESULT:                   APPROVED", "  RESULT:                   DENIED",
     "RESULT says 'DENIED' with more AYES than NAYES"),
    ("  RESULT:                   APPROVED", "  RESULT:                   APPROVED [UNANIMOUS]",
     "RESULT says 'APPROVED [UNANIMOUS]' but NAYES names 1"),
    ("  RESULT:                   APPROVED", "  RESULT:                   TABLED", "result 'TABLED' not understood"),
    ("  NAYES:                    Wesley Rice", "  NAYES:                    Wesley Rice\n  EXCUSED ABSENCE: None",
     "a vote table line not understood: 'EXCUSED ABSENCE: None'"),
    ("  NAYES:                    Wesley Rice", "  NAYES:                    Wesley Rice\n  AYES: Wesley Rice",
     "AYES is printed twice in one vote table"),
])
def test_a_table_that_contradicts_itself_or_is_not_understood_is_an_exception(old, new, reason):
    result = check(variant(load(NOV5), old, new))
    assert exceptions(result) == {"item:13.1": reason}
    assert not motions(result, "13.1") and not any(a["itemNumber"] == "13.1" for a in result["actions"])


def test_a_consent_motion_naming_other_items_than_the_agenda_is_an_exception():
    data = variant(load(NOV19), "Approve the Consent Calendar Items A-I; carried.",
                   "Approve the Consent Calendar Items A-H; carried.")
    result = check(data)
    assert exceptions(result)["consent"] == "consent motion covers items A-H, the agenda's consent items differ (9.I)"
    assert not [m for m in result["motions"] if m["scope"] == "consent"]
    data = variant(load(NOV5), "Items L and N pulled from the agenda", "Items L and N as amended by Commissioner Rice")
    assert exceptions(check(data))["consent"].startswith("consent motion 'Approve the Consent Calendar with the")


def test_a_misnumbered_item_heading_matched_by_title_or_not_at_all():
    # A stale number whose title agrees with one agenda item: stored under that item, with a note.
    data = variant(load(NOV5), "13.1 For possible action.", "13.7 For possible action.")
    result = check(data)
    assert len(motions(result, "13.1")) == 1 and not motions(result, "12")[1:]
    assert any("item printed as 13.7 matched to agenda item 13.1 by its title" in n for n in result["notes"])
    # A heading that matches nothing (and no section heading before it): the table after it is never given to the
    # item before, and that item stores nothing.
    page = next(p["text"] for p in data["pages"] if "13.7 For possible action." in p["text"])
    start = page.index("HUMAN RESOURCES")
    heading = page[start:page.index("Chairman Gardner read the agenda item", start)]
    data = variant(data, heading, "13.7 For possible action. Discussion of a parade on Main Street.\n\n")
    result = check(data)
    assert not motions(result, "13.1") and not motions(result, "12")
    assert exceptions(result)["item:12"].startswith("'13.7 For possible action. Discussion of a parade")
    assert not [a for a in result["actions"] if a["itemNumber"] == "12"]


def test_a_vote_result_with_no_motion_is_an_exception():
    data = variant(load(PC_OCT13), " RESULT:            CONTINUED", " RESULT:            APPROVED [UNANIMOUS]")
    result = check(data)
    assert exceptions(result)["item:3"] == "a vote result with no MOTION TO: 'APPROVED [UNANIMOUS]'"
    assert not any(a["itemNumber"] == "3" for a in result["actions"])
