# stpud: South Tahoe Public Utility District Board of Directors
## Sample
Five minutes documents, three read:
- 2026-12-03 (draft): in the December 17, 2026 agenda packet, PDF pages 40-43 (minutes start at page 40 and end at "ADJOURNMENT: 3:46 p.m." on page 43; pages 44-64 of the extract are other packet material). Text layer present; read from the pipeline's own `pdftotext -layout` extract.
- 2026-10-01, 2026-10-15, 2026-11-05, 2026-11-19 (approved, listing PDFs `.../<date>+Minutes.pdf`): **no text layer**. `pdfinfo` gives `Creator: Canon iR-ADV C5860 PDF`, `Producer: Adobe PSL 1.3e for Canon`; each page is a 150 dpi JPEG plus a 300 dpi CCITT stencil and no fonts. These are the signed approved minutes run through the office copier/scanner, so they are page images. The December 3 draft has text because it was put into the agenda packet from the word-processor file before signing. The pipeline has no OCR and cannot read the approved copies today.
- To judge the scans anyway, 2026-10-01 and 2026-11-19 (3 pages each) were re-downloaded, rasterized at 200 dpi and OCR'd with tesseract (OCR text, not pipeline text). OCR was clean enough to read every motion; it loses the item numbers in the left column (they come out as a separate run of "1. 2. 6. 7. 10." lines) and misreads a few characters ("Ful-ime", "Change Order No. |", "(d}(1)"). 2026-10-15 and 2026-11-05 were not OCR'd.

## Roll call
Printed as one line after the meeting heading: `ROLL CALL: Board of Directors: President Romsos, Directors Haven, Sheehan, Henderson and Exline`, then a separate `Absent: Director Haven` line when someone is absent (October 1 OCR), then `Staff:` and `Guests:` lists of full names. Members are titled surnames (President, Directors; the page masthead also prints full names with Director / Vice President / President). No alternates (elected five-member board). No late arrival or early departure appears in the sample. December 3 also records oaths of office for three directors (item 2) without changing the roll call.

## Motions and votes
One compact slash-separated line per motion, always with every member named:
`Moved Sheehan/Second Exline/Haven Yes/Romsos Yes/Henderson Yes/Sheehan Yes/Exline Yes` followed by `to <action text>`. An absent member appears in the same chain as `Haven Absent` (October 1, both motions). No, Abstain or Recused never appear in the sample but would presumably take the same `<Name> <Vote>` form.
Counts: December 3, 5 motions (consent, 6a, 7a, 7b, 7c); October 1 (OCR), 2 motions (consent, 7a), each with `Haven Absent`; November 19 (OCR), 3 motions (consent, 7a, 7b). 10 motions in 3 documents, all with five named votes; 8 all Yes, 2 four Yes plus one Absent; no split vote, no failed motion, no "unanimous" wording.
Consent: item 5 "ADOPTION OF CONSENT CALENDAR" carries one motion; its lettered sub-items (a, b, c) each print the action taken ("Received and filed ...", "Approved November 17, 2026, Minutes."). A pulled item is printed in the consent list as "This item was moved to Item 6a" and gets its own motion under item 6 "CONSENT ITEMS BROUGHT FORWARD". No per-item exceptions syntax. Closed session: "No reportable Board Action."
The vote chain wraps across lines at any point, including between a name and its vote ("Exline\n        Yes"), so a parser must join lines before splitting on "/".

## Item numbering
Top-level numbers 1-13 (Pledge, oaths, public comment, corrections, consent, consent brought forward, items for board action, committees, board reports, staff reports, GM report, notice of meetings, closed session), lettered sub-items (5a-c, 6a, 7a-c, 13a-b). This is the district's standing agenda template; the minutes appear to follow the agenda's numbering, but I did not compare against the stored December 3 agenda. The December 3 minutes title both 7b and 7c "Election of Board Officers" (President and Vice President), so title agreement alone cannot separate them; the number must decide.

## Consistency
Identical template in all three documents read (masthead, ROLL CALL line, numbered sections, slash vote chain, signature block for President and Board Clerk). Same clerk. One draft defect seen: a dangling "There will be a" sentence after 7a on December 3.

## Same format as
Not `slt-action-minutes` (that has `Moved/Seconded:` and separate `Yes:`/`No:` lines). Not like any other agency in this survey; LTVA/TDVA also print mover/seconder but give counts, not names. Needs its own parser.

## Verdict
NEW SIMPLE FORMAT: `stpud-slash-votes`. The vote line is fully structured and names every member, so attendance and per-member votes validate directly. A parser needs: the `ROLL CALL:` line plus optional `Absent:` line; numbered sections with lettered sub-items; joining wrapped lines and splitting `Moved X/Second Y/(Name Vote/)+` ; consent motion covering 5a-z except items noted "moved to Item 6x". Only the draft in the next packet is readable (decision: drafts are enough); the approved listing PDFs are scans and would need OCR, so the pipeline should take STPUD minutes from packets only, about two weeks after each meeting. Expected exceptions: none from the layout in this sample; any OCR route would add character errors in names ("|" for "1").

## Fixture excerpts
2026-12-03 draft, December 17 packet, PDF page 40 (roll call and consent motion):
```
ROLL CALL: Board of Directors: President Romsos, Directors Haven, Sheehan, Henderson and Exline
Staff: Ryan Lee, Andrea Salazar, Melonie Guttry, Paul Peschel, Robert Wakefield, Shelly Thomsen,
Megan Colvey, Chris Skelly, Anthony Gregorich, Greg Dupree, Vincent Stagnaro, Judy Leon, Alex
Tyler, Trevor Coolidge, Brent Goligoski, Kyle Ostberg, Brian Bartlett, Mark Seelos,
```
2026-12-03 draft, December 17 packet, PDF page 40-41 (consent with a pulled item):
```
5. ADOPTION OF CONSENT CALENDAR:

   Moved Sheehan/Second Exline/Haven Yes/Romsos Yes/Henderson Yes/Sheehan Yes/Exline Yes
   to approve the Consent Calendar with changes as presented.

   a. SEPTEMBER 30, 2026 FISCAL YEAR TO DATE FINANCIAL STATEMENTS
       (Andrea Salazar, Chief Financial Officer)
       Received and filed the September 30, 2026 Income Statement and Balance Sheet Reports.

===== PDF page 41 =====
REGULAR BOARD MEETING MINUTES: December 3, 2026                                             PAGE – 2


     b. 2026 PIONEER TRAIL WATERLINE PROJECT – REBID – This item was moved to Item 6a
```
2026-12-03 draft, December 17 packet, PDF page 41 (ordinary motion, vote wrapped mid-pair):
```
        Moved Exline/Second Sheehan/Haven Yes/Romsos Yes/Henderson Yes/Sheehan Yes/Exline
        Yes to approve Resolution No. 3351-26, a Resolution of the Board of Directors of the South
        Tahoe Public Utility District authorizing the execution, delivery and sale of Water Revenue
        Certificates of Participation to finance capital improvement projects and approving related
        documents and actions not to exceed $16 million maximum principal amount.
```
2026-10-01 approved, listing PDF page 1-2 (scan; tesseract OCR, not pipeline text): absent member in the chain:
```
ROLL CALL: Board of Directors: President Romsos, Directors Sheehan, Henderson and Exline

Absent: Director Haven
...
Moved Sheehan/Second Romsos/Haven Absent/Romsos Yes/Henderson Yes/Sheehan
Yes/Exline Yes to 1) Approve the proposed Scope of Work by Water Systems Consulting, Inc.
```
