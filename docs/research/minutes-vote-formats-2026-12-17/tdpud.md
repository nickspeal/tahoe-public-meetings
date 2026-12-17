# tdpud: Truckee Donner Public Utility District (Board of Directors)
## Sample
8 minutes documents, all draft minutes printed in the next regular meeting's agenda packet (CivicClerk, `tdpud.api.civicclerk.com`), all with a text layer:
- From the given export links: October 7 (regular, packet of November 4, PDF pages 220 to 224), October 14 (special, same packet, pages 225 to 226), November 4 (regular, packet of December 2, pages 17 to 20). The extracted 25-page windows run past the minutes into the next packet item; the minutes end at "ADJOURNMENT / Meeting adjourned at …".
- Added to widen the sample (the first three hold no split vote or absence): the packets of October 7 (fileId 1405: September 2 regular, pages 46 to 53, and September 8 special, page 54), September 2 (fileId 1398: August 5 regular, pages 54 to 59), and August 5 (fileId 1394: July 1 regular, pages 41 to 46, and July 23 special, page 47), found through `Events` on the CivicClerk API. PDFs were deleted after extraction.
Nothing was unreadable.

## Roll call
Item "2. Roll Call", then a labelled line with full names and titles: "Directors Present: Jeff Bender, Steve Randall, Christa Finn, Vice President Courtney Murrell, Board President Tony Laliotis". Absences are a separate "Absent:" line placed after the staff list and "Other: … General Counsel": "Absent: Director Jeff Bender, Vice President Courtney Murrell" (September 2 and 8), "Absent: Board President Tony Laliotis" (July 1). The vote lines use surnames only, so the roll call's full names must be reduced to surnames ("Board President" is not in the shared `TITLES` list; "President" is). No late arrivals, alternates, or remote attendance in the sample. One departure: "Director Bender recused himself for financial interest from items 14 and 15 and departed the meeting at 7:05 p.m." (July 1).

## Motions and votes
31 motions in 8 documents (Jul 1: 5, Jul 23 special: 0, Aug 5: 7, Sep 2: 10, Sep 8 special: 0, Oct 7: 5, Oct 14 special: 0, Nov 4: 4). Every motion has the same block, indented (schematic, not a quotation):
```
ACTION:    Motion made by Director <mover> to <action>, seconded by Director <seconder>.
AYES:      <surnames>
NAYS:      none
ABSTAIN:   none
ABSENT:    <surnames> | none
Motion passed.
```
The ACTION sentence wraps over up to 12 lines and the seconder is at its end ("…, seconded by Director Murrell."). All 31 passed; no NAYS or ABSTAIN names in the sample; 15 motions list ABSENT names (all 10 on September 2 and all 5 on July 1). The AYES list may end "and Murrell" (July 1) or have no "and" (other meetings).
- Recusal (July 1, items 14 and 15): the recusal is a narrative note before item 14; the two motions then list "AYES: Randall, Finn, and Murrell" and "ABSENT: Laliotis", and Bender appears in no vote line. A parser must take the note ("recused himself … from items 14 and 15") to record Bender as recused on those items; otherwise yes + absent (3 + 1) do not cover the 4 members present.
- Consent calendar: the items (9 to 12 on October 7) are printed first with their agenda text; then the motion names the items it covers ("to approve Consent Calendar items 9, 10, and 11 as presented"); a pulled item is noted ("Director Randall requested to pull item 12.") and gets its own ACTION block under the consent heading. On November 4 the motion reads "to approve the Consent Calendar as presented".
- A vote reported in narrative: October 7, under item 6 (Director Update), the President reports a closed-session decision from the September 8 meeting: "all three Board members present, Directors Finn, Randall, and Laliotis voted to approve a motion to approve a settlement agreement …". This is not a motion of October 7 and must not be stored against item 6; the September 8 minutes say "There was no reportable action taken in Closed Session."
- Typos: "seconded by Director Murrel" (October 7, item 13), one letter from Murrell (the existing one-letter tolerance covers it).

## Item numbering
Minutes print the agenda's numbers and titles ("12. Consideration of a Recruiting Services Contract …", followed by the agenda's recommended action indented) under the agenda's section headings (CONSENT CALENDAR, ACTION ITEMS, WORKSHOP, CLOSED SESSION, ADJOURNMENT). Out-of-order items keep their numbers: on October 7, "Item 14 was heard after Closed Session." and "14. Consideration of Adoption of Resolution No. 2026-17 …" is printed after item 17. The `slt-action-minutes` rule that headings follow agenda order would reject that heading; this format must allow a later reprint of an earlier number when a note says it was moved.

## Consistency
Identical template across all 8 documents (one District Clerk). A running header on each page ("TRUCKEE DONNER PUBLIC UTILITY DISTRICT / REGULAR BOARD MEETING MINUTES / … / 6:00 PM, WEDNESDAY, OCTOBER 7, 2026") and footer (page number, then "Page 220 of 276" from the packet) must be dropped. Column spacing after the labels varies ("ACTION:    " vs "ACTION:       "), and "ABSTAIN: none" has a single space.

## Same format as
Not `slt-action-minutes` (no "Roll Call" sentences, no `Moved/Seconded:` line), although the vote labels (`AYES`, `NAYS`, `ABSTAIN`, `ABSENT`) are in the shared `VOTE_LABELS`. Same family as truckee, ttsa, and tfhd: a mover/seconder sentence followed by one labelled name list per line. Closest is tfhd ("ACTION: Motion made by Director … seconded by Director …" then "AYES: …", "NAYS: …"); the `ACTION: Motion made by` opening is identical. One parser could read tdpud and tfhd's list-style motions with the same rules.

Outside this set, north-tahoe-fire (proposed `ntfire-ayes-noes`) has the same labelled lines and would fit the same format.

## Verdict
NEW SIMPLE FORMAT: `ayes-noes-lists` (shared with truckee, ttsa, tfhd). Draft minutes are already in stored packet text, which the votes step reads with no download. The block is fully regular in 31 of 31 motions. The parser needs: the "Directors Present:"/"Absent:" labelled roll call with full names and "Board President"/"Vice President" titles, reduced to surnames; the wrapped `ACTION: Motion made by … seconded by Director X.` sentence; `AYES/NAYS/ABSTAIN/ABSENT` lines; "Motion passed."; consent motions that name their items and pulled items with their own ACTION; recusal notes that name items; and an item reprinted out of order after "Item 14 was heard after Closed Session." Exceptions to expect: the narrative closed-session vote under a non-action item (should be logged, not stored), and any recusal whose note does not name the items.

## Fixture excerpts
Roll call with the absence printed after the staff list, July 1, 2026 regular meeting (draft, packet of August 5, fileId 1394), PDF page 41:
```
2. Roll Call
Directors Present: Jeff Bender, Steve Randall, Christa Finn, Vice President Courtney
Murrell

Staff in attendance: Brian Wright, General Manager; Mike Salmon, Chief Financial
Officer; Mike Swanson, Director of Electric Operations and Engineering; Chad Reed,
Water Utility Director; Steven Poncelet, Public Information & Strategic Affairs Director;
Xander Thomassian, Network & Systems Administrator; Martina Rochefort, District
Clerk/Executive Assistant

Absent: Board President Tony Laliotis
```

Consent motion naming its items, then the pulled item, October 7, 2026 regular meeting (draft, packet of November 4), PDF page 222:
```
Director Randall requested to pull item 12. No public comment was received.

      ACTION:    Motion made by Director Bender to approve Consent
                 Calendar items 9, 10, and 11 as presented, seconded by
                 Director Murrell.
      AYES:      Bender, Randall, Finn, Murrell, Laliotis
      NAYS:      none
      ABSTAIN: none
      ABSENT:    none
      Motion passed.
```

Recusal note before item 14, July 1, 2026, PDF page 43:
```
                 seconded by Director Randall.
      AYES:      Bender, Randall, Finn, and Murrell
      NAYS:      none
      ABSTAIN: none
      ABSENT:    Laliotis
      Motion passed.
Director Bender recused himself for financial interest from items 14 and 15 and
departed the meeting at 7:05 p.m.
```

The recused member then appears in no vote line, July 1, 2026, PDF page 44 (item 14):
```
      ACTION:    Motion made by Director Randall to determine the waiver of
                 current Penalty and Interest for APN# 019- 770-002-000
                 agreement complies with the requirements of Government
                 Code section 53340(f); and authorize the General Manager to
                 execute the Agreement regarding APN# 019-770-002-000,
                 accepting full payment for all installment special tax
                 amounts past due, in exchange for waiving current Penalty
                 and Interest amounts as presented, seconded by Director
                 Finn.
      AYES:      Randall, Finn, and Murrell
      NAYS:      none
      ABSTAIN: none
      ABSENT:    Laliotis
      Motion passed.
```
