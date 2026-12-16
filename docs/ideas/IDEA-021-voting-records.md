# IDEA-021: Voting records from minutes

Status: building; phases 1 and 2 implemented locally 2026-12-16 (collection, and display under past items); not deployed
Stage: Retention

## Problem and audience
Residents can see what a body was asked to decide but not what it decided or how each member voted. The maintainer wants to collect each member's votes over time, starting with the South Lake Tahoe City Council, to analyze voting trends later, and to show the recorded vote under past agenda items once it is stored.

## What exists today
The pipeline links minutes but never reads them (decision 0025). `meeting-records` and `draft-minutes` fill `minutes_url`, `minutes_status`, and `minutes_note`; discovery deliberately leaves minutes out of the captured documents (decision 0004, 2026-11-03 update). Two cases follow:

- **Minutes on the agency's listing** (South Lake Tahoe, Granicus, about two weeks after the meeting): a separate PDF that is not downloaded today. Reading votes means one more temporary download per meeting.
- **Draft minutes in a later packet** (most other agencies): the text is already in `document_pages` when the packet was stored, and `draft_minutes` already finds the page where they begin.

## Plan
Decisions the maintainer made on 2026-12-16 are marked **decided**; the rest are proposed defaults.

### Phase 1: collect South Lake Tahoe votes, no display
**Reading minutes.** A `votes` step after `draft-minutes` reads the minutes of each meeting that has a `minutes_url`, whose agency names a votes format, and whose minutes (URL, hash, parser version) have not been read. Draft minutes are enough to record votes (**decided**); when an approved copy with different text appears, it is read and replaces what the draft produced. The PDF is downloaded temporarily and its page text is kept, as for agendas (decision 0004), so a better parser can re-read it without another download and later formats can be developed from stored text. A scan row records URL, hash, status, parser version, and outcome so each version is read once.

**Parsers by format.** Parsers register under a format name and an agency picks one in `agencies.json` (`"votes": {"format": "slt-action-minutes"}`), as staff report rules and planning calendars do (decision 0027). Parsers are deterministic and are the normal path (**decided**).

**What is stored.**
- Per meeting, attendance: each member the roll call names, present or absent, with the title the minutes print (Mayor, Alternate, and so on) and, where the minutes say so, whom an alternate sat for.
- Per motion: the item number as printed, the matched `agenda_items` row, mover, seconder, the verbatim action text, the motion or resolution number, the minutes page, how it was read (`parser` or `ai`), and each member's vote (yes, no, abstain, recused, absent). Each vote says whether the minutes named the member or the vote was derived from "unanimous".
- Items with an action and no vote ("Received and Filed") keep the action text alone.
- A consent motion is stored once and applies to every consent item it covers, with the printed per-item exceptions ("No: <member> (item 6)", "Recused: <member> (item 12)") applied to those items only. Pulled items carry their own motion. An item may have several motions.

**Roster, filled by observation (decided).** A roster table holds one row per body and member. Nothing is entered by hand to start: reading a roll call adds members it has not seen and updates each member's first and last meeting seen, titles seen, and count of meetings attended. Members are keyed by body and the name the minutes print (usually a surname); a new name close to an existing one (a spelling variant, or a surname with and without initials) is flagged in the run summary instead of silently merged or split. A later, optional configuration file can add full names, merge variants, and set terms; analysis across an election needs it, collection does not.

**"Unanimous" and tallies without names.** Because attendance is stored per meeting, a motion recorded as "carried unanimously" or "5–0" becomes a yes vote for each member present, marked as derived. It is derived only when the roll call parsed, the count (when printed) equals the members present, and the minutes note no arrival, departure, or recusal the parser cannot place before or after the motion. Otherwise the motion keeps its outcome and no per-member votes. Alternates need no special handling: whoever the roll call lists as present is who voted.

**Validation, since a wrong vote attributed to a named official is the worst failure.** Every name in a motion must appear in that meeting's attendance. Yes, no, abstain, and recused must together equal the members present, and the absent list must match the roll call. The item number must match a stored item and the title printed in the minutes must agree with it (two signals, as staff report mapping requires). If an agenda is re-parsed and an item's number changes, votes re-link by number and title; a vote that no longer matches an item stays stored and is left off the page (**decided**). The same checks apply to every motion however it was read.

**AI help for deviations, with a record (decided).** The parser works block by block (the roll call, then each item). A block that looks like it holds a vote (it has words such as "moved", "motion", "ayes", "yes:", "carried") but does not yield a motion that passes validation is an exception. For each exception:
- The block's text, with the meeting's attendance and item list, goes to Claude Haiku 5.5 (Sonnet 5.5 fallback), which returns the motion in the same structure with the quotes it relied on. The result is kept only if every quote appears verbatim in the block and it passes the same validation; it is stored with method `ai`.
- An exceptions table records the meeting, minutes hash, format, parser version, page, the block text, the reason the parser gave, whether Claude was called, and whether its answer was accepted. If Claude's answer is rejected too, nothing is stored for that motion and the meeting gets a review note (decision 0041).
- `tahoe-ingest vote-exceptions` lists them, grouped by format and reason, so they can become fixtures and parser improvements. When a parser version changes, documents with exceptions are re-read from the stored text; a motion the new parser now reads replaces the `ai` one, and the exception is closed.
- Cost guards: an `ai_usage` purpose of `votes`, a per-run cap of $0.50 (`--votes-max-cost 0.50`, **decided**; expected to be reached rarely, and less often as parsers improve), the shared $5 monthly budget, and the run's time budget. A run with no exceptions makes no model call, which should be nearly every run for South Lake Tahoe. The run summary counts motions by method and open exceptions.

**Backfill.** `tahoe-ingest read-votes --since 2026-01-01` covers meetings from the coverage start (decision 0019).

### Phase 2: show the result under past items
The export adds an optional `minutesActions` list per item in one bulk read (named `votes` in the first draft of this plan). The item card gains a block such as "Passed 4–0, one absent · Resolution 2026-104", the names under each vote, the verbatim action, and a link to the minutes page, labeled as draft when the minutes are a draft. Derived votes say "unanimous" as the minutes do. The text is the minutes' own, per decision 0024.

### Phase 3: survey the other agencies, then add formats (decided)
Once South Lake Tahoe works, Opus agents survey the minutes of every other followed agency that has any in the database and report which are simple enough for a parser. This is development work, not a pipeline step, so it adds no recurring cost.
- Input: the stored packet pages where `draft_minutes` found minutes, and the stored text of listing minutes. Agencies whose listing minutes have not been read get a one-time collection of their 2026 minutes text first.
- Each agency's report: how many minutes were sampled; whether a roll call is printed and how alternates appear; how motions and votes are worded (named votes, "ayes/noes", "unanimous", counts only); how items are numbered against the agenda; how consistent the layout is across the sample; whether it matches a format another agency already uses.
- Output: a research note ranking agencies as ready for an existing format, needing a new simple format, or too narrative for a parser, with example excerpts to use as fixtures.

Formats are then added in that order, one per publishing style, each with fixtures. Legistar's API may expose roll calls directly for El Dorado and Washoe; unverified.

### Deferred
Member pages, agreement between members, votes by topic (a join with `item_topics`), a public data download, and votes read from recordings or transcripts.

## Evidence and dependencies
Six minutes documents from the South Lake Tahoe Granicus listing were read on 2026-12-16 (five City Council meetings from September 22 to November 17, 2026, and the September 17 Planning Commission meeting). All share one layout: a "Roll Call" paragraph naming present and absent members; under each numbered item, `Action: Moved/Seconded: A/B`, then `Yes:`, `No:`, `Recused:`, and `Absent:` lines of surnames, then `Action: Passed Motion 2026-153 …` or `Passed Resolution …`. The six hold 27 roll-call motions, six of them split. Minutes item numbers follow the agenda's. They are 7 pages or so each.

Cost: no model calls for South Lake Tahoe unless a document deviates from the layout. About 6 database statements per newly read minutes document (bulk inserts), a handful of documents a month, and one or two more bulk reads in the export (decision 0020). Rows are small.

Depends on `minutes_url` being set, so votes arrive when minutes do: about two weeks after a South Lake Tahoe meeting.

## Acceptance criteria
Fixtures built from the six sampled documents produce the expected attendance, motions, and votes, including a consent motion with per-item exceptions, a pulled item, an item with two motions, a recusal, and an absent member, with no model call. The roster after those fixtures holds each member once. A fixture with "carried unanimously" yields derived votes for the members present, and none when an unplaced departure is noted. A document with a name outside the roll call, or a tally that does not add up, records an exception; with a stubbed model, a valid answer is stored as `ai` and an invalid one stores nothing and leaves a review note. Re-running stores nothing new and calls no model. The export's query count does not grow with the archive.

## Open questions
None open. Phase 3's survey may raise new ones per agency.

## Links and updates
- 2026-12-16: proposed after the maintainer asked to collect members' votes over time and show them under past items. Related: [decision 0025](../decisions/0025-minutes-and-recording-links.md), [IDEA-017](IDEA-017-minutes-and-recordings.md).
- 2026-12-16: the maintainer decided that draft minutes are enough, that a roster fills from observed attendance, that parsers are deterministic with AI help and a record for deviations, and that Opus agents survey the other agencies after South Lake Tahoe is built.
- 2026-12-16: the maintainer set the AI fallback's per-run cap at $0.50, accepted leaving unmatched votes stored but off the page, and asked that the survey cover all followed agencies.
- 2026-12-16: phase 1 implemented locally on a branch, not yet deployed or run against production. The `votes` step runs after `draft-minutes` (`--votes-max-cost 0.50`, `--votes-documents 6`); `tahoe-ingest read-votes --since 2026-01-01` backfills and `tahoe-ingest vote-exceptions` lists exceptions by format and reason. Tables: `minutes_scans`, `minutes_pages`, `meeting_attendance`, `body_roster`, `minutes_motions`, `minutes_votes`, `minutes_item_actions`, `vote_exceptions`. The format is `slt-action-minutes` in `workers/ingestion/tahoe_ingest/vote_formats/` (see its README), named by `slt` and `slt-planning`. The six sampled documents, kept as fixtures under `tests/fixtures/minutes/`, give 30 attendance rows, 26 motions (the 27 above was a miscount: the text has 26 `Moved/Seconded` lines), 132 votes, and 71 item actions, with no exception and no model call. Choices made while building, all proposed defaults:
  - A printed name one letter from exactly one roll-call name counts as that member (the November 3 minutes print "Jinkins" once for Jinkens); the roster flags such pairs as near-duplicates and never merges them.
  - An item heading must carry a stored agenda number, a title that agrees with that item's, and come after the previous item in agenda order, so numbered lists of speakers and announcements are never read as items. A meeting with no numbered agenda items stored waits for its agenda.
  - A count printed without names that cannot become per-member votes keeps the motion's outcome with no votes, as planned; a count larger than the members present, or a "passed" result with no more yes than no votes, is an exception.
  - Draft minutes that `draft_minutes` found inside a stored agenda packet are read from the packet's stored text, from their first page through the page that records the adjournment, with no download; a draft link to an agenda item is not read. Draft minutes are checked again weekly for 120 days in case the draft is revised; an approved copy at a new URL with different text replaces the draft's rows.
  - The step writes everything once per run in bulk (18 statements for the six fixtures, and the same for one; decision 0020); a re-run that finds nothing new sends two read queries and writes nothing. `votes.votes_by_item(conn, meeting_ids=None)` is the bulk reader for phase 2: four queries, returning each agenda item's actions with the motion and per-member votes as they apply to that item (consent exceptions applied), re-matched to the current agenda item by number and title.
  - Exceptions Claude could not be asked about (no credentials, the per-run cap, or the time budget) leave the scan `pending-ai`; the next run that can call Claude reads them again from stored text. Without credentials nothing is sent and the exception stays open.
  - Fixtures hold the minutes text as published, except the e-signature audit page appended after the minutes (the maintainer asked on 2026-12-16 that nothing published in the minutes be redacted).
- 2026-12-16: phase 2 implemented locally on the same branch, not deployed. The export adds `minutesActions` to an agenda item when its minutes record something under it (`MinutesAction` and `MinutesMotion` in `packages/domain/public.ts`; `votes.public_actions`, the same four queries as `votes_by_item`, so the export reads 19 statements whatever the archive's size). Each action has the verbatim `text`, `records`, `page`, `url` (the minutes at that page; a packet's `#page=` is replaced, not repeated), `minutesStatus`, and `motion` (null for an action without a vote) with `scope`, `mover`, `seconder`, `result`, `outcome`, `method`, `derived`, the per-item `votes` and `counts`, and `printed` only when the minutes printed a tally instead of, or beside, names. `scripts/check_export.py` and `export_check.py` reject an action with neither text nor motion, counts that disagree with the votes, a derived motion with underived votes, or a motion with no votes and no printed tally. Choices made, all proposed defaults:
  - The expanded item gets a framed block after the agenda's summary, links, and attachments, labelled "What the minutes record" ("What the draft minutes record" for drafts), so the agenda's proposed action stays above and apart. Each motion shows a one-line result ("Passed 3–1, one absent · Ordinance 2026-1211, Resolution 2026-098"), the action as printed, who moved and seconded (a consent item says "Voted with the consent agenda" and quotes the consent result line), and the names under Yes, No, Abstained, Recused, and Absent. One "Read in the minutes" link (counted as `outbound-minutes`) opens the first action's page.
  - A collapsed item with a recorded vote shows a quiet pill beside the time-certain badge: "Passed 4–1", or "Two motions passed". Every consent item gets one too; on the November 17 sample it read as useful rather than cluttered. An action without a vote ("Received and Filed") shows its text alone and no pill.
  - Votes derived from "carried unanimously" or a count say "Passed unanimously (5–0)" or note "The minutes record this vote as 5–0 without naming each member; the names below come from the roll call." A count that could not be assigned to members shows the count and says the minutes do not name how each member voted.
  - Motions read with Claude's help look the same as parser motions: both passed the same validation.
  - Failed motions use the same blue as passed ones; red stays reserved for cancellations (decision 0031).

