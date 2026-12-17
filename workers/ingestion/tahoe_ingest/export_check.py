"""Validate the worker-to-website JSON boundary, including evidence integrity.

Ported from ``scripts/check_export.py`` so the installed worker (and its
container) can refuse to publish an invalid export. It reads the bundled
topic catalog and agency registry instead of the checkout's files.
"""
from __future__ import annotations

from datetime import date, datetime
import re
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

from .catalog import followed_agencies, per_record_host_agencies, public_topics

PACIFIC = ZoneInfo("America/Los_Angeles")
SUPPRESSION_DAYS = 3  # Matches tahoe_ingest.schedules: a nearby real record replaces a forecast.


# What an item's own staff report may be (packages/domain/public.ts StaffReport.mediaType).
STAFF_REPORT_TYPES = ("application/pdf", "text/html", "application/msword",
                      "application/vnd.openxmlformats-officedocument.wordprocessingml.document")

def check(data):
    errors = []
    def require(condition, message):
        if not condition:
            errors.append(message)

    def timestamp(value, label, nullable=False):
        if value is None and nullable:
            return
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
            require(dt.tzinfo is not None, f"{label}: timezone missing")
        except (AttributeError, TypeError, ValueError):
            errors.append(f"{label}: invalid timestamp")

    def url(value, label, nullable=False):
        if value is None and nullable:
            return
        parsed = urlparse(value or "")
        require(parsed.scheme in ("http", "https") and bool(parsed.netloc), f"{label}: invalid public URL")

    require(data.get("schemaVersion") == 2, "schemaVersion must be 2")
    require(data.get("mode") in ("live", "fixture"), "mode must be explicit")
    require(bool(data.get("coverageNote")), "coverageNote missing")
    timestamp(data.get("generatedAt"), "generatedAt")
    agencies = {a["id"] for a in data.get("agencies", [])}
    topics = {t["id"] for t in data.get("topics", [])}
    followed = set(followed_agencies())
    hosted = per_record_host_agencies()
    require(agencies <= followed, "exported agencies must be followed")
    require(data.get("topics") == public_topics(), "topics must match the ordered canonical catalog")
    for agency in data.get("agencies", []):
        require(agency.get("status") in ("ok", "error", "never_checked", "blocked"), f"{agency['id']}: invalid freshness status")
        timestamp(agency.get("lastCheckedAt"), f"{agency['id']}.lastCheckedAt", nullable=True)
        url(agency.get("officialUrl"), f"{agency['id']}.officialUrl")
        if "coverageNote" in agency:
            note = agency["coverageNote"]
            require(isinstance(note, str) and bool(note.strip()), f"{agency['id']}: coverageNote must be non-empty text")
    seen_meetings = set()
    seen_items = set()
    citation_count = 0
    for meeting in data.get("meetings", []):
        mid = meeting["id"]
        require(mid not in seen_meetings, f"duplicate meeting {mid}")
        seen_meetings.add(mid)
        require(meeting.get("agencyId") in agencies, f"{mid}: unknown agency")
        require(meeting.get("agencyId") not in hosted or bool((meeting.get("host") or "").strip()), f"{mid}: host required under this agency")
        require(meeting.get("host") is None or isinstance(meeting["host"], str), f"{mid}: host must be text")
        require(meeting.get("timezone") == "America/Los_Angeles", f"{mid}: Pacific timezone required")
        require(meeting.get("status") in ("scheduled", "rescheduled", "canceled", "unknown"), f"{mid}: unknown status")
        timestamp(meeting.get("startsAt"), f"{mid}.startsAt", nullable=True)
        if meeting.get("date"):
            try:
                require(bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", meeting["date"])), f"{mid}: invalid local date format")
                datetime.strptime(meeting["date"], "%Y-%m-%d")
            except (TypeError, ValueError):
                errors.append(f"{mid}: invalid local meeting date")
        timestamp(meeting.get("updatedAt"), f"{mid}.updatedAt")
        duration = meeting.get("duration") or {}
        require(isinstance(duration.get("minutes"), int) and duration["minutes"] > 0, f"{mid}: duration.minutes required")
        require(duration.get("source") in ("published", "observed", "estimated"), f"{mid}: invalid duration source")
        require(bool(duration.get("basis")), f"{mid}: duration basis required")
        url(meeting.get("officialUrl"), f"{mid}.officialUrl")
        url(meeting.get("minutesUrl"), f"{mid}.minutesUrl", nullable=True)
        url(meeting.get("recordingUrl"), f"{mid}.recordingUrl", nullable=True)
        require(meeting.get("minutesStatus") in (("approved", "draft") if meeting.get("minutesUrl") else (None,)),
                f"{mid}: minutesStatus must be approved or draft with minutesUrl, else absent")
        require(not meeting.get("minutesNote") or meeting.get("minutesStatus") == "draft", f"{mid}: minutesNote is only for draft minutes")
        for key in ("url", "remoteUrl", "watchUrl"):
            url((meeting.get("participation") or {}).get(key), f"{mid}.participation.{key}", nullable=True)
        require(set(meeting.get("topics", [])) <= topics, f"{mid}: unknown meeting topic")
        require("short-term-rentals" not in meeting.get("topics", []) or "housing" in meeting["topics"], f"{mid}: STR must include housing")
        # Warnings are shown to residents as written; review notes are the operator's parse outcomes (decision 0041).
        for key in ("warnings", "reviewNotes"):
            values = meeting.get(key, [])
            require(isinstance(values, list) and all(isinstance(v, str) and v.strip() for v in values),
                    f"{mid}: {key} must be a list of non-empty text")
        docs = {d["id"]: d for d in meeting.get("documents", [])}
        require(len(docs) == len(meeting.get("documents", [])), f"{mid}: duplicate document IDs")
        for doc in docs.values():
            url(doc.get("url"), f"{doc['id']}.url")
            require(bool(re.fullmatch(r"[0-9a-f]{64}", doc.get("sha256", ""))), f"{doc['id']}: invalid hash")
            timestamp(doc.get("fetchedAt"), f"{doc['id']}.fetchedAt")
            require(doc.get("mediaType", "application/pdf") in ("application/pdf", "text/html", "text/plain", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"), f"{doc['id']}: unsupported source format")
            pages = doc.get("pages", [])
            require(len({p["number"] for p in pages}) == len(pages), f"{doc['id']}: duplicate page")
            require(all(0 < p["number"] <= doc["pageCount"] for p in pages), f"{doc['id']}: invalid page bounds")
        for index, event in enumerate(meeting.get("history", [])):
            timestamp(event.get("at"), f"{mid}.history[{index}].at")
            require(event.get("change") in ("added", "revised"), f"{mid}: invalid history change")
            require(bool(event.get("document")), f"{mid}: history event lacks a document title")
        for item in meeting.get("items", []):
            iid = item["id"]
            require(iid not in seen_items, f"duplicate item {iid}")
            seen_items.add(iid)
            require(set(item.get("topics", [])) <= topics, f"{iid}: unknown topic")
            require("short-term-rentals" not in item.get("topics", []) or "housing" in item["topics"], f"{iid}: STR must include housing")
            # An item's own staff report (IDEA-013) is a source only for that item's citations.
            item_docs = docs
            report = item.get("staffReport")
            if report:
                rid = report.get("id", "")
                url(report.get("url"), f"{iid}.staffReport.url")
                require(rid not in docs, f"{iid}: staff report ID repeats a meeting document")
                require(bool(re.fullmatch(r"[0-9a-f]{64}", report.get("sha256", ""))), f"{iid}: invalid staff report hash")
                require(report.get("mediaType") in STAFF_REPORT_TYPES, f"{iid}: unsupported staff report format")
                require(0 < report.get("page", 0) <= report.get("pageEnd", 0) <= report.get("pageCount", 0),
                        f"{iid}: invalid staff report page range")
                require(all(0 < p["number"] <= report["pageCount"] for p in report.get("pages", [])), f"{iid}: invalid staff report page")
                item_docs = {**docs, rid: report}
            for index, attachment in enumerate(item.get("attachments") or []):
                url(attachment.get("url"), f"{iid}.attachments[{index}].url")
                require(bool(attachment.get("name")) and bool(attachment.get("label")), f"{iid}: attachment needs its printed name and a label")
            # What the minutes record under the item (IDEA-021): verbatim action text, a vote, or both.
            for index, action in enumerate(item.get("minutesActions") or []):
                errors.extend(minutes_action_errors(action, f"{iid}.minutesActions[{index}]"))
            summary = item.get("summary")
            citations = list(item.get("citations", []))
            if summary:
                require(summary.get("status") in ("published", "pending", "validation_failed"), f"{iid}: invalid summary status")
                if summary["status"] == "published":
                    require(bool(summary.get("text")) and bool(summary.get("citations")), f"{iid}: published summary lacks evidence")
                    citations.extend(summary.get("citations", []))
            for citation in citations:
                citation_count += 1
                doc = item_docs.get(citation.get("documentId"))
                require(doc is not None, f"{iid}: citation document missing")
                if not doc:
                    continue
                page = next((p for p in doc["pages"] if p["number"] == citation.get("page")), None)
                require(page is not None, f"{iid}: citation page missing")
                quote = " ".join(citation.get("quote", "").split())
                require(bool(quote), f"{iid}: empty citation quote")
                if page:
                    require(quote in " ".join(page["text"].split()), f"{iid}: citation quote absent from source page")
    seen_periods = set()
    for period in data.get("commentPeriods", []):
        pid = period.get("id")
        require(pid not in seen_periods, f"duplicate comment period {pid}")
        seen_periods.add(pid)
        require(period.get("agencyId") in agencies, f"{pid}: unknown agency")
        require(period.get("agencyId") not in hosted or bool((period.get("host") or "").strip()), f"{pid}: host required under this agency")
        url(period.get("officialUrl"), f"{pid}.officialUrl")
        url(period.get("participationUrl"), f"{pid}.participationUrl", nullable=True)
        require(bool(period.get("sourceQuote")), f"{pid}: missing source quote")
        require(bool(re.fullmatch(r"[0-9a-f]{64}", period.get("sourceSha256", ""))), f"{pid}: invalid source hash")
        require(set(period.get("topics", [])) <= topics, f"{pid}: unknown topic")
        timestamp(period.get("closesAt"), f"{pid}.closesAt", nullable=True)
        timestamp(period.get("lastCheckedAt"), f"{pid}.lastCheckedAt")
        timestamp(period.get("updatedAt"), f"{pid}.updatedAt")
        try:
            closes = date.fromisoformat(period['closesOn'])
            opens = date.fromisoformat(period['opensOn']) if period.get('opensOn') else None
            require(opens is None or opens <= closes, f"{pid}: invalid date range")
        except (KeyError, ValueError, TypeError):
            errors.append(f"{pid}: invalid comment window dates")
    return errors, f"{len(seen_meetings)} meetings, {len(seen_items)} items, {citation_count} citation references"


MINUTES_VOTES = ("yes", "no", "abstain", "recused", "absent")


def minutes_action_errors(action, label):
    """Errors in one ``AgendaItem.minutesActions`` entry (packages/domain/public.ts MinutesAction)."""
    errors = []
    def require(condition, message):
        if not condition:
            errors.append(f"{label}: {message}")

    parsed = urlparse(action.get("url") or "")
    require(parsed.scheme in ("http", "https") and bool(parsed.netloc), "url must be a public URL")
    require(action.get("minutesStatus") in ("approved", "draft"), "minutesStatus must be approved or draft")
    text, motion = action.get("text"), action.get("motion")
    require(text is None or (isinstance(text, str) and bool(text.strip())), "text must be non-empty or null")
    require(bool(text) or motion is not None, "an action needs its text or a motion")
    require(action.get("page") is None or (isinstance(action["page"], int) and action["page"] > 0), "page must be positive")
    require(isinstance(action.get("records"), list) and all(isinstance(r, dict) and r.get("kind") for r in action["records"]),
            "records must name their kind")
    if motion is None:
        return errors
    require(motion.get("scope") in ("consent", "item"), "motion scope must be consent or item")
    require(motion.get("outcome") in ("passed", "failed", None), "motion outcome must be passed, failed, or null")
    if "outcomeInferred" in motion:
        require(motion["outcomeInferred"] is True, "outcomeInferred must be true or absent")
        require(motion.get("result") is None and motion.get("outcome") in ("passed", "failed") and bool(motion.get("votes")),
                "an inferred outcome needs votes, an outcome, and no printed result")
    require(motion.get("method") in ("parser", "ai"), "motion method must be parser or ai")
    votes = motion.get("votes")
    require(isinstance(votes, list) and all(isinstance(v, dict) and (v.get("name") or "").strip() and v.get("vote") in MINUTES_VOTES
                                            for v in votes), "each vote needs a name and a known vote")
    counts = motion.get("counts") or {}
    if isinstance(votes, list):
        require({k: counts.get(k) for k in MINUTES_VOTES} == {k: sum(1 for v in votes if v.get("vote") == k) for k in MINUTES_VOTES},
                "counts must match the votes")
        require(len({v.get("name") for v in votes}) == len(votes), "a member is listed twice")
        require(not motion.get("derived") or (bool(votes) and all(v.get("derived") for v in votes)),
                "a derived motion's votes must all be derived")
        require(bool(votes) or bool(motion.get("printed")), "a motion without votes must carry the printed tally")
    return errors


def _local_day(meeting):
    if meeting.get("date"):
        return date.fromisoformat(meeting["date"])
    if meeting.get("startsAt"):
        return datetime.fromisoformat(meeting["startsAt"].replace("Z", "+00:00")).astimezone(PACIFIC).date()
    return None


def check_kinds(data):
    """Confirmed records vs. expected meetings derived from agency schedules at export time."""
    errors = []
    def require(condition, message):
        if not condition:
            errors.append(message)

    agency_urls = {a["id"]: a.get("officialUrl") for a in data.get("agencies", [])}
    try:
        export_day = datetime.fromisoformat(data["generatedAt"].replace("Z", "+00:00")).astimezone(PACIFIC).date()
    except (KeyError, AttributeError, ValueError):
        export_day = None
    confirmed_days = {}
    forecasts = []
    for meeting in data.get("meetings", []):
        mid = meeting.get("id")
        kind = meeting.get("kind")
        require(kind in ("confirmed", "forecast"), f"{mid}: kind must be confirmed or forecast")
        try:
            day = _local_day(meeting)
        except (TypeError, ValueError, AttributeError):
            continue  # Reported by check().
        if kind != "forecast":
            require(meeting.get("forecast") is None, f"{mid}: confirmed meeting must not carry forecast details")
            if day:
                confirmed_days.setdefault(meeting.get("agencyId"), []).append(day)
            continue
        forecasts.append((meeting, day))
        info = meeting.get("forecast") or {}
        require(mid == f"forecast:{meeting.get('agencyId')}:{meeting.get('date')}", f"{mid}: forecast ID must be forecast:<agency>:<date>")
        require(not meeting.get("documents") and not meeting.get("items") and not meeting.get("topics")
                and not meeting.get("reviewNotes"),
                f"{mid}: forecasts carry no documents, agenda items, topics, or review notes")
        require(meeting.get("status") == "scheduled", f"{mid}: forecast needs scheduled status")
        require(bool(meeting.get("date")), f"{mid}: forecast needs an expected date")
        require(bool(info.get("ruleLabel")) and bool(info.get("basis")) and info.get("source") in ("learned", "configured"),
                f"{mid}: forecast needs ruleLabel, basis, and source")
        require(meeting.get("officialUrl") == agency_urls.get(meeting.get("agencyId")), f"{mid}: forecast must link to the agency page")
    for meeting, day in forecasts:
        mid = meeting["id"]
        if day is None:
            continue
        if meeting.get("startsAt"):  # A rule without a time gives a date-only forecast.
            try:
                starts = datetime.fromisoformat(meeting["startsAt"].replace("Z", "+00:00")).astimezone(PACIFIC).date()
            except (AttributeError, ValueError):
                continue
            require(starts == day, f"{mid}: expected start is not on the forecast date")
        require(export_day is None or day > export_day, f"{mid}: forecasts must be after the export date")
        require(not any(abs((recorded - day).days) <= SUPPRESSION_DAYS for recorded in confirmed_days.get(meeting["agencyId"], [])),
                f"{mid}: a real record within {SUPPRESSION_DAYS} days must replace the forecast")
    return errors, len(forecasts)


PREVIEW_KINDS = ("notice", "planning-calendar")
AGENDA_DOCUMENT = re.compile(r"agenda|packet", re.I)  # Matches tahoe_ingest.core.agenda_posted.
SUPPLEMENT = re.compile(r"supplement", re.I)


def check_previews(data):
    """Previews (IDEA-018 R8): only on future meetings whose agenda is not posted, each from a dated official source."""
    errors = []
    def require(condition, message):
        if not condition:
            errors.append(message)

    topics = {t["id"] for t in data.get("topics", [])}
    try:
        export_day = datetime.fromisoformat(data["generatedAt"].replace("Z", "+00:00")).astimezone(PACIFIC).date()
    except (KeyError, AttributeError, ValueError):
        export_day = None
    for meeting in data.get("meetings", []):
        mid = meeting.get("id")
        found = meeting.get("previews")
        try:
            day = date.fromisoformat(meeting["date"]) if meeting.get("date") else None
        except (TypeError, ValueError):
            day = None  # Reported by check().
        if meeting.get("planned") is not None:
            require(meeting["planned"] is True, f"{mid}: planned is only ever true")
            require(meeting.get("kind") == "confirmed", f"{mid}: planned meetings keep kind confirmed")
            require(bool(found) or bool(meeting.get("documents")), f"{mid}: planned meeting needs a preview or a document")
        if "previewNotOnAgenda" in meeting:
            names = meeting["previewNotOnAgenda"]
            require(isinstance(names, list) and bool(names) and all(isinstance(n, str) and n.strip() for n in names),
                    f"{mid}: previewNotOnAgenda must list project names")
            require(bool(meeting.get("items")), f"{mid}: previewNotOnAgenda only on meetings with agenda items")
        if found is None:
            continue
        require(isinstance(found, list), f"{mid}: previews must be a list")
        if not found:
            continue
        require(meeting.get("kind") == "confirmed", f"{mid}: previews only on stored meetings")
        require(day is not None and (export_day is None or day > export_day), f"{mid}: previews only on meetings after the export day")
        require(not meeting.get("items"), f"{mid}: previews only while no agenda items are listed")
        require(not any(AGENDA_DOCUMENT.search(d.get("title") or "") and not SUPPLEMENT.search(d.get("title") or "")
                        for d in meeting.get("documents", [])), f"{mid}: previews only while no agenda is posted")
        for index, preview in enumerate(found if isinstance(found, list) else []):
            label = f"{mid}.previews[{index}]"
            source = preview.get("source") or {}
            require(bool((preview.get("subject") or "").strip()), f"{label}: subject required")
            require(set(preview.get("topics", [])) <= topics, f"{label}: unknown topic")
            require(set(preview.get("topics", [])) <= set(meeting.get("topics", [])), f"{label}: preview topics must be meeting topics")
            require(source.get("kind") in PREVIEW_KINDS, f"{label}: source kind must be notice or planning-calendar")
            require(bool((source.get("title") or "").strip()), f"{label}: source title required")
            require(bool((source.get("quote") or "").strip()), f"{label}: source quote required")
            parsed = urlparse(source.get("url") or "")
            require(parsed.scheme in ("http", "https") and bool(parsed.netloc), f"{label}: source url must be a public URL")
            try:
                published = date.fromisoformat(source["publishedOn"])
                require(day is None or day > published, f"{label}: dated on or before its source's publication date")
            except (KeyError, TypeError, ValueError):
                errors.append(f"{label}: source publishedOn must be a date")
    return errors


def validate_export(data: dict) -> tuple[list[str], dict]:
    """All export errors plus counts; an empty error list means the export may be published."""
    errors, _ = check(data)
    kind_errors, expected = check_kinds(data)
    meetings = data.get("meetings", [])
    stats = {"meetings": sum(1 for m in meetings if m.get("kind") != "forecast"), "expectedMeetings": expected,
             "items": sum(len(m.get("items", [])) for m in meetings),
             "agencies": len(data.get("agencies", [])), "commentPeriods": len(data.get("commentPeriods", []))}
    return errors + kind_errors + check_previews(data), stats
