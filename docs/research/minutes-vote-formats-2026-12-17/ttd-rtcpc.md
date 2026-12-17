# ttd-rtcpc: TTD — Regional Transit and Capital Programs Committee

## Sample
2 minutes documents read, both draft, both inside the next meeting's agenda packet (text-layer PDFs on tahoetransportation.org, pdftotext -layout):
- 2026-03-30: August 3 packet, PDF pages 5 to 8 (the link is `#page=1`; pages 1 to 4 are the August 3 agenda; the minutes start on packet page 5 and end on page 8 with "Respectfully Submitted", followed by the item III.A memo).
- 2026-08-03: November 2 packet, PDF pages 4 to 7 (link `#page=4`).
Both fit within the extracted pages; no re-download was needed. The committee meets rarely (March, August, November in 2026), so the sample is small: 2 meetings, 5 motions.

## Roll call
Same block as the TTD Board, one member per line with seat:
```
Committee Members in Attendance:
     Scott Bensing, Chair
     Cody Bass, SST-JPA (attended remotely)
     ...
Members Absent:
     Jared Deck, Placer County
```
- Full names with seat; motions use "Mr./Ms. Surname".
- Remote: `(attended remotely)`.
- Alternate: `Kira Richardson, TRPA (sitting in for Julie Regan)` while `Julie Regan, TRPA` is also listed under Members Absent (Mar 30). On Aug 3 the TRPA seat is held by `Nick Haven, TRPA` with no "sitting in" note.
- No arrivals or departures in the sample. Item I.A says only "Roll call was taken and it was determined a quorum was in attendance for the Committee."

## Motions and votes
`Motion/second by Mr. Speal/Ms. Richardson to approve the Committee agenda for today’s meeting. The motion passed unanimously.` and `Mr. Haven moved to recommend ... Ms. Hill seconded the motion. The motion passed unanimously.`
Counts: 5 motions in 2 documents (Mar 30: agenda, minutes; Aug 3: agenda as amended, minutes, item III.A recommendation). All 5 "passed unanimously"; mover and seconder always named; no named votes, counts, abstentions, recusals or failed motions. No consent calendar. Informational items end with `Action Requested: Informational Only`; an item pulled at agenda approval (Aug 3 III.B) is noted in the agenda-approval paragraph.

## Item numbering
Roman sections, lettered items (`I.`, `A. Roll Call and Determination of Quorum`, `III. DISCUSSION ITEMS`, `A. Review and Recommend ...`) matching the agenda's structure; the packet stamps memos with "RTCPC AGENDA ITEM: III.A." Section numbers can differ from the agenda when sections are dropped (Aug 3 minutes run to VIII; Mar 30 to VII). Not checked against stored agenda rows.

## Consistency
Identical template in both, same clerk as the TTD Board. Clerical slips exist (header "CAPITOL PROGRAMS" on Mar 30; Aug 3 "adjourned at 3:02 p.m." the same minute it was called to order).

## Same format as
Same template as `ttd` (TTD Board): same member block, same motion sentences, same results. One parser (`ttd-motion-second`) reads both. Not `slt-action-minutes`.

## Verdict
NEW SIMPLE FORMAT: `ttd-motion-second` (shared with ttd). Deterministic parsing is easy (member block, "Motion/second by X/Y" or "X moved ... Y seconded the motion.", "The motion passed unanimously."). Every vote would be derived from "unanimous", which needs surname-to-full-name matching and handling of the "sitting in for" alternate whose principal is also listed absent. Value is low: about 3 meetings a year and almost all motions are agenda/minutes approvals or recommendations to the Board. Exceptions to expect: the TRPA seat changing holder without a note (Haven vs Regan/Richardson), which the observed roster would flag as a new name.

## Fixture excerpts
Roll call with an alternate (2026-03-30 draft minutes, August 3 packet, PDF page 5):
```
     Committee Members in Attendance:
          Scott Bensing, Chair
          Cody Bass, SST-JPA (attended remotely)
          Nick Speal, California Governor Appointee
          Kira Richardson, TRPA (sitting in for Julie Regan)

     Members Absent:
          Jared Deck, Placer County
          Sharla Hales, Douglas County
          Julie Regan, TRPA
          Alexis Hill, Washoe County
```
Agenda approval with a pulled item, and minutes approval (2026-08-03 draft minutes, November 2 packet, PDF page 4):
```
                   B. Approval of Agenda for August 3, 2026
                      Ms. Styer requested to pull agenda item III.B. due to a change in funding. The
                      agenda item is anticipated to be brought back to the Committee in a couple of
                      months. Motion/second by Mr. Haven/Ms. Hill to approve today’s agenda as
                      amended. The motion passed unanimously.

                   C. Approval of Minutes for March 30, 2026
                      Motion/second by Mr. Haven/Ms. Hill to approve the Committee minutes. The
                      motion passed unanimously.
```
Action item motion (2026-08-03 draft minutes, November 2 packet, PDF page 5):
```
                       Action Requested: For Possible Action

                       Mr. Haven moved to recommend the TTD Board of Directors adopt Resolution
                       2026-002 approving the update to the Public Transit Agency Safety Plan for
                       the Tahoe Transportation District. Ms. Hill seconded the motion. The motion
                       passed unanimously.
```
