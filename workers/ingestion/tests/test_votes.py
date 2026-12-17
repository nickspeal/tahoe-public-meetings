"""Voting records from minutes (IDEA-021 phase 1): the parser, validation, the Claude fallback, and the step's writes."""
import contextlib
import copy
import json
import re
from datetime import date
from pathlib import Path

import psycopg
import pytest

from tahoe_ingest import catalog, cli, scheduled, vote_check, vote_formats, votes
from tahoe_ingest.evaluate_topics import ModelReply
from tahoe_ingest.vote_formats import REGISTRY, BoundFormat, agency_formats, check_config, member_key, slt_action

from test_pipeline import db  # noqa: F401  (pytest fixture)

FIXTURES = Path(__file__).resolve().parents[3] / "tests/fixtures/minutes"
TODAY = date(2026, 12, 16)
NOV17, NOV3, OCT13, OCT6, SEP22, PC_SEP17 = ("slt-council-2026-11-17", "slt-council-2026-11-03",
                                              "slt-council-special-2026-10-13", "slt-council-2026-10-06",
                                              "slt-council-2026-09-22", "slt-planning-2026-09-17")
SAMPLES = (NOV17, NOV3, OCT13, OCT6, SEP22, PC_SEP17)
SEP8 = "slt-council-2026-09-08"  # read in production on 2026-12-16; deviations from the samples' layout
# Per sample: attendance rows, motions, votes, item actions; no exceptions.
EXPECTED = {NOV17: (5, 4, 22, 20), NOV3: (5, 7, 35, 18), OCT13: (5, 2, 10, 4), OCT6: (5, 5, 25, 14),
            SEP22: (5, 5, 25, 12), PC_SEP17: (5, 3, 15, 3)}
WRITES = ("INSERT", "UPDATE", "DELETE")
NOV3_CONSENT_VOTE = "Yes: Bass, Roberts, Robbins, Jinkens, Horgan\nAction: Passed the Consent Agenda, excluding item 9."


def load(name: str) -> dict:
    return json.loads((FIXTURES / f"{name}.json").read_text())


def variant(data: dict, old: str, new: str) -> dict:
    """A copy of a fixture with one passage of its text changed (it must occur exactly once)."""
    data = copy.deepcopy(data)
    hits = [p for p in data["pages"] if old in p["text"]]
    assert len(hits) == 1 and hits[0]["text"].count(old) == 1, old
    hits[0]["text"] = hits[0]["text"].replace(old, new)
    data["sha256"] = f"{data['sha256'][:-8]}{abs(hash(new)) % 10**8:08d}"
    return data


class Reader:
    """Stands in for staff_reports.read_pdf: fixture pages by URL, every call recorded."""

    def __init__(self, documents: list[dict]):
        self.documents = {d["url"]: d for d in documents}
        self.calls = []

    def __call__(self, url, **_):
        self.calls.append(url)
        data = self.documents[url]
        return {"sha256": data["sha256"], "page_count": data["page_count"], "pages": copy.deepcopy(data["pages"]),
                "links": []}


class Model:
    """A stub Claude model: a fixed answer (or a function of the request); every call counted."""

    def __init__(self, answer, model="claude-haiku-5-5"):
        self.answer, self.model, self.calls, self.requests = answer, model, 0, []

    def complete(self, *, system, user, schema, max_tokens):
        self.calls += 1
        self.requests.append(user)
        answer = self.answer(user) if callable(self.answer) else self.answer
        usage = {"input_tokens": 3000, "output_tokens": 400, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}
        return ModelReply(text=json.dumps(answer), stop_reason="end_turn", usage=usage, model=self.model)


class Refuse:
    """A model that must not be called."""

    def complete(self, **_):
        raise AssertionError("no model call expected")


def no_model() -> dict:
    return {name: Refuse() for name, _ in votes.CHAIN}


def store(conn, *fixtures: dict) -> None:
    """The meetings and agenda items the minutes belong to, as capture and the records step leave them."""
    for data in fixtures:
        m = data["meeting"]
        conn.execute("""INSERT INTO meetings(id,agency_id,source_id,title,local_date,official_url,minutes_url,minutes_status)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(id) DO UPDATE SET minutes_url=excluded.minutes_url,
            minutes_status=excluded.minutes_status""",
                     (m["id"], m["agency_id"], m["source_id"], m["title"], m["local_date"], m["official_url"], data["url"],
                      m["minutes_status"]))
        for item in data["agenda_items"]:
            conn.execute("""INSERT INTO agenda_items(id,meeting_id,source_key,number,item_order,title,full_title,section,
                    source_fingerprint) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(id) DO NOTHING""",
                         (item["id"], m["id"], item["source_key"], item["number"], item["order"], item["title"],
                          item["full_title"], item["section"], f"fp-{item['id']}"))
    conn.commit()


def run(conn, reader, **kwargs):
    kwargs.setdefault("clients", no_model())
    kwargs.setdefault("today", TODAY)
    return votes.read_votes(conn, reader=reader, max_documents=None, **kwargs)


def counts(conn, meeting_id=None) -> dict:
    where = "WHERE meeting_id=%s" if meeting_id else ""
    args = (meeting_id,) if meeting_id else ()
    row = conn.execute(f"""SELECT
        (SELECT count(*) FROM meeting_attendance {where}) AS attendance,
        (SELECT count(*) FROM minutes_motions {where}) AS motions,
        (SELECT count(*) FROM minutes_votes v JOIN minutes_motions o ON o.id=v.motion_id
            {where.replace('meeting_id', 'o.meeting_id')}) AS votes,
        (SELECT count(*) FROM minutes_item_actions {where}) AS actions,
        (SELECT count(*) FROM vote_exceptions {where} {'AND' if where else 'WHERE'} status='open') AS exceptions""",
                       args * 5).fetchone()
    return dict(row)


def notes(conn, meeting_id) -> list[str]:
    return conn.execute("SELECT review_notes FROM meetings WHERE id=%s", (meeting_id,)).fetchone()["review_notes"]


@contextlib.contextmanager
def statements(monkeypatch):
    sent = []
    original = psycopg.Cursor.execute

    def execute(self, query, *args, **kwargs):
        sent.append(query if isinstance(query, str) else query.as_string(self))
        return original(self, query, *args, **kwargs)
    with monkeypatch.context() as patch:
        patch.setattr(psycopg.Cursor, "execute", execute)
        yield sent


def writes(sent: list[str]) -> list[str]:
    return [q for q in sent if q.lstrip().upper().startswith(WRITES)]


@pytest.fixture(autouse=True)
def no_credentials(monkeypatch):
    monkeypatch.setattr(votes, "has_credentials", lambda: False)


def by_number(data: dict, number: str) -> str:
    return next(i["id"] for i in data["agenda_items"] if i["number"] == number)


# ---- the parser and validation, without a database ---------------------------------------------------------------------

@pytest.mark.parametrize("name", SAMPLES)
def test_each_sample_parses_and_validates_without_exceptions(name):
    data = load(name)
    result = vote_check.check(slt_action.parse(data["pages"], agenda=data["agenda_items"]), data["agenda_items"])
    assert result["exceptions"] == []
    found = (len(result["attendance"]), len(result["motions"]), sum(len(m["votes"]) for m in result["motions"]),
             len(result["actions"]))
    assert found == EXPECTED[name]
    for motion in result["motions"]:
        assert motion["method"] == "parser" and not motion["derived"]
        assert motion["mover"] and motion["seconder"] and motion["mover"]["key"] != motion["seconder"]["key"]


def test_consent_agenda_with_per_item_exceptions_and_a_pulled_item():
    data = load(NOV17)
    result = vote_check.check(slt_action.parse(data["pages"], agenda=data["agenda_items"]), data["agenda_items"])
    present = {a["key"]: a["present"] for a in result["attendance"]}
    assert present == {"bass": False, "roberts": True, "robbins": True, "jinkens": True, "horgan": True}
    consent = next(m for m in result["motions"] if m["scope"] == "consent")
    assert consent["itemNumber"] is None and consent["mover"]["name"] == "Horgan"
    assert {(v["key"], v["vote"], v["item"]) for v in consent["votes"] if v["item"]} == {("robbins", "no", "6"),
                                                                                       ("horgan", "recused", "12")}
    item6 = {v["key"]: v["vote"] for v in vote_check.resolved_item_votes(consent["votes"], "6")}
    assert item6 == {"roberts": "yes", "robbins": "no", "jinkens": "yes", "horgan": "yes", "bass": "absent"}
    item12 = {v["key"]: v["vote"] for v in vote_check.resolved_item_votes(consent["votes"], "12")}
    assert item12["horgan"] == "recused" and item12["robbins"] == "yes"
    # Item 7 was pulled: it has its own motion and is not covered by the consent vote.
    pulled = [m for m in result["motions"] if m["itemNumber"] == "7"]
    assert len(pulled) == 1
    assert {v["key"]: v["vote"] for v in pulled[0]["votes"]} == {"robbins": "yes", "jinkens": "yes", "horgan": "yes",
                                                                 "roberts": "recused", "bass": "absent"}
    consent_actions = {a["itemNumber"] for a in result["actions"] if a["motion"] == consent["ordinal"]}
    assert "7" not in consent_actions and {"2", "6", "12"} <= consent_actions


def test_two_motions_abstention_recusal_departure_and_a_misspelt_name():
    data = load(NOV3)
    result = vote_check.check(slt_action.parse(data["pages"], agenda=data["agenda_items"]), data["agenda_items"])
    by_item = {}
    for m in result["motions"]:
        by_item.setdefault(m["itemNumber"], []).append(m)
    assert len(by_item["15"]) == 2  # two motions on one item; the second's record number is blank in the minutes
    assert [r["number"] for m in by_item["15"] for a in result["actions"] if a["motion"] == m["ordinal"]
            for r in a["records"]] == ["2026-148", None]
    assert {v["key"]: v["vote"] for v in by_item["14"][0]["votes"]}["horgan"] == "abstain"
    item16 = by_item["16"][0]
    assert item16["seconder"]["key"] == "jinkens"  # printed "Jinkins": one letter from a single roll call name
    assert {v["key"]: v["vote"] for v in item16["votes"]}["roberts"] == "recused"
    item17 = {v["key"]: v["vote"] for v in by_item["17"][0]["votes"]}
    assert item17 == {"bass": "yes", "roberts": "yes", "robbins": "yes", "horgan": "yes", "jinkens": "absent"}


def test_remote_member_and_planning_commission_roll_call():
    data = load(SEP22)
    result = vote_check.check(slt_action.parse(data["pages"], agenda=data["agenda_items"]), data["agenda_items"])
    roberts = next(a for a in result["attendance"] if a["key"] == "roberts")
    assert roberts["present"] and roberts["remote"]
    data = load(PC_SEP17)
    result = vote_check.check(slt_action.parse(data["pages"], agenda=data["agenda_items"]), data["agenda_items"])
    assert sorted(a["present"] for a in result["attendance"]) == [False, True, True, True, True]
    assert next(a for a in result["attendance"] if not a["present"])["title"] == "Chair"


def test_a_roll_call_missing_a_period_and_absent_recused_votes():
    """The September 8, 2026 minutes, as published: "… Jinkens, and Horgan Mayor Bass was present over Zoom …" with no
    period, and recusals printed as "Absent (Recused): Bass"."""
    data = load(SEP8)
    result = vote_check.check(slt_action.parse(data["pages"], agenda=data["agenda_items"]), data["agenda_items"])
    assert {a["key"]: (a["present"], a["remote"]) for a in result["attendance"]} == {
        "roberts": (True, False), "robbins": (True, False), "jinkens": (True, False), "horgan": (True, False),
        "bass": (True, True)}
    by_item = {m["itemNumber"]: {v["name"]: v["vote"] for v in m["votes"]} for m in result["motions"]}
    assert by_item["7"] == {"Roberts": "yes", "Robbins": "yes", "Jinkens": "yes", "Horgan": "yes", "Bass": "recused"}
    assert by_item["15"] == {"Roberts": "yes", "Robbins": "yes", "Horgan": "yes", "Jinkens": "no", "Bass": "recused"}
    assert sorted(by_item, key=int) == ["7", "14", "15", "16", "17", "18"]
    # Left as exceptions, not guessed: the consent result excludes item 18, which is not a consent item (the minutes
    # mean item 6), and the closed session report lists Jinkens absent with no departure noted, outside a numbered item.
    assert sorted(e["reason"] for e in result["exceptions"]) == [
        "pulled item 18 is not a consent item",
        "vote text outside a numbered agenda item: 'Yes: Bass, Roberts, Robbins, Horgan'"]


def test_a_missing_period_before_a_titled_absence_sentence():
    members, error = vote_formats.parse_roll_call(
        "Present were Mayor Pro Tem Roberts, and Councilmembers Robbins and Horgan Mayor Bass was absent.")
    assert error is None and [(m["name"], m["present"]) for m in members] == [
        ("Roberts", True), ("Robbins", True), ("Horgan", True), ("Bass", False)]


def check_variant(name, old, new):
    data = variant(load(name), old, new)
    return vote_check.check(slt_action.parse(data["pages"], agenda=data["agenda_items"]), data["agenda_items"])


def test_a_name_outside_the_roll_call_is_an_exception_and_stores_no_motion():
    result = check_variant(NOV3, NOV3_CONSENT_VOTE, NOV3_CONSENT_VOTE.replace("Horgan", "Smith"))
    assert [e["block"] for e in result["exceptions"]] == ["consent"]
    assert "smith" in result["exceptions"][0]["reason"].lower()
    assert not any(m["scope"] == "consent" for m in result["motions"])


def test_a_present_member_without_a_vote_is_an_exception():
    result = check_variant(NOV3, NOV3_CONSENT_VOTE, NOV3_CONSENT_VOTE.replace(", Horgan", ""))
    assert [e["block"] for e in result["exceptions"]] == ["consent"]


def test_a_count_that_disagrees_with_the_names_is_an_exception():
    result = check_variant(NOV3, NOV3_CONSENT_VOTE, NOV3_CONSENT_VOTE.replace("\nAction:", "\nVote: 4-0\nAction:", 1))
    assert [e["block"] for e in result["exceptions"]] == ["consent"]


def test_carried_unanimously_derives_yes_votes_from_the_roll_call():
    result = check_variant(NOV3, NOV3_CONSENT_VOTE, NOV3_CONSENT_VOTE.replace(
        "Yes: Bass, Roberts, Robbins, Jinkens, Horgan", "Motion carried unanimously."))
    assert result["exceptions"] == []
    consent = next(m for m in result["motions"] if m["scope"] == "consent")
    assert consent["derived"] and consent["tally"]["printed"] == {"unanimous": True} and consent["tally"]["yes"] == 5
    assert {(v["key"], v["vote"], v["derived"]) for v in consent["votes"]} == {
        (k, "yes", True) for k in ("bass", "roberts", "robbins", "jinkens", "horgan")}


def test_unanimous_after_a_departure_that_cannot_be_placed_derives_no_votes():
    # The departure is noted outside any item, so who was in the room for the consent vote is uncertain: the motion
    # keeps its outcome and no per-member votes (IDEA-021).
    data = variant(load(NOV3), "Consent Agenda\nNote: Item 9",
                   "Councilmember Horgan left the meeting.\n\nConsent Agenda\nNote: Item 9")
    data = variant(data, NOV3_CONSENT_VOTE, NOV3_CONSENT_VOTE.replace("Yes: Bass, Roberts, Robbins, Jinkens, Horgan",
                                                                      "Motion carried unanimously."))
    result = vote_check.check(slt_action.parse(data["pages"], agenda=data["agenda_items"]), data["agenda_items"])
    assert result["exceptions"] == []
    consent = next(m for m in result["motions"] if m["scope"] == "consent")
    assert consent["votes"] == [] and not consent["derived"] and consent["outcome"] == "passed"


def test_count_only_tally_derives_votes_only_when_it_equals_everyone_present():
    tally = NOV3_CONSENT_VOTE.replace("Yes: Bass, Roberts, Robbins, Jinkens, Horgan", "Vote: 5-0")
    result = check_variant(NOV3, NOV3_CONSENT_VOTE, tally)
    consent = next(m for m in result["motions"] if m["scope"] == "consent")
    assert consent["derived"] and len(consent["votes"]) == 5
    result = check_variant(NOV3, NOV3_CONSENT_VOTE, tally.replace("5-0", "4-1"))
    consent = next(m for m in result["motions"] if m["scope"] == "consent")
    assert result["exceptions"] == [] and consent["votes"] == [] and not consent["derived"]
    assert consent["tally"]["printed"] == {"yes": 4, "no": 1, "abstain": 0}


def test_a_count_that_does_not_add_up_is_an_exception():
    tally = NOV3_CONSENT_VOTE.replace("Yes: Bass, Roberts, Robbins, Jinkens, Horgan", "Vote: 6-0")
    result = check_variant(NOV3, NOV3_CONSENT_VOTE, tally)
    assert [e["block"] for e in result["exceptions"]] == ["consent"]


def test_member_keys_and_name_resolution():
    assert member_key("Jinkéns.") == member_key("jinkens") == "jinkens"
    members = {k: {"key": k, "name": k.title()} for k in ("jinkens", "robbins", "roberts", "horgan")}
    assert vote_check.resolve("Jinkins", members) == "jinkens"  # one letter off a single member
    assert vote_check.resolve("Councilmember Horgan", members) == "horgan"
    assert vote_check.resolve("J. Horgan", members) == "horgan"
    assert vote_check.resolve("Jinkins", {**members, "jenkins": {"key": "jenkins", "name": "Jenkins"}}) is None
    assert vote_check.resolve("Smith", members) is None


# ---- registry -----------------------------------------------------------------------------------------------------------

def test_registry_names_a_registered_format_for_each_body_with_votes():
    formats = {aid: f.format for aid, f in agency_formats().items()}
    assert formats["slt"] == formats["slt-planning"] == "slt-action-minutes"
    assert formats["slt-parks-recreation-commission"] == "slt-commission-action-minutes"
    assert set(formats.values()) <= set(REGISTRY)
    assert "ttsa" not in formats  # its agenda repeats item numbers per section, which matching cannot tell apart yet


def test_registry_rejects_unknown_formats_and_keys():
    with pytest.raises(ValueError, match="format"):
        check_config({"id": "x", "votes": {"format": "no-such-format"}})
    with pytest.raises(ValueError):
        check_config({"id": "x", "votes": {"format": "slt-action-minutes", "agencyId": "slt"}})
    check_config({"id": "x", "votes": {"format": "slt-action-minutes", "note": "Action minutes"}})
    check_config({"id": "x"})
    assert "votes" in catalog.AGENCY_KEYS


# ---- the step against a database ---------------------------------------------------------------------------------------

def test_six_samples_store_every_vote_with_no_model_call(db):
    fixtures = [load(n) for n in SAMPLES]
    store(db, *fixtures)
    reader = Reader(fixtures)
    report = run(db, reader)
    assert report["downloaded"] == 6 and report["claudeCalls"] == 0 and report["costUsd"] == 0
    assert report["exceptions"] == [] and report["failed"] == []
    assert report["motionsStored"] == {"parser": 26, "ai": 0} and report["votesStored"] == 132
    assert report["totals"] == {"motionsByMethod": {"parser": 26, "ai": 0}, "openExceptions": 0,
                                "rosterNearDuplicates": 0}
    assert counts(db) == {"attendance": 30, "motions": 26, "votes": 132, "actions": 71, "exceptions": 0}
    for name in SAMPLES:
        data = load(name)
        a, m, v, x = EXPECTED[name]
        assert counts(db, data["meeting"]["id"]) == {"attendance": a, "motions": m, "votes": v, "actions": x,
                                                     "exceptions": 0}
        assert notes(db, data["meeting"]["id"]) == []
    pages = db.execute("SELECT count(*) AS n FROM minutes_pages").fetchone()["n"]
    assert pages == sum(len(d["pages"]) for d in fixtures)
    scans = db.execute("SELECT status,parser_version,count(*) AS n FROM minutes_scans GROUP BY 1,2").fetchall()
    assert [dict(r) for r in scans] == [{"status": "done", "parser_version": slt_action.VERSION, "n": 6}]
    # The roster: each member once per body, seen at every meeting of that body.
    roster = db.execute("SELECT agency_id,member_key,meetings_seen,meetings_present,titles,near_duplicates "
                        "FROM body_roster ORDER BY agency_id,member_key").fetchall()
    council = [r for r in roster if r["agency_id"] == "slt"]
    assert [r["member_key"] for r in council] == ["bass", "horgan", "jinkens", "robbins", "roberts"]
    assert all(r["meetings_seen"] == 5 and r["near_duplicates"] == [] for r in council)
    assert next(r for r in council if r["member_key"] == "bass")["meetings_present"] == 3
    assert "Mayor Pro Tem" in next(r for r in council if r["member_key"] == "roberts")["titles"]
    assert len([r for r in roster if r["agency_id"] == "slt-planning"]) == 5


def test_votes_by_item_applies_consent_exceptions_and_reads_in_four_queries(db, monkeypatch):
    fixtures = [load(n) for n in SAMPLES]
    store(db, *fixtures)
    run(db, Reader(fixtures))
    nov17 = load(NOV17)
    with statements(monkeypatch) as one:
        found = votes.votes_by_item(db, [nov17["meeting"]["id"]])
    with statements(monkeypatch) as every:
        everything = votes.votes_by_item(db)
    assert len(one) == len(every) == 4
    assert sum(len(v) for v in everything.values()) >= 70
    item6 = found[by_number(nov17, "6")]
    assert len(item6) == 1 and item6[0]["motion"]["scope"] == "consent"
    assert item6[0]["motion"]["counts"] == {"yes": 3, "no": 1, "abstain": 0, "recused": 0, "absent": 1}
    assert item6[0]["records"] and item6[0]["minutesUrl"] == nov17["url"]
    item12 = found[by_number(nov17, "12")][0]["motion"]
    assert item12["counts"]["recused"] == 1
    item7 = found[by_number(nov17, "7")]
    assert [r["motion"]["scope"] for r in item7] == ["item"]
    assert item7[0]["motion"]["mover"] == "Robbins" and item7[0]["motion"]["method"] == "parser"
    # Item 3 was received and filed on the consent vote: the action and the consent motion's votes.
    item3 = found[by_number(nov17, "3")]
    assert item3[0]["text"] == "Received and Filed" and item3[0]["motion"]["counts"]["yes"] == 4


def test_a_rerun_reads_nothing_writes_nothing_and_calls_no_model(db, monkeypatch):
    fixtures = [load(n) for n in SAMPLES]
    store(db, *fixtures)
    reader = Reader(fixtures)
    run(db, reader)
    before = counts(db)
    with statements(monkeypatch) as sent:
        report = run(db, reader)
    assert len(reader.calls) == 6  # no second download
    assert report["unchanged"] == 6 and report["meetingsStored"] == 0 and report["claudeCalls"] == 0
    assert writes(sent) == [] and len(sent) <= 3
    assert counts(db) == before


def test_statements_do_not_grow_with_meetings_motions_or_votes(db, monkeypatch):
    fixtures = [load(n) for n in SAMPLES]
    store(db, *fixtures)
    with statements(monkeypatch) as one:
        run(db, Reader(fixtures), meeting=fixtures[0]["meeting"]["id"])
    with statements(monkeypatch) as five:
        run(db, Reader(fixtures))  # the other five meetings, with 22 motions and 110 votes between them
    assert len(five) == len(one)
    assert len(writes(five)) == len(writes(one))


def test_same_text_at_a_new_url_is_not_parsed_again(db, monkeypatch):
    data = load(OCT13)
    store(db, data)
    run(db, Reader([data]))
    moved = {**copy.deepcopy(data), "url": data["url"] + "&copy=2"}
    store(db, moved)
    with statements(monkeypatch) as sent:
        report = run(db, Reader([moved]))
    assert report["downloaded"] == 1 and report["unchanged"] == 1 and report["meetingsStored"] == 0
    assert [q.split("(")[0].split()[2] for q in writes(sent)] == ["minutes_scans"]


def test_approved_minutes_with_different_text_replace_the_draft_results(db):
    approved = load(NOV3)
    draft = variant(approved, "Abstain: Horgan", "No: Horgan")
    draft["url"] = approved["url"].replace("doc_id=", "doc_id=draft-")
    draft["meeting"] = {**draft["meeting"], "minutes_status": "draft"}
    store(db, draft)
    run(db, Reader([draft]))
    mid = approved["meeting"]["id"]
    item14 = by_number(approved, "14")

    def horgan():
        motion = votes.votes_by_item(db, [mid])[item14][0]["motion"]
        return next(v["vote"] for v in motion["votes"] if v["name"] == "Horgan")
    assert horgan() == "no"
    store(db, approved)
    report = run(db, Reader([approved]))
    assert report["downloaded"] == 1 and report["meetingsStored"] == 1
    assert horgan() == "abstain"
    scan = db.execute("SELECT url,minutes_status FROM minutes_scans WHERE meeting_id=%s", (mid,)).fetchone()
    assert scan == {"url": approved["url"], "minutes_status": "approved"}
    assert counts(db, mid)["motions"] == 7


def test_draft_minutes_are_checked_again_after_a_week(db):
    data = load(OCT13)
    data["meeting"] = {**data["meeting"], "minutes_status": "draft"}
    store(db, data)
    reader = Reader([data])
    run(db, reader)
    assert run(db, reader)["unchanged"] == 1 and len(reader.calls) == 1
    db.execute("UPDATE minutes_scans SET scanned_at=now()-interval '8 days'")
    db.commit()
    report = run(db, reader, today=date(2026, 10, 30))
    assert len(reader.calls) == 2 and report["unchanged"] == 1 and report["meetingsStored"] == 0


PACKET = "https://example.org/slt/packet-2026-10-20.pdf"


def store_packet(conn, minutes: dict, first_page: int, *, extra: str = "Staff report\nAction: Moved/Seconded: A/B") -> None:
    """A later meeting's stored agenda packet holding the draft minutes from ``first_page``, a staff report after them."""
    later = {**minutes["meeting"], "id": "slt:9001", "source_id": "9001", "title": "10 20 2026 City Council",
             "local_date": "2026-10-20", "minutes_status": None}
    conn.execute("""INSERT INTO meetings(id,agency_id,source_id,title,local_date,official_url) VALUES (%s,%s,%s,%s,%s,%s)""",
                 (later["id"], later["agency_id"], later["source_id"], later["title"], later["local_date"],
                  later["official_url"]))
    pages = [{"page_number": first_page - 1, "text": "Agenda item 2: City Council Meeting Minutes"}]
    pages += [{"page_number": first_page + n, "text": p["text"]} for n, p in enumerate(minutes["pages"])]
    pages.append({"page_number": first_page + len(minutes["pages"]), "text": extra})
    conn.execute("""INSERT INTO document_versions(id,meeting_id,source_document_id,title,url,sha256,fetched_at,page_count,status)
        VALUES ('v-packet',%s,'slt-agenda-packet','Agenda Packet',%s,'abc',now(),%s,'ok')""",
                 (later["id"], PACKET, first_page + len(minutes["pages"])))
    for page in pages:
        conn.execute("INSERT INTO document_pages(document_version_id,page_number,text) VALUES ('v-packet',%s,%s)",
                     (page["page_number"], page["text"]))
    conn.commit()


def test_draft_minutes_in_a_stored_agenda_packet_are_read_without_a_download(db):
    data = load(OCT13)
    data["meeting"] = {**data["meeting"], "minutes_status": "draft"}
    store(db, {**data, "url": f"{PACKET}#page=10"})
    db.execute("UPDATE meetings SET minutes_note='In the October 20, 2026 agenda packet, page 10' WHERE id=%s",
               (data["meeting"]["id"],))
    store_packet(db, data, 10)
    report = run(db, Reader([]))
    mid = data["meeting"]["id"]
    assert report["fromPacket"] == 1 and report["downloaded"] == 0 and report["exceptions"] == []
    assert counts(db, mid) == {"attendance": 5, "motions": 2, "votes": 10, "actions": 4, "exceptions": 0}
    pages = [r["page_number"] for r in db.execute("SELECT page_number FROM minutes_pages WHERE meeting_id=%s "
                                                  "ORDER BY 1", (mid,))]
    assert pages == [10, 11]  # through the adjournment; the staff report after it is not read
    assert {r["page"] for r in db.execute("SELECT page FROM minutes_motions WHERE meeting_id=%s", (mid,))} <= {10, 11}
    assert run(db, Reader([]))["unchanged"] == 1


def test_a_draft_link_to_an_agenda_item_is_not_read(db):
    data = load(OCT13)
    store(db, {**data, "url": f"{PACKET}#page=3"})
    db.execute("UPDATE meetings SET minutes_note='Item 2 on the October 20, 2026 agenda' WHERE id=%s",
               (data["meeting"]["id"],))
    db.commit()
    report = run(db, Reader([]))
    assert report["notMinutesText"] == 1 and report["documentsFound"] == 1 and counts(db)["motions"] == 0


def test_packet_minutes_without_an_adjournment_are_not_read(db):
    data = variant(load(OCT13), "adjourned the meeting", "closed the meeting")
    store(db, {**data, "url": f"{PACKET}#page=10"})
    db.execute("UPDATE meetings SET minutes_note='In the October 20, 2026 agenda packet, page 10' WHERE id=%s",
               (data["meeting"]["id"],))
    store_packet(db, data, 10)
    report = run(db, Reader([]))
    assert report["packetUnread"][0]["reason"].startswith("no adjournment") and report["failed"] == []
    assert counts(db)["motions"] == 0


def test_meetings_without_numbered_agenda_items_wait(db):
    data = load(OCT13)
    data["agenda_items"] = []
    store(db, data)
    reader = Reader([data])
    report = run(db, reader)
    assert report["waitingForAgenda"] == 1 and reader.calls == []


def test_dry_run_reads_and_writes_nothing(db, monkeypatch):
    data = load(OCT13)
    store(db, data)
    reader = Reader([data])
    with statements(monkeypatch) as sent:
        report = votes.read_votes(db, reader=reader, dry_run=True, today=TODAY)
    assert reader.calls == [] and writes(sent) == []
    assert report["wouldRead"] == [{"meeting": data["meeting"]["id"], "how": "download", "url": data["url"]}]


def test_an_exception_stores_nothing_for_its_block_and_leaves_a_review_note(db):
    data = variant(load(NOV3), NOV3_CONSENT_VOTE, NOV3_CONSENT_VOTE.replace("Horgan", "Smith"))
    store(db, data)
    report = run(db, Reader([data]), clients=None)  # no Claude credentials
    mid = data["meeting"]["id"]
    assert report["claudeCalls"] == 0 and "claudeUnavailable" in report and "stoppedEarly" not in report
    assert [e["block"] for e in report["exceptions"]] == ["consent"]
    assert counts(db, mid)["motions"] == 6 and counts(db, mid)["exceptions"] == 1
    assert db.execute("SELECT count(*) AS n FROM minutes_motions WHERE meeting_id=%s AND scope='consent'",
                      (mid,)).fetchone()["n"] == 0
    assert notes(db, mid) == ["Minutes votes: the consent agenda's vote could not be read reliably; review required."]
    exc = db.execute("SELECT * FROM vote_exceptions WHERE meeting_id=%s", (mid,)).fetchone()
    assert exc["block"] == "consent" and "Smith" in exc["block_text"] and exc["parser_version"] == slt_action.VERSION
    assert not exc["claude_called"] and not exc["accepted"] and exc["format"] == "slt-action-minutes"
    listing = votes.list_exceptions(db)
    assert listing["count"] == 1 and listing["groups"][0]["format"] == "slt-action-minutes"


def test_a_parser_version_bump_rereads_exceptions_from_stored_text(db, monkeypatch):
    broken = variant(load(NOV3), NOV3_CONSENT_VOTE, NOV3_CONSENT_VOTE.replace("Yes:", "Yes -"))
    healthy = load(OCT13)
    store(db, broken, healthy)
    reader = Reader([broken, healthy])
    run(db, reader, clients=None)  # no Claude: the exception stays open
    mid = broken["meeting"]["id"]
    assert counts(db, mid)["exceptions"] == 1 and notes(db, mid)

    def fixed(pages, *, agenda):  # a later parser version that reads "Yes -"
        pages = [{**p, "text": p["text"].replace("Yes -", "Yes:")} for p in pages]
        return slt_action.parse(pages, agenda=agenda)
    bumped = {aid: BoundFormat(f.agency_id, f.format, f"{f.version}-next", f.config, fixed)
              for aid, f in agency_formats().items()}
    monkeypatch.setattr(votes, "agency_formats", lambda: bumped)
    report = run(db, reader)
    assert len(reader.calls) == 2  # no download: the stored text is read again
    assert report["reread"] == 1 and report["unchanged"] == 1  # only the document with an exception
    assert counts(db, mid) == {"attendance": 5, "motions": 7, "votes": 35, "actions": 18, "exceptions": 0}
    assert notes(db, mid) == []
    closed = db.execute("SELECT status,closed_at FROM vote_exceptions WHERE meeting_id=%s", (mid,)).fetchone()
    assert closed["status"] == "closed" and closed["closed_at"] is not None


def consent_answer(**overrides):
    motion = {"mover": "Jinkens", "seconder": "Horgan", "unanimous": False,
              "result": "Passed the Consent Agenda, excluding item 9.", "quote": "Moved/Seconded: Jinkens/Horgan",
              "votes": [{"name": name, "vote": "yes", "itemNumber": None,
                         "quote": "Voting yes were Bass, Roberts, Robbins, Jinkens and Horgan."}
                        for name in ("Bass", "Roberts", "Robbins", "Jinkens", "Horgan")]}
    motion.update(overrides)
    return {"attendance": [], "motions": [motion]}


UNREADABLE = NOV3_CONSENT_VOTE.replace("Yes: Bass, Roberts, Robbins, Jinkens, Horgan",
                                       "Voting yes were Bass, Roberts, Robbins, Jinkens and Horgan.")


def test_claude_reads_a_block_the_parser_cannot_and_its_answer_is_validated(db):
    data = variant(load(NOV3), NOV3_CONSENT_VOTE, UNREADABLE)
    store(db, data)
    model = Model(consent_answer())
    report = run(db, Reader([data]), clients={"claude-haiku-5-5": model})
    mid = data["meeting"]["id"]
    assert model.calls == 1 and report["claudeCalls"] == 1 and report["costUsd"] > 0
    assert "<passage>" in model.requests[0] and "Voting yes were" in model.requests[0]
    assert report["motionsStored"] == {"parser": 6, "ai": 1}
    consent = db.execute("SELECT * FROM minutes_motions WHERE meeting_id=%s AND scope='consent'", (mid,)).fetchone()
    assert consent["method"] == "ai" and consent["mover_name"] == "Jinkens"
    assert notes(db, mid) == []
    exc = db.execute("SELECT * FROM vote_exceptions WHERE meeting_id=%s", (mid,)).fetchone()
    assert exc["claude_called"] and exc["accepted"] and exc["model"] == "claude-haiku-5-5" and exc["status"] == "open"
    usage = db.execute("SELECT purpose,count(*) AS n FROM ai_usage GROUP BY 1").fetchall()
    assert [dict(r) for r in usage] == [{"purpose": "votes", "n": 1}]
    # A re-run neither calls Claude again nor changes anything.
    again = run(db, Reader([data]), clients={"claude-haiku-5-5": model})
    assert model.calls == 1 and again["unchanged"] == 1
    assert votes.read_votes(db, reader=Reader([data]), today=TODAY)["totals"]["motionsByMethod"] == {"parser": 6, "ai": 1}


def test_a_consent_answer_cannot_cover_an_item_the_minutes_misnumber(db):
    """September 8: the consent result excludes "Items 7 and 18" where item 6 was the one pulled (no action taken). Even
    a well-quoted answer from Claude is rejected, so item 6 never gets the consent votes."""
    data = load(SEP8)
    store(db, data)
    model = Model({"attendance": [], "motions": [{
        "mover": "Jinkens", "seconder": "Robbins", "unanimous": False, "quote": "Moved/Seconded: Jinkens/Robbins",
        "result": "Passed the Consent Agenda, excluding Items 7 and 18.",
        "votes": [{"name": n, "vote": "yes", "itemNumber": None, "quote": "Yes: Bass, Roberts, Robbins, Jinkens, Horgan"}
                  for n in ("Bass", "Roberts", "Robbins", "Jinkens", "Horgan")]}]})
    report = run(db, Reader([data]), clients={"claude-haiku-5-5": model})
    mid = data["meeting"]["id"]
    assert model.calls == 1 and report["motionsStored"] == {"parser": 6, "ai": 0}
    assert counts(db, mid) == {"attendance": 5, "motions": 6, "votes": 30, "actions": 19, "exceptions": 2}
    covered = db.execute("""SELECT a.item_number FROM minutes_item_actions a WHERE a.meeting_id=%s
        AND a.motion_id IS NOT NULL ORDER BY a.ordinal""", (mid,)).fetchall()
    assert [r["item_number"] for r in covered] == ["7", "14", "15", "16", "17", "18"]
    assert any("consent agenda" in n for n in notes(db, mid))


@pytest.mark.parametrize("answer, reason", [
    (consent_answer(quote="Moved and seconded by Jinkens and Horgan"), "quote"),  # not verbatim
    (consent_answer(votes=[{"name": "Smith", "vote": "yes", "itemNumber": None,
                            "quote": "Voting yes were Bass, Roberts, Robbins, Jinkens and Horgan."}]), "Smith"),
    (consent_answer(votes=[{"name": n, "vote": "yes", "itemNumber": None,
                            "quote": "Voting yes were Bass, Roberts, Robbins, Jinkens and Horgan."}
                           for n in ("Bass", "Roberts", "Robbins", "Jinkens")]), "validation"),
])
def test_an_answer_that_fails_the_checks_stores_nothing(db, answer, reason):
    data = variant(load(NOV3), NOV3_CONSENT_VOTE, UNREADABLE)
    store(db, data)
    sonnet = Model(answer, model="claude-sonnet-5-5")
    model = Model(answer)
    report = run(db, Reader([data]), clients={"claude-haiku-5-5": model, "claude-sonnet-5-5": sonnet})
    mid = data["meeting"]["id"]
    assert model.calls == 1 and sonnet.calls == 0  # a well-formed answer is not asked again
    assert report["motionsStored"] == {"parser": 6, "ai": 0}
    exc = db.execute("SELECT * FROM vote_exceptions WHERE meeting_id=%s", (mid,)).fetchone()
    assert exc["claude_called"] and not exc["accepted"] and exc["ai_reason"]
    assert reason.lower() in exc["ai_reason"].lower() or reason == "validation"
    assert notes(db, mid) == ["Minutes votes: the consent agenda's vote could not be read reliably; review required."]


def test_claude_reads_a_roll_call_the_parser_cannot(db):
    data = load(OCT13)
    text = "\n".join(p["text"] for p in data["pages"])
    roll = re.search(r"Roll Call\n(.+?)\n\n", text, re.S)[1]
    data = variant(data, roll, roll + " The Brown Act was observed")
    store(db, data)
    attendance = vote_check.check(slt_action.parse(load(OCT13)["pages"], agenda=data["agenda_items"]),
                                  data["agenda_items"])["attendance"]
    answer = {"motions": [], "attendance": [
        {"name": a["name"], "title": None, "present": a["present"],
         "quote": next(s.strip() for s in roll.split(".") if a["name"] in s)} for a in attendance]}
    model = Model(answer)
    report = run(db, Reader([data]), clients={"claude-haiku-5-5": model})
    mid = data["meeting"]["id"]
    assert model.calls == 1 and report["exceptions"][0]["block"] == "roll-call" and report["exceptions"][0]["accepted"]
    assert counts(db, mid)["motions"] == 2
    methods = {r["method"] for r in db.execute("SELECT method FROM meeting_attendance WHERE meeting_id=%s", (mid,))}
    assert methods == {"ai"}


def test_claude_may_give_the_singular_of_a_plural_title_the_roll_call_prints():
    """September 8 in production: Claude answered "Councilmember" for "Councilmembers Robbins, Jinkens, and Horgan"."""
    roll = "Present were Mayor Pro Tem Roberts, and Councilmembers Robbins, Jinkens, and Horgan Mayor Bass was present."
    quote = "Present were Mayor Pro Tem Roberts, and Councilmembers Robbins, Jinkens, and Horgan"

    def answer(title):
        return {"attendance": [{"name": "Robbins", "title": title, "present": True, "quote": quote}]}
    members, reason = votes.ai_attendance(answer("Councilmember"), roll)
    assert reason is None and members[0]["title"] == "Councilmember"
    assert votes.ai_attendance(answer("Councilmembers"), roll)[0][0]["title"] == "Councilmember"
    assert votes.ai_attendance(answer("Commissioner"), roll)[1] == "title 'Commissioner' is not in the roll call"


def test_the_cost_limit_defers_claude_and_a_later_run_reads_stored_text(db):
    data = variant(load(NOV3), NOV3_CONSENT_VOTE, UNREADABLE)
    store(db, data)
    reader = Reader([data])
    model = Model(consent_answer())
    report = run(db, reader, clients={"claude-haiku-5-5": model}, max_cost=0.0001)
    assert model.calls == 0 and report["pendingAi"] == 1 and "per-run cost limit" in report["stoppedEarly"]
    assert db.execute("SELECT status FROM minutes_scans").fetchone()["status"] == "pending-ai"
    report = run(db, reader, clients={"claude-haiku-5-5": model})
    assert len(reader.calls) == 1 and report["reread"] == 1 and model.calls == 1
    assert report["motionsStored"]["ai"] == 1
    assert db.execute("SELECT status FROM minutes_scans").fetchone()["status"] == "done"


def test_a_failed_download_is_retried_after_a_day(db):
    data = load(OCT13)
    store(db, data)

    def failing(url, **_):
        from tahoe_ingest.staff_reports import FetchFailed
        raise FetchFailed("HTTP 503")
    report = run(db, failing)
    assert report["failed"][0]["meeting"] == data["meeting"]["id"]
    reader = Reader([data])
    assert run(db, reader)["unchanged"] == 1 and reader.calls == []
    db.execute("UPDATE minutes_scans SET scanned_at=now()-interval '25 hours'")
    db.commit()
    assert run(db, reader)["meetingsStored"] == 1


def test_near_duplicate_roster_names_are_flagged_not_merged(db):
    first, second = load(OCT13), load(OCT6)
    text = "\n".join(p["text"] for p in second["pages"])
    roll = re.search(r"Roll Call\n(.+?)\n\n", text, re.S)[1]
    misspelt = variant(second, roll, roll.replace("Jinkens", "Jinkins"))
    store(db, first, misspelt)
    report = run(db, Reader([first, misspelt]))
    assert report["totals"]["rosterNearDuplicates"] == 2
    keys = [r["member_key"] for r in db.execute("SELECT member_key FROM body_roster WHERE agency_id='slt' ORDER BY 1")]
    assert "jinkens" in keys and "jinkins" in keys
    assert votes.near("jinkens", "jinkins") and not votes.near("roberts", "robbins")


# ---- the scheduled step and the CLI ----------------------------------------------------------------------------------------

def test_scheduled_votes_step(db):
    data = load(OCT13)
    store(db, data)
    run_ = scheduled.Run(db)
    options = scheduled.Options(coverage_start=date(2026, 1, 1))
    assert options.votes_max_cost == 0.50
    status, report = scheduled.read_votes(db, options, run_, Reader([data]), TODAY)
    assert status == "ok" and report["meetingsStored"] == 1 and report["totals"]["motionsByMethod"]["parser"] == 2
    off = scheduled.Options(votes_documents=0)
    assert scheduled.read_votes(db, off, run_, Reader([data]), TODAY)[0] == "skipped"


def test_cli_commands_parse():
    args = cli._parser().parse_args(["read-votes", "--since", "2026-01-01", "--dry-run"])
    assert args.since == date(2026, 1, 1) and args.max_cost == 0.50
    args = cli._parser().parse_args(["vote-exceptions", "--all"])
    assert args.all
    args = cli._parser().parse_args(["run-scheduled"])
    assert args.votes_max_cost == 0.50


# ---- the public export (phase 2) ---------------------------------------------------------------------------------------

def exported_items(payload: dict) -> dict:
    return {i["id"]: i for m in payload["meetings"] for i in m["items"]}


def test_export_carries_what_the_minutes_record_and_passes_the_export_check(db):
    from tahoe_ingest.core import export_public
    from tahoe_ingest.export_check import check
    fixtures = [load(n) for n in SAMPLES]
    store(db, *fixtures)
    before = export_public(db, today=TODAY)
    assert not any("minutesActions" in i for i in exported_items(before).values())
    run(db, Reader(fixtures))
    payload = export_public(db, today=TODAY)
    assert check(payload)[0] == []
    items = exported_items(payload)
    nov17, nov3 = load(NOV17), load(NOV3)
    # A consent item with a per-item exception: the consent motion's votes as they apply to item 6.
    item6 = items[by_number(nov17, "6")]["minutesActions"]
    assert len(item6) == 1 and item6[0]["motion"]["scope"] == "consent"
    assert item6[0]["motion"]["counts"] == {"yes": 3, "no": 1, "abstain": 0, "recused": 0, "absent": 1}
    assert ("Robbins", "no") in {(v["name"], v["vote"]) for v in item6[0]["motion"]["votes"]}
    assert item6[0]["records"] == [{"kind": "Ordinance", "number": "2026-1211"}, {"kind": "Resolution", "number": "2026-098"}]
    assert item6[0]["url"] == f"{nov17['url']}#page={item6[0]['page']}" and item6[0]["minutesStatus"] == "approved"
    assert set(item6[0]["motion"]) == {"scope", "mover", "seconder", "result", "outcome", "method", "derived", "votes",
                                       "counts"}  # no printed tally: the minutes named every member
    # An action without a vote keeps its text alone.
    proclamation = items[by_number(nov17, "1")]["minutesActions"]
    assert proclamation[0]["motion"] is None and proclamation[0]["text"].startswith("Issued a Proclamation")
    # Two motions on one item, in the minutes' order.
    two = [i["minutesActions"] for i in items.values() if len(i.get("minutesActions", [])) == 2]
    assert two and all(a["motion"]["scope"] == "item" for a in two[0])
    # Items the minutes say nothing about, and meetings without minutes, are unchanged.
    assert all("minutesActions" not in i for i in items.values() if i["number"] == "")
    assert sum(len(i.get("minutesActions", [])) for i in items.values()) == 71
    # Draft minutes are labelled as drafts on every action they record.
    db.execute("UPDATE meetings SET minutes_status='draft' WHERE id=%s", (nov3["meeting"]["id"],))
    drafted = exported_items(export_public(db, today=TODAY))
    statuses = {i["id"]: {a["minutesStatus"] for a in i.get("minutesActions", [])} for i in drafted.values()}
    assert all(statuses[i["id"]] == {"draft"} for i in nov3["agenda_items"] if statuses.get(i["id"]))
    assert statuses[by_number(nov17, "6")] == {"approved"}


def test_export_queries_do_not_grow_with_minutes_motions_or_votes(db, monkeypatch):
    from tahoe_ingest.core import export_public
    fixtures = [load(n) for n in SAMPLES]
    store(db, *fixtures)
    run(db, Reader(fixtures), meeting=fixtures[0]["meeting"]["id"])
    with statements(monkeypatch) as one:
        small = export_public(db, today=TODAY)
    run(db, Reader(fixtures))  # the other five meetings' minutes
    with statements(monkeypatch) as six:
        large = export_public(db, today=TODAY)
    count = lambda payload: sum(len(i.get("minutesActions", [])) for m in payload["meetings"] for i in m["items"])  # noqa: E731
    assert count(small) < count(large) == 71
    assert len(six) == len(one)


def test_minutes_page_url_replaces_a_packet_page_and_keeps_other_fragments():
    assert votes.minutes_page_url("https://x.gov/m.pdf", 3) == "https://x.gov/m.pdf#page=3"
    assert votes.minutes_page_url("https://x.gov/packet.pdf#page=41", 43) == "https://x.gov/packet.pdf#page=43"
    assert votes.minutes_page_url("https://x.gov/p.pdf#zoom=80&page=2", 5) == "https://x.gov/p.pdf#zoom=80&page=5"
    assert votes.minutes_page_url("https://x.gov/m.pdf#page=4", None) == "https://x.gov/m.pdf#page=4"


def test_export_check_rejects_inconsistent_minutes_actions():
    from tahoe_ingest.export_check import minutes_action_errors
    vote = lambda name, v, derived=False: {"name": name, "vote": v, "derived": derived}  # noqa: E731
    motion = {"scope": "item", "mover": "A", "seconder": "B", "result": "Passed", "outcome": "passed", "method": "parser",
              "derived": False, "votes": [vote("A", "yes"), vote("B", "no")],
              "counts": {"yes": 1, "no": 1, "abstain": 0, "recused": 0, "absent": 0}}
    good = {"text": "Passed Motion 2026-1", "records": [{"kind": "Motion", "number": "2026-1"}], "page": 2,
            "url": "https://x.gov/m.pdf#page=2", "minutesStatus": "draft", "motion": motion}
    assert minutes_action_errors(good, "i") == []
    assert minutes_action_errors({**good, "motion": None}, "i") == []
    assert minutes_action_errors({**good, "text": None, "motion": None}, "i")
    assert minutes_action_errors({**good, "minutesStatus": None}, "i")
    assert minutes_action_errors({**good, "motion": {**motion, "counts": {**motion["counts"], "yes": 2}}}, "i")
    assert minutes_action_errors({**good, "motion": {**motion, "derived": True}}, "i")
    assert minutes_action_errors({**good, "motion": {**motion, "votes": [], "counts": dict.fromkeys(motion["counts"], 0)}}, "i")
    count_only = {**motion, "votes": [], "counts": dict.fromkeys(motion["counts"], 0), "printed": {"yes": 4, "no": 1, "abstain": 0}}
    assert minutes_action_errors({**good, "motion": count_only}, "i") == []


# ---- shared helpers for new formats (IDEA-021 phase 3) -------------------------------------------------------------------

def test_labelled_lists_read_wrapped_titled_remote_and_inline_names():
    lines = ["    AYES:      Director Bender, Vice President Randall, Ms. Finn (via Zoom), and Board President",
             "               Murrell",
             "    NAYS:      none",
             "",
             "    ABSTAIN: None.  ABSENT: Dr. Laliotis (via telephonic)",
             "    Motion passed."]
    lists = vote_formats.read_lists(lines)
    assert lists.error is None and lists.end == 5
    assert lists.lists == {"yes": ["Bender", "Randall", "Finn", "Murrell"], "no": [], "abstain": [], "absent": ["Laliotis"]}
    assert [v["vote"] for v in lists.votes] == ["yes"] * 4 + ["absent"]
    assert lists.quote.splitlines()[0] == "AYES: Director Bender, Vice President Randall, Ms. Finn (via Zoom), and Board President Murrell"
    # Semicolons, a "Yeas"/"Abstentions" label, a recusal; a line that is not names ends the lists.
    lists = vote_formats.read_lists(["Yeas: Wilkins; Cox; Toub", "Abstentions: Hansford", "Recused: Clement",
                                     "The motion carried."])
    assert lists.lists == {"yes": ["Wilkins", "Cox", "Toub"], "abstain": ["Hansford"], "recused": ["Clement"]}
    assert lists.end == 3
    # A line that only holds names continues the list before it; a stop pattern ends the lists anyway.
    assert vote_formats.read_lists(["Ayes: Polivy, Romack", "Zabriskie"]).lists == {"yes": ["Polivy", "Romack", "Zabriskie"]}
    assert vote_formats.read_lists(["Ayes: Polivy, Romack", "Zabriskie"], stop=re.compile("Zab")).end == 1
    assert vote_formats.read_lists(["Motion by Director Cox"]).error == "no labelled list"
    assert vote_formats.read_lists(["Ayes: Cox, the rest"]).error


def test_printed_names_match_roll_call_members_by_surname_or_full_name_without_guessing():
    def members(*names):
        return {member_key(n): {"name": n} for n in names}
    full = members("Maria Ramirez-Thomas", "Jane Smith", "Robert Darzynkiewicz", "Alyce Wong")
    assert vote_formats.match_member("Ramirez Thomas", full) == "maria ramirezthomas"
    assert vote_formats.match_member("Ramirez -Thomas", full) == member_key("Maria Ramirez-Thomas")
    assert vote_formats.match_member("Smith", full) == "jane smith"
    assert vote_formats.match_member("J. Smith", full) == "jane smith"
    assert vote_formats.match_member("Darzykiewicz", full) == "robert darzynkiewicz"  # one letter off the surname
    assert vote_formats.match_member("Wang", full) is None  # under five letters: no misspelling allowed
    surnames = members("Smith", "Wong", "Ramirez Thomas")
    assert vote_formats.match_member("Jane Smith", surnames) == "smith"
    assert vote_formats.match_member("Maria Ramirez-Thomas", surnames) == "ramirez thomas"
    # Two members with one surname: only the first name or its initial decides, never a guess.
    twins = members("Jane Smith", "John Smith", "Alyce Wong")
    assert vote_formats.match_member("Smith", twins) is None
    assert vote_formats.match_member("J. Smith", twins) is None
    assert vote_formats.match_member("John Smith", twins) == "john smith"
    assert vote_formats.match_member("Jane  Smith", twins) == "jane smith"
    assert vote_formats.match_member("Dave Wong", twins) == "alyce wong"  # a first-name variant of the only Wong
    assert vote_formats.clean_name("Vice Chair Dr. Lee (via Zoom)") == "Lee"


# ---- matching items by title, inferred outcomes, procedural votes (IDEA-021 phase 3) ------------------------------------

SYNTHETIC_AGENDA = [
    {"id": "x:2", "number": "2", "title": "Approval of Minutes of the November 4 Meeting", "full_title": None,
     "section": "Consent Calendar", "order": 2},
    {"id": "x:4", "number": "4", "title": "Adoption of the Fiscal Year 2027 Budget", "full_title": None,
     "section": "Action Items", "order": 4},
    {"id": "x:5", "number": "5", "title": "Ordinance Amending Short-Term Rental Regulations", "full_title": None,
     "section": "Action Items", "order": 5},
    {"id": "x:6", "number": "6", "title": "Short-Term Rental Program Annual Update", "full_title": None,
     "section": "Action Items", "order": 6},
]
NO_MINUTES_ITEM = [i for i in SYNTHETIC_AGENDA if i["number"] != "2"]


def synthetic_block(key, number, title, cast=(("Lee", "yes"), ("Park", "yes"), ("Diaz", "no")), *, result="Motion passed.",
                    tally=None, position=10):
    motion = {"mover": "Lee", "seconder": "Park", "votes": [{"name": n, "vote": v, "item": None} for n, v in cast],
              "tally": tally, "result": result, "page": 1, "position": position + 1, "quote": "Motion by Lee"}
    return {"key": key, "kind": "item", "number": number, "title": title, "page": 1, "position": position,
            "text": f"{title}\nMotion by Lee", "motions": [motion], "pulled": [], "voteLike": True, "error": None,
            "actions": [{"text": result, "records": [], "page": 1, "motion": 0}] if result else []}


def synthetic(*blocks) -> dict:
    members = [{"name": n, "title": "Director", "present": True, "remote": False, "satFor": None}
               for n in ("Lee", "Park", "Diaz")]
    return {"rollCall": {"page": 1, "text": "Present: Lee, Park, Diaz", "attendance": members, "error": None},
            "presence": [], "blocks": list(blocks), "notes": []}


def test_an_item_heading_without_a_number_is_matched_by_its_title_alone():
    result = vote_check.check(synthetic(synthetic_block("title:budget", None, "Adoption of the FY 2027 Budget")),
                              SYNTHETIC_AGENDA)
    assert result["exceptions"] == []
    assert [m["itemNumber"] for m in result["motions"]] == ["4"]
    assert [(a["itemNumber"], a["agendaItemId"]) for a in result["actions"]] == [("4", "x:4")]


def test_items_out_of_agenda_order_or_with_a_stale_number_match_when_the_title_agrees():
    result = vote_check.check(synthetic(
        synthetic_block("item:5", "5", "Ordinance Amending Short-Term Rental Regulations", position=10),
        synthetic_block("item:4", "4", "Adoption of the Fiscal Year 2027 Budget", position=20),   # heard after item 5
        synthetic_block("item:8", "8", "Short-Term Rental Program Annual Update", position=30)),   # printed as 8 for 6
        SYNTHETIC_AGENDA)
    assert result["exceptions"] == []
    assert [m["itemNumber"] for m in result["motions"]] == ["5", "4", "6"]
    assert result["notes"] == ["item:8: item printed as 8 matched to agenda item 6 by its title"]


def test_a_heading_that_matches_no_single_agenda_item_stores_nothing_and_is_not_sent_to_claude():
    ambiguous = synthetic_block("title:str", None, "Short-Term Rental", position=10)
    procedural = synthetic_block("title:Approval of Minutes", None, "Approval of Minutes", position=20)
    speakers = {**synthetic_block("item:3", "3", "Jane Resident, Tahoe Paradise", position=30), "motions": [],
                "actions": [], "voteLike": False}
    parsed = synthetic(ambiguous, procedural, speakers)
    result = vote_check.check(parsed, NO_MINUTES_ITEM)
    assert result["motions"] == [] and result["actions"] == []
    assert [(e["block"], e["kind"], e["reason"]) for e in result["exceptions"]] == [
        ("title:str", "region", "heading 'Short-Term Rental' agrees with more than one agenda item (5, 6)"),
        ("title:Approval of Minutes", "region", "heading 'Approval of Minutes' does not match a stored agenda item")]

    class NoClaude:
        def __getattr__(self, name):
            raise AssertionError("an unmatched heading is never sent to Claude")
    read = votes.read_document(parsed, NO_MINUTES_ITEM, claude=NoClaude(), meeting={"id": "x", "local_date": None},
                               body="Board")
    assert [e["claudeCalled"] for e in read["exceptions"]] == [False, False]
    assert votes.review_notes(read["exceptions"])[1] == (
        "Minutes votes: a vote outside any agenda item (Approval of Minutes) was not stored; review required.")
    # When the agenda does list the approval of minutes, its title agrees and the vote is stored under that item.
    result = vote_check.check(synthetic(procedural), SYNTHETIC_AGENDA)
    assert result["exceptions"] == [] and [m["itemNumber"] for m in result["motions"]] == ["2"]


def test_two_headings_matched_to_one_agenda_item_store_neither():
    result = vote_check.check(synthetic(synthetic_block("item:4", "4", "Adoption of the Fiscal Year 2027 Budget"),
                                        synthetic_block("title:budget", None, "Fiscal Year 2027 Budget", position=20)),
                              SYNTHETIC_AGENDA)
    assert result["motions"] == [] and {e["kind"] for e in result["exceptions"]} == {"region"}


def test_an_outcome_is_inferred_from_named_votes_only_when_no_result_is_printed():
    def motion(**kwargs):
        result = vote_check.check(synthetic(synthetic_block("item:4", "4", "Fiscal Year 2027 Budget", **kwargs)),
                                  SYNTHETIC_AGENDA)
        assert result["exceptions"] == []
        return result["motions"][0]
    printed = motion()
    assert (printed["outcome"], printed["outcomeInferred"]) == ("passed", False)
    assert (motion(result=None)["outcome"], motion(result=None)["outcomeInferred"]) == ("passed", True)
    tie = motion(result=None, cast=(("Lee", "yes"), ("Park", "no"), ("Diaz", "abstain")))
    assert (tie["outcome"], tie["outcomeInferred"]) == ("failed", True)
    unanimous = motion(result=None, cast=(), tally={"unanimous": True})
    assert unanimous["derived"] and (unanimous["outcome"], unanimous["outcomeInferred"]) == ("passed", True)
    count_only = motion(result=None, cast=(), tally={"yes": 2, "no": 0, "abstain": 0})  # not everyone present: no votes
    assert count_only["votes"] == [] and (count_only["outcome"], count_only["outcomeInferred"]) == (None, False)


def test_an_inferred_outcome_is_stored_and_exported(db):
    sep22 = load(SEP22)
    store(db, sep22)
    run(db, Reader([sep22]))
    stored = db.execute("SELECT scope,outcome,outcome_inferred FROM minutes_motions WHERE outcome_inferred").fetchall()
    assert stored == [{"scope": "consent", "outcome": "passed", "outcome_inferred": True}]  # no result line printed
    exported = [a["motion"] for actions in votes.public_actions(db).values() for a in actions if a["motion"]]
    inferred = [m for m in exported if m.get("outcomeInferred")]
    assert inferred and all(m["scope"] == "consent" and m["result"] is None and m["outcome"] == "passed" for m in inferred)
    assert all("outcomeInferred" not in m for m in exported if m["result"])


def test_export_check_rejects_an_inferred_outcome_beside_a_printed_result():
    from tahoe_ingest.export_check import minutes_action_errors
    motion = {"scope": "item", "mover": "A", "seconder": "B", "result": None, "outcome": "passed", "outcomeInferred": True,
              "method": "parser", "derived": False, "votes": [{"name": "A", "vote": "yes", "derived": False}],
              "counts": {"yes": 1, "no": 0, "abstain": 0, "recused": 0, "absent": 0}}
    action = {"text": None, "records": [], "page": 2, "url": "https://x.gov/m.pdf#page=2", "minutesStatus": "draft",
              "motion": motion}
    assert minutes_action_errors(action, "i") == []
    assert minutes_action_errors({**action, "motion": {**motion, "result": "Passed"}}, "i")
    assert minutes_action_errors({**action, "motion": {**motion, "outcomeInferred": False}}, "i")


# ---- an approved copy that reads worse keeps the draft (IDEA-021 phase 3) --------------------------------------------------

def draft_then(db, approved: dict):
    """Store and read a draft of the November 3 minutes, then point the meeting at ``approved`` and read again."""
    draft = variant(load(NOV3), "Abstain: Horgan", "No: Horgan")
    draft["url"] = draft["url"].replace("doc_id=", "doc_id=draft-")
    draft["meeting"] = {**draft["meeting"], "minutes_status": "draft"}
    store(db, draft)
    reader = Reader([draft, approved])
    run(db, reader)
    before = counts(db, draft["meeting"]["id"])
    store(db, approved)
    return draft, reader, before, run(db, reader)


@pytest.mark.parametrize("change, reason", [
    (lambda a: {**a, "pages": [{**p, "text": "  \f "} for p in a["pages"]], "sha256": "f" * 64},
     "the approved copy has no text"),
    (lambda a: variant(a, "Present were Mayor Bass,", "Present were mayor bass,"),
     "the approved copy's roll call could not be read and the draft's was"),
    (lambda a: variant(a, "Abstain: Horgan", "Abstain: Smith"), "the approved copy gives 6 motions where the draft gave 7"),
])
def test_an_approved_copy_that_reads_worse_keeps_the_draft_and_is_read_once(db, change, reason):
    approved = change(load(NOV3))
    draft, reader, before, report = draft_then(db, approved)
    mid = approved["meeting"]["id"]
    assert report["keptDraft"] == [{"meeting": mid, "url": approved["url"], "reason": reason}]
    assert report["meetingsStored"] == 0 and report["claudeCalls"] == 0
    assert counts(db, mid) == before and before["motions"] == 7
    scan = db.execute("SELECT url,sha256,minutes_status,report FROM minutes_scans WHERE meeting_id=%s", (mid,)).fetchone()
    assert (scan["url"], scan["sha256"], scan["minutes_status"]) == (approved["url"], approved["sha256"], "approved")
    assert scan["report"]["keptDraft"]["reason"] == reason and scan["report"]["keptDraft"]["draftUrl"] == draft["url"]
    # The draft's rows link to the draft, labelled draft.
    actions = [a for found in votes.public_actions(db, [mid]).values() for a in found]
    assert actions and all(a["url"].startswith(draft["url"]) and a["minutesStatus"] == "draft" for a in actions)
    # Read once: later runs neither download the approved copy again nor change anything; a forced re-read of the
    # stored (draft) text keeps the record.
    calls = len(reader.calls)
    assert run(db, reader)["unchanged"] == 1 and len(reader.calls) == calls
    assert run(db, reader, force=True)["reread"] == 1 and len(reader.calls) == calls
    scan = db.execute("SELECT report FROM minutes_scans WHERE meeting_id=%s", (mid,)).fetchone()
    assert scan["report"]["keptDraft"]["reason"] == reason and counts(db, mid) == before


def test_a_second_worse_approved_copy_still_keeps_the_first_draft_and_a_better_one_replaces_it(db):
    blank = {**load(NOV3), "pages": [{"page_number": 1, "text": ""}], "sha256": "e" * 64}
    draft, reader, before, report = draft_then(db, blank)
    mid = blank["meeting"]["id"]
    second = {**variant(load(NOV3), "Present were Mayor Bass,", "Present were mayor bass,"),
              "url": blank["url"] + "&copy=2"}
    store(db, second)
    reader.documents[second["url"]] = second
    report = run(db, reader)
    assert [k["reason"] for k in report["keptDraft"]] == ["the approved copy's roll call could not be read and the draft's was"]
    scan = db.execute("SELECT report FROM minutes_scans WHERE meeting_id=%s", (mid,)).fetchone()["report"]
    assert scan["keptDraft"]["draftUrl"] == draft["url"] and counts(db, mid) == before
    better = {**load(NOV3), "url": blank["url"] + "&copy=3"}
    store(db, better)
    reader.documents[better["url"]] = better
    report = run(db, reader)
    assert report["keptDraft"] == [] and report["meetingsStored"] == 1
    actions = [a for found in votes.public_actions(db, [mid]).values() for a in found]
    assert all(a["url"].startswith(better["url"]) and a["minutesStatus"] == "approved" for a in actions)
