# Local ingestion worker

This worker uses PostgreSQL and stores extracted page text, immutable PDF hashes,
source URLs, item evidence, topic tags, and editorial changes. Source PDFs are
temporary downloads. `refresh-document` requires `pdfinfo` and `pdftotext`.

From the repository root:

```sh
UV_CACHE_DIR=/private/tmp/tahoe-uv-cache uv sync --project workers/ingestion --extra test
export DATABASE_URL='postgresql://tahoe:tahoe-local@127.0.0.1:55432/tahoe'
workers/ingestion/.venv/bin/tahoe-ingest init-db
workers/ingestion/.venv/bin/tahoe-ingest run-scheduled --no-publish --out apps/web/src/data/public.json
workers/ingestion/.venv/bin/tahoe-ingest status
```

Meetings come only from the live pipeline: discovery of each agency's official
index and capture of the documents it links (decision 0033). No hand-built
meeting record is loaded, locally or in production; `tests/fixtures/` holds test
inputs only. The public export describes the covered records and links to the
official sources without claiming exhaustive coverage. Meetings with a known
date but no published start time remain date-only in the export.
For one already-known meeting, `refresh-document MEETING_ID DOC_ID HTTPS_PDF_URL`
downloads and extracts with bounded bytes/pages, then records the hash and text.
That marks affected summaries pending until items are reprocessed. An OCR or
item parsing failure remains visible as an operator task.

`discover AGENCY_ID --limit 5 --out candidates.json` inspects the agency's
official index, as its `discovery` block in the registry describes, with a
bounded result count. `capture candidates.json` downloads up
to five meetings and two PDFs each into temporary scratch space and stores
page text and hashes. It reads items with the agenda layouts each agency's
registry entry names (`agenda.layouts` in `packages/domain/agencies.json`,
defined in `config/agenda-layouts.json`; decision 0015). It requires
sequential numbering and an ending marker, and publishes item excerpts only
with exact page quotes.
For an unknown, incomplete, or conflicting agenda layout, it keeps the PDF
text and meeting record, leaves prior items in place, invalidates affected
summaries if the source changed, and flags item review. These parsers do not
interpret votes, adoption, or supporting attachments. Scanned PDFs without
extractable text require OCR/manual review. The parsing pass inspects only
the first 6 TTD, 12 SLT, or 8 Truckee pages, and the PDF downloader caps each
file at 80 MiB (`MAX_PDF_BYTES`; a larger declared Content-Length is refused
before the body is read) and 800 pages (`MAX_PAGES`).
A packet over either limit beside another captured document of the meeting
(the agenda) is left out rather than failed: items parse from the agenda, the
meeting shows no retrieval warning, the agency keeps its status, and a
`processing_runs` row (stage `capture`, status `oversized`, detail `url` and
`reason`) records the URL so it is never downloaded again; staff report rules
read such packets themselves with their own limits. An oversized document that
is not a packet, or a packet with nothing else captured, fails as any other
download does ("Some official documents could not be retrieved…", the agency
shown as unable to verify its source, a daily retry).

### Agency agenda layouts

Each layout in `config/agenda-layouts.json` describes one agenda format: its
cover text, outline markers per level, ending marker, and page furniture
(running headers, page or time columns, packet page numbers) for the shared
engine in `outline.py`. Formats the engine cannot describe (NTCD's
centered-number table, South Shore TMA's bullets, and the original TTD, SLT
City Council, and Truckee Town Council parsers) name a hand-written parser in
`agenda_custom.py` instead. `agenda_layouts.py` holds the named levels and
patterns that layouts share. An agency lists its layouts in its registry
entry, so a body that publishes in a supported format (another committee of
the same district) needs only that entry; see the
[configuration guide](../../config/README.md#agenda-layouts). To add or fix a
layout:

1. Capture one of the agency's agendas, add or edit the layout, name it in
   the agency's `agenda.layouts`, and read the extracted items against the
   PDF, not just the count.
2. Add the agenda's pages and reviewed items to
   `tests/fixtures/agenda-layouts/AGENCY--MEETING.json` (`"expected": null`
   for a document that must be rejected). Every layout needs one.
3. Run `tahoe-ingest reparse --agency AGENCY --dry-run`, then without
   `--dry-run`, to re-parse stored text with no source fetch. By default it
   only touches meetings with no items or with items waiting to be
   reprocessed. `--force` reparses every stored meeting for that agency.
   Items keep citing the copy of the agenda they cite while it is current and
   reads the same items, as in capture (decision 0034); a meeting whose items
   cite an HTML agenda is reported under `kept`, since only a capture can read
   its markup again. A reparse replaces the meeting's parse review notes and
   drops the "still need to be refreshed" warning, writing whenever either
   differs from what is stored, so a stale note does not stick; a meeting of an
   agency with no layout loses only that warning (reported under `cleared`).

Legistar agencies expose agenda PDFs through the public web API
(`https://webapi.legistar.com/v1/CLIENT/events`); the meeting-detail pages
alone sometimes return cache errors.

Item summaries follow decision 0024. The export leads with the requested
action an agenda prints under the item (`requested_actions.py`, exact page
text, no model), else the agenda excerpt. `map-staff-reports` links items to
their own staff reports with one rule module per publishing format
(`tahoe_ingest/staff_report_rules/`, chosen by each agency's `staffReports` entry; decision 0026) and lists SLT
and TRPA attachments; `summarize-items` adds one to three sentences that Claude selects
and trims from the report, each published only when it is the cited passage with
words deleted (`item_summaries.validate`; the first must pass, a later failing
sentence is left out; numbers stay whole, and a sentence that trims a passage other
than the one cited is cited to that passage). Model and validator read the pages in reading order
(`reading_view.py`: form side labels moved out of sentences, attested hyphenations
joined); citations quote the stored page text. A rejected answer is retried with the
reason, and kept in its `ai_usage.error` after `reply:`. Use `--dry-run` for
pending items and cost; `--meeting ID` to try one meeting. Claude topic classification (decision 0011) runs in `classify-topics`, which the scheduled pipeline calls when Claude credentials are available: `ANTHROPIC_API_KEY` locally, or workload identity federation on Cloud Run (see the [deployment runbook](../../docs/operations/deployment.md)).

Short titles ([decision 0035](../../docs/decisions/0035-short-titles-for-long-agenda-items.md)):
`shorten-titles [--dry-run] [--agency ID] [--meeting ID] [--max-cost USD]` has Claude (Haiku, then Sonnet) write a
headline of 6 to 14 words for each item whose whole agenda text (`full_title`, else the title) is over 200
characters. `short_titles.validate` publishes a headline only when every word is a word of that text (or a simple
inflection of one, or a connecting word), every number is printed in it, and a "deny", "not", "repeal", or similar
word governing something the headline names is kept. Results are cached in `ai_short_titles` by a hash of the text,
so a re-posted agenda or a standing item at the next meeting costs nothing, and the export adds `shortTitle` to the
item. `run-scheduled` runs it as `short-titles` within `--short-title-max-cost` ($0.05 per run by default, about
180 titles; 0 turns it off). `short-title ITEM_ID --suppress --reason ... --author ...` hides a bad headline (the
item's own title, with its ellipsis and whole text, returns), `--text "..."` replaces it, and `--clear` removes the
override. An override is stored in `editorial.short_title` with the hash of the agenda text it was made for, so it
applies wherever that text appears (as the headline does), is left behind when the title is revised, and keeps that
text from being sent to Claude. Only the shown headline is exported.

Previews (IDEA-018) are subjects an official source says are planned for a
future meeting before its agenda is posted. `extract-notices [--dry-run]
[--force]` has Claude (Haiku, then Sonnet) read each tracked comment period
notice that changed; it keeps only events whose quote, dates, times, places, and
hosts appear in the notice, and turns them into one-off meetings and previews
(`notices.py`). `read-planning-calendars [--agency ID] [--dry-run]
[--max-calendars N] [--force]` parses each new agenda planning calendar with its
format's deterministic rules (`tahoe_ingest/planning_calendar_rules/`, chosen
by the agency's `planningCalendar` entry; see the [configuration
guide](../../config/README.md#planning-calendars)), stores it with
`previews.replace_source`, creates planned meetings for dates with no stored
meeting, and then tags new subjects (`classify-subjects [--dry-run]`). Both
accept `--max-cost` and `--monthly-budget`. Unchanged notices and calendars
cost no download, model call, or write; the export reads current previews in
one query. After a format fix, `--force` reads stored calendars again from
their stored text and replaces their previews (see the [rules
README](tahoe_ingest/planning_calendar_rules/README.md#fixing-a-format-after-a-bad-calendar)).

`evaluate-topics` compares the title rules with Claude Haiku 5.5 on stored
agenda items, given either the title alone or the title plus the item's own
agenda-page excerpt. It only reads the database. Without `ANTHROPIC_API_KEY`
(or with `--dry-run`) it makes no network calls. It prints the sample, one
meeting's prompt, the rule results, and a monthly cost projection, and writes
`data/topic-eval/disagreements.{json,md}` for labeling. The live run needs
the optional SDK: `uv sync --project workers/ingestion --extra test --extra ai`.
Edit the prompt in `tahoe_ingest/prompts/topic_classification.md`. To measure
an edit, a live run also compares the agenda-context results with production's
stored ones (`claude:stored`), and lists items whose Tahoe relevance flipped,
including flips that change no topic. See
`docs/research/topic-classification-evaluation-2026-10-20.md`.

The ordered topic catalog lives at `packages/domain/topics.json`; the worker,
public export, and export validator read that one catalog. Build the worker
container from the repository root so the catalog is available:
`docker build -f workers/ingestion/Dockerfile .`. The build hook bundles a
catalog copy in the installed wheel; there is no runtime dependency on the
checkout path. A newly added catalog topic may initially have no automatic
rule and can still receive operator overrides.

Generated topic tags use versioned, explainable title rules. They classify
each agenda item's own title, because page excerpts can include neighboring
items and attachments. The stored tag evidence records the matched title span,
rule, and source citation. A funding “Cycle B” never counts as cycling; explicit
cycling and bike or street safety actions do. TTD transit terms include service,
ridership, fleet, and clearly named operating budgets, but generic financial
statements do not receive a transit tag by agency alone. An item can have
several topics. Road names in property addresses and park names in geographic
descriptions do not alone trigger those topics. This is a conservative filter
and can miss actions whose topic appears only in supporting materials. The maintainer's
tag overrides remain separate.
After changing rules, run `tahoe-ingest reclassify --dry-run` to preview counts,
then `tahoe-ingest reclassify` to update generated tags in place. That command
does not rewrite source PDFs, extracted text, or summary versions.

Operator edits: `correct ITEM_ID --text ... --reason ... --author ...`,
`tag ITEM_ID biking --author ...`, `tag ITEM_ID biking --exclude --author ...`,
`suppress ITEM_ID`, and `short-title ITEM_ID --suppress|--text ...|--clear` (above).
These local commands have no remote write endpoint. They are internal steering;
the public export carries only the latest summary text.

## Configured coverage and one-off notices

See the [configuration guide](../../config/README.md). Shared topic rules and agencies live in `packages/domain/`; `ingest-one-offs --dry-run` validates `config/one-off-meetings.json`, and `ingest-one-offs` upserts notices without fabricating agendas or start times. `agencies` lists followed entries as resolved (with `extends` applied), and `coverage-doc` regenerates the registry tables of `docs/operations/source-coverage.md` (`--check` only reports). Run `init-db` after registry edits, and `reclassify` after topic or `topicHints` edits. Entries without a `discovery` block are snapshot-only; see [source coverage](../../docs/operations/source-coverage.md).

`learn-schedules [--agency ID] [--dry-run | --write] [--registry PATH] [--json]` infers regular meeting patterns from stored meetings. It needs 3+ matches and a 60%+ match rate, and `--write` never replaces a `configured` schedule. `export --forecast-days N` (default 90, or `TAHOE_FORECAST_DAYS`; 0 disables) adds expected meetings derived from those schedules. Forecasts are never written to the database. See [Meeting schedules and expected meetings](../../config/README.md#meeting-schedules-and-expected-meetings).

## Reviewed source acquisition and public comment windows

[Decision 0014](../../docs/decisions/0014-reviewed-sources-and-public-comment-periods.md) and the [configuration guide](../../config/README.md) describe the current sources. Configured discovery supports reviewed Granicus/Legistar/CivicClerk/Municode/category indexes and rolling links. PDF, HTML, and plain text are captured through a bounded fetcher; curl/system CA certificates provide a verified-TLS fallback. HTML uses source sections rather than invented PDF pages. Partial fetch failures retain the notice and successful documents. `quarantine-meeting ID --reason TEXT` hides a misattributed record without deleting its provenance.

`ingest-comment-periods [FILE]` verifies official notice text and imports a separate comment window; default `config/public-comment-periods.json`. It never submits a comment or manufactures a multi-day meeting. No active period was verified in this review. Placer's persistent 403 errors remain [SOURCE-001](../../docs/issues/SOURCE-001-placer-downloads.md).

## Scheduled pipeline (Cloud Run Job)

`tahoe-ingest run-scheduled` builds an empty database from scratch and keeps it current. Production data comes only from this command: live official sources, read as the tracked configuration in the image describes, never a local dump or a hand-built meeting record (decision 0033). Steps, in order:

1. `init-db` (idempotent; includes `public_exports`).
2. `comment-periods` from `config/` (comment notices are fetched and verified). 3. `notices`: Claude reads each tracked notice whose text or prompt changed (`extract-notices`; only with Claude credentials, within `--max-cost`/`--monthly-budget`). 4. `one-offs` from `config/`, after `notices`, so a configured entry with the same ID overrides extracted fields.
5. `discover`: every followed agency with a discovery adapter. History before the scheduled window comes from the separate one-time backfill; this step only keeps recent and upcoming meetings current. The policy constants live at the top of `tahoe_ingest/scheduled.py`:
   - Each index is read up to discovery's maximum (`--discovery-limit 20`; undated WordPress posts, which each cost a page fetch, stay at 6). The window is applied after reading, so far-future postings never crowd out recent past meetings.
   - Each index page is read once per run: bodies that share a publisher's index (Douglas County's three and South Lake Tahoe's four, on 4 MB Granicus pages) reuse it. An index read that times out or loses its connection is retried once after 5 seconds; HTTP errors are not retried.
   - Window: 60 days back (`--past-days`) to 120 days ahead (`--future-days`). The look-back lets minutes and revised packets linked after a monthly or bimonthly body's next meeting still be picked up. Dated meetings before the coverage floor, 2026-01-01, are never captured; undated WordPress posts are exempt.
   - Upcoming meetings and meetings from the last 7 days are re-downloaded every run, which catches revised agendas and cancellations. An older meeting is settled, and skipped, once every document a capture would fetch (every listed one, up to the cap below) is already stored at the same URL (an oversized packet counts as stored). A newly linked document makes it captured again. Its failed downloads are retried at most once a day.
   - At most 10 meetings per agency are captured per run, nearest to today first; the rest wait for the next run. Every document discovery lists for a meeting is captured, in discovery's order (the agenda first, then its packet), 1 second between downloads. Discovery leaves out minutes, staff reports, attachments, and other bodies' agendas, so a meeting has one to three documents (Legistar: accessible agenda, packet, agenda PDF). Items are read from the agenda PDF; Legistar's accessible HTML copy keeps the PDF's line breaks without its indentation, so it would give each title's first line only, and it is read only when no PDF of the agenda was. A safety cap of 10 (`capture.MAX_DOCUMENTS`, `--max-documents`) guards against a page that suddenly links dozens of files: a listing over it logs a `capture: … lists N documents` warning, and the meeting is stored without items, with a review note, until the listing is fixed.
   - Stored meetings outside the window are never deleted or hidden.
   - Minutes and video links on each listing row are kept with the candidate. For meetings not captured this run (settled, deferred, or outside the window) they update the stored meeting directly, without a download (decision 0025).
   - Candidates in `config/quarantined-meeting-candidates.json` are skipped.
   - Each capture replaces the meeting's whole warning and review note lists with what the listing and this download show; see "Meeting warnings" below.
6. `quarantine`, 7. `reparse`, 8. `reclassify`.
9. `meeting-records`: YouTube feeds and the Truckee Laserfiche minutes folder from `config/meeting-records.json`, matched to stored meetings (skipped with `--skip-discovery`). 10. `draft-minutes`: draft minutes found through "Approval of minutes" items in later agendas: the packet page, else the minutes file attached to the item, else the item. See [decision 0025](../../docs/decisions/0025-minutes-and-recording-links.md).
11. `classify-topics` (only with Claude credentials, within `--max-cost`/`--monthly-budget`), 12. `participation` (same guards).
13. `staff-reports`: up to `--staff-report-meetings` (6) meetings are scanned for item staff reports and attachment links (`map-staff-reports`; one rule per agency, decision 0026). 14. `planning-calendars`: new agenda planning calendars become previews and planned meetings (`read-planning-calendars`; IDEA-018); at most `--max-calendars` (4) downloads, and only calendars newer than the stored one. A calendar that fails validation is named in `failures`. 15. `classify-subjects`: Claude tags for new preview subjects (same guards as `classify-topics`). 16. `short-titles`: Claude headlines for agenda items with more than 200 characters of agenda text (`shorten-titles`, decision 0035), within `--short-title-max-cost` ($0.05; 0 turns it off) and the monthly budget; before summaries, so a summary backlog that reaches the time budget does not starve it. 17. `summarize-items`: Claude staff report summaries within `--summary-max-cost` ($0.50) and the monthly budget (decision 0024).
18. `export` (mode `live`), 19. `validate` (the `scripts/check_export.py` checks, ported to `tahoe_ingest/export_check.py`, plus `--min-meetings 1`), 20. `store` in `public_exports` (latest 5 kept), 21. POST to `VERCEL_DEPLOY_HOOK_URL` if set (30-second timeout; the URL never appears in output).

A failure in steps 2–17 is recorded (`processing_runs`, agency status, the summary's `failures`) and the run continues with status `degraded`. The command exits non-zero only when export, validation, storage, or the deploy hook fails; an invalid export is never stored. stdout gets one JSON summary line (`severity`, per-step status and timings, counts, failures, `aiCostUsd`, `peakMemory`); progress lines go to stderr as JSON. A PostgreSQL advisory lock skips a run that overlaps another. `publish-export --file PATH` validates and stores an existing export file (`--no-hook` skips the deploy).

`--claude-time-budget SECONDS` (default 2700, 45 minutes from the run's start; 0 disables it) keeps steps 18–21 inside the job's 60-minute timeout. Once it has passed, steps 3, 11, 12, 15, 16, and 17 send no new Claude request, 14 starts no new download, and 13 is skipped. Each checks before its next meeting, notice, subject batch, item, or calendar, never mid-request, keeps what it finished, and reports `stoppedEarly` ("time budget reached; remaining … on the next run"), `timeBudgetReached`, and what it deferred. Such a step is `degraded`; the summary adds `timeBudgetSeconds`, `timeBudgetReached`, and `timeBudgetSteps`, and an ntfy alert names the stopped steps and the run's length. See [Time budget](../../docs/operations/deployment.md#time-budget).

### Meeting warnings

A meeting's warnings are for residents and are shown as written; parser and capture outcomes for the operator are review notes, stored apart in `meetings.review_notes` and exported as `reviewNotes` ([decision 0041](../../docs/decisions/0041-review-notes-apart-from-warnings.md)). Review notes are a parse failure ("No complete … agenda recognized …; review required."), a document set that was cut short or not fully captured, and the notes on items published despite irregular numbering (decision 0032); the website shows none of them as written, only a short explanation beside the agenda history for an unreadable or inconsistent agenda. Anything new written for the operator goes to `review_notes`, never to `warnings`.

A stored warning names a known, specific issue with what was captured (a document that could not be retrieved or read), or states a fact the meeting's date alone does not (a multi-day meeting's span: "Meets October 13–14, 2026."); there are no blanket "check the source" caveats ([decision 0039](../../docs/decisions/0039-warnings-name-known-issues.md)). Agenda availability is state, not a warning: an upcoming meeting with no captured document is shown as "Agenda not posted yet" from its empty document list (`agendaAvailability` in the website), and the agency's last check comes from the run. Likewise "Subject to change" on a planned meeting comes from the export's `planned` flag, not a stored warning.

No parse failure is recorded for a canceled meeting (its notice is not expected to parse; items are still stored if it does) or when no captured document is an agenda (only minutes, a supplement, or a cancellation notice, judged by title and ID; `agenda.is_agenda_document`). "Source documents changed; some agenda details still need to be refreshed." (`core.REPROCESSING_WARNING`) is added only when a source change voided the summary of at least one published item, and only once.

Discovery capture owns a meeting's warning and review note lists. Each capture writes both whole from the listing row and that download (`capture._capture_row`), so a warning from an earlier capture, a planned-meeting preview, or a former hand-built record does not outlive the next capture. Between captures, live steps may add what they find (a revised source PDF awaiting reprocessing, an event withdrawn from a revised notice), and `reparse` replaces the review notes it supersedes; the next capture replaces those too. One-off meetings (from `config/one-off-meetings.json` or a notice) and planned meetings (from a planning calendar) carry the warnings their own step writes on each run, until a capture takes over a planned meeting. A document version captured again with more of its pages takes the new capture's warnings.

`clean-unpublished-minutes [--apply]` clears the minutes links stored for bodies whose registry entry says `"minutes": {"published": false}` (one read, one write). `rescan-minutes-items [--apply]` marks for the `staff-reports` step the later meetings whose minutes item still gives an earlier meeting an agenda-item minutes link, so their rules can list the attached minutes files; the scheduled step rescans them within `--staff-report-meetings` per run (decision 0025, 2026-12-17 update). Both are dry runs unless `--apply` is given.

`clean-hand-built [--apply]` is the one-time cleanup of what the former hand-built records (`tests/fixtures/meetings.json` and the dated lists now in `docs/research/verified-agency-meetings/`) left in a database: their warnings, the document warnings the bundle wrote, and meetings that exist only because of them and hold no source content. It is a dry run unless `--apply` is given, reads in one statement, and running it again changes nothing. Run it from a repository checkout; see `tahoe_ingest/hand_built.py` for the rules.

`clean-retired-warnings [--apply]` is the one-time removal of stored meeting warnings and review notes no code writes any more (`retired_warnings.RETIRED`: the former "No agenda PDF is linked" note, "Check the notice for changes.", the two "… require source review." discovery caveats, the planned meetings' "Subject to change.", and the two retired start-time caveats), plus the "still need to be refreshed" warning on meetings with no active item. Settled meetings are never captured again, so without it they keep these for good. It is a dry run unless `--apply` is given, reads in one statement and writes in one more, leaves `updated_at` alone, and running it again changes nothing.

Before decision 0041 review notes were stored among warnings. `init_db` moves them once, the first time it applies the schema with `meetings.review_notes` (`core.migrate_review_notes`, recorded in `ingest_migrations` as `meeting-review-notes-v1`): stored warnings that match the patterns the website used to hide go to `review_notes`, and the old "await reprocessing" text takes the resident wording. It is one read and one write, and leaves `updated_at` alone.

### History backfill

`tahoe-ingest backfill --since YYYY-MM-DD [--until YYYY-MM-DD] [--agency ID ...] [--dry-run]` captures every meeting dated in a range. Coverage starts on 2026-01-01, so the full-year run is `backfill --since 2026-01-01`. `--until` defaults to 120 days ahead. Each followed agency with a `discovery` block is enumerated by `source_discovery.discover_configured_range`, through the date-range variant of its type:

| Discovery type | How it reaches back |
| --- | --- |
| `granicus`, `granicus-row-ids`, `link-index`, `trpa`, `civicplus`, `rss`, `meeting-files` | Reads the whole index page |
| `dated-table` | Reads one yearly page per year (`indexUrlTemplate`) |
| `municode` | Queries the Municode API by date |
| `legistar` | Queries the web API by date and adds department-page rows for dates the API does not cover |
| `civicclerk` | Pages the event list until events are older than `--since` |
| `wordpress-meetings` | Pages the posts until they are 180 days older than `--since`. The date comes from the post title. An undated matching post published in the range is kept |

Meetings already stored with documents are skipped, and quarantined candidates are ignored, so the command is resumable. A rerun downloads only what is missing, including documents that failed earlier. Capture uses the scheduled run's path: `capture.capture_candidates`, incremental commits, every listed document of a meeting (up to the safety cap of 10), and at least 1 second between downloads (`--delay`). Each failing index or document is recorded and never stops the run. Stored meetings still take the minutes and video links their listings show. After capture, the backfill runs the scheduled post-steps from `scheduled.py`: quarantine, reparse, reclassify, meeting-records, draft-minutes, classify-topics within the same cost guards (and `--claude-time-budget SECONDS`, default 0: none), export, validate, store, and the deploy hook. With `YOUTUBE_API_KEY` set (a free YouTube Data API key), meeting-records reads each configured channel's uploads back to `--since` instead of the 15-video feed; without it, older recordings wait for a later backfill with a key. `--no-publish` stops after validation. `--dry-run` only discovers and reports.

`--recapture-unparsed` also captures stored meetings that a capture could now give items: not canceled or quarantined, with no active items or a parser's "review required" note, and with an HTML agenda page (read only at capture, `html_agenda`) or a newly listed document. Stored PDF text is left to the reparse post-step. The summary names each one under `byAgency.<agency>.recaptureMeetings` (reason `htmlAgenda` or `newDocument`); see the [deployment runbook](../../docs/operations/deployment.md#history-backfill).

`tahoe-ingest meeting-records [--since YYYY-MM-DD] [--backfill] [--skip-feeds] [--dry-run]` runs the meeting-records and draft-minutes steps alone; the next export publishes the links. `--since` needs `YOUTUBE_API_KEY`. `--backfill` needs no key: it reads each configured channel's uploads (or configured playlist) from the public YouTube playlist page and its continuation endpoint (`records.page_videos`, about 100 videos a request, at most 6 requests per channel, stopping once titles predate 2026-01-01) instead of the 15-video feed. It is for one-off runs; the scheduled run stays on the feed.

The backfill takes the scheduled run's advisory lock. It waits up to `--lock-wait-minutes` (default 45) for a running scheduled run and then exits as `skipped`. A scheduled run that starts during a backfill skips itself.

The JSON summary extends the `run-scheduled` summary with:

- `window`
- `byAgency`: `found`, `alreadyStored`, `toCapture`, `captured`, `failed`, `documentFailures`, `earliestListed`, `earliestInRange`, `reachesSince`, `error`, and per-agency seconds
- `totals`, including `agenciesNotReachingSince`
- `downloads` (documents and bytes)
- `phaseSeconds`
- `database` (`pg_database_size` and row counts before and after)
- `exportBytes`

A live dry run on 2026-10-20 for `--since 2026-01-01` found 201 meetings in 19 agencies. Every source reached 2026-01-01 except four whose indexes list only recent items: `trcd` (earliest 2026-01-13), `trpa-advisory` (2026-03-11), `trpa-governing` (2026-07-22), and `truckee-north-shore-tma` (2026-10-01). Placer returned its known 403 ([SOURCE-001](../../docs/issues/SOURCE-001-placer-downloads.md)). See the [deployment runbook](../../docs/operations/deployment.md#history-backfill) for the separate `tahoe-backfill` Cloud Run job.

Environment: `DATABASE_URL` (required; hosted URLs need `?sslmode=require`), `VERCEL_DEPLOY_HOOK_URL` (optional, from Secret Manager), the `ANTHROPIC_*` federation IDs with `TAHOE_IDENTITY_TOKEN_SOURCE=gcp-metadata` (optional; `ANTHROPIC_API_KEY` also works locally), `TAHOE_FORECAST_DAYS`. `TAHOE_SOURCE_ROOT` (`/app` in the image) locates `config/`; `TAHOE_SCRATCH_DIR` overrides the scratch parent (default `TMPDIR`).

Build from the repository root; the root `.dockerignore` is an allowlist, and `.gcloudignore` mirrors it for Cloud Build (keep the two in step):

```sh
docker build --platform linux/amd64 -f workers/ingestion/Dockerfile -t tahoe-ingest .
docker run --rm -e DATABASE_URL=... tahoe-ingest            # run-scheduled
```

Sizing: PDFs stream to a file in a per-run directory under `TMPDIR` (`http.download`, 1 MiB at a time, hashed as they arrive) and are removed after each file, on errors too, and at the end of the run; the worker never holds a whole PDF in memory. Cloud Run's `/tmp` is in memory, so a file still counts once, at its size. Measured in the amd64 image with a 2 GiB limit and `/tmp` on tmpfs, reading a packet (`read_pdf` or `download_extract`, all pages) peaks at about its size plus 100 MiB for the container (worker about 57–70 MiB, `pdftotext` 36–52 MiB): 140 MiB for an 85 MiB, 1,065-page packet, 292 MiB for a 229 MiB, 1,539-page one, and 485 MiB for a 409 MiB, 2,005-page one, in 2–12 seconds. Before streaming, the same reads peaked at 225, 521, and 896 MiB, because the body was also held in memory and each `pdfinfo`/`pdftotext` child started as a copy of the large worker. Capture's limits (80 MiB, 800 pages) and the core staff report limits are unchanged; the Douglas packet rule allows 300 MiB and 2,000 pages (under 400 MiB of memory for its largest allowed read). The 505-page SLT packet is about 38 MB. A from-scratch run in the amd64 image with `/tmp` on tmpfs (including that packet and two other ~500-page packets) peaked at about 170 MiB for the container and took about 6 minutes; a rerun took about 2 minutes. Give the job 1 GiB of memory and 1 vCPU, a task timeout of at least 30 minutes, and `--max-retries 0` or 1 (the next scheduled run retries sources anyway).
