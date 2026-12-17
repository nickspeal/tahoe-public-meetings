# ivgid: IVGID — Board

## Sample
5 approved minutes PDFs from the CivicClerk API listing (`ivgid.api.civicclerk.com/v1/Meetings/GetMeetingFileStream(fileId=...)`), all with a text layer: September 9, September 23, October 14, November 10, November 18 (special), 2026. The minutes proper end at "ADJOURNMENT" on PDF page 26, 12, 16, 19, and 7 respectively; the rest of each PDF (up to 57 pages) is appended written public comment ("Public Comment submitted for the Record"), which a parser must stop before. The September 23 approved copy still prints "DRAFT – SUBJECT TO APPROVAL BY THE BOARD OF TRUSTEES" under its title. Every page carries a running header ("IVGID Board of Trustees -N- Meeting Minutes <date>") and a 5-line district footer, which interrupt motion blocks that cross a page break (October 14 consent motion, pages 14–15).

## Roll call
Item `B. ROLL CALL OF TRUSTEES*`, a sentence with full names; titles vary by meeting:
- "Trustees Mick Homan, Michelle Jezycki, Dave Noble, Ray Tulloch, and Board Chair Michaela Tonking were present at roll call." (September 9)
- "Vice Chair Michelle Jezycki, Treasurer Mick Homan, Trustee Dave Noble, Trustee Ray Tulloch and Chair Michaela Tonking were present at roll call." (November 10)
- Absence and late arrival in prose: "Trustee Ray Tulloch was in transit at roll call and joined the meeting at 4:40 (before Item D. Approval of the Agenda). Chair Michaela Tonking was out of town and was not recorded as present." (September 23)
- Remote attendance: "Treasurer Homan and Vice Chair Jezycki were in the Boardroom; Trustee Noble, Trustee Tulloch and Chair Tonking attended remotely." (November 18)
Two meetings add `C. ROLL CALL OF TRUSTEE CANDIDATES*` (candidates, one of whom is sitting Trustee Noble), which must not be read as board attendance. Names: full names in the roll call ("Ray"/"Raymond" Tulloch, "Dave"/"David" Noble both appear), "Trustee <Surname>" in votes. Five trustees.

## Motions and votes
Fully tabulated named roll-call votes, every time. 30 motions in 5 documents (7, 2, 10, 8, 3). Block shape:
```
MOTION: to <action text, may wrap several lines>
Moved By Trustee <X>, Seconded by Trustee <Y>
YEAS: Trustee Chair Tonking, Trustee Jezycki, ...      <count>
NAYS: None | Trustee <Z>                               <count>
ABSTAIN: Trustee <W>                                    <count>     (only when used)
                                                        MOTION PASSED
```
Consent motions use "Action: Approve, Motion by Trustee Noble, Seconded by Trustee Homan." instead of "Moved By". Outcomes: 22 motions 5-0 (or 4-0 at the meeting with four present), 7 split 4-1 with Trustee Tulloch named under NAYS (October 14 G.5; November 10 H.3, H.7, H.8, G.2/H.9; November 18 two motions), 1 with "ABSTAIN: Trustee Tulloch" (September 23, H.1, 3-0-1). No failed motion, no recusal. The chair is listed as "Trustee Chair Tonking" in YEAS. Procedural motions are recorded the same way (open/close public hearing, approve agenda on November 18), so one item may carry two or three motions (October 14 G.2 and G.3: open hearing, close hearing, adopt resolution).

Layout hazard: when YEAS wraps, the counts drift off their lines, e.g. "YEAS: ... Trustee 5" / "Homan, Trustee Tulloch 0" / "NAYS: None" (September 9), or "YEAS: ... Trustee 4" / "Homan 1" / "NAYS: Trustee Tulloch" (November 10). A parser must read the names across lines and treat the right-column numbers as a sequence (yeas, nays, abstain) rather than per line; some blocks print no NAYS count at all.

Consent calendar: one motion naming the items it covers ("Approve Consent Calendar Items H.1.; H.2.; and H.4. as presented"), then each covered item with "Action: Approved". Pulled items are stated in the agenda-approval prose and the consent motion ("Item I.4 was moved to General Business as Item G.6"). No per-item vote exceptions. Items "For Possible Action" sometimes end with no motion: "No motion was made. Chair Tonking summarized the Board's direction ..." (October 14 G.6) or simply no action recorded (November 10 H.1 ACFR "Review and Accept"). Agenda approval is usually prose ("the agenda was approved as amended"), a motion block only on November 18.

## Item numbering
Section letter + number with a dot, as on the agenda: `G.1 (For Possible Action) <agenda title>. (Requesting Staff Member: ...)`. Sections shift by meeting (consent is G, H, or I). Renumbering is frequent and printed explicitly: the heading keeps the original agenda number and a line below gives the new one — "H.3 (For Possible Action) Approve and Authorize a Blanket Purchase ..." / "Item I.1. (Formerly consent item H.3.)" (September 9, a consent item heard under General Business I while its heading still says H.3); November 10 reordered H.1–H.4 and moved consent G.2 to H.9, all with "(Previously H.1.)"/"(Formerly H.2.)" notes. Matching should use the heading number (the agenda number), not the "Item X (Formerly Y)" line.

## Consistency
Identical template across all five (one district clerk); the only variations are the consent "Action: Approve, Motion by" line and wrapping of the YEAS line.

## Same format as
Not `slt-action-minutes`, though conceptually close (named yes/no lists per motion, a separate consent block). The labelled-list style is nearest to `north-tahoe-fire` (Ayes/Noes/Abstain/Absent), but labels, name prefixes ("Trustee"), the right-hand counts, and the "MOTION PASSED" trailer differ; a shared parser would need both label sets. No other agency here matches.

## Verdict
NEW SIMPLE FORMAT (`ivgid-yeas-nays`). Every motion names each trustee's vote and the mover and seconder, and attendance is a single sentence, so per-member votes need no derivation. What a parser must handle: stop at ADJOURNMENT (ignore appended public comment), strip running headers/footers inside a block, read YEAS/NAYS/ABSTAIN names across wrapped lines with counts that drift between lines, the two mover/seconder phrasings, several motions per item, the consent motion's explicit item list, renumbered items (use the heading's agenda number), "Trustee Chair <name>", and full-name roll calls against surname votes (first-name variants Ray/Raymond, Dave/David). Exceptions: arrivals/departures in prose (September 23: Tulloch joined before agenda approval, so all motions follow — placeable only by reading the parenthesis), remote-attendance sentences, the candidates' roll call, and "For Possible Action" items with no motion (outcome only, no vote). With 30 motions and 7 split votes in two months, this is the most valuable agency in my set.

## Fixture excerpts
September 23, 2026, approved minutes, CivicClerk PDF, PDF page 1 (roll call with absence and late arrival):
```
     B.       ROLL CALL OF TRUSTEES*
     Trustees Mick Homan, Dave Noble and Vice Chair Michelle Jezycki were present during
     roll call. Trustee Ray Tulloch was in transit at roll call and joined the meeting at 4:40
     (before Item D. Approval of the Agenda). Chair Michaela Tonking was out of town and
     was not recorded as present.
```

October 14, 2026, approved minutes, PDF page 11 (ordinary motion with a split vote):
```
          MOTION: to Approve a Professional Service Agreement between Incline
          Village General Improvement District and Bullpen Innovation Consulting to
          provide State Intergovernmental Relations and Lobbying Services.
          Moved By Trustee Noble, Seconded by Trustee Homan
          YEAS: Trustee Chair Tonking, Trustee Jezycki, Trustee Noble,         4
          Trustee Homan
          NAYS: Trustee Tulloch                                                1
                                                                  MOTION PASSED
```

September 23, 2026, approved minutes, PDF page 10 (abstention):
```
          Moved By Trustee Noble, Seconded by Trustee Homan
          YEAS: Trustee Jezycki, Trustee Noble, Trustee Homan                                                          3
          NAYS: None                                                                                                   0
          ABSTAIN: Trustee Tulloch                                                                                     1
                                                                                                            MOTION PASSED
```

September 9, 2026, approved minutes, PDF page 16 (hardest case: consent motion with drifting counts, a pulled item heard later under its old number):
```
      MOTION: Approve Consent Calendar Items H.1.; H.2.; and H.4. as presented in
      the agenda packet.
      Action: Approve, Motion by Trustee Noble, Seconded by Trustee Homan.
      YEAS: Trustee Chair Tonking, Trustee Jezycki, Trustee Noble, Trustee 5
      Homan, Trustee Tulloch                                                 0
      NAYS: None
                                                              MOTION PASSED
           H.1       (For Possible Action) Approval of the IVGID Board of Trustees
                     Meeting Minutes for August 12, 2026. (Requesting Staff Member:
                     District Clerk Heidi White) – Action: Approved
```
```
      I.         GENERAL BUSINESS (For possible Action)

           H.3       (For Possible Action) Approve and Authorize a Blanket Purchase
                     Order with Dell Corporation in the amount of $200,000 for Fiscal
                     Year 2026-27 for Computer and Hardware Purchases, Pursuant to
                     NRS.332.115 and Board Policy 21.1.0. (Requesting Staff Member:
                     Director of Finance Noemi Barter & Director of Administrative
                     Services Eric Milavsky)
           Item I.1. (Formerly consent item H.3.) Approval of Blanket Purchase Order FY
           2026-2027 with Dell Corporation to purchase computer hardware is available
```
