"""Votes from TRPA minutes, format ``trpa-ayes-nays`` (IDEA-021 phase 3): parse-level tests, no database or model."""
import copy
import json
from pathlib import Path

import pytest

from tahoe_ingest import vote_check
from tahoe_ingest.vote_formats import REGISTRY, trpa

FIXTURES = Path(__file__).resolve().parents[3] / "tests/fixtures/minutes"
GB_JUL22, GB_AUG26, GB_SEP23, GB_NOV18 = ("trpa-governing-2026-07-22", "trpa-governing-2026-08-26",
                                          "trpa-governing-2026-09-23", "trpa-governing-2026-11-18")
APC_MAY13, APC_JUL8 = "trpa-advisory-2026-05-13", "trpa-advisory-2026-07-08"
# Per fixture: attendance rows, motions, votes, item actions, and the exceptions expected (block, part of the reason).
EXPECTED = {
    GB_JUL22: (15, 2, 30, 5, []),
    GB_AUG26: (15, 2, 30, 5, []),
    GB_SEP23: (15, 2, 30, 4, [("item:7.A", "'US Forest Service representative' not understood")]),
    GB_NOV18: (16, 0, 0, 2, [("consent", "Rice was present but has no vote"),
                             ("item:7.A", "Rice was present but has no vote")]),
    APC_MAY13: (19, 2, 38, 4, [("item:3", "does not match a stored agenda item"),
                               ("item:4.B", "Ferris was present but has no vote")]),
    APC_JUL8: (19, 0, 0, 1, [("item:3", "does not match a stored agenda item"),
                             ("item:4.C", "Alling was present but has no vote")]),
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


def read(data: dict) -> dict:
    return vote_check.check(trpa.parse(data["pages"], agenda=data["agenda_items"]), data["agenda_items"])


def votes(motion: dict) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for vote in motion["votes"]:
        found.setdefault(vote["vote"], []).append(vote["name"])
    return {k: sorted(v) for k, v in found.items()}


def exceptions(result: dict) -> list[tuple[str, str]]:
    return [(e["block"], e["reason"]) for e in result["exceptions"]]


def test_format_is_registered():
    assert REGISTRY["trpa-ayes-nays"].version == trpa.VERSION
    assert REGISTRY["trpa-ayes-nays"].parse is trpa.parse


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_fixture_counts(name):
    data = load(name)
    result = read(data)
    attendance, motions, n_votes, actions, expected = EXPECTED[name]
    assert len(result["attendance"]) == attendance
    assert len(result["motions"]) == motions
    assert sum(len(m["votes"]) for m in result["motions"]) == n_votes
    assert len(result["actions"]) == actions
    found = exceptions(result)
    assert len(found) == len(expected), found
    for (block, reason), (want_block, want) in zip(found, expected):
        assert block == want_block and want in reason, (block, reason)
    assert all(not m["derived"] for m in result["motions"])
    # The parse is deterministic.
    assert trpa.parse(data["pages"], agenda=data["agenda_items"]) == trpa.parse(data["pages"],
                                                                                agenda=data["agenda_items"])


# ---- the roll call ---------------------------------------------------------------------------------------------------

def test_roll_call_alternates_and_absent_alternate():
    """"Mr. Rodriquez (for Mr. Aguilar)" sits for a member; "Mr. Tolbert (for Mr. Rice)" is an alternate listed absent.
    Draft watermark letters and a stray "2." between the two lists are passed over."""
    parsed = trpa.parse(load(GB_JUL22)["pages"], agenda=load(GB_JUL22)["agenda_items"])
    members = {m["name"]: m for m in parsed["rollCall"]["attendance"]}
    assert members["Rodriquez"]["satFor"] == "Aguilar" and members["Rodriquez"]["present"]
    assert members["Tolbert"] == {"name": "Tolbert", "title": None, "present": False, "remote": False,
                                  "satFor": "Rice"}
    assert not members["Hays"]["present"]
    assert "Aguilar" not in members and "Rice" not in members
    assert sum(m["present"] for m in members.values()) == 13


def test_roll_call_substitution_part_way_through():
    """"Ms. Laine (Mr. Ferry for Ms. Laine, 11:00 a.m.)": neither time can be placed against a motion, so both are
    uncertain for every motion (a vote is read if printed, none is required)."""
    data = load(GB_NOV18)
    parsed = trpa.parse(data["pages"], agenda=data["agenda_items"])
    members = {m["name"]: m for m in parsed["rollCall"]["attendance"]}
    assert members["Holloway"]["satFor"] == "Gustafson"
    assert members["Ferry"]["satFor"] == "Laine" and members["Ferry"]["present"]
    assert [(p["name"], p["event"], p["block"]) for p in parsed["presence"]] == [("Laine", "left", None),
                                                                                  ("Ferry", "arrived", None)]


def test_roll_call_late_arrivals_titles_and_alternates_on_the_apc():
    data = load(APC_JUL8)
    parsed = trpa.parse(data["pages"], agenda=data["agenda_items"])
    members = {m["name"]: m for m in parsed["rollCall"]["attendance"]}
    assert members["Smokey"]["title"] == "Chairman" and members["Smokey"]["present"]
    assert members["Drennan"]["title"] == "Chief" and not members["Drennan"]["present"]
    assert members["Sullivan"]["satFor"] == "Ferris"
    assert {p["name"] for p in parsed["presence"] if p["event"] == "arrived" and p["block"] is None} == {
        "Altman", "Teshara", "Hitchcock"}


def test_member_listed_present_and_absent_fails_the_roll_call():
    """The March 11 APC minutes list Mr. Teshara both present and absent: nothing of the meeting is stored."""
    data = variant(load(APC_MAY13), "Members absent: Mr. Alling,", "Members absent: Mr. Teshara, Mr. Alling,")
    result = read(data)
    assert exceptions(result) == [("roll-call", "roll call names a member twice")]
    assert not result["motions"] and not result["attendance"]


def test_unknown_roll_call_note_fails_the_roll_call():
    data = variant(load(APC_JUL8), "Mr. Altman (arr. 9:42. a.m.)", "Mr. Altman (by phone from 10 a.m.)")
    result = read(data)
    assert exceptions(result) == [("roll-call", "roll call note '(by phone from 10 a.m.)' not understood")]


# ---- motions ---------------------------------------------------------------------------------------------------------

def test_consent_calendar_with_numbered_items_matched_by_title():
    """August 26 prints the consent items "1.", "2.", "3." where the agenda has 6.A to 6.C; each is matched by its
    title and carries the consent motion."""
    result = read(load(GB_AUG26))
    consent, resolution = result["motions"]
    assert consent["scope"] == "consent" and consent["mover"]["name"] == "Aldean" and consent["seconder"] is None
    assert consent["outcome"] == "passed" and not consent["outcomeInferred"]
    assert votes(consent) == {"yes": sorted(["Aldean", "Rodriguez", "Bass", "Cannata", "Faustinos", "Gustafson",
                                             "Guthreau", "Hill", "Hoenigman", "Kieckhefer", "Laine", "Leumer",
                                             "Tolbert", "Williamson"]), "absent": ["Hays"]}
    assert [a["itemNumber"] for a in result["actions"] if a["motion"] == consent["ordinal"]] == ["6.A", "6.B", "6.C"]
    assert resolution["itemNumber"] == "7.A" and resolution["result"] == "Motion carried."
    action = next(a for a in result["actions"] if a["motion"] == resolution["ordinal"])
    assert action["text"].startswith("Ms. Laine made a motion to approve the Resolution Recognizing")
    assert action["text"].endswith("Motion carried.")


def test_alternate_suffix_in_vote_lists_is_kept_in_the_quote():
    result = read(load(GB_JUL22))
    consent = result["motions"][0]
    assert "Mr. Rodriquez (for Mr. Aguilar)" in consent["quote"]
    assert "Absent: Mr. Tolbert (for Mr. Rice)" in consent["quote"]
    assert votes(consent)["absent"] == ["Hays", "Tolbert"]


def test_alternate_listed_for_another_member_is_an_exception():
    old = ("Mr. Kieckhefer, Ms. Laine, Ms. Leumer, Mr.\n       Tolbert (for Mr. Rice), Ms. Williamson\n\n"
           "       Motion carried.\n\n7.")
    data = variant(load(GB_AUG26), old, old.replace("(for Mr. Rice)", "(for Mr. Bass)"))
    result = read(data)
    assert exceptions(result) == [("consent", "Tolbert is listed for Bass, which the roll call does not say")]
    assert [m["itemNumber"] for m in result["motions"]] == ["7.A"]


def test_member_absent_from_the_meeting_is_read_absent_when_no_list_names_them():
    """The lists leave out the non-voting Presidential appointee; the roll call lists her absent, so she is absent.
    A member the roll call lists absent who appears in a vote list is an exception, never moved."""
    result = read(load(GB_SEP23))
    assert all(votes(m)["absent"] == ["Hays"] for m in result["motions"])
    data = variant(load(GB_SEP23), "Ayes: Mr. Tolbert\n", "Ayes: Mr. Tolbert, Ms. Hays\n")
    assert ("item:8.A", "Hays was absent but is listed yes") in exceptions(read(data))


def test_failed_split_vote_after_a_withdrawn_motion():
    result = read(load(GB_SEP23))
    appeal = next(m for m in result["motions"] if m["itemNumber"] == "8.A")
    assert appeal["mover"]["name"] == "Tolbert" and appeal["seconder"] is None
    assert appeal["outcome"] == "failed" and appeal["result"] == "Motion Failed."
    assert votes(appeal)["yes"] == ["Tolbert"] and len(votes(appeal)["no"]) == 13
    assert (appeal["tally"]["yes"], appeal["tally"]["no"], appeal["tally"]["absent"]) == (1, 13, 1)
    assert any("withdrawn motion was left out" in n and "Ms. Laine made a motion to deny" in n for n in result["notes"])


def test_tmpo_consent_calendar_is_kept_apart_from_the_trpa_consent():
    """The TMPO's consent item (7.A) is pulled from the TRPA consent motion and gets its own motion; on September 23
    its Absent list names a seat outside the roll call, so it is an exception and the TRPA consent still stands."""
    data = load(GB_SEP23)
    parsed = trpa.parse(data["pages"], agenda=data["agenda_items"])
    consent = next(b for b in parsed["blocks"] if b["key"] == "consent")
    assert consent["pulled"] == ["7.A"]
    result = read(data)
    covered = [a["itemNumber"] for a in result["actions"] if a["motion"] == result["motions"][0]["ordinal"]]
    assert covered == ["6.A", "6.B"]
    fixed = variant(data, "        Absent: US Forest Service representative\n", "")
    result = read(fixed)
    assert not result["exceptions"]
    tmpo = next(m for m in result["motions"] if m["itemNumber"] == "7.A")
    assert tmpo["scope"] == "item" and tmpo["mover"]["name"] == "Hill" and len(votes(tmpo)["yes"]) == 14


def test_vote_list_contradicting_the_roll_call_is_an_exception():
    """November 18: the roll call lists Mr. Rice present, both consent votes list him absent with no departure noted.
    Nothing is stored for either; with the lists agreeing, both are read."""
    result = read(load(GB_NOV18))
    assert not result["motions"]
    old = ("Mr. Hoenigman, Mr. Kieckhefer, Ms. Laine\n\n    Absent: Ms. Leumer, Mr. Rice, Ms. Williamson\n"
           "    Motion carried.")
    data = variant(load(GB_NOV18), old, "Mr. Hoenigman, Mr. Kieckhefer, Ms. Laine, Mr. Rice\n\n"
                                        "    Absent: Ms. Leumer, Ms. Williamson\n    Motion carried.")
    result = read(data)
    consent = result["motions"][0]
    assert consent["scope"] == "consent" and "Rice" in votes(consent)["yes"]
    # Laine, who left part way through, and Ferry, who took her seat, need no vote; Laine's printed one is kept.
    assert "Laine" in votes(consent)["yes"] and "Ferry" not in str(votes(consent))
    assert exceptions(result) == [("item:7.A", "Rice was present but has no vote on item 7.A")]


def test_file_name_heading_is_matched_by_title():
    """"Best in Basin Awards.pdf" prints no letter; the block gives no number and vote_check matches it by title."""
    data = load(GB_NOV18)
    parsed = trpa.parse(data["pages"], agenda=data["agenda_items"])
    block = next(b for b in parsed["blocks"] if b["key"].startswith("title:Best in Basin"))
    assert block["number"] is None and block["title"] == "Best in Basin Awards"
    assert vote_check.AgendaItems(data["agenda_items"]).match(None, block["title"]) == ("8.A", None)


def test_voice_votes_name_nobody():
    """A voice vote is an action without a vote under its item; the TRPA/TMPO switches are notes only."""
    result = read(load(GB_NOV18))
    minutes = next(a for a in result["actions"] if a["itemNumber"] == "5.A")
    assert minutes["motion"] is None
    assert minutes["text"] == ("Ms. Aldean made a motion to approve the October 28, 2026 minutes as presented. "
                               "Motion carried by voice vote.")
    assert sum("adjourn as the TRPA and convene as the TMPO" in n for n in result["notes"]) == 1
    assert not any("adjourn" in (a["text"] or "") for a in result["actions"])


def test_minutes_approval_moved_inside_a_sentence():
    result = read(load(GB_JUL22))
    minutes = next(a for a in result["actions"] if a["itemNumber"] == "5.A")
    assert minutes["motion"] is None and minutes["text"].startswith("Ms. Aldean said she submitted")
    assert minutes["text"].endswith("Motion carried-voice vote.")


def test_two_motions_on_one_item_with_seconder_and_abstention():
    result = read(load(APC_MAY13))
    first, second = result["motions"]
    assert first["itemNumber"] == second["itemNumber"] == "4.A"
    assert (first["mover"]["name"], first["seconder"]["name"]) == ("Hitchcock", "Young")
    assert "Mr. Young seconded the motion." in first["quote"]
    assert len(votes(first)["yes"]) == 14 and "abstain" not in votes(first)
    assert votes(second)["abstain"] == ["Erlich"] and len(votes(second)["yes"]) == 13
    assert votes(second)["absent"] == ["Alling", "Drennan", "Drew", "Hill", "Smokey"]
    # "Ordinance 2026- __" is printed with its number blank.
    assert [r for a in result["actions"] if a["itemNumber"] == "4.A" for r in a["records"]] == [
        {"kind": "Ordinance", "number": None}]


def test_minutes_approval_with_only_abstentions_is_not_stored():
    """"Abstentions: …" and "Motion passed." with no Ayes list, under "DISPOSITION OF MINUTES", which matches no
    agenda item: logged outside any item, never guessed as all-but-the-abstainers."""
    result = read(load(APC_JUL8))
    found = next(e for e in result["exceptions"] if e["block"] == "item:3")
    assert found["kind"] == "region" and "Abstentions: Ms. Sullivan, Mr. Alling" in found["text"]


def test_lists_that_do_not_cover_everyone_present_are_exceptions():
    """July 8, 4.C: 13 ayes and one nay of 17 present; Alling's early departure is noted only after the vote. May 13,
    4.B: Young and Ferris are missing from both lists. Neither is stored, but the motion's printed text is."""
    result = read(load(APC_JUL8))
    assert not result["motions"]
    action = result["actions"][0]
    assert action["itemNumber"] == "4.C" and action["motion"] is None and action["text"].endswith("Motion passed.")
    result = read(load(APC_MAY13))
    assert {m["itemNumber"] for m in result["motions"]} == {"4.A"}


def test_roman_section_in_agenda_item_anchor():
    """"Agenda Item No. IV.A." (March 11) is item 4.A."""
    data = variant(load(APC_MAY13), "Agenda Item No 4.A.", "Agenda Item No. IV.A.")
    parsed = trpa.parse(data["pages"], agenda=data["agenda_items"])
    assert any(b["key"] == "item:4.A" and b["number"] == "4.A" for b in parsed["blocks"])
    assert len(read(data)["motions"]) == 2


# ---- deviations become exceptions ------------------------------------------------------------------------------------

def test_vote_list_without_a_mover_is_an_exception():
    data = variant(load(GB_SEP23), "    Mr. Tolbert made a motion to grant the appeal.\n", "")
    result = read(data)
    assert ("item:8.A", "a vote list outside a motion: 'Ayes: Mr. Tolbert'") in exceptions(result)
    assert not any(m["itemNumber"] == "8.A" for m in result["motions"])


def test_result_without_vote_lists_is_an_exception():
    old = ("       Ayes: Ms. Aldean, Mr. Rodriguez (for Mr. Aguilar), Mr. Bass, Mr. Cannata, Ms. Faustinos, Ms.\n"
           "       Gustafson, Mr. Guthreau, Ms. Hill, Mr. Hoenigman, Mr. Kieckhefer, Ms. Laine, Ms. Leumer, Mr.\n"
           "       Tolbert (for Mr. Rice), Ms. Williamson\n\n       Motion carried.\n\n8.")
    data = variant(load(GB_AUG26), old, "       Motion carried.\n\n8.")
    result = read(data)
    assert exceptions(result) == [("item:7.A", "a motion result with no vote list: 'Motion carried.'")]


def test_unread_vote_name_is_an_exception():
    data = variant(load(GB_SEP23), "Ayes: Mr. Tolbert\n", "Ayes: Mr. Tolbert, the Chair's designee\n")
    assert ("item:8.A", "vote name \"the Chair's designee\" not understood") in exceptions(read(data))


def test_motion_with_no_recorded_vote_is_an_exception():
    old = "    Ms. Laine withdrew her motion.\n"
    data = variant(load(GB_SEP23), old, "")
    assert ("item:8.A", "a motion with no recorded vote before the next motion") in exceptions(read(data))


def test_name_not_in_the_roll_call_is_an_exception():
    data = variant(load(APC_MAY13), "Ms. Sibr, Ms. Ferris, Mr. Ferry.", "Ms. Sibr, Ms. Ferris, Mr. Ferry, Mr. Hill.")
    assert ("item:4.A", "Hill was absent but is listed yes") in exceptions(read(data))
    data = variant(load(APC_MAY13), "Ms. Sibr, Ms. Ferris, Mr. Ferry.", "Ms. Sibr, Ms. Ferris, Mr. Ferry, Mr. Nobody.")
    assert ("item:4.A", "'Nobody' is not in the roll call") in exceptions(read(data))


def test_labelled_motion_carried_by_voice_vote_is_an_action_without_votes():
    old = ("    Ms. Hill made a motion to approve the TMPO Consent Calendar.\n    Ayes: Ms. Aldean, Mr. Rodriguez, "
           "Mr. Bass, Mr. Cannata, Ms. Faustinos, Ms. Holloway, Mr.\n    Guthreau, Ms. Hill, Mr. Hoenigman, "
           "Mr. Kieckhefer, Ms. Laine\n    Absent: Ms. Leumer, Mr. Rice, Ms. Williamson\n    Motion carried.")
    data = variant(load(GB_NOV18), old, "    Ms. Hill made a motion to approve the TMPO Consent Calendar.\n"
                                        "    Motion carried by voice vote.")
    result = read(data)
    assert [e["block"] for e in result["exceptions"]] == ["consent"]
    action = next(a for a in result["actions"] if a["itemNumber"] == "7.A")
    assert action["motion"] is None and action["text"].endswith("Motion carried by voice vote.")
