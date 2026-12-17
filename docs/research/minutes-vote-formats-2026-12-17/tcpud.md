# tcpud: TCPUD — Board

## Sample
Five approved minutes documents are in the manifest (August 21, September 18, October 23 special, October 27 special workshop, November 4 budget workshop). All five are Granicus `MinutesViewer.php` links that redirect (302) to `docs.google.com/gview?url=...`, wrapping `https://tahoecitypud.granicus.com/DocumentViewer.php?file=tahoecitypud_<hash>.pdf&view=1`. During the survey export the proxy refused tahoecitypud.granicus.com (manifest `contentType` is a 403 "no rule allows this host" error, `textChars` 0); during this survey the host answered, so the PDFs could be fetched directly.

I downloaded two of them directly (August 21 and September 18, the two regular meetings). Both are **scans with no text layer**: PDF Creator "PaperStream Capture 2.10", Producer "PFU PDF Library 2.0.0", `pdftotext` returns nothing (5 and 6 pages). **The pipeline cannot read these minutes today (it has no OCR).** To judge the layout I rasterized them (`pdftoppm -gray -r 200`) and ran `tesseract` (with `OMP_THREAD_LIMIT=1`; without it tesseract stalled). OCR text: `minutes/tcpud/extra/2026-08-21/ocr.txt`, `minutes/tcpud/extra/2026-09-18/ocr.txt`. The three special/workshop meetings were not downloaded. OCR quality is good for body text (a few artefacts: "4," for "4.", "Page 40f5", "Acommunity", garbled signature lines and masthead).

## Roll call
Printed as a header block, not a sentence. Directors are given with title and full name, then staff:
`DIRECTORS PRESENT: President Gail Scoville, Vice President John Pang` / `Directors Ellie Beals, Dan Wilkins, and Judy Friedman`, then `STAFF PRESENT:` (one per line, "Name, Title"), then `ABSENT:` — in both samples the ABSENT line listed only staff (all five directors were present at both meetings), so how an absent director appears is unconfirmed; presumably on the same `ABSENT:` line, mixed with staff. `OTHERS PRESENT:` lists presenters. No late arrival, early departure, or remote attendance appeared in the sample. A masthead in the right margin also lists the five directors by full name (the OCR interleaves it with the title lines).

## Motions and votes
Every motion is one line in a fixed shape: `Motion to <action text>: <Mover> / <Seconder> / <ayes>-<noes>`, surnames only, e.g. `Motion to approve the Consent Calendar: Pang / Wilkins / 5-0`. Long action text wraps onto a second line before the colon. 8 motions in 2 documents (4 each: agenda approval, consent calendar, two action items); all 8 are `5-0`. No member's vote is named; the tally is a count only. No recusal, abstention, failed motion, or split vote appeared, so their notation is unknown (a `4-1` would not say who dissented unless the clerk adds a note). One item ended in "The Board approved the request" with no motion line (August 21, E.1). Consent calendar: a single motion under `D. CONSENT CALENDAR - ACTION`, followed by the full list of consent items (numbered 1–14 with lettered sub-items); no pulled items or per-item exceptions in the sample.

## Item numbering
Lettered sections (`A. CALL TO ORDER`, `B. APPROVAL OF AGENDA - ACTION`, `D. CONSENT CALENDAR - ACTION`, `E. ACTION ITEMS / GENERAL BUSINESS - DISCUSSION AND POSSIBLE ACTION`, ...) with numbered items inside (`2. Approve Enterprise Resource Planning ...`). The titles are the agenda titles. One item heading lost its number in OCR ("Review Draft 2027-2031 Strategic Plan ..." on August 21 page 4). Item numbers restart in each section, so a key must be section letter + number (E.2).

## Consistency
The two regular-meeting minutes are identical in template (same clerk, "Prepared by Terri Viehmann", same header, same motion line). The special meetings were not checked.

## Same format as
Not `slt-action-minutes`. The Parks and Recreation Committee minutes (`tcpud-parks-recreation-committee`) use the same header and clerk but contain no motions. No other agency in this survey uses the `Mover / Seconder / 5-0` line.

## Verdict
NOT READABLE (scans). The minutes are scanned paper with no text layer, so the pipeline cannot read a single vote today. If OCR were added, this would be a NEW SIMPLE FORMAT (`tcpud-slash-tally`): the motion line `Motion to ...: Surname / Surname / N-N` is perfectly regular and the `DIRECTORS PRESENT:` block gives full names with titles, so "5-0" with five directors present would derive per-member yes votes under the existing rule. A parser would need to join wrapped motion text up to the colon, match surnames in the motion to full names in the roll call, separate directors from staff on the `ABSENT:` line, and key items by section letter + number. Exceptions would be any split tally (no dissenter is named), any director arrival/departure, and OCR errors in names or tallies (a misread digit would be caught by the count check). OCR is a prerequisite and a pipeline change, so this agency is not worth a format until that decision is made.

## Fixture excerpts
OCR text (tesseract), not pipeline text.

August 21, 2026, approved minutes, PDF page 1 (roll call):
```
DIRECTORS PRESENT: President Gail Scoville, Vice President John Pang
Directors Ellie Beals, Dan Wilkins, and Judy Friedman
STAFF PRESENT: Sean Barclay, General Manager

Steve Gross, Legal Counsel
Kim Boyd, Director of Strategic Affairs/Interim Director of Parks & Recreation
Ryan Philpott, Director of Finance and Administration
Sarah Hussong Johnson, Director of Engineering
Caty DeLone, Human Resources Manager
Terri Viehmann, District Clerk
Cory Allison, Management Analyst - Engineering
ABSENT: Dan Lewis, Director of Utilities
```

August 21, 2026, approved minutes, PDF page 1 (consent motion):
```
D. CONSENT CALENDAR - ACTION
There was no public comment.

Motion to approve the Consent Calendar: Pang / Wilkins / 5-0
1. Minutes

a. Sewer & Water Committee - July 9, 2026
```

August 21, 2026, approved minutes, PDF page 2 (wrapped motion; hardest case seen, an item approved with no motion line just above it):
```
TCCSEA requested that the Board authorize opening the parking lot to public access in 2027, subject to
provisions to be determined in an Operating Agreement. The Board agreed to open the parking lot in 2027.
The Board approved the request

There was no public comment.

2. Approve Enterprise Resource Planning Vendor Selection and Statement of Work, and Authorize
General Manager to Execute Final Master Services Agreement
```
```
Motion to Approve Enterprise Resource Planning Vendor Selection and Statement of Work, and
Authorize General Manager to Execute Final Master Services Agreement: Pang / Friedman / 5-0
```
