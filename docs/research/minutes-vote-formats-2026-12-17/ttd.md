# ttd: Tahoe Transportation District

## Sample
5 minutes documents read, all draft, all inside the next meeting's agenda packet (text-layer PDFs on tahoetransportation.org, pdftotext -layout), each 9 to 11 minutes pages plus attached written public comments:
- 2026-08-05: September 16 packet, PDF pages 5 to 15 (the link is `#page=1`; pages 1 to 4 are the Sept 16 agenda).
- 2026-09-16: October 7 packet, PDF pages 5 to 13.
- 2026-10-07: November 4 packet, PDF pages 5 to 11.
- 2026-11-04: December 2 packet, PDF pages 5 to 11.
- 2026-12-02: December 17 special-meeting packet, PDF pages 3 to 9.
All minutes ended well inside the 24 extracted pages; nothing needed re-downloading. Each minutes page carries a running footer ("Tahoe Transportation District Board Meeting Minutes – <date>  Page N") plus the packet footer ("Tahoe Transportation District Board ~ Page N ~ / Meeting Packet - <date>"); the Aug 5 minutes' first page footer misprints "April 1, 2026".

## Roll call
A block at the top before item I, one member per line, full name + seat:
```
TTD Board Members in Attendance:
      Andy Chapman, TNT-TMA, Chair
      ...
TTD Board Members Absent:
      Brian Bigley, Member at Large, Vice-Chair
```
- Names: full names with seat/affiliation (and "Chair", "Vice-Chair"); motions use "Ms./Mr. Surname".
- Remote: `(attended remotely)` suffix (Oct 7: 6 members; Nov 4: 4; Dec 2: 3).
- Alternate: `Stefan Watkins (Hvly), (sitting in for Brian Bigley)` (Aug 5), while Bigley is also listed under Absent.
- The heading varies: `TTD Board Members Absent:`, `TTD Board Member(s) Absent:`; Dec 2 has no Absent block at all.
- Arrivals and departures are separate lines in the body at the point they happened: `Mr. Bigley arrived at 3:01 p.m.`, `Mr. Robbins arrived at 3:08 p.m.`, `Ms. Regan exited at 4:09.`, `Ms. Hales exited at 4:15 p.m.` / `Ms. Hales returned at 4:18 p.m.` (Aug 5 has 10 exit/return lines). Members who arrived late are still in "in Attendance" with no mark.
- The list includes NDOT and Caltrans representatives (Kevin Verre, Guinevere Hobdy, Alex Fong, David Smith); whether they vote on TTD items (I believe they are ex officio non-voting on the TTD board) is not stated in the minutes, so "unanimous" cannot be turned into per-member votes without a configured voting roster.
- The item I.A text says only "Roll call was taken and it was determined a quorum was in attendance".

## Motions and votes
One or two sentences, inside the item's paragraph:
- `Motion/Second by Ms. Laine/Ms. Hill to approve the minutes, once corrected. The motion passed unanimously.` (also `Motion/second by`, and without the "to ..." clause: `Motion/Second by Ms. Regan/Mr. Bigley. The motion passed unanimously.`)
- `Ms. Bagwell moved to approve consent items VIII.A, B, C, D,F and G. Ms. Hill seconded the motion. The motion passed unanimously.`
Mover and seconder always named. Votes are never named individually and never counted.
Counts over 5 documents: 22 motions; 20 "The motion passed unanimously."; 2 "The motion passed with Ms. Regan abstaining." / "... with Mr. Bensing abstaining." (the abstention is the only named vote). No failed motions, no "no" votes, no recusals, no counts. 10 of 22 are approval of agenda/minutes; 4 consent motions; 8 business-item motions (5 on Nov 4, including a motion to reconsider).
- Consent: the motion lists the consent items it covers ("consent items VIII.A, B, C, D,F and G", "consent items IV.A. through IV.E. as amended", "agenda items V.A. and V.B.", "the consent items"); a pulled item gets its own motion (Aug 5 VIII.E, voted separately so a member could abstain; Nov 4 V.C pulled). The consent motion may come before or after the pulled-item note.
- Items with no motion end with `Action Requested: Informational Only`; an action item can end with no motion and a direction (Oct 7 V.A: "Staff is directed to form a stakeholder group ...").

## Item numbering
Roman sections with lettered items (I.A, VIII.E, VI.C), printed as `IV.   TAHOE TRANSPORTATION ...` and `A. <title>`, and referenced in motions ("item VIII.H.", "Agenda Item VI.C."). Minutes headings differ from the agenda's in both numbers and titles:
- Sept 16: agenda I to X; minutes jump from VII to XIII and XIV (Public Interest Comments, Adjournment), and print "IV. TTC BUSINESS ITEMS" where the agenda says "IV. TTC CONSENT ITEMS"; "I. ... CALL TO ORDER AND ROLL" where the agenda says "CALL TO ORDER AND GENERAL MATTERS".
- Committee reports appear as sections III and IV in regular meetings, shifting later numbers; these follow each meeting's own agenda (Aug 5 minutes run to XIV, Nov 4 to XI).
Item letters within consent and business sections look aligned to the agenda (motions cite them), but section numbers cannot be trusted alone; matching needs letter + title.

## Consistency
One clerk, one template across all 5 (header block, member list, Roman sections, "Motion/Second by X/Y" or "X moved ... Y seconded the motion.", "The motion passed unanimously."). Minor variation in capitalisation and in which of the two motion sentence styles is used. Discussion is narrative summary, much shorter than TRPA's.

## Same format as
Identical template to `ttd-rtcpc` (same clerk; same member-list block, "Motion/second by", "passed unanimously"). Not `slt-action-minutes`, not the TRPA formats. One parser reads both TTD bodies.

## Verdict
NEW SIMPLE FORMAT: `ttd-motion-second` (shared with ttd-rtcpc). The text is regular enough for a deterministic parser: the member list block (full name, seat, "(attended remotely)", "(sitting in for X)"), the two motion sentence shapes with mover/seconder, the result sentence "passed unanimously" or "passed with <member> abstaining", and inline "arrived at"/"exited at"/"returned at" lines that can be placed before or after each motion by position. Because no vote is named, every per-member vote would be derived from "unanimous"; that needs (a) mapping "Ms. Laine" to "Brooke Laine", (b) a voting roster that excludes ex officio members (NDOT, Caltrans) or treats them explicitly, (c) the arrivals/departures placed in order (Oct 7: Bigley arrived 3:01 after the agenda vote; Robbins arrived after the consent vote; Aug 5 had many exits before the business items). Exceptions: the Aug 5 alternate who sits for a member also listed absent; Dec 2 with no Absent block; section-number mismatches with the agenda (match on item letter + title); motions without the "to ..." clause (the action is the item title).

## Fixture excerpts
Roll call with alternate and remote marker (2026-08-05 draft minutes, September 16 packet, PDF page 5):
```
  TTD Board Members in Attendance:
        Andy Chapman, TNT-TMA, Chair
        Lori Bagwell, Carson City
        Scott Bensing, Nevada Governor Appointee
        Cindy Gustafson, Placer County
        Sharla Hales, Douglas County
        Alexis Hill, Washoe County
        Brooke Laine, El Dorado County
        Chris Proctor, SS-TMA
        Julie Regan, Tahoe Regional Planning Agency Appointee
        Scott Robbins, City of South Lake Tahoe
        Stefan Watkins (Hvly), (sitting in for Brian Bigley)
        Guinevere Hobdy, NDOT
        Alex Fong, Caltrans (attended remotely)

  TTD Board Members Absent:
        Brian Bigley, Member at Large, Vice-Chair
        Nick Speal, California Governor Appointee
```
Ordinary motions with an arrival between them and an abstention (2026-10-07 draft minutes, November 4 packet, PDF page 5):
```
                 B. Approval of TTD Agenda of October 7, 2026
                    Motion/second by Ms. Bagwell/Ms. Laine to approve the TTD agenda for
                    today’s meeting. The motion passed unanimously.

                      Mr. Bigley arrived at 3:01 p.m.

                 C. Approval of TTD Meeting Minutes for September 16, 2026
                    Mr. Marino advised of an error that was identified in the first paragraph on
                    page nine of the hard copy of the Board packet, page 13 online that mentions
                    Ms. Regan. He further advised that the error would be corrected.
                    Motion/Second by Ms. Laine/Mr. Bigley to approve the minutes as amended.
                    The motion passed with Ms. Regan abstaining.
```
Consent with a pulled item voted separately for an abstention (2026-08-05 draft minutes, September 16 packet, PDF page 9):
```
                    Ms. Bagwell moved to approve consent items VIII.A, B, C, D,F and G. Ms. Hill
                    seconded the motion. The motion passed unanimously.

                    Mr. Chapman asked for public comments after consent items VIII.A, B,C,D,F,
                    and G had been motioned, seconded.

                    Mr. Bensing abstained from voting on item VIII.E. to avoid any potential
                    conflict of interest as a property owner within proximity to the project site.

                    Ms. Bagwell motioned for the approval of consent item VIII.E. Ms. Gustafson
                    seconded the motion. The motion passed with Mr. Bensing abstaining.
```
