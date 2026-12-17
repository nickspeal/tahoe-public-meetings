# ltva: Lake Tahoe Visitors Authority Board of Directors
## Sample
Three draft minutes, each in the next month's agenda packet starting at PDF page 3, read from the pipeline's `pdftotext -layout` extract (pages 3-27):
- 2026-09-10 (October 8 packet): minutes run past page 27; the extract ends inside item 15 with no adjournment, so items 15 onward were not seen.
- 2026-10-08 (November 12 packet): pages 3-27, ends "20. Adjournment" on page 27.
- 2026-11-12 (December 10 packet): minutes run past page 27; the extract ends at "15. Updates by Staff".
The minutes are long because discussion is recorded near-verbatim as speaker dialogue ("Nastasia: …", "Carta: …"); a 25-page window is not always enough to reach the adjournment.

## Roll call
Item "2. Roll Call" (November: "2. Silent Roll Call") with `Board Members Present: <full names>` and `Board Members Absent: <full names>` (or "None"); October 8 printed no Absent line. Full first-and-last names. Staff and guests are listed under item 3. No alternates. Arrivals are printed as narrative ("Board Member Trent Poole from Heavenly Mountain Resort joined the meeting via Zoom.", October 8, after item 6), but the roll call can already list a late member as present (October 8 lists seven present while the first two votes total five). A member appointed during the meeting (Trent Poole, item 7 on September 10) votes from then on with no roll-call change.

## Motions and votes
Each motion: a sentence "A motion was made to approve …", then an indented block of labelled lines with surnames:
`Moved: Cewinski` / `Seconded: Osborne` / optional `Abstained: Carta, Cewinski (not present at the meeting)` / `Approved: 4:0` (or `2:0:2`, yes:no:abstain). Per-member yes/no votes are never named; only mover, seconder and abstainers are. Speakers also use "K. Hall" when two members share a surname.
Counts: September 10 (pages seen), 9 motions; October 8, 4; November 12, 11. 24 motions in 3 documents: 20 "N:0", 4 "N:0:N" with named abstainers. No "Opposed"/no votes, no failed motion, no recusal. October 8 item 7 records "No motion was made …" (deferred).
Counts versus attendance: November 12 (7 present, all 7:0 or 6:0:1) derives cleanly. September 10: roll call 4 present, items 5-7 are 4:0 / 2:0:2, then 5:0 after Poole's appointment in item 7. October 8: 7 listed present but items 5-6 total 5 (5:0, 3:0:2), Poole's arrival is noted after item 6, and a second late arrival (presumably Rice) is never noted; from item 9 the count is 7:0.
Consent: no consent calendar; minutes, agenda, and financial statements are separate motions.

## Item numbering
Numbered 1-20 in agenda order, with lettered sub-items in places (November 12, 6a "LTVA Board Chair", 6b Treasurer, each with its own motion; item 10 Events Update holds several funding motions). Items are titled with the agenda's prefixes ("Possible Action:", "Review and Discuss:", "Update:"). Renumbering occurs: on September 10 the board moved agenda item 17 to 13, and the minutes print it as "13. Possible Action: LTVA Historical Performance", shifting the numbers after it relative to the agenda.

## Consistency
Same template and clerk in all three (header "Board of Directors Meeting Minutes", footer "VisitLakeTahoe.com … Page N of M"). Indentation of the vote block varies; a block can break across a page (October 8, "Moved: Cewinski" on page 13, "Seconded/Approved" on page 14 after the footer).

## Same format as
Same staff and template as `tdva` (TDVA is administered by LTVA staff): both use `Moved:/Seconded:/Abstained:/Approved: N:N`. TDVA adds the variant labels `Motion:/Second:` and prints the abstain count differently (2:0 plus a name, versus LTVA's 2:0:2). One parser can read both. Not `slt-action-minutes`.

## Verdict
NEW SIMPLE FORMAT: `moved-seconded-tally` (shared with TDVA). The vote block is regular and easy to parse, but it gives counts, not names, so votes become per-member only by derivation from attendance, and only when the count equals the members present. Parser needs: roll call Present/Absent lines (wrapping across lines), numbered items with sub-letters, the labelled block (also split across a page footer), `N:N` and `N:N:N` tallies, abstainer names with parenthetical reasons. Exceptions: meetings with unnoted or narratively noted arrivals (October 8 items 5-6), mid-meeting appointments (September 10), agenda reordering (item numbers differ from the agenda after a move), and minutes longer than the 25-page window. Expect a large share of motions stored as count-only outcomes without per-member votes.

## Fixture excerpts
2026-09-10 draft, October 8 packet, PDF page 3 (roll call):
```
2.     Roll Call
       Board Members Present: Nick Carta, Jennifer Cewinski, Karie Hall, and Corinna Osborne
       Board Members Absent: Cody Bass and Wesley Rice
```
2026-09-10 draft, October 8 packet, PDF page 5 (motion with abstentions):
```
6.   Approval of Minutes: June 11, 2026

     A motion was made to approve the June 11, 2026, minutes as presented.

            Moved:         Osborne
            Seconded:      K. Hall
            Abstained:     Carta, Cewinski (not present at the meeting)
            Approved:      2:0:2
```
2026-10-08 draft, November 12 packet, PDF pages 3-4 (hardest: seven listed present, five voting, late arrival noted afterwards):
```
       Board Members Present: Corinna Osborne, Cody Bass, Nick Carta, Jennifer Cewinski, Trent
       Poole, Wesley Rice, and Jason Sides
```
```
5.     Approval of Agenda
       A motion was made to approve the agenda as presented.

              Moved:         Cewinski
              Seconded:      Carta
              Approved:      5:0
```
```
6.   Approval of Minutes: September 10, 2026
     A motion was made to approve the September 10, 2026, minutes as presented.

            Moved:         Cewinski
            Seconded:      Carta
            Abstained:     Bass, Sides (not present at the meeting)
            Approved:      3:0:2

     Board Member Trent Poole from Heavenly Mountain Resort joined the meeting via Zoom.
```
