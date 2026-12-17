# truckee-fire: Truckee Fire Protection District (Board of Directors)
## Sample
6 approved minutes documents, all with a text layer, each a separate PDF linked from the district's board meeting archive (Squarespace `/s/…` links that redirect to static1.squarespace.com): from the export links, September 15 (9 pages) and October 20 (11 pages of minutes plus 3 pages of an attached schematic design drawing that extract as a few broken words); added to widen the sample from the same archive page, March 17, June 16, July 21, and August 18, 2026. Approved minutes are posted as item "1A"/"2A"/"3A" of the following month's meeting. No drafts were sampled. PDFs were deleted after extraction. Nothing was unreadable.

## Roll call
Labelled lines of surnames after the call to order: "Directors Present: Herrick, Hernandez, Prado, and Wilford." and "Directors Absent: Botto." ("Directors Absent: None." when all attended). The presiding officer is named in the call to order ("Chair Herrick called the meeting to order", "Acting Chair Prado" when the chair was absent). "Employees Present:" (staff) and "Others Present:" follow; "Others Present" lists legal counsel and members of the public by name, so it must never be read as members. No late arrivals, departures, alternates, or remote attendance in the sample.

## Motions and votes
31 motions in 6 documents, plus 6 adjournment motions (one per meeting, "Director Prado made a motion to adjourn the meeting. Director Botto seconded the motion." followed by "Acting Chair Prado adjourned the meeting." with no vote or result). Per meeting: Mar 17: 3, Jun 16: 15, Jul 21: 3, Aug 18: 1, Sep 15: 5, Oct 20: 4.
- Mover and seconder in two sentences: "Director Hernandez made a motion to adopt Resolution 18-2026; …. Director Botto seconded the motion." (or "moved to accept the Consent Calendar as presented"; the seconder sentence is sometimes just "Director Wilford seconded.").
- Named roll-call votes, 19 motions (resolutions and most action items): "Roll call vote: Director Botto – yes, Director Hernandez – yes, and Director Prado – yes." on one wrapped line, entries separated by commas or, in March and June, sometimes by a period ("Director Herrick – yes. Director Prado – yes"). Only "yes" occurs in the sample.
- Count only, 12 motions (the consent calendar at every meeting, 4 items on June 16, 2 on July 21): "Motion passed unanimously 3/0" with no names.
- Every motion, named or not, ends "Motion passed unanimously 4/0" (a slash count, with or without a period). The count always equals the members present. No noes, abstentions, recusals, or failed motions in the sample.
- Consent calendar: the motion comes first ("moved to accept the Consent Calendar as presented"), then "For the record the Consent Calendar includes the following:" and the lettered items (A to I). No pulled items or per-item exceptions seen.
- Each item also carries boilerplate ("Chair Herrick asked for Board questions. There were none." and the same for public comment and Board discussion) that holds no vote.

## Item numbering
Sections are printed as "CONSENT CALENDAR – ITEM 8", "NEW BUSINESS – ITEM 12", and sub-items by letter at the end of the title line: "Discussion with Possible Action: TFPD Final Budget for Fiscal Year 2026/2027. – Item A", with attachment lines "Resolution 18-2026; … – Item 1" (attachment numbers, not items). The agenda (`truckee-fire-board`: numbered sections, lettered items) numbers the same item 12.A, so the minutes number must be built from the section number plus the trailing letter. Errors seen: September 15 prints "WRITTEN COMMUNICATIONS-ITEM 11" and "BOARD COMMUNICATIONS-ITEM 12" after "NEW BUSINESS – ITEM 12" (stale numbers: they should follow 12), and October 20's second new-business item has no "– Item B" suffix at all. Items heard out of order are noted ("Acting Chair Prado moved Item 12 E before Item 5.") and printed under their own number ("NEW BUSINESS – ITEM 12 E").

## Consistency
One template and clerk across all six (same headers "Truckee Fire Protection District / Minutes –Board Meeting / <date> / Page N of M", same boilerplate). Minor variation in separators inside the roll-call vote line, and in which items get a named vote versus a count.

## Same format as
Not `slt-action-minutes`. The named votes ("Director X – yes") are one-line per-motion lists like tfhd's November per-member lines ("Director Brown – AYE"), but here several members share one wrapped line. No other agency in this survey uses "Motion passed unanimously 4/0". A separate small format is simpler than stretching `ayes-noes-lists`.

Outside this set, ovpsd (proposed `ovpsd-pipe-roll-call`) prints the same "Name – Vote" pairs on one line ("Cox – Yes | Hover-Smoot – Yes | …", pipes instead of commas); one rule for "Name – vote" pairs with either separator could serve both.

## Verdict
NEW SIMPLE FORMAT: `roll-call-dash-votes`. Votes follow one pattern in all 31 motions: a mover sentence, a seconder sentence, optionally "Roll call vote: Director X – yes, …", and "Motion passed unanimously N/0". A parser needs: the "Directors Present:"/"Directors Absent:" lines, the two-sentence mover/seconder form, the dash vote list with comma or period separators (and "– no", "– abstain" accepted though unseen), and the slash count, which, for the 12 count-only motions, becomes derived yes votes when it equals the members present (it did in all 12). Item headings are "SECTION – ITEM n" plus a trailing "– Item X" letter; matching by section number and letter, with the title as the second signal, will reject the stale-numbered sections (they hold no motions in the sample) and the October 20 item without a letter (it does hold a motion: it would be an exception unless the parser falls back to the title within the section). Adjournment motions carry no vote and can be ignored or stored as actions.

## Fixture excerpts
Roll call, October 20, 2026 (approved), PDF page 1:
```
Chair Herrick called the meeting to order at 5:30 P.M.

Directors Present:    Herrick, Hernandez, Prado, and Wilford.

Directors Absent:     Botto.
```

Ordinary motion with a named roll-call vote, October 20, 2026, PDF page 6:
```
Director Wilford made a motion to approve the staff recommendation as presented in the staff
report. Director Prado seconded the motion.

Roll call vote: Director Herrick – yes, Director Hernandez – yes, Director Prado – yes, and Director
Wilford – yes.

Motion passed unanimously 4/0
```

Consent calendar with a count only, September 15, 2026 (approved), PDF page 3:
```
Director Hernandez moved to accept the Consent Calendar as presented. Director Botto seconded
the motion.

Motion passed unanimously 3/0

For the record the Consent Calendar includes the following:

   A. Approval of the August 18, 2026 Regular Board Meeting Minutes.
   B. Approval of the August 13, 2026 Finance Committee Meeting Minutes.
   C. Approval of the August 27, 2026 Finance Committee Meeting Minutes.
   D. Check Register – August 2026.
   E. Fund Balance – August 2026.
   F. Balance Sheets – August 2026.
   G. LAIF Fund Report - August 2026.
   H. TFPD Organizational Chart.
   I. Training Reports – August 2026.
```

Hardest case: a vote split from its result by a page break, under a heading with no "– Item B" letter, October 20, 2026, PDF pages 6 to 7:
```
Director Herrick made a motion to authorize the Fire Chief to amend Grant No. 09-2026 to increase
funding for the Prosser Dam Road Fire Mitigation Project by $18,402.66. Director Prado seconded
the motion.

Roll call vote: Director Herrick – yes, Director Hernandez – yes, Director Prado – yes, and Director
Wilford – yes.

===== PDF page 7 =====
                                                              Truckee Fire Protection District
                                                                            Minutes –Board Meeting
                                                                                  October 20, 2026
                                                                                       Page 7 of 11


Motion passed unanimously 4/0
```
