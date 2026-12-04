"""Re-run agenda parsers over stored document text, without fetching sources.

Use after adding or changing an agency layout. By default only meetings that
have no active agenda items, or whose items await reprocessing after a source
change, are parsed; ``force`` reparses every stored meeting of a parsed
agency. Results go through the normal ingest path, so citations are
validated against the stored pages and topic tags are generated as usual.

Items keep citing the document they cite while it is current and still reads
the same items (``parse_agenda``'s ``prefer``, as in capture), so a reparse never
moves a meeting's items to another copy of the same agenda. Items read from an
HTML agenda's markup cannot be read again from its stored text: a meeting whose
items cite an HTML document is left as captured (reported under ``kept``) unless
its items await reprocessing.

A reparse owns the meeting's parse outcome: its review notes (decision 0041)
become the new failure or irregular-numbering notes, and the "still need to be
refreshed" warning (``REPROCESSING_WARNING``) is dropped. A failed reparse
writes whenever either differs from what is stored, so a stale note never
sticks. A meeting of an agency with no layout cannot be reparsed: only that
warning is dropped (``cleared``). A canceled meeting, or one whose documents
include no agenda (minutes, a supplement), records no parse failure; items are
still stored when its agenda does parse.
"""
from __future__ import annotations

import json
import re

from .agenda import has_parser, is_accessible_copy, parse_agenda
from .core import REPROCESSING_WARNING, _json, cited_documents, ingest_bundle, iso

# Review notes a parse outcome replaces. Every note capture and the parsers write matches; anything else is kept.
STALE = re.compile(r"No parser exists|require (?:source )?review|review required|review all agenda documents|"
                   r"agenda text (?:is )?not (?:yet )?(?:captured|extracted)", re.I)


def reparse_meetings(conn, *, agency: str | None = None, meeting: str | None = None,
                     force: bool = False, dry_run: bool = False) -> dict:
    report = {"parsed": [], "failed": [], "skipped": 0, "kept": [], "cleared": []}
    rows = conn.execute("""SELECT m.* ,
            (SELECT count(*) FROM agenda_items i WHERE i.meeting_id=m.id AND i.active) AS active_items
        FROM meetings m
        WHERE m.quarantine_reason IS NULL
          AND EXISTS (SELECT 1 FROM document_current c WHERE c.meeting_id=m.id)
          AND (%s::text IS NULL OR m.agency_id=%s) AND (%s::text IS NULL OR m.id=%s)
        ORDER BY m.agency_id, m.local_date NULLS LAST, m.id""", (agency, agency, meeting, meeting)).fetchall()
    selected = []
    for m in rows:
        warnings = _json(m["warnings"]) or []
        stuck = REPROCESSING_WARNING in warnings
        if stuck and not has_parser(m["agency_id"]):
            # Nothing can reparse it (its items, if any, come from a capture), so the warning would never clear.
            report["cleared"].append(m["id"])
            if not dry_run:
                conn.execute("UPDATE meetings SET warnings=%s WHERE id=%s",
                             (json.dumps([w for w in warnings if w != REPROCESSING_WARNING]), m["id"]))
            continue
        if not has_parser(m["agency_id"]) or not (force or meeting or stuck or m["active_items"] == 0):
            report["skipped"] += 1
            continue
        selected.append((m, warnings, stuck))
    stored = _stored_documents(conn, [m["id"] for m, _, _ in selected])
    cited = cited_documents(conn, meetings=[m["id"] for m, _, _ in selected]) if selected else {}
    for m, warnings, stuck in selected:
        documents, pages = stored.get(m["id"], ([], []))
        prefer = cited.get(m["id"], set())
        if not stuck and any(d["id"] in prefer and d["media_type"] == "text/html" and not is_accessible_copy(d)
                             for d in documents):
            # Capture reads these items from the page's markup (html_agenda); the stored text alone would give
            # other items, or the PDF's, and the next capture would move them back. Items awaiting reprocessing
            # are reparsed anyway: a settled meeting may never be captured again.
            report["kept"].append({"meeting": m["id"], "reason": "items come from an HTML agenda; a capture rereads it"})
            continue
        parsed = parse_agenda(m["agency_id"], documents, pages, prefer=prefer)
        # A canceled meeting's notice is not expected to parse; a failure there is no issue to report (decision 0039).
        failure = parsed.warning if m["status"] != "canceled" else None
        entry = {"meeting": m["id"], "items": len(parsed.items)} if parsed.complete else {"meeting": m["id"], "warning": failure}
        if parsed.complete and parsed.notes:
            entry["notes"] = list(parsed.notes)
        report["parsed" if parsed.complete else "failed"].append(entry)
        if dry_run:
            continue
        kept = [w for w in warnings if w != REPROCESSING_WARNING]
        notes = _json(m["review_notes"]) or []
        kept_notes = [n for n in notes if not STALE.search(n)]
        if not parsed.complete:
            # Rewritten whenever it differs, so a stale note goes even when the failure itself is unchanged.
            new_notes = kept_notes + ([failure] if failure else [])
            if kept != warnings or new_notes != notes:
                conn.execute("UPDATE meetings SET warnings=%s, review_notes=%s WHERE id=%s",
                             (json.dumps(kept), json.dumps(new_notes), m["id"]))
            continue
        row = {"agency": m["agency_id"], "id": m["source_id"], "title": m["title"],
               "starts_at": iso(m["starts_at"]), "date": m["local_date"].isoformat() if m["local_date"] else None,
               "timezone": m["timezone"], "status": m["status"], "location": m["location"],
               "source_meeting_url": m["official_url"], "participation": _json(m["participation"]),
               "warnings": kept, "review_notes": kept_notes + list(parsed.notes), "partial_logistics": True, "documents": documents, "documents_complete": False,
               "pages": pages, "agenda_items": parsed.items, "items_complete": True}
        result = ingest_bundle(conn, {"meetings": [row]}, mode="fixture")
        if result["failed"]:
            report["parsed"].pop()
            report["failed"].append({"meeting": m["id"], "warning": "; ".join(result["errors"])})
    return report


def _stored_documents(conn, meeting_ids: list[str]) -> dict[str, tuple[list[dict], list[dict]]]:
    """Current documents and page text of each meeting, read in two queries for the whole batch."""
    if not meeting_ids:
        return {}
    stored, source_ids = {}, {}
    for v in conn.execute("""SELECT c.meeting_id,v.* FROM document_current c JOIN document_versions v ON v.id=c.version_id
            WHERE c.meeting_id=ANY(%s) ORDER BY c.meeting_id,c.source_document_id""", (meeting_ids,)):
        documents, _ = stored.setdefault(v["meeting_id"], ([], []))
        documents.append({"id": v["source_document_id"], "title": v["title"], "url": v["url"], "sha256": v["sha256"],
                          "fetched_at": iso(v["fetched_at"]), "page_count": v["page_count"],
                          "media_type": v["media_type"], "warnings": _json(v["warnings"]) or []})
        source_ids[v["id"]] = (v["meeting_id"], v["source_document_id"])
    for p in conn.execute("""SELECT p.document_version_id,p.page_number,p.text FROM document_pages p
            JOIN document_current c ON c.version_id=p.document_version_id
            WHERE c.meeting_id=ANY(%s) ORDER BY c.meeting_id,c.source_document_id,p.page_number""", (meeting_ids,)):
        meeting_id, source_document_id = source_ids[p["document_version_id"]]
        stored[meeting_id][1].append({"document_id": source_document_id, "page_number": p["page_number"], "text": p["text"]})
    return stored

