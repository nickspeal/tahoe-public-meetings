# placer-transportation: Placer County — Transportation Planning Agency

## Sample
3 approved "Action Minutes" PDFs on pctpa.net (listing links: August 26, September 23, October 28, 2026). All three are scans (Creator "KM_C308", Producer "KONICA MINOLTA bizhub C308") with no text layer: `pdftotext` returns 0 characters, so **the pipeline cannot read these minutes today** (it has no OCR). To judge the layout I re-downloaded two (Aug 26, 4 pages; Sep 23, 3 pages), rasterised at 200 dpi and ran `tesseract` (OCR text kept in `minutes/placer-transportation/extra/ocr/08.ocr.txt` and `09.ocr.txt`; PDFs deleted). October 28 was not OCR'd. Everything below is from OCR output, which has errors (numbering lost, signature lines garbled, "1-80" for I-80).

## Roll call
One paragraph at the top, after the header listing the four bodies the board sits as (PCTPA, Western Placer CTSA, Placer County ALUC, PCLTA):
`ROLL CALL | Present: Ben Brown, Trinity Burruss, Amanda Cortez, Anthony DeMattei, Alice Dowdin Calvillo, Bruce Houdesheldt, Suzanne Jones (Chair). Absent: Broadway, Wilkins`
- Present: full names; Absent: surnames only (Aug 26); on Sep 23 the "Absent:" list follows the last present name with no period ("... Dan Wilkins Absent: Ben Brown, Anthony DeMattei") and uses full names.
- Chair marked "(Chair)". Alternates are not marked: on Sep 23 "Kelley Davis" is present as the alternate for Dowdin Calvillo (the Aug 26 minutes say "Her alternate, Mayor Davis, has been notified"), but the roll call does not say so, and Dowdin Calvillo is not listed absent either.
- No remote attendance, arrivals, or departures recorded in the two documents.

## Motions and votes
Short action-minutes sentences naming mover and seconder by surname:
- "A motion to approve the June 24, 2026 Action Minutes was made by Dowdin Calvillo and seconded Cortez. The motion passed unanimously."
- "Upon motion by Houdesheldt, seconded by Cortez, the Commission unanimously adopted Resolution No. 26-27, ..."
- "Action Taken: On a motion by DeMattei, seconded by Houdesheldt, with Burruss opposed, the Board authorized ..."
Counts: 8 motions in 2 documents; 7 unanimous ("The motion passed unanimously." or "unanimously adopted"), 1 split with the dissenter named ("with Burruss opposed"). No counts, no named roll-call votes, no abstentions or recusals, no failed motions. Informational items end with "Action Taken: No action required. Informational item."
- Consent: one motion naming the items it covers ("items 1-3 and 5-11 as shown below"), item 4 pulled and approved by its own motion under a "Consent Calendar: Item 4" heading; Sep 23 consent covers all items. The motion text precedes the list of consent item titles.
- The same document records actions of different bodies: the ALUC public hearing is "the Commission", the rest "the Board"; the roll call is shared.

## Item numbering
Consent items are numbered 1 to 11 (OCR lost several numbers); other items are headed by title only ("Freeway Service Patrol Contractor Award", "PUBLIC HEARING: City of Auburn Draft 2045 General Plan Consistency Determination") with no agenda letter, although staff refer to agenda letters in the text ("when the agenda reached Item G", "pulling Item J"). Matching to agenda items would be by title, or by the consent number.

## Consistency
The two OCR'd documents share one template (same header, ROLL CALL line, Action Minutes wording, "Action Taken:" lines, Executive Director's report bullets, signature block by the Executive Director, Chair and Clerk). Motion sentences vary in phrasing ("A motion to ... was made by X and seconded by Y", "Upon motion by X, seconded by Y, the Board unanimously adopted", "Action Taken: On a motion by X, seconded by Y, with Z opposed, the Board ...").

## Same format as
None in this survey. The motion phrasing is closest to `ttd-motion-second` (mover/seconder sentence plus "passed unanimously"), but the roll call is a single paragraph and the split vote is phrased "with X opposed". Not `slt-action-minutes`.

## Verdict
NOT READABLE (scans). The published minutes are scanned with no text layer, so the pipeline gets no text, and adding OCR is outside the current design. If OCR were added, the layout itself is simple (a NEW SIMPLE FORMAT along the lines of `pctpa-action-minutes`: ROLL CALL paragraph, "motion by X, seconded by Y", "passed unanimously" / "unanimously adopted" / "with X opposed"), but OCR errors in names and numbers would make the name-matching and item-number checks fail often, alternates are not marked in the roll call, items carry no agenda letters, and one document mixes the actions of four bodies.

## Fixture excerpts
These are tesseract OCR output, not the pipeline's extraction (which is empty).

Roll call and minutes approval (2026-08-26 approved Action Minutes, OCR of PDF page 1):
```
ROLL CALL | Present: Ben Brown, Trinity Burruss, Amanda Cortez, Anthony DeMattei, Alice
Dowdin Calvillo, Bruce Houdesheldt, Suzanne Jones (Chair). Absent: Broadway, Wilkins

Agenda Review

Matt noted PCTPA Consent Item 4 would be pulled when the agenda reached Item G, due to a
discrepancy in the posted LOTA amount; David would speak to the item at that time. No changes
to the agenda as posted.

Approval of Action Minutes — June 24, 2026
A motion to approve the June 24, 2026 Action Minutes was made by Dowdin Calvillo and
seconded Cortez. The motion passed unanimously.
```
Consent with a pulled item (2026-08-26, OCR of PDF pages 1 and 2):
```
CONSENT CALENDAR: Placer County Transportation Planning Agency (PCTPA)

A motion to approve the PCTPA Consent Calendar items 1-3 and 5-11 as shown below was

made by Cortez and seconded by Dowdin Calvillo. The motion passed unanimously.
```
```
Consent Calendar: Item 4
A motion to approve Item 4 of the PCTPA Consent Calendar item as shown below was made by
Houdesheldt and seconded by Cortez. The motion passed unanimously.
```
Split vote with the dissenter named (2026-08-26, OCR of PDF page 2; public commenters' names replaced):
```
Public comment: [member of the public] and [member of the public] of Extreme Towing, the unsuccessful proposer
for Beats 265 and 281, spoke in opposition to the staff recommendation. Officer [member of the public]
of the California Highway Patrol addressed the Board regarding notice of violation
(NOV) history among FSP operators, noting that violations occur across all FSP tow companies
as a normal part of day-to-day operations and should not be attributed to any single contractor.

Action Taken: On a motion by DeMattei, seconded by Houdesheldt, with Burruss opposed, the
Board authorized the Executive Director to execute the following agreements between PCTPA
and Sierra Hart Towing:
```
Roll call with an unmarked alternate (Davis) (2026-09-23 approved Action Minutes, OCR of PDF page 1):
```
ROLL CALL | Present: Ken Broadway, Trinity Burruss, Amanda Cortez, Kelley Davis, Bruce
Houdesheldt, Suzanne Jones (Chair), Dan Wilkins Absent: Ben Brown, Anthony DeMattei
```
