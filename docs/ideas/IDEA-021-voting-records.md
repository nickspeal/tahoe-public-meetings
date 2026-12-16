# IDEA-021: Voting records from minutes

Status: proposed
Stage: Retention

## Problem and audience
Residents can see what a body was asked to decide but not what it decided or how each member voted. The maintainer wants to collect each member's votes over time, starting with the South Lake Tahoe City Council, to analyze voting trends later, and to show the recorded vote under past agenda items once it is stored.

## What exists today
The pipeline links minutes but never reads them (decision 0025). `meeting-records` and `draft-minutes` fill `minutes_url`, `minutes_status`, and `minutes_note`; discovery deliberately leaves minutes out of the captured documents (decision 0004, 2026-11-03 update). Two cases follow:

- **Minutes on the agency's listing** (South Lake Tahoe, Granicus, about two weeks after the meeting): a separate PDF that is not downloaded today. Reading votes means one more temporary download per meeting.
- **Draft minutes in a later packet** (most other agencies): the text is already in `document_pages` when the packet was stored, and `draft_minutes` already finds the page where they begin.

## Smallest useful version
**Phase 1: collect South Lake Tahoe votes, no display.**

- A `votes` step after `draft-minutes` reads the minutes of each meeting that has a `minutes_url`, whose agency names a votes format, and whose minutes (URL, status, parser version) have not been read. The PDF is downloaded temporarily; a scan row records URL, hash, status, and outcome so each version is read once. An approved copy replaces what a draft produced.
- Parsers register under a format name and an agency picks one in `agencies.json` (`"votes": {"format": "slt-action-minutes"}`), as staff report rules and planning calendars do (decision 0027). The South Lake Tahoe format is deterministic, with no model call.
- Stored per meeting: the roll call (present and absent, as printed); per motion, the item number as printed, the matched `agenda_items` row, mover, seconder, the verbatim action text, the motion or resolution number, the minutes page, and each member's vote (yes, no, abstain, recused, absent). Items with an action and no roll call ("Received and Filed") keep the action text alone.
- A consent motion is stored once and applies to every consent item it covers, with the printed per-item exceptions ("No: <member> (item 6)", "Recused: <member> (item 12)") applied to those items only. Pulled items carry their own motion. An item may have several motions.
- Members are rows keyed by agency and the name the minutes print (a surname). An optional roster in configuration adds full names and terms; it is needed before analysis spans an election, not before collection.
- `tahoe-ingest read-votes --since 2026-01-01` backfills from the coverage start (decision 0019).

**Validation, since a wrong vote attributed to a named official is the worst failure.** Every name in a motion must appear in that meeting's roll call. Yes, no, abstain, and recused must together equal the members present, and the absent list must match the roll call. The item number must match a stored item and the title printed in the minutes must agree with it (two signals, as staff report mapping requires). A motion that fails any check is not stored; the meeting gets a review note (decision 0041) and the run summary counts it.

**Phase 2: show the result under past items.** The export adds an optional `votes` list per item in one bulk read. The item card gains a block such as "Passed 4–0, one absent · Resolution 2026-104", the names under each vote, the verbatim action, and a link to the minutes page, labeled as draft when the minutes are a draft. The text is the minutes' own, per decision 0024.

**Phase 3: other bodies.** One format per publishing style. Bodies whose draft minutes sit in a stored packet read the stored pages and need no download. Narrative minutes ("carried unanimously", "5–0") can use Claude extraction validated verbatim against the page text, the way `notices` works, under the shared budget. Legistar's API may expose roll calls directly for El Dorado and Washoe; unverified.

Deferred: member pages, agreement between members, votes by topic (a join with `item_topics`), a public data download, and votes read from recordings or transcripts.

## Evidence and dependencies
Six minutes documents from the South Lake Tahoe Granicus listing were read on 2026-12-16 (five City Council meetings from September 22 to November 17, 2026, and the September 17 Planning Commission meeting). All share one layout: a "Roll Call" paragraph naming present and absent members; under each numbered item, `Action: Moved/Seconded: A/B`, then `Yes:`, `No:`, `Recused:`, and `Absent:` lines of surnames, then `Action: Passed Motion 2026-153 …` or `Passed Resolution …`. The six hold 27 roll-call motions, six of them split. Minutes item numbers follow the agenda's. They are 7 pages or so each.

Cost: no model calls for South Lake Tahoe. About 4 database statements per newly read minutes document (bulk inserts), a handful of documents a month, and one or two more bulk reads in the export (decision 0020). Rows are small.

Depends on `minutes_url` being set, so votes arrive when minutes do: about two weeks after a South Lake Tahoe meeting.

## Acceptance criteria
Fixtures built from the six sampled documents produce the expected motions and votes, including a consent motion with per-item exceptions, a pulled item, an item with two motions, a recusal, and an absent member. A document with a name outside the roll call, or a tally that does not add up, stores nothing for that motion and leaves a review note. Re-running stores nothing new. The export's query count does not grow with the archive.

## Open questions
- Show votes from draft minutes, or only from approved ones?
- Keep surnames as printed until a roster is needed, or configure the roster up front?
- Which bodies follow the City Council and Planning Commission?
- If an agenda is re-parsed and an item's number changes, votes re-link by number and title; is leaving an unmatched vote off the page (but stored) acceptable?

## Links and updates
- 2026-12-16: proposed after the maintainer asked to collect members' votes over time and show them under past items. Related: [decision 0025](../decisions/0025-minutes-and-recording-links.md), [IDEA-017](IDEA-017-minutes-and-recordings.md).
