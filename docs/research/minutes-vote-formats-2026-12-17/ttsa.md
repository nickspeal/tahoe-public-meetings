# ttsa: Tahoe-Truckee Sanitation Agency (Board of Directors)
## Sample
7 minutes documents, 6 of them read from a text layer:
- From the export links: October 21 (approved, the CivicClerk "Minutes" file, fileId 8747, 3 pages) and November 18 (draft, December 16 agenda packet, PDF pages 6 to 8; the extracted window runs on into later packet items, and the minutes end at "X. ADJOURNMENT" and "Date Approved:").
- Added to widen the sample, the approved "Minutes" files listed on the CivicClerk API `Events` for May 20 (fileId 6681), June 17 (7714), July 15 (7715), August 19 (7711), and September 16 (8745).
- Every approved file is a signed paper copy scanned on a "PFU ScanSnap Home 3.1.0 #iX500" (the PDF Creator field) with an OCR text layer (`GlyphLessFont`). Five of them have that layer; May 20 has none (0 characters from `pdftotext`; no fonts). May 20 was rasterized at 200 dpi and read with `tesseract` for pages 1 and 2 to confirm the layout: it is the same template (3 motions visible, "ABSENT: Director Cox" on each). The pipeline cannot read May 20 today.
- The draft minutes in the next month's packet are born-digital (November 18; partial pages of the July 15 and August 19 drafts were also seen in the August 19 and September 16 packets), but carry a diagonal "DRAFT" watermark whose letters land in the text as stray lines and prefixes ("T", "AF", " R", "D").
PDFs were deleted after extraction.

## Roll call
"I. CALL TO ORDER", a sentence ("… Roll Call and Pledge of Allegiance followed."), then labelled vertical lists, one member per line: "Directors Present: President Wilson / Director Clement (via teleconference) / Director Hansford / Director Toub" and "Directors Absent: Director Wilkins". Names are title plus surname ("Director Cox", "President Wilson"); some meetings print full names ("Director Albert Clement", "Director Catherine Hansford"). Remote attendance: "(via teleconference)". "Directors Absent:" is omitted when everyone attended. "Staff Present:", "Consultants Present:", and "Public Present:" lists follow (the public list can name a member-designate of another agency). No alternates, late arrivals, or departures in the sample; a planned remote appearance is mentioned in narrative ("Director Wilkins will be remote for the November 18th Board Meeting").

## Motions and votes
28 motions in the 6 documents with text (Jun 17: 10, Jul 15: 4, Aug 19: 3, Sep 16: 3, Oct 21: 4, Nov 18: 4), plus at least 3 in the May 20 scan. Every motion has the same block:
- "MOTION by Director Wilkins, SECOND by Director Cox, to approve the Consent Calendar; unanimously approved." (the action text, then "; unanimously approved." or "; Motion approved.");
- "The Board approved the motion by the following vote:" (or "… following roll call vote:");
- `AYES:` (titles and surnames, "Director Clement, Director Cox, …, and President Wilson", sometimes "Directors Clement, Cox, Wilkins, Hansford, and President Wilson"), `NOES:`, `ABSENT:`, `ABSTAIN:` lines;
- "Motion approved."
All 28 passed with no NOES. One abstention: "ABSTAIN: Director Cox" on the resolution commending him (October 21, VI.3), with "unanimously approved" still printed in the motion line. ABSENT names appear on 17 motions (all 10 of June 17 and all 3 of August 19, "President Wilson" or "Director Wilson"; all 4 of November 18, "Director Wilkins" on three).
- The agenda itself is adopted by a motion ("REVIEW AND ADOPT AGENDA"), every meeting.
- Consent calendar: items listed ("1. Review and Approval of the Board Meeting Minutes …", "2. Ratification of the Payment of General Fund Warrants"), then one motion. No pulled items or per-item exceptions seen.
- Errors that validation must catch: November 18, item VI.1, "ABSENT: Director Wilson" while Wilson is also under AYES and Wilkins was the absent member (the other three motions that day say "ABSENT: Director Wilkins"); June 17, "MOTION by Director Cox. SECOND by None," on the agenda motion. Both should be exceptions, not stored votes.
- OCR damage in the approved copies: labels with semicolons ("ABSENT; President Wilson", "NOES; None"), two labels merged on one line ("ABSENT: Director Wilson ABSTAIN: None", "Hansford NOES: None"), missing spaces ("DirectorCox", "DirectorWilkins"), "MOTION by Director Wilkins. SECOND by …" (period for comma), and misread words in headings ("Aaencv" for Agency).

## Item numbering
Roman-numeral sections with arabic items restarting in each ("V. CONSENT CALENDAR" / "1." / "2.", "VI. REGULAR AGENDA" / "1." to "4."), matching the agenda (`ttsa-board` layout, `sectionRestart`); staff memos cite items as "Item: IV.1.". The October 21 approved scan prints some sections without numerals ("PUBLIC COMMENT", "REVIEW AND ADOPT AGENDA") and OCR reads "I." as "!.". In the November 18 draft the agenda adoption is "III. REVIEW AND ADOPT AGENDA / 1. Review and Adopt Agenda.". Because item numbers repeat across sections, matching must use section plus number (or the stored agenda's equivalent), not the bare number.

## Consistency
Identical template across all 7 documents (one Board Clerk). The variation is in how the text arrives: born-digital drafts with watermark fragments, OCR'd approved scans with label and spacing damage, one scan with no text.

## Same format as
Not `slt-action-minutes`. Same family as truckee, tdpud, and tfhd: a mover/seconder sentence followed by labelled name lists (`AYES`/`NOES`/`ABSENT`/`ABSTAIN`, all in the shared `VOTE_LABELS`). ttsa's "MOTION by X, SECOND by Y, to …" opening is its own; the rest would read with the same parser.

Outside this set, north-tahoe-fire (proposed `ntfire-ayes-noes`) has the same labelled lines and would fit the same format.

## Verdict
NEW SIMPLE FORMAT: `ayes-noes-lists` (shared with truckee, tdpud, tfhd), reading the draft minutes from the stored packet text. The vote block is identical in all 28 text-layer motions. A parser needs: the vertical "Directors Present:"/"Directors Absent:" roll call with "(via teleconference)", "MOTION by Director X, SECOND by Director Y, to …", "The Board approved the motion by the following (roll call) vote:", the four label lines (tolerating ";" for ":"), "Motion approved.", Roman section plus item numbers, and dropping single-letter watermark lines. The approved copies are a problem: they are scans whose OCR text merges and mislabels vote lines, and one has no text at all. Because the plan replaces a draft's rows when an approved copy with different text appears, the approved OCR copy would replace clean draft rows with exceptions; for this agency the draft (packet) text should be kept as the read source and the approved scan not re-read, or re-read only if it parses cleanly. Expected exceptions: clerk errors like the November 18 "ABSENT: Director Wilson" (validation rejects it, as it should) and "SECOND by None".

## Fixture excerpts
Roll call with remote attendance and a watermark fragment, November 18, 2026 (draft, December 16 packet), PDF page 6:
```
       Directors Present:         President Wilson
                                  Director Clement (via teleconference)
                                  Director Hansford




                                                              T
                                  Director Toub
       Directors Absent:          Director Wilkins
```

Ordinary motion, consent calendar, November 18, 2026, PDF page 7:
```
V.    CONSENT CALENDAR
      1.   Review and Approval of the Regular Board Meeting Minutes from the Previous Month.
      2.   Ratification of the Payment of General Fund Warrants.
           MOTION by Director Hansford, SECOND by Director Toub, to Motion to Approve the Consent Calendar;
           unanimously approved.
           The Board approved the motion by the following roll call vote:
           AYES: Director Clement, Director Hansford, Director Toub, and President Wilson
           NOES: None
           ABSENT: Director Wilkins
           ABSTAIN: None




                                                           T
           Motion approved.
```

Abstention, October 21, 2026 (approved, OCR text layer of a scan), PDF page 3:
```
                 MOTION by Director Wilkins. SECOND by Director Clement, to approve Resolution No. 11-2026 for
                 Commendation of Director Dale Cox for his Dedicated Service to the Board; unanimously approved.


                 The Board approved the motion by the following roll call vote:

                 AYES: Director Clement, Director Wilkins, Director Hansford, and President Wilson
                 NOES: None
                 ABSENT: None
                 ABSTAIN: Director Cox


                 Motion approved.
```

Clerk error that validation must reject (Wilson is both aye and absent; Wilkins was the absent member), November 18, 2026, PDF page 7:
```
           MOTION by Director Toub, SECOND by Director Hansford, to approve the update to the Capital
           Improvement Budget for Fiscal Year 2027 (FY27); unanimously approved.
           The Board approved the motion by the following roll call vote:
           AYES: Director Clement, Director Hansford, Director Toub, and President Wilson
           NOES: None
           ABSENT: Director Wilson
           ABSTAIN: None
 R
           Motion approved.
```
