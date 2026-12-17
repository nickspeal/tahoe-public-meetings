# douglas-transportation: Douglas County — Regional Transportation Commission
## Sample
One minutes document: 2026-05-21, "Douglas County Board of County Commissioners and Regional Transportation Commission Joint Meeting".
- Approved (header "APPROVED JULY 2, 2026"); listing PDF from the Douglas County Granicus MinutesViewer; 81 pages with a text layer.
- It is the Board of County Commissioners' regular meeting minutes. The Regional Transportation Commission (RTC) sat for agenda items 5 to 8 only. Items 9 to 16 are ordinary Board business: minutes, consent calendar A–S, a mural presentation, Community Development items, adjournment.
- The PDF is long because it is minutes alone, with no attachments. It is transcribed ("When applicable, the minutes below have been transcribed"; 494 speaker turns), with the Board's running header on every page.
- The one other stored RTC meeting (2026-07-13, an RTC-only meeting) has no minutes link, so no RTC-only minutes were seen.

## Roll call
Two lists, one per body, in the Douglas list layout (full name, comma, title, "- via Zoom" suffix):
```
COMMISSIONERS PRESENT:          (five Board members)
REGIONAL TRANSPORTATION COMMISSIONERS PRESENT:
Mark Gardner, Chair
Kenneth Miller, Vice Chair
Wesley Rice, Member- via Zoom
STAFF PRESENT:
```
The RTC has three members: two county commissioners (Gardner, Rice) and a Town of Gardnerville representative (Miller). Their titles differ by body: Gardner is Chair of both; Rice is "Commissioner" on the Board and "Member" on the RTC.

Names vary between the roll call and the votes:
- "Kenneth Miller" in the roll call, "Kenneth W Miller" in the vote tables, "Kenneth W Miller , Regional Transportation Commission Vice Chair" as one mover;
- "Nathan Tolbert, Vice Chair" as one seconder, "Nathan E Tolbert" elsewhere.

No absences in the roll call. Tarkanian left briefly during item 12; only the transcript says so ("Commissioner Tarkanian has left us for a few moments").

## Motions and votes
The same vote table as the other Douglas bodies (MOTION TO / RESULT / MOVER / SECONDER / AYES, every vote named).

10 motions in the document, all `APPROVED [UNANIMOUS]`, plus 4 PRESENTATION HELD results:
- RTC motions, 4, each with AYES "Mark Gardner, Wesley Rice, Kenneth W Miller":
  - 6.1, approve RTC minutes;
  - 6.2, two motions (elect a Chair, elect a Vice Chair);
  - 7, the joint item: direct a change order.
- Board motions, 6:
  - 4, approve the agenda;
  - 7, the joint item: pause construction (5 AYES);
  - 9, approve minutes;
  - consent calendar;
  - 12, mural concept: 4 AYES, Tarkanian out, no structured note;
  - 13.1, continue.

The joint item 7 has two motions, one per body, back to back. Which body voted can be told only from who is in AYES and the mover's title ("Regional Transportation Commission Vice Chair", "Member"). The minutes print no label for it.

In 2 of the 10 tables the AYES list wraps so that pdftotext prints the first line of names above the `AYES:` label and the last word on the label line:
```
                           Wesley Rice, Sharla Hales, Mark Gardner, Danny Tarkanian, Nathan E
 AYES:                     Tolbert
```

No NAYES, ABSTAIN, or recusals in this sample. The consent calendar motion ("Approve the Consent Calendar; carried.") covers lettered items 10.A to 10.S, with no exceptions.

## Item numbering
The minutes follow the stored agenda's numbering: 4, 5, 6.1, 6.2, 7, 8, 9, 10.A–S, 11, 12, 13.1, 14, 15, 16. Section headings mark which body is sitting: "REGIONAL TRANSPORATION COMMISSION AGENDA" (misspelled as in the agenda), "JOINT MEETING ADMINISTRATIVE AGENDA", then "8. ADJOURN AS BOARD OF COUNTY COMMISSIONERS SITTING JOINTLY WITH THE REGIONAL TRANSPORTATION COMMISSION". There is no renumbering. The stored meeting for this agency carries the whole joint agenda, Board items included.

## Consistency
One document only, so consistency across RTC minutes cannot be judged. The layout is identical to the Board's and Planning Commission's minutes. The RTC usually meets jointly with the Board inside Board minutes, so its votes will normally be a section of a Board document.

## Same format as
Same as `douglas-commissioners` and `douglas-planning`: one parser (`granicus-vote-table`) reads it. Not `slt-action-minutes`.

## Verdict
NEW SIMPLE FORMAT: `granicus-vote-table` (shared with `douglas-commissioners` and `douglas-planning`). Low priority: one document and four RTC motions in the sample.

The votes are named and rigid, but three things are specific to this body:
1. The meeting is a joint Board/RTC meeting stored under this agency. The parser must keep only the RTC's motions, or attribute each motion to the body whose roster matches its AYES. Otherwise the Board's six motions (including the consent calendar) would be recorded as RTC votes, and the validator would reject them because Hales, Tarkanian, and Tolbert are not in the RTC roll call. One option is a two-roster roll call: read "REGIONAL TRANSPORTATION COMMISSIONERS PRESENT:" as this body's attendance and treat motions whose voters are all in "COMMISSIONERS PRESENT:" as another body's.
2. Names differ between roll call and votes ("Kenneth Miller" / "Kenneth W Miller"). The existing initial-tolerant resolver handles it.
3. The AYES wrap prints names above the label.

Exceptions to expect: the same unrecorded step-outs as the Board (item 12 here), which affect Board motions, not RTC ones. The RTC-only meeting (2026-07-13) has no minutes to judge; if it publishes separate minutes, they should be surveyed before enabling.

## Fixture excerpts
2026-05-21 approved minutes, listing PDF, PDF page 1 (two-body roll call):
```
1. CALL TO ORDER
The meeting was called to order at 10:00 AM.

COMMISSIONERS PRESENT:
Mark Gardner, Chair
Nathan E Tolbert, Vice Chair
Wesley Rice, Commissioner- via Zoom
Danny Tarkanian, Commissioner- via Zoom
Sharla Hales, Commissioner

REGIONAL TRANSPORTATION COMMISSIONERS PRESENT:
Mark Gardner, Chair
Kenneth Miller, Vice Chair
Wesley Rice, Member- via Zoom
```

2026-05-21 approved minutes, listing PDF, PDF page 15 (ordinary RTC motion; "Kenneth W Miller" against "Kenneth Miller" in the roll call):
```
MOTION TO: Appoint Mark Gardner as Chair of the Regional Transportation Commission; carried.
  RESULT:                   APPROVED [UNANIMOUS]
  MOVER:                    Kenneth W Miller, Member
  SECONDER:                 Wesley Rice, Member
  AYES:                     Mark Gardner, Wesley Rice, Kenneth W Miller
```

2026-05-21 approved minutes, listing PDF, PDF pages 25 to 26 (hardest case: joint item 7 voted once by each body, with no label saying which; the first table's AYES wraps above its label):
```
MOTION TO: Direct staff to pause construction on Muller Parkway Phase 2 Improvements PWP# DO
2024-227 until the litigation is resolved; carried.
 RESULT:                   APPROVED [UNANIMOUS]
 MOVER:                    Wesley Rice, Commissioner
 SECONDER:                 Nathan E Tolbert, Vice Chair
                           Wesley Rice, Sharla Hales, Mark Gardner, Danny Tarkanian, Nathan E
 AYES:                     Tolbert
```
```
MOTION TO: Direct staff to issue a change order to remove Phase 2 from the scope of work under the
current contract with Qualcon, Incorporated; carried.
 RESULT:                   APPROVED [UNANIMOUS]
 MOVER:                    Kenneth W Miller , Regional Transportation Commission Vice Chair
 SECONDER:                 Wesley Rice, Member
 AYES:                     Mark Gardner, Wesley Rice, Kenneth W Miller
```
