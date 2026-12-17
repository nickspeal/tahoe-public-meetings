"""Format ``ivgid-yeas-nays``: IVGID Board of Trustees minutes (IDEA-021 phase 3). Parse-level only: no database, no
model call."""
import copy
import json
from pathlib import Path

import pytest

from tahoe_ingest import vote_check
from tahoe_ingest.vote_formats import REGISTRY, ivgid

FIXTURES = Path(__file__).resolve().parents[3] / "tests/fixtures/minutes"
SEP9, SEP23, OCT14, NOV10, NOV18 = ("ivgid-2026-09-09", "ivgid-2026-09-23", "ivgid-2026-10-14", "ivgid-2026-11-10",
                                    "ivgid-special-2026-11-18")
# Per fixture: attendance rows, motions, votes, item actions; no exceptions.
EXPECTED = {SEP9: (5, 7, 35, 9), SEP23: (5, 2, 10, 2), OCT14: (5, 10, 50, 12), NOV10: (5, 8, 40, 8),
            NOV18: (5, 3, 15, 3)}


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
    return vote_check.check(ivgid.parse(data["pages"], agenda=data["agenda_items"]), data["agenda_items"])


def motions_of(result: dict, item: str | None) -> list[dict]:
    if item is None:
        return [m for m in result["motions"] if m["scope"] == "consent"]
    return [m for m in result["motions"] if m["itemNumber"] == item]


def votes(motion: dict) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for vote in motion["votes"]:
        found.setdefault(vote["vote"], []).append(vote["key"])
    return {k: sorted(v) for k, v in found.items()}


def reasons(result: dict) -> dict[str, str]:
    return {e["block"]: e["reason"] for e in result["exceptions"]}


ALL_YES = {"yes": ["dave noble", "michaela tonking", "michelle jezycki", "mick homan", "ray tulloch"]}
FOUR_ONE = {"yes": ["dave noble", "michaela tonking", "michelle jezycki", "mick homan"], "no": ["ray tulloch"]}


def test_the_format_is_registered():
    assert REGISTRY["ivgid-yeas-nays"].version == ivgid.VERSION == "ivgid-yeas-nays-1"


@pytest.mark.parametrize("name", list(EXPECTED))
def test_each_fixture_parses_and_validates_without_exceptions(name):
    result = check(load(name))
    assert result["exceptions"] == []
    counts = (len(result["attendance"]), len(result["motions"]), sum(len(m["votes"]) for m in result["motions"]),
              len(result["actions"]))
    assert counts == EXPECTED[name]
    assert all(m["outcome"] == "passed" and not m["outcomeInferred"] and not m["derived"] for m in result["motions"])


def test_split_votes_name_the_trustee_who_voted_no():
    split = {(name, m["itemNumber"]) for name in EXPECTED for m in check(load(name))["motions"]
             if votes(m).get("no")}
    assert split == {(OCT14, "G.5"), (NOV10, "H.3"), (NOV10, "H.7"), (NOV10, "H.8"), (NOV10, "G.2"), (NOV18, "F.1")}
    for name, item in split:
        for motion in motions_of(check(load(name)), item):
            assert votes(motion) == FOUR_ONE
            assert motion["tally"]["yes"] == 4 and motion["tally"]["no"] == 1
    assert len(motions_of(check(load(NOV18)), "F.1")) == 2


def test_counts_that_drift_off_their_lines_are_read_as_a_sequence():
    # "YEAS: … Trustee Noble, 4" / "Trustee Homan 1" / "NAYS: Trustee Tulloch": the 1 is the NAYS count.
    motion = motions_of(check(load(NOV18)), "F.1")[0]
    assert motion["tally"]["printed"] == {"yes": 4, "no": 1, "abstain": 0}
    # "YEAS: … Trustee 5" / "Homan, Trustee Tulloch 0" / "NAYS: None": a list wrapped after a title.
    consent = motions_of(check(load(SEP9)), None)[0]
    assert votes(consent) == ALL_YES and consent["tally"]["printed"] == {"yes": 5, "no": 0, "abstain": 0}
    motion = motions_of(check(load(NOV10)), "H.3")[0]  # "… Trustee 4" / "Homan 1" / "NAYS: Trustee Tulloch"
    assert votes(motion) == FOUR_ONE and motion["tally"]["printed"] == {"yes": 4, "no": 1, "abstain": 0}
    # A NAYS count left off: the names are still read, with no printed tally.
    data = variant(load(NOV10), "Trustee             4\n          Homan                                          "
                   "                                  1\n", "Trustee             4\n          Homan\n")
    motion = motions_of(check(data), "H.3")[0]
    assert votes(motion) == FOUR_ONE and "printed" not in motion["tally"]


def test_a_printed_count_that_disagrees_with_the_names_is_an_exception():
    data = variant(load(SEP9), "Trustee Jezycki, Trustee Noble, Trustee 5", "Trustee Jezycki, Trustee Noble, Trustee 4")
    result = check(data)
    assert reasons(result) == {"consent": "the printed count 4 does not match the yes names"}
    assert motions_of(result, None) == [] and len(result["motions"]) == 6


def test_absence_late_arrival_and_abstention():
    result = check(load(SEP23))
    attendance = {a["key"]: a["present"] for a in result["attendance"]}
    assert attendance == {"mick homan": True, "dave noble": True, "michelle jezycki": True, "ray tulloch": False,
                          "michaela tonking": False}
    consent, h1 = motions_of(result, None)[0], motions_of(result, "H.1")[0]
    # Tulloch joined "before Item D. Approval of the Agenda", so he votes on both; the chair was out of town.
    assert votes(consent) == {"yes": ["dave noble", "michelle jezycki", "mick homan", "ray tulloch"],
                              "absent": ["michaela tonking"]}
    assert votes(h1) == {"yes": ["dave noble", "michelle jezycki", "mick homan"], "abstain": ["ray tulloch"],
                         "absent": ["michaela tonking"]}
    assert h1["tally"]["printed"] == {"yes": 3, "no": 0, "abstain": 1}
    parsed = ivgid.parse(load(SEP23)["pages"], agenda=load(SEP23)["agenda_items"])
    assert [(e["name"], e["event"]) for e in parsed["presence"]] == [("Ray Tulloch", "arrived")]


def test_a_late_arrival_is_placed_by_the_item_the_roll_call_names():
    # Placed after the consent vote instead, Tulloch could not have voted on it: that block is an exception.
    data = variant(load(SEP23), "(before Item D. Approval of the Agenda)", "(before Item H.1 General Business)")
    result = check(data)
    assert reasons(result) == {"consent": "Ray Tulloch was absent but is listed yes"}
    assert votes(motions_of(result, "H.1")[0])["abstain"] == ["ray tulloch"]
    # An item the minutes do not print: the roll call fails and nothing is stored.
    data = variant(load(SEP23), "(before Item D. Approval of the Agenda)", "(before Item Q. Approval of the Agenda)")
    result = check(data)
    assert result["motions"] == [] and reasons(result)["roll-call"].startswith("late arrival before item Q")


def test_a_roll_call_sentence_the_parser_does_not_know_stores_nothing():
    data = variant(load(SEP23), "Chair Michaela Tonking was out of town and",
                   "Chair Michaela Tonking telephoned in briefly and")
    result = check(data)
    assert result["motions"] == [] and result["attendance"] == []
    assert reasons(result)["roll-call"].endswith("not understood")


def test_remote_attendance_and_the_candidates_roll_call_are_not_board_attendance():
    remote = {a["key"]: a["remote"] for a in check(load(NOV18))["attendance"]}
    assert remote == {"mick homan": False, "michelle jezycki": False, "dave noble": True, "ray tulloch": True,
                      "michaela tonking": True}
    for name in (SEP9, OCT14):  # "C. ROLL CALL OF TRUSTEE CANDIDATES" names Ryan Brooks and Harry Swenson
        keys = {a["key"] for a in check(load(name))["attendance"]}
        assert keys == {"mick homan", "michelle jezycki", "dave noble", "ray tulloch", "michaela tonking"}


def test_a_remote_name_outside_the_roll_call_fails_the_roll_call():
    data = variant(load(NOV18), "Trustee Noble, Trustee Tulloch and", "Trustee Noble, Trustee Brooks and")
    result = check(data)
    assert result["motions"] == [] and "'Brooks' is not a member present" in reasons(result)["roll-call"]


def test_approval_of_the_agenda_is_stored_under_its_lettered_agenda_item():
    motion = motions_of(check(load(NOV18)), "E")[0]
    assert votes(motion) == ALL_YES
    assert (motion["mover"]["name"], motion["seconder"]["name"]) == ("Homan", "Noble")


def test_renumbered_items_use_the_heading_s_agenda_number():
    result = check(load(SEP9))
    # "H.3 … Dell Corporation" heard as "Item I.1. (Formerly consent item H.3.)": stored under H.3, not I.1.
    h3 = motions_of(result, "H.3")[0]
    assert "Dell" in h3["quote"] and (h3["mover"]["name"], h3["seconder"]["name"]) == ("Jezycki", "Homan")
    i1 = motions_of(result, "I.1")[0]
    assert "Set a New Date, Time, for a Public Hearing" in i1["quote"]
    assert (i1["mover"]["name"], i1["seconder"]["name"]) == ("Noble", "Tulloch")
    # November 10: H.4 heard first ("Item H.1 (Previously H.4.)"), consent G.2 moved to H.9.
    result = check(load(NOV10))
    g2 = motions_of(result, "G.2")[0]
    assert g2["scope"] == "item" and "SE Group" in g2["quote"] and votes(g2) == FOUR_ONE
    assert [m["itemNumber"] for m in result["motions"]] == [None, "H.3", "H.2", "H.5", "H.6", "H.7", "H.8", "G.2"]


def test_the_consent_motion_covers_the_items_it_names():
    for name, covered, mover in ((SEP9, ["H.1", "H.2", "H.4"], "Noble"), (OCT14, ["I.1", "I.2", "I.3"], "Noble"),
                                 (NOV10, ["G.1"], "Noble"), (SEP23, ["G.1"], "Noble")):
        result = check(load(name))
        consent = motions_of(result, None)[0]
        assert consent["mover"]["name"] == mover
        linked = sorted(a["itemNumber"] for a in result["actions"] if a["motion"] == consent["ordinal"])
        assert linked == covered, name
    # October 14: I.4 was pulled to General Business, where no motion was made.
    result = check(load(OCT14))
    assert [a for a in result["actions"] if a["itemNumber"] == "I.4"] == []
    assert motions_of(result, "I.4") == []


def test_a_consent_motion_naming_a_non_consent_item_is_an_exception():
    data = variant(load(OCT14), "Consent Calendar Items I.1, I.2 and I.3", "Consent Calendar Items I.1, I.2 and G.4")
    assert reasons(check(data)) == {"consent": "the consent motion names item G.4, which is not a consent item"}


def test_a_consent_motion_that_names_no_items_after_one_was_pulled_is_an_exception():
    data = variant(load(OCT14), "To approve Consent Calendar Items I.1, I.2 and I.3 as provided in",
                   "To approve the Consent Calendar as provided in")
    assert "does not name the items it covers" in reasons(check(data))["consent"]


def test_a_public_hearing_sub_item_belongs_to_its_item():
    result = check(load(OCT14))
    for item, resolution in (("G.2", "1930"), ("G.3", "1931")):
        found = motions_of(result, item)
        assert len(found) == 3 and all(votes(m) == ALL_YES for m in found)
        assert "Open the Public Hearing" in found[0]["quote"] and "Close the Public Hearing" in found[1]["quote"]
        assert f"Resolution No. {resolution}" in found[2]["quote"]


def test_a_motion_across_a_page_break_is_read_without_the_running_header_and_footer():
    consent = motions_of(check(load(OCT14)), None)[0]  # MOTION on page 14, "Action: Approve, Motion by" on page 15
    assert consent["page"] == 14 and votes(consent) == ALL_YES
    assert "Incline Village" not in consent["quote"].split("\n")[0][-40:]
    h1 = motions_of(check(load(SEP23)), "H.1")[0]  # statement on page 9, the rest on page 10
    assert "IVGID Board of Trustees" not in h1["quote"] and "Moved By Trustee Noble" in h1["quote"]


def test_appended_public_comment_after_the_adjournment_page_is_not_read():
    data = load(NOV18)
    data["pages"].append({"page_number": 99, "text": (
        "     Z.1  (For Possible Action) Approve the Agenda as submitted\n"
        "     MOTION: to Approve the Agenda as submitted\n     Moved By Trustee Homan, Seconded by Trustee Noble\n"
        "     YEAS: Trustee Tulloch      1\n     NAYS: Trustee Chair Tonking, Trustee Jezycki   2\n")})
    result = check(data)
    assert result["exceptions"] == [] and len(result["motions"]) == 3


def test_minutes_without_an_adjournment_are_not_read():
    data = variant(load(NOV18), "H.         ADJOURNMENT", "H.         CLOSING")
    result = check(data)
    assert result["motions"] == [] and reasons(result)["roll-call"].startswith("no ADJOURNMENT heading")


def test_a_name_outside_the_roll_call_is_an_exception():
    data = variant(load(OCT14), "NAYS: Trustee Tulloch", "NAYS: Trustee Brooks")
    result = check(data)
    assert reasons(result) == {"item:G.5": "'Brooks' is not in the roll call"}
    assert motions_of(result, "G.5") == []


def test_a_present_member_without_a_vote_is_an_exception():
    data = variant(load(NOV10), "YEAS: Trustee Chair Tonking, Trustee Jezycki, Trustee Noble, Trustee         5\n"
                   "     Homan, Trustee Tulloch",
                   "YEAS: Trustee Chair Tonking, Trustee Jezycki, Trustee Noble, Trustee         4\n     Homan")
    assert reasons(check(data)) == {"consent": "Ray Tulloch was present but has no vote on item G.1"}


def test_a_motion_without_a_mover_line_is_an_exception():
    data = variant(load(NOV18), "      Moved By Trustee Homan, Seconded by Trustee Noble\n      YEAS: Trustee Chair "
                   "Tonking, Trustee Jezycki, Trustee Noble, Trustee 5",
                   "      YEAS: Trustee Chair Tonking, Trustee Jezycki, Trustee Noble, Trustee 5")
    assert reasons(check(data)) == {"item:E": "motion with no 'Moved By' line: 'to Approve the Agenda as submitted'"}


def test_a_vote_in_prose_is_an_exception_not_a_guess():
    data = variant(load(SEP23), "agenda was approved.", "agenda was approved on a motion by Trustee Noble, seconded by "
                   "Trustee Homan.")
    result = check(data)
    assert "vote text outside a motion block" in reasons(result)["item:D"]
    assert len(result["motions"]) == 2


def test_an_unread_heading_before_a_motion_is_an_exception():
    # The H.3 heading without "(For Possible Action)" is not read as a heading, so its motion falls under H.1: the
    # block is an exception rather than a vote stored under the wrong item.
    data = variant(load(NOV10), "H.3        (For Possible Action) Adopt Resolution No. 1932",
                   "H.3        Adopt Resolution No. 1932")
    result = check(data)
    assert "looks like an item heading" in reasons(result)["item:H.1"]
    assert motions_of(result, "H.1") == [] and motions_of(result, "H.3") == []
    # Under a section heading instead, the motion is outside any item.
    data = variant(load(SEP23), "H.1        (For Possible Action) Approve and Authorize the Board Chair",
                   "H.1        Approve and Authorize the Board Chair")
    result = check(data)
    assert reasons(result)["region:H. GENERAL BUSINESS - (For possible Action)"].startswith("vote text outside")
    assert len(result["motions"]) == 1
