"""Minutes links that open the minutes file, not the agenda item that presents it (decision 0025 update, 2026-12-17).

The staff report rules list the files attached to minutes items, ``draft_minutes`` links the one holding each earlier
meeting's minutes, agencies that publish no minutes get no link, and the votes step never reads an agenda-item link.
No network; fixtures under tests/fixtures/staff-reports/.
"""
import copy
import os
import uuid
from datetime import date

import psycopg
import pytest

from tahoe_ingest import catalog, draft_minutes, records, staff_reports, votes
from tahoe_ingest.core import ingest_bundle, init_db
from tahoe_ingest.draft_minutes import _minutes_file, link_draft_minutes, names_day, request_minutes_rescans
from tahoe_ingest.source_discovery import page_links
from test_staff_reports import load, run_rule

import re


# --- Rules: the files attached to minutes items ------------------------------------------------------------------

def minutes_files(data):
    _, ctx, read = run_rule(data)
    numbers = {i["id"]: i["number"] for i in data["items"]}
    found = {numbers[a.item_id]: [f["url"] for f in a.files] for a in ctx.attachments
             if draft_minutes.MINUTES_ITEM.search(next(i["title"] for i in data["items"] if i["id"] == a.item_id))}
    return found, ctx, read


@pytest.mark.parametrize("agency, expected", [
    ("washoe-commissioners", {"8.A.1": ["https://washoe-nv.legistar1.com/washoe-nv/attachments/12752f3f-9748-4707-8cf2-26c133e54356.pdf",
                                        "https://washoe-nv.legistar1.com/washoe-nv/attachments/070ab3ec-7754-4f26-bd84-406ebbbcf3d0.pdf",
                                        "https://washoe-nv.legistar1.com/washoe-nv/attachments/3438bb9f-2d9b-4625-b05f-56c9d2c55773.pdf"]}),
    ("washoe-planning", {"7": ["https://washoe-nv.legistar1.com/washoe-nv/attachments/a2564554-b058-4a2b-89ca-fa6f0bf23d22.pdf"]}),
    # El Dorado's agenda prints no "Attachments:" list, so the Legistar row's files lack the agenda's signal.
    ("el-dorado-supervisors", {}),
    ("truckee-tahoe-airport", {
        "1": ["https://truckeetahoeairport.com/board_meetings/412/view_file?file=tab+01+-+september+23%2C+2026+special+meeting+minutes.pdf"],
        "2": ["https://truckeetahoeairport.com/board_meetings/412/view_file?file=tab+02+-+september+23%2C+2026+regular+meeting+minutes.pdf"]}),
    ("ovpsd", {"E-1": ["https://ovpsd.org/wp-content/uploads/2026/10/E-1_2026-09-29_RegularMeetingMinutes_DRAFT.pdf"]}),
    ("trpa-governing", {"5.A": ["https://www.trpa.gov/wp-content/uploads/Draft-September-23-Governing-Board-Minutes.pdf"]}),
    ("north-tahoe-fire", {"5": ["https://www.ntfire.net/s/5-CL-Approval-of-MinutesSeptember-2026.pdf"]}),
    ("slt-planning", {"1": ["https://slt.granicus.com/MetaViewer.php?view_id=6&clip_id=2320&meta_id=218975"]}),
])
def test_rules_list_the_files_attached_to_minutes_items(agency, expected):
    found, ctx, _ = minutes_files(load(agency))
    assert found == expected
    # Minutes items stay without a staff report.
    data = load(agency)
    mapped, _, _ = run_rule(data)
    assert all(mapped[n] is None for n in expected)


def test_legistar_lists_only_files_the_agenda_prints_under_the_item():
    data = load("washoe-commissioners")
    page = data["stored"][next(iter(data["stored"]))]
    number = next(n for n, text in page.items() if "8.A.1." in text)
    page[number] = page[number].replace("2026-09-08 W", "")
    found, _, _ = minutes_files(data)
    assert [u.rsplit("/", 1)[1][:8] for u in found["8.A.1"]] == ["12752f3f", "070ab3ec"]


def test_airport_reads_the_attachments_page_for_minutes_items_alone():
    data = load("truckee-tahoe-airport")
    data["items"] = [i for i in data["items"] if i["number"] in ("1", "2")]
    data["expected"] = {"1": None, "2": None}
    found, ctx, read = minutes_files(data)
    assert set(found) == {"1", "2"} and read == [data["meeting"]["official_url"]]


def test_trpa_minutes_item_takes_its_agenda_row_link_first():
    data = load("trpa-governing")
    item = next(i for i in data["items"] if i["number"] == "5.A")
    citation = item["citations"][0]
    agenda = next(d for d in data["documents"] if d["version_id"] == citation["documentId"])
    url = "https://www.trpa.gov/wp-content/uploads/Draft-September-23-2026-GB-Minutes-row.pdf"
    data["downloads"][agenda["url"]]["links"].append(
        {"page": citation["page"], "top": 400, "left": 120, "width": 300, "height": 12, "url": url, "text": citation["quote"]})
    found, ctx, _ = minutes_files(data)
    assert found["5.A"] == [url]
    assert next(a for a in ctx.attachments if a.item_id == item["id"]).evidence["agendaPage"] == citation["page"]


def test_slt_commission_reaches_the_clip_agenda_when_the_event_url_is_gone():
    data = load("slt-planning")
    event = "https://slt.granicus.com/AgendaViewer.php?view_id=6&event_id=1381"
    for document in data["documents"]:
        document["url"] = event  # stored before the clip existed; the event URL now serves a 404 page
    found, ctx, read = minutes_files(data)
    assert found == {"1": ["https://slt.granicus.com/MetaViewer.php?view_id=6&clip_id=2320&meta_id=218975"]}
    assert read[0] == event and "https://slt.granicus.com/GeneratedAgendaViewer.php?view_id=6&clip_id=2320" in read
    mapped, _, _ = run_rule(copy.deepcopy(data))
    assert [n for n, m in mapped.items() if m] == [n for n, e in data["expected"].items() if e]


def test_slt_commission_without_any_clip_still_retries_a_failed_agenda():
    data = load("slt-planning")
    for document in data["documents"]:
        document["url"] = "https://slt.granicus.com/AgendaViewer.php?view_id=6&event_id=1381"
    data["meeting"]["official_url"] = "https://slt.granicus.com/AgendaViewer.php?view_id=6&event_id=1381"
    with pytest.raises(staff_reports.FetchFailed):
        run_rule(data)


# --- draft_minutes: choosing the file ---------------------------------------------------------------------------

@pytest.mark.parametrize("text, day, expected", [
    ("12 01 2026 City Council Minutes .docx 12_01_2026_City_Council_Minutes_.pdf", date(2026, 12, 1), True),
    ("090126_PC Minutes_Draft - TMP 12407", date(2026, 9, 1), True),
    ("09012026 Minutes", date(2026, 9, 1), True),
    ("E-1_2026-09-29_RegularMeetingMinutes_DRAFT.pdf", date(2026, 9, 29), True),
    ("10.21.26 Board Minutes", date(2026, 10, 21), True),
    ("Minutes Sept. 23 Special", date(2026, 9, 23), True),
    ("TAB 02 - OCTOBER 16, 2026 SPECIAL MEETING MINUTES.pdf", date(2026, 10, 16), True),
    ("2026-09-08 W", date(2026, 9, 9), False),
    ("Minutes Sept. 23, 2025", date(2026, 9, 23), False),
    ("090126 Minutes", date(2026, 9, 2), False),
    ("Resolution 1209012026", date(2026, 9, 1), False),
    ("a2564554-b058-4a2b-89ca-fa6f0bf23d22.pdf", date(2026, 9, 1), False),
])
def test_names_day(text, day, expected):
    assert names_day(text, day) is expected


def target(day, title="Board Meeting"):
    return {"local_date": day, "title": title}


def file(name, url=None):
    return {"name": name, "url": url or f"https://example.gov/{name.replace(' ', '_')}.pdf", "label": name}


def test_each_meeting_an_item_presents_gets_its_own_file():
    files = [file("2026-10-13 Staff Report"), file("2026-08-25 W"), file("2026-09-08 W")]
    assert _minutes_file(files, target(date(2026, 8, 25)), single=False, same_day=1)["name"] == "2026-08-25 W"
    assert _minutes_file(files, target(date(2026, 9, 8)), single=False, same_day=1)["name"] == "2026-09-08 W"
    # Washoe Planning's December 1 item presents November 4 and November 9: each takes its own file.
    files = [file("110426_PC Minutes_Draft"), file("110926_PC Minutes_Draft")]
    assert _minutes_file(files, target(date(2026, 11, 4)), single=False, same_day=1)["name"] == "110426_PC Minutes_Draft"
    assert _minutes_file(files, target(date(2026, 11, 9)), single=False, same_day=1)["name"] == "110926_PC Minutes_Draft"
    assert _minutes_file(files, target(date(2026, 11, 10)), single=False, same_day=1) is None


def test_same_day_special_and_regular_meetings_must_agree():
    special = file("TAB 01 - SEPTEMBER 23, 2026 SPECIAL MEETING MINUTES.pdf")
    regular = file("TAB 02 - SEPTEMBER 23, 2026 REGULAR MEETING MINUTES.pdf")
    day = date(2026, 9, 23)
    assert _minutes_file([special], target(day, "Board of Directors Special Meeting"), single=True, same_day=2) == special
    assert _minutes_file([special], target(day, "Board of Directors Meeting"), single=True, same_day=2) is None
    assert _minutes_file([regular], target(day, "Board of Directors Meeting"), single=True, same_day=2) == regular
    # With one meeting that day, a source's special or regular label is not held against it.
    assert _minutes_file([special], target(day, "Board of Directors Meeting"), single=True, same_day=1) == special


def test_an_undated_file_is_taken_only_as_the_single_minutes_file_of_a_single_meeting():
    minutes, report = file("Minutes"), file("Staff Report")
    day = date(2026, 9, 18)
    assert _minutes_file([minutes, report], target(day), single=True, same_day=1) == minutes
    assert _minutes_file([minutes, report], target(day), single=False, same_day=1) is None
    assert _minutes_file([minutes, file("Committee Minutes")], target(day), single=True, same_day=1) is None
    assert _minutes_file([file("Minutes of September 8, 2026")], target(day), single=True, same_day=1) is None


def test_final_copy_beats_the_draft_and_word_files_and_executive_summaries_are_left_out():
    draft, final = file("Draft Minutes 10-20-2026"), file("Final Minutes 10-20-2026")
    day = date(2026, 10, 20)
    assert _minutes_file([draft, final], target(day), single=True, same_day=1) == final
    word = file("10 20 2026 Minutes", "https://example.gov/10_20_2026_Minutes.docx")
    assert _minutes_file([word], target(day), single=True, same_day=1) is None
    assert _minutes_file([file("10 20 2026 Executive Summary")], target(day), single=True, same_day=1) is None


# --- Database: links, the rescan request, and agencies without minutes ------------------------------------------

@pytest.fixture
def db():
    url = os.getenv("TEST_DATABASE_URL") or os.getenv("DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL or DATABASE_URL is required")
    schema = "test_minutes_links_" + uuid.uuid4().hex
    with psycopg.connect(url, autocommit=True) as admin:
        admin.execute(f'CREATE SCHEMA "{schema}"')
    try:
        with psycopg.connect(url, options=f"-c search_path={schema}") as connection:
            connection.row_factory = psycopg.rows.dict_row
            init_db(connection)
            yield connection
    finally:
        with psycopg.connect(url, autocommit=True) as admin:
            admin.execute(f'DROP SCHEMA "{schema}" CASCADE')


def meeting(agency, source_id, day, items, title="Board Meeting"):
    pages = ["AGENDA " + " ".join(i["title"] for i in items)]
    return {"agency": agency, "id": source_id, "title": title, "date": day,
            "source_meeting_url": f"https://example.gov/meetings/{source_id}", "status": "scheduled",
            "documents": [{"id": f"{agency}-agenda", "title": "Agenda", "url": f"https://example.gov/{source_id}.pdf",
                           "sha256": f"{abs(hash((agency, source_id))):064x}"[-64:], "fetched_at": "2026-10-01T00:00:00Z",
                           "page_count": 1, "warnings": []}],
            "pages": [{"document_id": f"{agency}-agenda", "page_number": 1, "text": pages[0]}],
            "agenda_items": [{**i, "source_number": i["number"], "order": n,
                              "source_pages": [{"document_id": f"{agency}-agenda", "page_number": 1, "quote": i["title"]}]}
                             for n, i in enumerate(items, 1)],
            "items_complete": True, "documents_complete": True}


def links(db, mid):
    return db.execute("SELECT minutes_url,minutes_status,minutes_note FROM meetings WHERE id=%s", (mid,)).fetchone()


def attach(db, item_id, files):
    db.execute("""INSERT INTO item_attachments(item_id,source_fingerprint,method,files,evidence)
        SELECT id,source_fingerprint,'test',%s::jsonb,'{}'::jsonb FROM agenda_items WHERE id=%s""",
               (psycopg.types.json.Json(files), item_id))


def test_an_attached_minutes_file_replaces_the_agenda_item_link_and_a_rescan_is_requested_until_then(db):
    earlier = meeting("ttd", "7144", "2026-08-05", [{"number": "I.A", "title": "Call to order"}])
    later = meeting("ttd", "7070", "2026-10-07", [{"number": "I.C", "title": "Approval of Minutes of August 5, 2026"},
                                                  {"number": "II.A", "title": "Budget"}])
    assert ingest_bundle(db, {"meetings": [earlier, later]})["failed"] == 0
    assert link_draft_minutes(db, since=date(2026, 1, 1)) == {"matched": 1, "updated": 1}
    fallback = links(db, "ttd:7144")
    assert fallback == {"minutes_url": "https://example.gov/7070.pdf#page=1", "minutes_status": "draft",
                        "minutes_note": "Item I.C on the October 7, 2026 agenda"}
    assert votes.minutes_source(fallback) is False

    # The later meeting was scanned before its rule listed minutes files: the rescan request marks it, once.
    db.execute("INSERT INTO staff_report_scans(meeting_id,items_sha256,status,report) VALUES ('ttd:7070','current','done','{}')")
    dry = request_minutes_rescans(db, since=date(2026, 1, 1))
    assert dry["wouldMark"] == 1 and dry["meetings"] == [{"meeting": "ttd:7070", "minutesOf": ["ttd:7144"], "state": "would mark"}]
    assert db.execute("SELECT items_sha256 FROM staff_report_scans").fetchone()["items_sha256"] == "current"
    assert request_minutes_rescans(db, since=date(2026, 1, 1), dry_run=False)["marked"] == 1
    assert request_minutes_rescans(db, since=date(2026, 1, 1), dry_run=False)["marked"] == 0
    meetings = staff_reports._load(db, agency="ttd", meeting=None)
    assert "ttd:7070" in [m.id for m in staff_reports._pending(db, meetings, force=False, today=date(2026, 12, 17))]

    # Once the scan lists the item's files, the minutes file replaces the agenda-item link on the next run.
    attach(db, "ttd:7070:I.C", [{"url": "https://example.gov/files/I.C-Staff-Report.pdf", "name": "Staff Report", "label": "Staff Report"},
                                {"url": "https://example.gov/files/080526-Board-Minutes.pdf", "name": "080526 Board Minutes",
                                 "label": "080526 Board Minutes"}])
    assert link_draft_minutes(db, since=date(2026, 1, 1)) == {"matched": 1, "updated": 1}
    row = links(db, "ttd:7144")
    assert row == {"minutes_url": "https://example.gov/files/080526-Board-Minutes.pdf", "minutes_status": "draft",
                   "minutes_note": "Attached to item I.C on the October 7, 2026 agenda"}
    assert votes.minutes_source(row) is True
    assert link_draft_minutes(db, since=date(2026, 1, 1))["updated"] == 0  # idempotent
    assert request_minutes_rescans(db, since=date(2026, 1, 1))["meetings"] == []

    # An attachment list stored for an earlier version of the item's text is not used.
    db.execute("UPDATE item_attachments SET source_fingerprint='old'")
    db.execute("UPDATE meetings SET minutes_url=NULL,minutes_status=NULL,minutes_note=NULL WHERE id='ttd:7144'")
    link_draft_minutes(db, since=date(2026, 1, 1))
    assert links(db, "ttd:7144")["minutes_note"] == "Item I.C on the October 7, 2026 agenda"


def test_agencies_that_publish_no_minutes_get_no_minutes_link(db):
    assert {"trcd", "state-lands"} <= records.minutes_unpublished()
    earlier = meeting("trcd", "2026-10-15", "2026-10-15", [{"number": "I", "title": "Call to order"}])
    later = meeting("trcd", "2026-12-17", "2026-12-17", [{"number": "VIII.1", "title": "October 15, 2026, Board Meeting Minutes"}])
    assert ingest_bundle(db, {"meetings": [earlier, later]})["failed"] == 0
    assert link_draft_minutes(db, since=date(2026, 1, 1)) == {"matched": 0, "updated": 0}
    assert links(db, "trcd:2026-10-15") == {"minutes_url": None, "minutes_status": None, "minutes_note": None}
    # No source stores one either: a listing link offered on capture, or a record matched later.
    listed = {**earlier, "minutes_url": "https://example.gov/minutes.pdf", "minutes_status": "approved", "partial_logistics": True}
    assert ingest_bundle(db, {"meetings": [listed]})["failed"] == 0
    stored = db.execute("SELECT * FROM meetings WHERE id='trcd:2026-10-15'").fetchone()
    assert stored["minutes_url"] is None
    assert records.apply_links(db, dict(stored), {"minutes_url": "https://example.gov/m.pdf", "minutes_status": "draft"}) is False

    # Links stored before the registry said so are cleared by the cleanup, a dry run unless asked.
    db.execute("""UPDATE meetings SET minutes_url='https://example.gov/12-17.pdf#page=3',minutes_status='draft',
        minutes_note='Item VIII.1 on the December 17, 2026 agenda' WHERE id='trcd:2026-10-15'""")
    dry = records.clean_unpublished_minutes(db)
    assert dry["dryRun"] and dry["cleared"] == 0 and [m["id"] for m in dry["meetings"]] == ["trcd:2026-10-15"]
    assert links(db, "trcd:2026-10-15")["minutes_url"]
    assert records.clean_unpublished_minutes(db, dry_run=False)["cleared"] == 1
    assert links(db, "trcd:2026-10-15") == {"minutes_url": None, "minutes_status": None, "minutes_note": None}
    assert records.clean_unpublished_minutes(db, dry_run=False)["meetings"] == []


# --- votes, discovery, and the registry -------------------------------------------------------------------------

def test_votes_read_nothing_behind_an_agenda_item_link_even_without_a_page_fragment():
    html_agenda = {"minutes_url": "https://ovpsd.org/agenda/regular-board-meeting-tuesday-october-27-2026-830-a-m/",
                   "minutes_note": "Item E-1 on the October 27, 2026 agenda"}
    assert votes.minutes_source(html_agenda) is False
    assert votes.minutes_source({**html_agenda, "minutes_note": "On the October 27, 2026 agenda"}) is False
    attached = {"minutes_url": "https://ovpsd.org/wp-content/uploads/2026/10/E-1_2026-09-29_RegularMeetingMinutes_DRAFT.pdf",
                "minutes_note": "Attached to item E-1 on the October 27, 2026 agenda"}
    assert votes.minutes_source(attached) is True
    packet = {"minutes_url": "https://example.gov/p.pdf#page=4", "minutes_note": "In the October 7, 2026 agenda packet, page 4"}
    assert votes.minutes_source(packet) == ("https://example.gov/p.pdf", 4)
    assert votes.minutes_source({"minutes_url": "https://example.gov/approved.pdf", "minutes_note": None}) is True


def test_trpa_page_reads_a_bare_minutes_link_from_its_file_name():
    page = """<a href="https://www.trpa.gov/wp-content/uploads/DRAFT-March-11-2026-APC-Minutes.pdf">Minutes</a>
    <a href="https://www.trpa.gov/wp-content/uploads/DRAFT-March-11-2026-Legal-Committee-Minutes.pdf">Minutes</a>
    <a href="https://www.trpa.gov/wp-content/uploads/May-13-2026-APC-Agenda.pdf">Agenda</a>"""
    own, earlier = page_links("trpa-advisory", re.compile("Advisory Planning Commission"), "2026-05-13", page,
                              "https://www.trpa.gov/apc-may-13-2026/")
    assert own == {}
    assert [(e["date"], e["minutes_url"], e["minutes_status"]) for e in earlier] == [
        ("2026-03-11", "https://www.trpa.gov/wp-content/uploads/DRAFT-March-11-2026-APC-Minutes.pdf", "draft")]


def test_registry_minutes_block():
    trcd = next(a for a in catalog.agency_catalog() if a["id"] == "trcd")
    assert trcd["minutes"]["published"] is False
    for bad in ({"published": True}, {"published": False, "extra": 1}, {"published": False, "note": " "}, []):
        with pytest.raises(ValueError):
            catalog.validate_minutes({"id": "x", "minutes": bad})
    catalog.validate_minutes({"id": "x", "minutes": {"published": False}})
