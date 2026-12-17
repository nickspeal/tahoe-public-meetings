"""Format stpud-slash-votes: South Tahoe Public Utility District Board minutes (IDEA-021), parse level only."""
import copy
import json
from pathlib import Path

import pytest

from tahoe_ingest import vote_check
from tahoe_ingest.vote_formats import REGISTRY, stpud

FIXTURES = Path(__file__).resolve().parents[3] / "tests/fixtures/minutes"
DEC3, SEP3, OCT1, AUG26, OCT15 = ("stpud-2026-12-03", "stpud-2026-09-03", "stpud-2026-10-01",
                                  "stpud-special-2026-08-26", "stpud-2026-10-15")
# Per fixture: attendance rows, motions, votes, item actions; no exceptions.
EXPECTED = {DEC3: (5, 5, 25, 6), SEP3: (5, 5, 25, 9), OCT1: (5, 2, 10, 3), AUG26: (5, 1, 5, 1), OCT15: (5, 5, 25, 9)}


def load(name: str) -> dict:
    return json.loads((FIXTURES / f"{name}.json").read_text())


def variant(data: dict, old: str, new: str) -> dict:
    """A copy of a fixture with one passage of its text changed (it must occur exactly once)."""
    data = copy.deepcopy(data)
    hits = [p for p in data["pages"] if old in p["text"]]
    assert len(hits) == 1 and hits[0]["text"].count(old) == 1, old
    hits[0]["text"] = hits[0]["text"].replace(old, new)
    return data


def checked(data: dict) -> dict:
    return vote_check.check(stpud.parse(data["pages"], agenda=data["agenda_items"]), data["agenda_items"])


def motion(result: dict, item: str | None, n: int = 0) -> dict:
    found = [m for m in result["motions"] if m["itemNumber"] == item]
    return found[n]


def votes(m: dict) -> dict:
    return {v["name"]: v["vote"] for v in m["votes"]}


def test_registered():
    assert REGISTRY["stpud-slash-votes"].version == stpud.VERSION
    assert REGISTRY["stpud-slash-votes"].parse is stpud.parse


@pytest.mark.parametrize("name", list(EXPECTED))
def test_fixture_counts(name):
    result = checked(load(name))
    assert result["exceptions"] == []
    counted = (len(result["attendance"]), len(result["motions"]), sum(len(m["votes"]) for m in result["motions"]),
               len(result["actions"]))
    assert counted == EXPECTED[name]
    for m in result["motions"]:  # STPUD prints no result line: the votes decide the outcome
        assert m["result"] is None and m["outcome"] == "passed" and m["outcomeInferred"]
        assert not m["derived"]


def test_roll_call_titles_and_names():
    result = checked(load(DEC3))
    assert [(m["name"], m["title"], m["present"]) for m in result["attendance"]] == [
        ("Romsos", "President", True), ("Haven", "Director", True), ("Sheehan", "Director", True),
        ("Henderson", "Director", True), ("Exline", "Director", True)]


def test_pulled_consent_item_and_renumbered_consent_items():
    result = checked(load(DEC3))
    consent = motion(result, None)
    assert consent["scope"] == "consent"
    assert (consent["mover"]["name"], consent["seconder"]["name"]) == ("Sheehan", "Exline")
    # The minutes print the consent items as 5.a-5.c; the agenda stores them as 4.a-4.c. Item 5.b was moved to 6a.
    covered = sorted(a["itemNumber"] for a in result["actions"] if a["motion"] == consent["ordinal"])
    assert covered == ["4.A", "4.C"]
    pulled = motion(result, "4.B")
    assert pulled["block"] == "item:6.a" and pulled["ordinal"] != consent["ordinal"]
    action = next(a for a in result["actions"] if a["itemNumber"] == "4.B")
    assert action["text"].startswith("to approve Change Order No. 1 to Vinciguerra Construction")
    assert "item:6.a: item printed as 6.a matched to agenda item 4.B by its title" in result["notes"]
    received = next(a for a in result["actions"] if a["itemNumber"] == "4.A")
    assert received["text"] == ("Received and filed the September 30, 2026 Income Statement and Balance Sheet "
                                "Reports.")


def test_two_items_with_one_title_are_told_apart_by_number():
    result = checked(load(DEC3))
    president, vice = motion(result, "7.B"), motion(result, "7.C")
    assert (president["mover"]["name"], president["seconder"]["name"]) == ("Haven", "Henderson")
    assert (vice["mover"]["name"], vice["seconder"]["name"]) == ("Sheehan", "Exline")
    texts = {a["itemNumber"]: a["text"] for a in result["actions"]}
    assert texts["7.B"] == "to elect Shane Romsos as Board President for 2027 Calendar Year."
    assert texts["7.C"] == "to elect Nick Haven as Board Vice President for 2027 Calendar Year."


def test_chain_wrapped_between_name_and_vote_and_dangling_sentence():
    result = checked(load(DEC3))
    cop = motion(result, "7.A")
    assert votes(cop) == {"Haven": "yes", "Romsos": "yes", "Henderson": "yes", "Sheehan": "yes", "Exline": "yes"}
    action = next(a for a in result["actions"] if a["itemNumber"] == "7.A")
    assert action["records"] == [{"kind": "Resolution", "number": "3351-26"}]
    assert action["text"].endswith("not to exceed $16 million maximum principal amount.")  # "There will be a" dropped


def test_reading_stops_at_the_adjournment():
    data = load(DEC3)
    parsed = stpud.parse(data["pages"], agenda=data["agenda_items"])
    assert max(b["page"] for b in parsed["blocks"]) == 43  # pages 44-54 are other packet material
    assert all("BOARD AGENDA ITEM" not in b["text"] for b in parsed["blocks"])


def test_recusal_split_vote_and_return():
    result = checked(load(SEP3))
    vertex = motion(result, "6.A")
    assert votes(vertex) == {"Haven": "yes", "Romsos": "yes", "Henderson": "recused", "Sheehan": "yes", "Exline": "yes"}
    assert vertex["tally"]["recused"] == 1
    split = motion(result, "6.C")
    assert votes(split) == {"Haven": "yes", "Romsos": "yes", "Henderson": "yes", "Sheehan": "yes", "Exline": "no"}
    assert (split["tally"]["yes"], split["tally"]["no"]) == (4, 1) and split["outcome"] == "passed"
    parsed = stpud.parse(load(SEP3)["pages"], agenda=load(SEP3)["agenda_items"])
    block = next(b for b in parsed["blocks"] if b["key"] == "item:6.a")
    assert block["title"] == "VertexOne VXsmart Customer Platform Contract Renewal"  # the recusal note comes first
    assert [(p["name"], p["event"]) for p in parsed["presence"]] == [("Henderson", "recused"), ("Henderson", "arrived")]
    # The second Items for Board Action section, after closed session
    late = motion(result, "13.A")
    assert (late["mover"]["name"], late["seconder"]["name"]) == ("Haven", "Sheehan")


def test_absent_member():
    result = checked(load(OCT1))
    assert {m["name"]: m["present"] for m in result["attendance"]} == {
        "Romsos": True, "Sheehan": True, "Henderson": True, "Exline": True, "Haven": False}
    for m in result["motions"]:
        assert votes(m)["Haven"] == "absent"
        assert (m["tally"]["yes"], m["tally"]["absent"]) == (4, 1)


def test_absent_member_also_printed_in_the_roll_call_line():
    # August 6, 2026 printed the whole board on the ROLL CALL line and then "Absent: Joel Henderson".
    data = variant(load(OCT1), "President Romsos, Directors Sheehan, Henderson and Exline\nAbsent: Director Haven",
                   "President Romsos, Directors Haven, Sheehan, Henderson and Exline\nAbsent: Nick Haven")
    result = checked(data)
    assert result["exceptions"] == []
    assert {m["name"]: m["present"] for m in result["attendance"]}["Haven"] is False
    assert len(result["motions"]) == 2


def test_motion_under_a_closed_session_item_matched_by_title():
    result = checked(load(AUG26))
    m = motion(result, "4.A")
    assert m["block"] == "item:6.a" and (m["mover"]["name"], m["seconder"]["name"]) == ("Romsos", "Exline")
    assert "item:6.a: item printed as 6.a matched to agenda item 4.A by its title" in result["notes"]


def test_member_leaving_after_every_vote():
    data = load(OCT15)
    parsed = stpud.parse(data["pages"], agenda=data["agenda_items"])
    assert [(p["name"], p["event"]) for p in parsed["presence"]] == [("Henderson", "left")]
    result = checked(data)
    assert all(votes(m)["Henderson"] == "yes" for m in result["motions"])


# ---- deviations become exceptions, never guesses ---------------------------------------------------------------

def blocks_failed(result: dict) -> dict:
    return {e["block"]: e["reason"] for e in result["exceptions"]}


def test_unknown_vote_word_fails_the_block():
    data = variant(load(DEC3), "Moved Haven/Second Henderson/Haven Yes/Romsos Yes/Henderson Yes/Sheehan Yes/Exline",
                   "Moved Haven/Second Henderson/Haven Yes/Romsos Yea/Henderson Yes/Sheehan Yes/Exline")
    result = checked(data)
    assert "vote chain not understood" in blocks_failed(result)["item:7.b"]
    assert "7.B" not in {m["itemNumber"] for m in result["motions"]}
    assert len(result["motions"]) == 4


def test_member_missing_from_the_chain_fails_the_block():
    data = variant(load(SEP3), "Moved Sheehan/Second Henderson/Haven Yes/Romsos Yes/Henderson Yes/Sheehan",
                   "Moved Sheehan/Second Henderson/Haven Yes/Romsos Yes/Sheehan")
    result = checked(data)
    assert blocks_failed(result)["item:6.c"] == "Henderson was present but has no vote on item 6.C"


def test_name_not_in_the_roll_call_fails_the_block():
    data = variant(load(OCT15), "Moved Haven/Second Romsos/Haven Yes/Romsos Yes/Henderson Yes/Sheehan Yes/Exline",
                   "Moved Haven/Second Romsos/Haven Yes/Romsos Yes/Anderson Yes/Sheehan Yes/Exline")
    result = checked(data)
    assert blocks_failed(result)["item:6.a"] == "'Anderson' is not in the roll call"


def test_absent_member_voting_fails_the_block():
    data = variant(load(OCT1), "Moved Sheehan/Second Romsos/Haven Absent/", "Moved Sheehan/Second Romsos/Haven Yes/")
    result = checked(data)
    assert blocks_failed(result)["item:6.a"] == "Haven was absent but is listed yes"


def test_absent_mover_fails_the_block():
    data = variant(load(OCT1), "Moved Sheehan/Second Romsos/Haven Absent/", "Moved Haven/Second Romsos/Haven Absent/")
    result = checked(data)
    assert blocks_failed(result)["item:6.a"] == "mover 'Haven' was not present"


def test_chain_without_a_moved_line_fails_the_block():
    data = variant(load(OCT15), "Moved Exline/Second Henderson/Haven Yes", "Exline/Henderson/Haven Yes")
    result = checked(data)
    assert blocks_failed(result)["item:6.d"].startswith("vote text outside a motion")


def test_moved_without_second_fails_the_block():
    data = variant(load(OCT15), "Moved Exline/Second Henderson/Haven Yes", "Moved Exline/Haven Yes")
    result = checked(data)
    assert blocks_failed(result)["item:6.d"].startswith("motion not understood")


def test_vote_under_a_moved_consent_item_is_an_exception():
    data = variant(load(DEC3), "REBID – This item was moved to Item 6a\n",
                   "REBID – This item was moved to Item 6a\n        Moved Sheehan/Second Exline/Haven Yes/Romsos Yes/"
                   "Henderson Yes/Sheehan Yes/Exline Yes to approve.\n")
    result = checked(data)
    assert blocks_failed(result)["region:pulled 5.b"] == "vote text under a consent item that was moved"


def test_pulled_item_matching_no_agenda_item_fails_the_consent_motion():
    data = variant(load(DEC3), "b. 2026 PIONEER TRAIL WATERLINE PROJECT – REBID – This item was moved",
                   "b. SNOW REMOVAL CONTRACT – This item was moved")
    result = checked(data)
    assert blocks_failed(result)["consent"].startswith("pulled consent item 5.b")
    assert None not in {m["itemNumber"] for m in result["motions"]}


def test_motion_under_a_repeated_letter_is_an_exception():
    # September 3 lists closed session items a, b, c and then "a." again; a motion there is never read as item 12.c's.
    data = load(SEP3)
    old = "Utility District Information Technology Manager, Chris Skelly.\n\nNo reportable Board Action."
    hit = next(p for p in data["pages"] if old.split("\n")[0] in p["text"])
    start = hit["text"].index(old.split("\n")[0])
    end = hit["text"].index("No reportable Board Action.", start) + len("No reportable Board Action.")
    hit["text"] = (hit["text"][:start] + "Utility District Information Technology Manager, Chris Skelly.\n\n"
                   "Moved Haven/Second Sheehan/Haven Yes/Romsos Yes/Henderson Yes/Sheehan Yes/Exline Yes to approve."
                   + hit["text"][end:])
    result = checked(data)
    assert blocks_failed(result)["item:12.a#2"] == "item:12.a is printed more than once"
    assert "12.C" not in {m["itemNumber"] for m in result["motions"]}
    assert len(result["motions"]) == 5


def test_unreadable_roll_call_is_an_exception():
    data = variant(load(OCT1), "Absent: Director Haven", "Absent: Director Haven (excused for the first hour)")
    result = checked(data)
    assert [e["block"] for e in result["exceptions"]] == ["roll-call"]
    assert result["motions"] == []


def test_vote_before_the_first_item_is_an_exception():
    data = variant(load(OCT1), "1. PLEDGE OF ALLEGIANCE:",
                   "Moved Exline/Second Sheehan/Haven Absent/Romsos Yes/Henderson Yes/Sheehan Yes/Exline Yes to "
                   "approve the agenda.\n\n1. PLEDGE OF ALLEGIANCE:")
    result = checked(data)
    assert blocks_failed(result)["region:before the first item"] == "vote text before the first agenda item"
    assert len(result["motions"]) == 2


def test_no_roll_call():
    data = variant(load(OCT1), "ROLL CALL: Board of Directors:", "Present:")
    result = checked(data)
    assert result["exceptions"][0]["block"] == "roll-call" and result["exceptions"][0]["reason"] == "no ROLL CALL line"
