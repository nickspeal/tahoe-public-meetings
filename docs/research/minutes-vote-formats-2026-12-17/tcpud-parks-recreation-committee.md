# tcpud-parks-recreation-committee: TCPUD — Parks and Recreation Committee

## Sample
Five approved minutes documents are in the manifest (July 14, August 11, September 8, October 13, November 10). All are Granicus `MinutesViewer.php` links that redirect (302) to a Google viewer wrapping `https://tahoecitypud.granicus.com/DocumentViewer.php?file=tahoecitypud_<hash>.pdf&view=1`. During the survey export the proxy refused tahoecitypud.granicus.com (403, `textChars` 0); during this survey the host answered.

I downloaded two directly (October 13, 3 pages; November 10, 2 pages). Both are **scans with no text layer** (Creator "PaperStream Capture 2.10", Producer "PFU PDF Library 2.0.0"; `pdftotext` returns nothing). **The pipeline cannot read them today (no OCR).** I rasterized them (`pdftoppm -gray -r 200`) and ran `tesseract`; OCR text is in `minutes/tcpud-parks-recreation-committee/extra/2026-10-13/ocr.txt` and `.../2026-11-10/ocr.txt`. The other three were not downloaded.

## Roll call
Same header block as the TCPUD Board minutes: `DIRECTORS PRESENT: Judy Friedman (Chair), Gail Scoville` (full names; the chair marked in parentheses), then `STAFF PRESENT:` one per line, then (November 10) `ABSENT:` listing only staff. The committee is two directors; both were present at both meetings. No arrivals, departures, or remote attendance noted.

## Motions and votes
None. 0 motions in 2 documents. The committee makes recommendations to the Board, recorded as a closing sentence on each item: "There was no public comment. The committee supports Board approval on the Consent Calendar." (4 times: October 13 items 2 and 3, November 10 items 2 and 3) or "Budget will be discussed under Action Items at the October Board meeting." No mover, seconder, or tally is ever printed; there is no agenda-approval motion either.

## Item numbering
Plain numbers from 1 (`1. Public Comment`, `2. Award Construction Contract ...`, ... `9. Adjournment`), titles as on the agenda, sub-items lettered (`7. Department Reports` / `a.` / `b.`). No renumbering seen.

## Consistency
Both documents use the identical template and clerk (Terri Viehmann, District Clerk), matching the TCPUD Board minutes' header.

## Same format as
Shares the header and roll-call block with `tcpud` (Board); no motion lines at all, so nothing to share with `slt-action-minutes` or any other format.

## Verdict
NOT READABLE (scans). The minutes are scanned with no text layer, so the pipeline cannot read them; and even with OCR there would be nothing to store but attendance, because this two-member advisory committee records recommendations ("The committee supports Board approval on the Consent Calendar"), not votes. Recommend no `votes` entry for this body. If attendance alone were ever wanted, the `DIRECTORS PRESENT:` block would be read by the same code as a future `tcpud-slash-tally` format.

## Fixture excerpts
OCR text (tesseract), not pipeline text.

November 10, 2026, approved minutes, PDF page 1 (roll call):
```
DIRECTORS PRESENT: Judy Friedman (Chair), Gail Scoville
STAFF PRESENT: Sean Barclay, General Manager
Kim Boyd, Asst. GM, Director of Strategic Affairs/Interim Director of Parks and Recreation
Sarah Hussong Johnson, Director of Engineering
Kay Berntson, Parks and Facilities Superintendent
Ryan Philpott, Director of Finance and Administration
Aaron Hussmann, Public Affairs Specialist
Cory Allison, Management Analyst - Engineering
Terri Viehmann, District Clerk
ABSENT: Mitch Jonas, Assistant Parks and Facilities Superintendent
Kurt Williams, Recreation Superintendent
```

October 13, 2026, approved minutes, PDF page 1 (an action item: a recommendation, no vote):
```
3. Approve Amendment No. 2 to the Professional Services Agreement with Auerbach Engineering
Corporation for Construction Support Services for the Lake Forest Boat Ramp Maintenance Dredging
Project
Engineering Manager Stelter explained that the amendment provides full-time construction inspection, including
water quality sampling outside the turbidity curtain every two hours and verification of dredged volumes. The
cost is consistent with typical construction services costs.

There was no public comment. The committee supports Board approval on the Consent Calendar.
```
