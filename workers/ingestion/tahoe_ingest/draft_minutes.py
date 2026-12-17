"""Draft minutes found through a later meeting's agenda (IDEA-017, decision 0025).

Most agencies never post approved minutes. The draft goes into the packet of the
same body's next meeting as a consent item: "Approval of Minutes of June 3, 2026",
"Minutes of August 25, 2026, Regular Meeting.", "City Council Meeting Minutes".
This step links each earlier meeting to that item, labelled as a draft.

Matching uses stored agenda items only, so it reaches meetings older than the
scheduled discovery window:

- A dated item (in its title or cited agenda text) belongs to the same agency's
  meeting on each named date, up to MAX_GAP_DAYS earlier. Dates on which the agency
  has no meeting (another body's minutes, such as an advisory committee's) are skipped.
- An undated item belongs to the agency's immediately preceding meeting, only when
  exactly one meeting was held that day and the item names no other body.
- The earliest later meeting wins when several agendas list the same minutes.

The link opens the packet page where those minutes begin when the stored text
shows one (a page outside the agenda that says "minutes" and the date near its top);
otherwise the minutes file the agenda attaches to the item (``item_attachments``, stored
by the staff report step), chosen by the date its name prints or, for an item that
presents one meeting's minutes, as the item's only file named minutes; otherwise it
opens the agenda at the item. Listing links (tahoe_ingest.records) always outrank these.

Agencies whose registry entry says ``"minutes": {"published": false}`` get no link.
"""
from __future__ import annotations

import json
import re
import urllib.parse
from datetime import date, timedelta

from .records import apply_links, dates_in, merged, minutes_unpublished, qualifiers, FIELDS

MINUTES_ITEM = re.compile(r"\bminutes\b", re.I)
SPEAKING_TIME = re.compile(r"\b(?:\d+|one|two|three|four|five|ten)[- ]minutes?\b", re.I)
UNDATED_WORDS = re.compile(r"\b(?:approv(?:e|al)|adopt(?:ion)?|consider(?:ation)?|of|the|draft|regular|special|meeting|minutes|and)\b", re.I)
MAX_GAP_DAYS = 200
UNDATED_MIN_GAP_DAYS = 10  # minutes are seldom ready for a meeting a week later
UNDATED_MAX_GAP_DAYS = 120
HEAD_CHARS = 600
FOLLOWING_CHARS = 300
# The note of a link to the agenda item itself, not to the minutes' own pages ("Item 6.1 on the September 8, 2026
# agenda", "On the September 8, 2026 agenda"). The votes step reads nothing behind such a link.
AGENDA_ITEM_NOTE = re.compile(r"^(?:Item \S+ )?[Oo]n the .+ agenda$")
NOT_MINUTES_FILE = re.compile(r"staff\s*report|executive\s*summary|\bmemo(?:randum)?\b|\bcover\s*sheet\b", re.I)
_MONTH_NAMES = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
                "november", "december")


def _json(value):
    return json.loads(value) if isinstance(value, str) else (value or [])


def _long(day: date) -> str:
    return f"{day:%B} {day.day}, {day.year}"


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]+", text.lower()) if len(w) > 2}


def minutes_targets(item: dict, meetings: list[dict]) -> list[dict]:
    """The earlier meetings of the item's agency whose minutes this agenda item presents."""
    if not MINUTES_ITEM.search(item["title"]) or SPEAKING_TIME.search(item["title"]):
        return []
    later = item["local_date"]
    earlier = [m for m in meetings if m["local_date"] and m["local_date"] < later and m.get("status") != "canceled"
               and "closed" not in qualifiers(m["title"])]
    text = " ".join([item["title"], *(c.get("quote", "") for c in _json(item["citations"])), item.get("following", "")])
    named = [d for d in dates_in(text) if timedelta(days=1) <= later - d <= timedelta(days=MAX_GAP_DAYS)]
    if named:
        found = []
        for day in named:
            same = [m for m in earlier if m["local_date"] == day]
            if len(same) > 1:  # "Minutes: May 20, 2026, Special Meeting" next to the regular meeting's item
                same = [m for m in same if qualifiers(m["title"]) == qualifiers(item["title"])]
            if len(same) == 1:
                found.append(same[0])
        return found
    # Undated: words other than "approval of the draft regular meeting minutes" must
    # all appear in the later meeting's title ("City Council Meeting Minutes" on a City
    # Council agenda), so another body's minutes are never taken for this body's.
    rest = _words(UNDATED_WORDS.sub(" ", item["title"]))
    if rest - _words(item["meeting_title"]) or not earlier:
        return []
    previous = max(m["local_date"] for m in earlier)
    same = [m for m in earlier if m["local_date"] == previous]
    if len(same) != 1 or not timedelta(days=UNDATED_MIN_GAP_DAYS) <= later - previous <= timedelta(days=UNDATED_MAX_GAP_DAYS):
        return []
    return same


def following_text(page_text: str, quote: str, next_title: str | None) -> str:
    """Agenda text after an item's cited line, up to the next item's title or FOLLOWING_CHARS.

    Sub-items often carry the dates: "1. Minutes a. Parks and Recreation Committee –
    September 8, 2026 … c. Board of Directors Meeting – September 18, 2026".
    """
    text = re.sub(r"\s+", " ", page_text or "")
    quote = re.sub(r"\s+", " ", quote or "").strip()
    start = text.find(quote) if quote else -1
    if start < 0:
        return ""
    rest = text[start + len(quote):start + len(quote) + FOLLOWING_CHARS]
    if next_title and len(next_title.strip()) >= 15:  # a short title ("Finance") can be a sub-item's first word
        cut = rest.find(re.sub(r"\s+", " ", next_title).strip()[:40])
        if cut >= 0:
            rest = rest[:cut]
    return rest


def minutes_heading(head: str, day: date) -> bool:
    """True when a page's opening text is the start of minutes of ``day``.

    The word "minutes" must come early and not after "agenda" or an approval verb, so an
    agenda page listing "Approve the Regular Meeting Minutes of August 11, 2026" is not taken
    for the minutes themselves.
    """
    found = MINUTES_ITEM.search(head[:HEAD_CHARS])
    if not found:
        return False
    before = head[:found.start()]
    if re.search(r"\bagenda\b", before, re.I) or re.search(r"\b(?:approv\w*|adopt\w*)\b(?:\W+\w+){0,6}\W*$", before, re.I):
        return False
    return day in dates_in(head)


def _minutes_page(pages: list[dict], day: date, agenda_pages: set) -> dict | None:
    """The first packet page outside the agenda that opens the minutes of ``day``."""
    for page in sorted(pages, key=lambda p: (p["page_number"], p["version_id"])):
        if (page["version_id"], page["page_number"]) in agenda_pages or page["media_type"] != "application/pdf":
            continue
        if minutes_heading(page["head"], day):
            return page
    return None


def _file_text(file: dict) -> str:
    """A file's printed name and its URL's file name, with underscores and escapes read as spaces."""
    path = urllib.parse.urlparse(file.get("url") or "").path
    name = urllib.parse.unquote(path.rsplit("/", 1)[-1])
    return re.sub(r"[_+]+", " ", f"{file.get('name') or ''} {name}")


def names_day(text: str, day: date) -> bool:
    """True when ``text`` (a file name) writes ``day``: any form ``records.dates_in`` reads ("September 23, 2026",
    "2026-09-08", "10.21.26"), or the compact forms agencies give minutes files: "12 01 2026", "09_22_2026",
    "090126", "09012026", and a month and day with no year ("Sept. 23"). Patterns are built from ``day``, so
    unrelated numbers are never read as dates."""
    text = re.sub(r"_+", " ", text or "")
    if day in dates_in(text):
        return True
    m, d, y, yy = f"{day.month:02d}", f"{day.day:02d}", str(day.year), f"{day.year % 100:02d}"
    sep = r"[ .-]+"
    forms = [rf"0?{day.month}{sep}0?{day.day}{sep}(?:{y}|{yy})", rf"{m}{d}(?:{y}|{yy})"]
    month = _MONTH_NAMES[day.month - 1]
    names = sorted({month, month[:3], month[:4]}, key=len, reverse=True)
    forms.append(rf"(?:{'|'.join(names)})\.?\s*0?{day.day}(?:st|nd|rd|th)?(?!\s*,?\s*\d{{4}})")
    return any(re.search(rf"(?<![0-9A-Za-z]){form}(?![0-9A-Za-z])", text, re.I) for form in forms)


def _minutes_file(files: list[dict], target: dict, *, single: bool, same_day: int) -> dict | None:
    """The file attached to a minutes item that holds ``target``'s minutes, or None when no one file is certain.

    By date: the files whose name writes the target's date, staff reports and executive summaries left out. By
    elimination, for an item presenting one meeting's minutes (``single``): its only file named minutes that writes
    no other date. When the agency met more than once that day (``same_day``), the special or regular label in the
    file name must agree with the meeting's. Of a draft and a final copy, the final is taken. Word files are left out.
    """
    # The votes step reads minutes as PDFs, so a Word file is never taken.
    usable = [f for f in files if f.get("url") and not NOT_MINUTES_FILE.search(_file_text(f))
              and not re.search(r"\.docx?$", urllib.parse.urlparse(f["url"]).path, re.I)]
    day = target["local_date"]
    chosen = [f for f in usable if names_day(_file_text(f), day)]
    if not chosen and single:
        chosen = [f for f in usable if MINUTES_ITEM.search(_file_text(f))
                  and all(d == day for d in dates_in(_file_text(f)))]
    if same_day > 1:
        chosen = [f for f in chosen if qualifiers(_file_text(f)) == qualifiers(target["title"])]
    if len(chosen) > 1:
        final = [f for f in chosen if re.search(r"\bfinal\b", _file_text(f), re.I)]
        if len(final) == 1:
            chosen = final
    return chosen[0] if len(chosen) == 1 else None


def find_draft_minutes(conn, *, since: date) -> tuple[dict[str, dict], dict[str, dict]]:
    """(meeting ID → draft-minutes links, stored meetings by ID) from agendas of meetings dated ``since`` or later.

    Six queries in all, whatever the number of meetings.
    """
    found, meetings = _find(conn, since=since)
    return {mid: links for mid, (links, _) in found.items()}, meetings


def _find(conn, *, since: date) -> tuple[dict[str, tuple[dict, str]], dict[str, dict]]:
    """``find_draft_minutes`` with the later meeting each link comes from: {meeting ID: (links, later meeting ID)}."""
    from .core import stored_page_texts
    items = list(conn.execute("""SELECT i.id,i.meeting_id,i.number,i.item_order,i.title,i.citations FROM agenda_items i
        WHERE i.active AND i.meeting_id IN (SELECT i2.meeting_id FROM agenda_items i2 JOIN meetings m ON m.id=i2.meeting_id
          WHERE i2.active AND i2.title ~* '\\mminutes\\M' AND m.local_date >= %s AND m.quarantine_reason IS NULL)""", (since,)))
    if not items:
        return {}, {}
    meetings = {m["id"]: dict(m) for m in conn.execute("""SELECT id,agency_id,title,local_date,status,official_url,
        minutes_url,minutes_status,minutes_note,recording_url FROM meetings
        WHERE quarantine_reason IS NULL AND local_date >= %s""", (since - timedelta(days=MAX_GAP_DAYS),))}
    later_ids = sorted({i["meeting_id"] for i in items if i["meeting_id"] in meetings})
    agenda_pages: dict[str, set] = {}
    for item in items:
        for citation in _json(item["citations"]):
            agenda_pages.setdefault(item["meeting_id"], set()).add((citation.get("documentId"), int(citation.get("page") or 0)))
    pages: dict[str, list[dict]] = {}
    # Extracted text keeps layout whitespace, so a page's opening words are read with spaces collapsed.
    for p in conn.execute("""SELECT * FROM (SELECT c.meeting_id,v.id AS version_id,v.url,v.media_type,p.page_number,
              left(regexp_replace(left(p.text,4000),'\\s+',' ','g'),%s) AS head
            FROM document_current c JOIN document_versions v ON v.id=c.version_id
            JOIN document_pages p ON p.document_version_id=v.id WHERE c.meeting_id=ANY(%s)) pages
            WHERE head ~* '\\mminutes\\M'""", (HEAD_CHARS, later_ids)):
        pages.setdefault(p["meeting_id"], []).append(dict(p))
    cited = sorted({c.get("documentId") for i in items for c in _json(i["citations"]) if c.get("documentId")})
    versions = {v["id"]: v for v in conn.execute("SELECT id,url,media_type FROM document_versions WHERE id=ANY(%s)", (cited,))}

    minutes_items = [i for i in items if MINUTES_ITEM.search(i["title"])]
    # The files the agenda links under each minutes item, as the staff report step last stored them for its current text.
    attached = {r["item_id"]: _json(r["files"]) for r in conn.execute("""SELECT t.item_id,t.files FROM item_attachments t
            JOIN agenda_items i ON i.id=t.item_id AND i.source_fingerprint=t.source_fingerprint
            WHERE t.item_id=ANY(%s)""", (sorted(i["id"] for i in minutes_items),))}
    first_citation = {i["id"]: _json(i["citations"])[0] for i in minutes_items if _json(i["citations"])}
    page_texts = stored_page_texts(conn, list(first_citation.values()))
    ordered: dict[str, list[dict]] = {}
    for item in sorted(items, key=lambda i: i["item_order"]):
        ordered.setdefault(item["meeting_id"], []).append(item)

    unpublished = minutes_unpublished()
    by_agency: dict[str, list[dict]] = {}
    for m in meetings.values():
        by_agency.setdefault(m["agency_id"], []).append(m)
    chosen: dict[str, tuple] = {}
    for item in sorted(minutes_items, key=lambda i: i["id"]):
        later = meetings.get(item["meeting_id"])
        if not later or not later["local_date"] or later["local_date"] < since or later["agency_id"] in unpublished:
            continue
        siblings = ordered[item["meeting_id"]]
        after = next((s["title"] for s in siblings[siblings.index(item) + 1:]), None)
        citation = first_citation.get(item["id"])
        following = following_text(page_texts.get((citation["documentId"], int(citation["page"])), ""),
                                   citation.get("quote", ""), after) if citation else ""
        context = {**item, "local_date": later["local_date"], "meeting_title": later["title"], "following": following}
        agency_meetings = by_agency.get(later["agency_id"], [])
        targets = minutes_targets(context, agency_meetings)
        for target in targets:
            key = (later["local_date"], later["id"], item["id"])
            if target["id"] in chosen and chosen[target["id"]][0] <= key:
                continue
            same_day = sum(1 for m in agency_meetings if m["local_date"] == target["local_date"] and m.get("status") != "canceled"
                           and "closed" not in qualifiers(m["title"]))
            chosen[target["id"]] = (key, _link(item, later, target, pages.get(later["id"], []),
                                               agenda_pages.get(later["id"], set()), versions,
                                               files=attached.get(item["id"], []), single=len(targets) == 1,
                                               same_day=same_day), later["id"])
    return {mid: (links, later_id) for mid, (_, links, later_id) in chosen.items()}, meetings


def _link(item, later, target, pages, agenda_pages, versions, *, files=(), single=True, same_day=1) -> dict:
    when = _long(later["local_date"])
    page = _minutes_page(pages, target["local_date"], agenda_pages)
    if page:
        return {"minutes_url": f"{page['url']}#page={page['page_number']}", "minutes_status": "draft",
                "minutes_note": f"In the {when} agenda packet, page {page['page_number']}"}
    attached = _minutes_file(list(files), target, single=single, same_day=same_day)
    if attached:
        # The same rank as the agenda-item link below, so it replaces one stored by an earlier run.
        where = f"item {item['number']} on the {when} agenda" if item["number"] else f"the {when} agenda"
        return {"minutes_url": attached["url"], "minutes_status": "draft", "minutes_note": f"Attached to {where}"}
    label = f"Item {item['number']} on the {when} agenda" if item["number"] else f"On the {when} agenda"
    citation = next(iter(_json(item["citations"])), None)
    version = versions.get(citation.get("documentId")) if citation else None
    if version:
        url = version["url"] + (f"#page={int(citation['page'])}" if version["media_type"] == "application/pdf" and citation.get("page") else "")
    else:
        url = later["official_url"]
    return {"minutes_url": url, "minutes_status": "draft", "minutes_note": label}


def agenda_item_link(links: dict) -> bool:
    """True for a link to the agenda item that presents the minutes rather than to the minutes themselves."""
    return bool(links.get("minutes_url")) and bool(AGENDA_ITEM_NOTE.match(links.get("minutes_note") or ""))


def link_draft_minutes(conn, *, since: date, dry_run: bool = False) -> dict:
    """Store draft-minutes links where no better minutes link exists."""
    found, meetings = find_draft_minutes(conn, since=since)
    updated = 0
    for meeting_id, links in sorted(found.items()):
        meeting = meetings[meeting_id]
        if dry_run:
            updated += merged(meeting, links) != {k: meeting.get(k) for k in FIELDS}
        elif apply_links(conn, meeting, links):
            updated += 1
    return {"matched": len(found), "updated": updated}


RESCAN_MARK = "rescan-requested:minutes-attachments"


def request_minutes_rescans(conn, *, since: date, dry_run: bool = True) -> dict:
    """Ask the staff report step to scan again the later meetings whose minutes item still gives an agenda-item link.

    A meeting qualifies when an earlier meeting's stored minutes link is the agenda-item fallback, this step would
    still store that fallback (no packet page and no attached minutes file), and the later meeting's agency has a
    staff report rule, whose scan may now list the files attached to the minutes item. With ``dry_run`` False, one
    update marks their staff report scans out of date; the scheduled ``staff-reports`` step then rescans them within
    its per-run meeting limit, nearest to today first, and the next ``draft-minutes`` step links the files found.
    A meeting not yet scanned is already pending and is not marked. Seven reads and at most one update.
    """
    from .staff_reports import _supported
    found, meetings = _find(conn, since=since)
    supported = set(_supported())
    wanted: dict[str, list[str]] = {}
    for target_id, (links, later_id) in sorted(found.items()):
        if agenda_item_link(links) and agenda_item_link(meetings[target_id]) and meetings[later_id]["agency_id"] in supported:
            wanted.setdefault(later_id, []).append(target_id)
    scans = {r["meeting_id"]: r["items_sha256"] for r in conn.execute(
        "SELECT meeting_id,items_sha256 FROM staff_report_scans WHERE meeting_id=ANY(%s)", (sorted(wanted),))}
    marked = sorted(mid for mid in wanted if mid in scans and scans[mid] != RESCAN_MARK)
    report = {"dryRun": dry_run, "meetings": [{"meeting": mid, "minutesOf": targets,
                                               "state": ("would mark" if dry_run else "marked") if mid in marked
                                               else "not scanned yet" if mid not in scans else "already marked"}
                                              for mid, targets in sorted(wanted.items())],
              "marked": 0}
    if marked and not dry_run:
        conn.execute("UPDATE staff_report_scans SET items_sha256=%s WHERE meeting_id=ANY(%s)", (RESCAN_MARK, marked))
        conn.commit()
        report["marked"] = len(marked)
    elif dry_run:
        report["wouldMark"] = len(marked)
    return report
