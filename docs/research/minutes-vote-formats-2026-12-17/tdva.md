# tdva: Tahoe Douglas Visitors Authority Board of Directors
## Sample
Two draft minutes, read from the pipeline's `pdftotext -layout` extract of the following agenda packet:
- 2026-09-21 special meeting (October 14 packet, PDF pages 11-12, ends "9. Adjournment" on page 12; pages 13-19 are other packet material).
- 2026-10-14 regular meeting (November 11 packet, PDF pages 3-17, ends "18. Adjournment" on page 17; page 18 onward is a Tourism Improvement District agenda and other material).
Only two meetings had minutes in the export.

## Roll call
Item "2. Roll Call": `Board members present: John McLaughlin, Arik Knowles, and Jason Sides` / `Board members absent: Wesley Rice`. Full names. Staff and guests under item 3. No alternates, no arrivals or departures in the sample. The September 21 meeting was Zoom only (stated in the header sentence), the October 14 meeting hybrid.

## Motions and votes
Same block as LTVA: "A motion was made to approve …" then labelled lines with surnames and a count. Two label sets occur: `Motion:` / `Second:` (both agenda approvals, item 5) and `Moved:` / `Seconded:` (the other five). Abstentions are named (`Abstained: Sides`) but the tally omits them (`Approved: 2:0`), unlike LTVA's `2:0:2`. On September 21 a prose sentence repeats the vote with first names ("A motion was made by Arik and seconded by John … Jason abstained from the vote. The motion passed with John and Arik voting in favor.").
Counts: September 21, 2 motions; October 14, 5 motions (agenda, two sets of minutes, July financials, item 11 transfer). 7 motions: 6 "3:0", 1 "2:0" with one abstention. No no votes, failures, or recusals. Every count equals the members present (3), so derived votes would validate for all 7.

## Item numbering
Numbered 1-9 (special) and 1-18 (regular) in agenda order, titles with the agenda's prefixes ("Possible Action:", "Review and Discuss:", "Update:"). No sub-items or renumbering seen. Not compared item by item against the stored agendas.

## Consistency
Identical template in both (header "TAHOE DOUGLAS VISITORS AUTHORITY / BOARD OF DIRECTORS MEETING MINUTES", "Page N of M" footer); only the Motion/Moved label varies.

## Same format as
`ltva` (same staff and template). One parser `moved-seconded-tally` reads both if it accepts `Motion:|Moved:` and `Second:|Seconded:`, and both `N:N` (abstentions named but not counted) and `N:N:N` tallies. Not `slt-action-minutes`.

## Verdict
NEW SIMPLE FORMAT: `moved-seconded-tally` (shared with LTVA). Small, three-member board; counts always equal attendance in the sample, so all 7 motions would yield derived per-member votes with abstainers named. Exceptions to expect: the abstain-count convention differs from LTVA (the check "count equals members present" must add named abstainers when the tally has two numbers), and any meeting where a member arrives late. Low volume (about monthly).

## Fixture excerpts
2026-10-14 draft, November 11 packet, PDF page 3 (roll call and the `Motion:/Second:` variant):
```
2. Roll Call
   Board members present: John McLaughlin, Arik Knowles, and Jason Sides
   Board members absent: Wesley Rice
```
```
5. Approval of the Agenda

   A motion was made to approve the agenda as presented.

          Motion:       Sides
          Second:       Knowles
          Approved:     3:0
```
2026-10-14 draft, November 11 packet, PDF page 13 (ordinary motion):
```
A motion was made to approve the Item Request to Transfer $128,575 to Cover Operating Deficit as
presented.

       Moved:          Knowles
       Seconded:       Sides
       Approved:       3:0
```
2026-09-21 draft, October 14 packet, PDF page 12 (abstention named, not counted):
```
   A motion was made by Arik and seconded by John to appoint Jason as the TDVA representative to the
   LTVA Board of Directors. Jason abstained from the vote. The motion passed with John and Arik voting in
   favor.

          Moved:         Knowles
          Seconded:      McLaughlin
          Abstained:     Sides
          Approved:      2:0
```
