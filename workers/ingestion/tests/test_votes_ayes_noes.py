"""Formats ``ayes-noes-lists`` (TDPUD, TTSA, TFHD) and ``upon-motion-ayes-noes`` (North Tahoe Fire): parse-level tests,
no database and no model (IDEA-021)."""
import copy
import json
from pathlib import Path

import pytest

from tahoe_ingest import vote_check
from tahoe_ingest.vote_formats import REGISTRY, ayes_noes

FIXTURES = Path(__file__).resolve().parents[3] / "tests/fixtures/minutes"
TDPUD_JUL1, TDPUD_SEP2, TDPUD_OCT7 = "tdpud-2026-07-01", "tdpud-2026-09-02", "tdpud-2026-10-07"
TFHD_SEP24, TFHD_OCT22, TFHD_NOV19 = "tfhd-2026-09-24", "tfhd-2026-10-22", "tfhd-2026-11-19"
TTSA_OCT21, TTSA_NOV18 = "ttsa-2026-10-21", "ttsa-2026-11-18"
NTF_JUN23, NTF_JUL28, NTF_AUG25 = "north-tahoe-fire-2026-06-23", "north-tahoe-fire-2026-07-28", "north-tahoe-fire-2026-08-25"
PARSERS = {"tdpud": ayes_noes.parse, "tfhd": ayes_noes.parse, "ttsa": ayes_noes.parse,
           "north-tahoe-fire": ayes_noes.parse_upon}
NARRATIVE = ("region:vote reported in narrative", "region")
REPEATED = "a number with another item of this agenda"
# Per fixture: attendance rows, motions, votes, item actions, and the exceptions (block, kind) left on purpose.
EXPECTED = {
    TDPUD_JUL1: (5, 5, 25, 8, []),
    TDPUD_SEP2: (5, 10, 50, 13, []),
    TDPUD_OCT7: (5, 5, 25, 7, [NARRATIVE]),
    TFHD_SEP24: (5, 1, 5, 1, [NARRATIVE]),
    TFHD_OCT22: (5, 7, 35, 12, [NARRATIVE, ("item:15.6", "item")]),
    TFHD_NOV19: (5, 5, 25, 8, [NARRATIVE]),
    TTSA_OCT21: (5, 0, 0, 0, [("region:REVIEW AND ADOPT AGENDA", "region"), ("region:consent", "region"),
                              ("region:item:1#3", "region"), ("region:item:3", "region")]),
    TTSA_NOV18: (5, 0, 0, 0, [("region:item:1", "region"), ("region:consent", "region"),
                              ("region:item:1#4", "region"), ("region:item:2#2", "region")]),
    NTF_JUN23: (5, 6, 30, 6, [("region:motion after items 12.2, 12.3, 12.4", "region")]),
    NTF_JUL28: (5, 1, 5, 1, []),
    NTF_AUG25: (5, 4, 20, 4, [("region:motion after items 12.2, 12.3, 12.4", "region"),
                              ("region:18. Discussion and Possible Action on the Employment Agreeme", "region")]),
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


def parse(data: dict) -> dict:
    return PARSERS[data["meeting"]["agency_id"]](data["pages"], agenda=data["agenda_items"])


def check(data: dict, agenda: list[dict] | None = None) -> dict:
    agenda = data["agenda_items"] if agenda is None else agenda
    return vote_check.check(PARSERS[data["meeting"]["agency_id"]](data["pages"], agenda=agenda), agenda)


def motion(result: dict, item: str) -> dict:
    found = [m for m in result["motions"] if m["itemNumber"] == item and m["scope"] == "item"]
    assert len(found) == 1, (item, [m["itemNumber"] for m in result["motions"]])
    return found[0]


def consent_motion(result: dict) -> dict:
    found = [m for m in result["motions"] if m["scope"] == "consent"]
    assert len(found) == 1
    return found[0]


def votes(m: dict, item: str | None = None) -> dict[str, list[str]]:
    """{vote: [printed names]} for one motion, as it applies to ``item`` (consent exceptions applied)."""
    found: dict[str, list[str]] = {}
    for v in vote_check.resolved_item_votes(m["votes"], item):
        found.setdefault(v["vote"], []).append(v["name"])
    return {k: sorted(v) for k, v in found.items()}


def reasons(result: dict) -> dict[str, str]:
    return {e["block"]: e["reason"] for e in result["exceptions"]}


def test_formats_are_registered():
    assert REGISTRY["ayes-noes-lists"].version == ayes_noes.VERSION
    assert REGISTRY["upon-motion-ayes-noes"].version == ayes_noes.UPON_VERSION
    assert REGISTRY["ayes-noes-lists"].parse is ayes_noes.parse


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_each_fixture_parses_and_validates_with_only_the_expected_exceptions(name):
    result = check(load(name))
    votes_stored = sum(len(m["votes"]) for m in result["motions"])
    attendance, motions, vote_count, actions, exceptions = EXPECTED[name]
    assert (len(result["attendance"]), len(result["motions"]), votes_stored, len(result["actions"])) == (
        attendance, motions, vote_count, actions), reasons(result)
    assert sorted((e["block"], e["kind"]) for e in result["exceptions"]) == sorted(exceptions), reasons(result)
    assert all(m["method"] == "parser" and not m["derived"] for m in result["motions"])
    assert all(m["outcome"] == "passed" for m in result["motions"])


# ---- TDPUD ----------------------------------------------------------------------------------------------------------

def test_tdpud_roll_call_reads_full_names_titles_and_the_absent_line_after_the_staff():
    result = check(load(TDPUD_JUL1))
    people = {(a["name"], a["title"], a["present"]) for a in result["attendance"]}
    assert people == {("Jeff Bender", None, True), ("Steve Randall", None, True), ("Christa Finn", None, True),
                      ("Courtney Murrell", "Vice President", True), ("Tony Laliotis", "Board President", False)}


def test_tdpud_recusal_note_naming_items_records_the_member_recused_on_those_items_only():
    result = check(load(TDPUD_JUL1))
    for item in ("14", "15"):
        assert votes(motion(result, item)) == {"yes": ["Finn", "Murrell", "Randall"], "absent": ["Laliotis"],
                                               "recused": ["Bender"]}
        assert "recused himself for financial interest from items 14 and 15" in motion(result, item)["quote"]
    assert votes(motion(result, "13")) == {"yes": ["Bender", "Finn", "Murrell", "Randall"], "absent": ["Laliotis"]}


def test_tdpud_recusal_contradicted_by_the_vote_lists_is_an_exception():
    data = variant(load(TDPUD_JUL1), "AYES:      Randall, Finn, and Murrell\n      NAYS:      none\n      ABSTAIN: none\n"
                   "      ABSENT:    Laliotis\n      Motion passed.\n\n15.",
                   "AYES:      Bender, Randall, Finn, and Murrell\n      NAYS:      none\n      ABSTAIN: none\n"
                   "      ABSENT:    Laliotis\n      Motion passed.\n\n15.")
    result = check(data)
    assert "noted as recused from item 14 but is listed yes" in reasons(result)["item:14"]
    assert [m["itemNumber"] for m in result["motions"] if m["itemNumber"] == "14"] == []


def test_tdpud_consent_motion_naming_its_items_leaves_the_pulled_item_to_its_own_motion():
    result = check(load(TDPUD_OCT7))
    consent = consent_motion(result)
    covered = sorted(a["itemNumber"] for a in result["actions"] if a["motion"] == consent["ordinal"])
    assert covered == ["10", "11", "9"]
    own = motion(result, "12")
    assert (own["mover"]["name"], own["seconder"]["name"]) == ("Randall", "Bender")
    assert [a["motion"] for a in result["actions"] if a["itemNumber"] == "12"] == [own["ordinal"]]


def test_tdpud_item_heard_out_of_agenda_order_keeps_its_number():
    result = check(load(TDPUD_OCT7))
    late = motion(result, "14")
    assert (late["mover"]["name"], late["seconder"]["name"]) == ("Bender", "Murrell")
    assert [m["itemNumber"] for m in result["motions"]] == [None, "12", "13", "15", "14"]
    assert motion(result, "13")["seconder"] == {"key": "courtney murrell", "name": "Murrel"}  # one letter off, kept as printed
    assert {"kind": "Resolution", "number": "2026-17"} in [r for a in result["actions"] if a["itemNumber"] == "14"
                                                          for r in a["records"]]


def test_tdpud_closed_session_vote_reported_in_narrative_is_logged_never_stored_or_sent():
    result = check(load(TDPUD_OCT7))
    [exception] = result["exceptions"]
    assert exception["kind"] == "region"  # votes.py sends only roll-call, consent, and item exceptions to Claude
    assert "Randall, and Laliotis voted to approve a motion" in exception["text"]
    assert not [a for a in result["actions"] if a["itemNumber"] == "6"]


def test_tdpud_two_absent_members_and_lists_split_across_a_page_break():
    result = check(load(TDPUD_SEP2))
    assert [m["itemNumber"] for m in result["motions"]] == [None] + [str(n) for n in range(12, 21)]
    assert sorted(a["name"] for a in result["attendance"] if not a["present"]) == ["Courtney Murrell", "Jeff Bender"]
    for m in result["motions"]:
        assert votes(m, m["itemNumber"]) == {"yes": ["Finn", "Laliotis", "Randall"], "absent": ["Bender", "Murrell"]}
    assert "ABSTAIN: none\nABSENT: Bender, Murrell" in motion(result, "14")["quote"]


def test_tdpud_text_after_the_adjournment_is_never_read():
    data = load(TDPUD_SEP2)
    data["pages"][-1]["text"] += "\n\n12. Treasurer's Report\n      ACTION:    Motion made by Director Smith to approve, " \
                                 "seconded by Director Jones.\n      AYES:      Smith, Jones\n      Motion passed.\n"
    data["pages"].append({"page_number": 53, "text": "AYES: Bender\nNAYS: Randall\nMotion passed."})
    assert check(data) == check(load(TDPUD_SEP2))


def test_tdpud_recusal_from_a_consent_item_is_a_recused_vote_on_that_item_only():
    data = variant(load(TDPUD_OCT7), "Director Randall requested to pull item 12.",
                   "Director Randall requested to pull item 12. Director Finn recused herself from item 10.")
    result = check(data)
    consent = consent_motion(result)
    assert votes(consent, "10") == {"yes": ["Bender", "Laliotis", "Murrell", "Randall"], "recused": ["Finn"]}
    assert votes(consent, "9") == votes(consent, "11") == {"yes": ["Bender", "Finn", "Laliotis", "Murrell", "Randall"]}


def test_a_packet_page_that_begins_with_the_previous_minutes_adjournment_is_read_from_the_roll_call():
    data = load(TDPUD_OCT7)
    data["pages"][0]["text"] = "ADJOURNMENT\nMeeting adjourned at 9:26 p.m.\n\n" + data["pages"][0]["text"]

    def stored(result):  # what is stored, without line positions
        return ([(m["itemNumber"], m["mover"], m["seconder"], m["votes"], m["result"]) for m in result["motions"]],
                [(a["itemNumber"], a["motion"]) for a in result["actions"]], [e["block"] for e in result["exceptions"]])
    assert stored(check(data)) == stored(check(load(TDPUD_OCT7)))


def test_tdpud_consent_motion_naming_a_non_consent_item_is_an_exception():
    data = variant(load(TDPUD_OCT7), "Calendar items 9, 10, and 11 as presented", "Calendar items 9, 10, and 13 as presented")
    result = check(data)
    assert "names item 13, which is not a consent item" in reasons(result)["consent"]
    assert not [m for m in result["motions"] if m["scope"] == "consent"]


def test_tdpud_own_motion_for_an_item_that_was_not_pulled_is_an_exception():
    data = variant(load(TDPUD_OCT7), "Director Randall requested to pull item 12. No public comment was received.",
                   "No public comment was received.")
    data = variant(data, "Calendar items 9, 10, and 11 as presented", "Calendar as presented")
    result = check(data)
    assert "item 12 has its own motion in the consent section but was not pulled" in reasons(result)["consent"]
    assert not [m for m in result["motions"] if m["scope"] == "consent"]


def test_tdpud_name_not_in_the_roll_call_is_an_exception():
    data = variant(load(TDPUD_SEP2), "AYES:      Randall, Finn, Laliotis\n      NAYS:      none\n      ABSTAIN: none\n"
                   "      ABSENT:    Bender, Murrell\n      Motion passed.\n\nACTION ITEMS",
                   "AYES:      Randall, Finn, Laliotis, Smith\n      NAYS:      none\n      ABSTAIN: none\n"
                   "      ABSENT:    Bender, Murrell\n      Motion passed.\n\nACTION ITEMS")
    result = check(data)
    assert reasons(result)["consent"] == "'Smith' is not in the roll call"


def test_a_heading_whose_title_does_not_match_never_passes_its_motion_to_the_item_before():
    # "14. 2026 Mid-Year Financial Update" begins with a digit; were it not read as a heading, its motion would
    # be item 13's second motion. A numbered line with an agenda item's number but another title is a region.
    data = variant(load(TDPUD_SEP2), "14. 2026 Mid-Year Financial Update", "14. Mid-Year Budget Workshop")
    result = check(data)
    assert [m["itemNumber"] for m in result["motions"]].count("13") == 1
    assert "a motion under a heading that is not an agenda item" in reasons(result)["region:14. Mid-Year Budget Workshop"]
    assert all(m["itemNumber"] != "14" for m in result["motions"])


def test_a_motion_with_no_vote_lists_is_an_exception():
    data = variant(load(TDPUD_SEP2), "      AYES:      Randall, Finn, Laliotis\n      NAYS:      none\n      ABSTAIN: none\n"
                   "      ABSENT:    Bender, Murrell\n      Motion passed.\n\n13.", "\n13.")
    result = check(data)
    assert reasons(result)["item:12"] == "no vote lists after the motion"


# ---- TFHD -----------------------------------------------------------------------------------------------------------

def test_tfhd_roll_call_reads_name_then_office_pairs_and_remote_attendance():
    result = check(load(TFHD_OCT22))
    people = {(a["name"], a["title"], a["present"], a["remote"]) for a in result["attendance"]}
    assert people == {("Mary Brown", "Treasurer", True, True), ("Alyce Wong", "Secretary", True, False),
                      ("Robert Darzynkiewicz", "Vice Chair", True, False), ("Michael McGarry", "Chair", True, False),
                      ("Dale Chamblin", "Board Member", True, False)}


def test_tfhd_absent_line_reads_name_then_office_pairs():
    data = variant(load(TFHD_NOV19), "Michael McGarry, Chair; Dale Chamblin, Board Member\n",
                   "Michael McGarry, Chair\nAbsent: Dale Chamblin, Board Member\n")
    attendance = parse(data)["rollCall"]["attendance"]
    assert [(a["name"], a["title"], a["present"]) for a in attendance][-1] == ("Dale Chamblin", "Board Member", False)
    assert len(attendance) == 5


def test_tfhd_departure_before_a_vote_makes_the_member_absent_on_later_motions():
    result = check(load(TFHD_OCT22))
    for m in result["motions"]:
        assert votes(m, m["itemNumber"]) == {"yes": ["Chamblin", "Darzynkiewicz", "McGarry", "Wong"],
                                             "absent": ["Brown"]}


def test_tfhd_departure_not_noted_is_an_exception():
    data = variant(load(TFHD_OCT22), "Director Brown departed the meeting at 6:18 p.m.", "Discussion continued.")
    result = check(data)
    assert reasons(result)["item:8.1"] == "Mary Brown was present but has no vote on item 13.1"
    assert all(m["itemNumber"] != "13.1" for m in result["motions"])


def test_tfhd_stale_item_number_matches_its_item_by_title():
    result = check(load(TFHD_OCT22))
    mec = motion(result, "13.1")
    assert (mec["mover"]["name"], mec["seconder"]["name"]) == ("Wong", "Darzynkiewicz")
    assert "item:8.1: item printed as 8.1 matched to agenda item 13.1 by its title" in result["notes"]


def test_tfhd_motion_text_after_the_seconder_and_no_result_line_infers_the_outcome():
    result = check(load(TFHD_OCT22))
    grant = motion(result, "15.4")
    assert (grant["mover"]["name"], grant["seconder"]["name"]) == ("Darzynkiewicz", "Wong")
    assert grant["result"] is None and grant["outcome"] == "passed" and grant["outcomeInferred"]


def test_tfhd_mover_printed_as_a_number_is_an_exception():
    result = check(load(TFHD_OCT22))
    assert reasons(result)["item:15.6"] == "mover printed as 'Director 2026-07'"
    assert not [m for m in result["motions"] if m["itemNumber"] == "15.6"]


def test_tfhd_closed_session_counts_reported_in_narrative_are_logged():
    result = check(load(TFHD_NOV19))
    [exception] = result["exceptions"]
    assert exception["kind"] == "region" and "approved with a roll call vote of 5-0" in exception["text"]
    assert not [m for m in result["motions"] if m["itemNumber"] in ("5.1", "5.4", "8")]


def test_tfhd_one_line_per_member_and_a_misspelt_seconder():
    result = check(load(TFHD_NOV19))
    mec = motion(result, "13.1")
    assert mec["seconder"] == {"key": "robert darzynkiewicz", "name": "Darzykiewicz"}
    assert votes(mec) == {"yes": ["Brown", "Chamblin", "Darzynkiewicz", "McGarry", "Wong"]}
    assert "Chair McGarry – AYE" in mec["quote"]
    assert votes(motion(result, "16.3")) == {"yes": ["Brown", "Chamblin", "Darzynkiewicz", "McGarry", "Wong"]}


def test_tfhd_split_vote_in_one_line_per_member():
    data = variant(load(TFHD_NOV19), "    Director Brown – AYE\n    Director Chamblin – AYE\n    Director Darzynkiewicz – AYE\n"
                   "    Director Wong – AYE\n    Chair McGarry – AYE\n\n    16.2.",
                   "    Director Brown – NAY\n    Director Chamblin – AYE\n    Director Darzynkiewicz – ABSTAIN\n"
                   "    Director Wong – AYE\n    Chair McGarry – AYE\n\n    16.2.")
    result = check(data)
    split = motion(result, "16.1")
    assert votes(split) == {"yes": ["Chamblin", "McGarry", "Wong"], "no": ["Brown"], "abstain": ["Darzynkiewicz"]}
    assert split["outcome"] == "passed" and split["outcomeInferred"]


def test_tfhd_member_line_the_parser_does_not_read_is_an_exception():
    data = variant(load(TFHD_NOV19), "    Director Brown – AYE\n    Director Chamblin – AYE\n    Director Darzynkiewicz – AYE\n"
                   "    Director Wong – AYE\n    Chair McGarry – AYE\n\n    16.2.",
                   "    Director Brown – Present\n    Director Chamblin – AYE\n    Director Darzynkiewicz – AYE\n"
                   "    Director Wong – AYE\n    Chair McGarry – AYE\n\n    16.2.")
    result = check(data)
    assert reasons(result)["item:16.1"] == "vote line not understood: 'Director Brown – Present'"
    assert all(m["itemNumber"] != "16.1" for m in result["motions"])


def test_tfhd_motion_after_a_run_of_sub_items_belongs_to_the_one_item_it_names():
    result = check(load(TFHD_SEP24))
    [mec] = result["motions"]
    assert mec["itemNumber"] == "11.1"  # not 11.17, the last heading printed before it
    assert votes(mec) == {"yes": ["Brown", "Chamblin", "Darzynkiewicz", "McGarry", "Wong"]}


def test_tfhd_motion_after_a_run_of_sub_items_naming_none_of_them_is_logged():
    data = variant(load(TFHD_SEP24), "to approved the Medical Executive\n    Committee Consent Agenda as presented",
                   "to approve the items as\n    presented")
    result = check(data)
    assert not result["motions"]
    [run] = [e for e in result["exceptions"] if e["block"].startswith("region:motion after items 11.1, 11.2, 11.3")]
    assert run["kind"] == "region" and run["reason"].endswith("11.16, 11.17 and names none of them alone")


# ---- TTSA -----------------------------------------------------------------------------------------------------------

def test_ttsa_agenda_numbers_restart_in_each_section_so_nothing_is_stored_and_nothing_is_sent():
    for name in (TTSA_OCT21, TTSA_NOV18):
        result = check(load(name))
        assert not result["motions"] and not result["actions"]
        assert all(e["kind"] == "region" for e in result["exceptions"])
        assert any(REPEATED in e["reason"] for e in result["exceptions"])


def section(data: dict, *names: str) -> list[dict]:
    return [i for i in data["agenda_items"] if i["section"] in names]


def test_ttsa_ocr_copy_reads_semicolon_labels_merged_labels_and_an_abstention():
    data = load(TTSA_OCT21)
    agenda = [i for i in data["agenda_items"] if i["section"] == "Consent Calendar"
              or (i["section"] == "Regular Agenda" and i["number"] in ("3", "4"))]
    result = check(data, agenda)
    consent = consent_motion(result)  # "and President\nWilson NOES: None" and "ABSENT; None" read as labels
    assert votes(consent, "1") == {"yes": ["Clement", "Cox", "Hansford", "Wilkins", "Wilson"]}
    commendation = motion(result, "3")
    assert votes(commendation) == {"yes": ["Clement", "Hansford", "Wilkins", "Wilson"], "abstain": ["Cox"]}
    assert commendation["result"] == "Motion approved."
    assert ("Wilkins", "Clement") == (commendation["mover"]["name"], commendation["seconder"]["name"])  # "Wilkins. SECOND"


def test_ttsa_draft_watermark_remote_member_and_the_clerk_error_on_absence():
    data = load(TTSA_NOV18)
    result = check(data, section(data, "Regular Agenda"))
    people = {(a["name"], a["present"], a["remote"]) for a in result["attendance"]}
    assert people == {("Wilson", True, False), ("Clement", True, True), ("Hansford", True, False),
                      ("Toub", True, False), ("Wilkins", False, False)}  # "Toub" printed after a watermark "T"
    # VI.1 lists President Wilson under AYES and under ABSENT, where Wilkins was absent: rejected, not stored.
    assert reasons(result)["item:1"] == "'Wilson' is listed twice"
    lafco = motion(result, "2")
    assert votes(lafco) == {"yes": ["Clement", "Hansford", "Toub", "Wilson"], "absent": ["Wilkins"]}


def test_ttsa_seconder_printed_as_none_is_an_exception():
    data = variant(load(TTSA_NOV18), "SECOND by Director Hansford, to Recommend", "SECOND by None, to Recommend")
    result = check(data, section(data, "Regular Agenda"))
    assert reasons(result)["item:2"] == "seconder printed as 'None'"
    assert not result["motions"]


# ---- North Tahoe Fire -----------------------------------------------------------------------------------------------

def test_north_tahoe_fire_absent_directors_come_from_the_vote_lines_and_a_late_arrival_is_unplaced():
    data = load(NTF_AUG25)
    parsed = parse(data)
    assert parsed["presence"] == [{"name": "Ragan", "event": "arrived", "position": parsed["presence"][0]["position"],
                                   "block": None, "quote": "Ragan (arrived at 3:16 p.m.)"}]
    result = vote_check.check(parsed, data["agenda_items"])
    people = {(a["name"], a["present"]) for a in result["attendance"]}
    assert people == {("Baffone", True), ("Doyle", True), ("Fielding", True), ("Ragan", False), ("Kromydas", False)}
    assert votes(motion(result, "6")) == {"yes": ["Baffone", "Doyle", "Fielding"], "absent": ["Kromydas", "Ragan"]}
    eight = motion(result, "8")
    assert votes(eight) == {"yes": ["Baffone", "Doyle", "Fielding", "Ragan"], "absent": ["Kromydas"]}
    assert eight["seconder"]["name"] == "Ragan"
    assert [a["text"] for a in result["actions"] if a["itemNumber"] == "8"] == [
        ("The Board adopted Resolution 12-2026 in support of the El Dorado County Emergency Preparedness, Healthcare "
        "Access, and Wildfire Prevention Initiative.")]


def test_north_tahoe_fire_motion_covering_several_sub_items_and_an_item_missing_from_the_agenda_are_logged():
    result = check(load(NTF_AUG25))
    found = reasons(result)
    assert found["region:motion after items 12.2, 12.3, 12.4"] == ("the motion follows items 12.2, 12.3, 12.4 and "
                                                                    "names none of them alone")
    assert "a motion under a heading that is not an agenda item" in found[
        "region:18. Discussion and Possible Action on the Employment Agreeme"]
    assert not [m for m in result["motions"] if m["itemNumber"] in ("12.4", "13.1", "17", "18")]


def test_north_tahoe_fire_remote_director_and_an_absence_named_only_in_the_vote():
    result = check(load(NTF_JUL28))
    people = {(a["name"], a["present"], a["remote"]) for a in result["attendance"]}
    assert people == {("Baffone", True, True), ("Doyle", True, False), ("Kromydas", True, False),
                      ("Ragan", True, False), ("Fielding", False, False)}
    assert votes(motion(result, "2")) == {"yes": ["Baffone", "Doyle", "Kromydas", "Ragan"], "absent": ["Fielding"]}


def test_north_tahoe_fire_misspelt_mover_resolves_to_the_director():
    result = check(load(NTF_JUN23))
    assert motion(result, "9")["mover"] == {"key": "fielding", "name": "Fieldling"}


def test_north_tahoe_fire_count_word_that_disagrees_with_the_ayes_is_an_exception():
    data = variant(load(NTF_JUL28), "The vote was four in favor:", "The vote was five in favor:")
    result = check(data)
    assert reasons(result)["item:2"] == "the vote was five in favor, but 4 names are listed under Ayes"
    assert not result["motions"]


def test_north_tahoe_fire_present_director_listed_absent_without_a_note_is_an_exception():
    data = variant(load(NTF_JUN23), "The vote was five in favor:\n\n        Ayes:             Directors Baffone, Doyle, "
                   "Fielding, Kromydas, and Ragan\n        Noes:             None\n        Abstain:          None\n"
                   "        Absent:           None\n\n 6.",
                   "The vote was four in favor:\n\n        Ayes:             Directors Baffone, Doyle, Fielding, and "
                   "Kromydas\n        Noes:             None\n        Abstain:          None\n"
                   "        Absent:           Director Ragan\n\n 6.")
    result = check(data)
    assert reasons(result)["item:5"] == "Ragan was present but has no vote on item 5"
    assert not [m for m in result["motions"] if m["itemNumber"] == "5"]
