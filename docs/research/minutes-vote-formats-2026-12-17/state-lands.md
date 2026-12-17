# state-lands: California State Lands Commission
## Sample
The export's minutes link for the 2026-08-25 meeting is `https://www.slc.ca.gov/meeting/10-21-26-voting-record/` ("Item III on the October 21, 2026 agenda", which confirms the August 25 minutes). That page is the October 21 meeting's own page: the order of business and agenda, and above the agenda a "Voting Record" section for October 21 itself. It is also the October 21 meeting's stored agenda document. It does not contain the August 25 minutes; the Commission does not post minutes (registry: "Minutes are not posted separately"). August 25's own voting record is on its own page, `/meeting/08-25-26-voting-record/`.
Read: the stored October 21 HTML, plus the "Voting Record" section of every meeting in the Commission's meeting RSS feed (`/category/meeting/feed/`, the pipeline's discovery source; its `content:encoded` carries each page's full HTML): 2026-10-21, 08-25, 07-28, 06-23, 04-07, 03-16 (emergency), 02-09, 2025-12-16, 2025-11-07 (special). The 2025-10-14 page has no voting record section. 9 voting records, all HTML text; no PDF.

## Roll call
"Commissioners Present", one line per seat: full name and office, with alternates named and whom they sit for: `Michele Perrault, Chief Deputy Director and Alternate for Director of the Department of Finance Joe Stephenshaw`. Absent seats are written as the seat ("Department of Finance – no representative present", "No representative present for the Department of Finance"). Partial attendance is in parentheses: `Malia M. Cohen, State Controller (Harpreet Nakhwal, Attorney, was present for Consent Calendar, Regular Calendar, and Public Comment.)`; February 9 and December 16, 2025 list which items a principal and which items an alternate sat for ("Kristina Kunkel … sat for Public Comment, Minutes, Consent Calendar, Regular Item 71, and Closed Session"). No absent list for people.

## Motions and votes
One sentence per action with a count and every member's vote in parentheses, surnames, en dash: `Item 59 – Staff presentation was made. The item was approved as presented by a vote of 2-1 (Kounalakis–Yes; Perrault–Yes; Cohen–No).` Mover and seconder are not recorded (one exception: March 16 "Upon motion by Kounalakis, seconded by Cohen"). Values seen: Yes, No, Abstained, Not present / not present (with the seat name "Finance–Not present" or "Department of Finance–Not Present" in place of a person). The count excludes abstentions and absences ("2-0 (Cohen–Yes; Larson–Yes; Perrault–Abstained)").
Counts across the 9 records: 40 tallies with names: 29 "3-0", 10 "2-0" (5 with one Abstained, 5 with one seat not present), 1 "2-1" (the only No). 20 items "informational, no vote required"; several "was pulled from the agenda". No failed motion. Wording drifts ("approved as presented a vote of", "by a 2-0 vote", "Vote 2-0", "approved as amended by a vote of 3-0").
Consent: one sentence with item ranges and exceptions stated separately: "Consent Item 42 was pulled from the Consent Calendar." / "Consent Items 27 and 28 were moved from the Consent Calendar to the Regular Calendar." / "Consent Items 01-26, 29-41, and 43-57 were approved as presented by a vote of 3-0 (…)". Moved items then get their own vote in the regular calendar; a group can share one sentence ("Items 64-93 – …").
Minutes approval: "The Minutes of the August 25, 2026 meeting were approved by a vote of 3-0 (…)": this is how the earlier meeting's minutes are confirmed; the minutes text itself is never published.

## Item numbering
Numbers are the agenda's consent and regular calendar numbers (01-57, 58-64 on October 21) and "Item I(a)" for an added emergency item; regular items are listed "in order heard", not numeric order. Titles are not repeated in the voting record (number only), so the planned "number and title must agree" check has only the number to go on; the item's existence and calendar (consent vs regular) are the second signal.

## Consistency
One template across all nine records; minor wording drift and clerical slips. One real inconsistency: the July 28 record lists Cohen and Kounalakis present and Finance absent, but its minutes sentence reads "approved by a vote of 3-0 (Cohen–Yes; Larson–Yes; Perrault–Yes)", copied from the June 23 record (Larson and Perrault were not present on July 28). Validation (every name in attendance) would reject it, correctly.

## Same format as
Nothing else in the survey; not `slt-action-minutes`.

## Verdict
NEW SIMPLE FORMAT: `slc-voting-record`. This is the easiest source in the set: each meeting's own page (already the stored agenda document for that meeting, and present in the discovery feed) carries a short, structured voting record with every member's vote named, published soon after the meeting, so no extra download and no draft/approved distinction. Two pipeline changes: read the voting record from the meeting's own page rather than from the `minutes_url`, which points at the next meeting's page (the current link misattributes October 21's record to August 25); and treat the record as the source of votes for its own meeting. The parser needs: Commissioners Present lines (person, office, "Alternate for <principal>", seat-absent phrasing, per-item sitting notes), sentences `Item N[ – …]. … by a vote of A-B (<Name>–<Vote>; …)`, consent range lists with pulled/moved exceptions, "Items X-Y" groups, and seat names ("Finance") as an absent marker. Exceptions: per-item alternate substitution (February 9, December 16) where who sat depends on the item; the July 28 copy error; titles absent for matching. Since the Commission is statewide and only Tahoe items are summarized, most votes will attach to items the site does not show; storing all is cheap.

## Fixture excerpts
2026-10-21, voting record on `https://www.slc.ca.gov/meeting/10-21-26-voting-record/` (stored HTML rendered to text; no PDF pages), attendance and consent:
```
Voting Record
Commissioners Present
Malia M. Cohen, State Controller
Eleni Kounalakis, Lieutenant Governor
Michele Perrault, Chief Deputy Director and Alternate for Director of the Department of Finance Joe Stephenshaw
Vote
```
```
Consent Calendar
Consent Item 42 was pulled from the Consent Calendar.
Consent Items 27 and 28 were moved from the Consent Calendar to the Regular Calendar.
Consent Items 01-26, 29-41, and 43-57 were approved as presented by a vote of 3-0 (Kounalakis–Yes; Perrault–Yes; Cohen–Yes).
```
2026-10-21, same page (split vote, items in order heard):
```
Regular Calendar
(Items appear in order heard.)
Item 58 – Staff presentation was made. The item was approved as presented by a vote of 3-0 (Perrault–Yes; Kounalakis–Yes; Cohen–Yes).
Item 59 – Staff presentation was made. The item was approved as presented by a vote of 2-1 (Kounalakis–Yes; Perrault–Yes; Cohen–No).
Item 60 – Staff presentation was made. The item was approved as presented by a vote of 3-0 (Kounalakis–Yes; Perrault–Yes; Cohen–Yes).
Item 27 – Staff presentation was made. The item was approved as presented by a vote of 3-0 (Kounalakis–Yes; Perrault–Yes; Cohen–Yes).
```
2026-02-09, voting record on `/meeting/02-09-2026-voting-record/` (from the meeting feed; hardest: alternate sitting for some items, abstention not counted):
```
Commissioners Present
Malia M. Cohen, State Controller, was present for Item 73 and adjournment of meeting (participated virtually). Kristina Kunkel, Deputy State Controller, Environmental Policy and Alternate for Controller Malia Cohen, sat for Public Comment, Minutes, Consent Calendar, Regular Item 71, and Closed Session (participated virtually).
Karl Larson, Policy Director and Alternate for Lt. Governor Eleni Kounalakis
Michele Perrault, Chief Deputy Director and Alternate for Director of the Department of Finance Joe Stephenshaw
Vote
Confirmation of Minutes
The Minutes of the December 16, 2026 meeting were approved by a vote of 2-0 (Kunkel–Yes; Larson–Abstained; Perrault–Yes).
```
2026-07-28, voting record on `/meeting/july-28-2026-voting-record/` (seat absent; and the copied minutes vote naming members not present):
```
Commissioners Present
Malia M. Cohen, State Controller (Harpreet Nakhwal, Attorney, was present for Consent Calendar, Regular Calendar, and Public Comment.)
Eleni Kounalakis, Lieutenant Governor
Department of Finance – no representative present
Confirmation of the Minutes
The Minutes of the April 7, 2026 meeting were approved by a vote of 3-0 (Cohen–Yes; Larson–Yes; Perrault–Yes).
Consent Calendar
Consent Items 01 and 02 were approved as presented by a vote of 2-0 (Cohen–Yes; Kounalakis–Yes; Finance–Not present).
```
