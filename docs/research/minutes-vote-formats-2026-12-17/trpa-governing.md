# trpa-governing: TRPA — Governing Board

## Sample
5 minutes documents read, all from TRPA's own text-layer PDFs (pdftotext -layout):
- 2026-07-22, draft. The manifest link is the August 26 agenda (`#page=2`), a 6-page agenda only, not a packet; the "page 7" it cites does not exist in that file. Agenda item 5.A on that agenda is a hyperlink to `Draft-July-22-2026-Governing-Board-Minutes.pdf` (trpa.gov), which I downloaded and extracted (44 pages; text kept in `minutes/trpa-governing/extra/jul22/jul22.txt`, extracted without page markers).
- 2026-08-26, approved ("Final-...-Minutes.pdf", 43 pages), listing PDF.
- 2026-09-23, 2026-10-28, 2026-11-18, draft ("Draft-...-Minutes.pdf", 29, 34 and 20 pages), listing PDFs.
Nothing unreadable. The documents are long (20 to 44 pages) because they are near-verbatim narrative of presentations and public comment (a footer says the first draft is generated with AI from the recording and transcript, then edited by staff); the vote content is a few blocks in the first 3 pages plus any action items further in.

## Roll call
Printed under item 1 "CALL TO ORDER AND DETERMINATION OF QUORUM" as two comma lists of honorific + surname, wrapped over lines:
`Members present: Ms. Aldean, Mr. Rodriguez (for Mr. Aguilar), Mr. Bass, ...` and `Members absent: Ms. Hays`.
- Names: "Ms./Mr. Surname" only, everywhere (roll call, movers, vote lists). No titles (Chair is in the call-to-order sentence: "Chair Ms. Williamson called the meeting to order", "Vice-chair Mr. Hoenigman ...").
- Alternates: `Mr. Tolbert (for Mr. Rice)`, `Ms. Holloway (for Ms. Gustafson)`, `Mr. Rodriguez (for Mr. Aguilar)` (spelled "Rodriquez" throughout the July 22 draft). An absent alternate seat is printed as `Members absent: Ms. Hays, Mr. Tolbert (for Mr. Rice)` (July 22).
- Mid-meeting substitution inside the roll call: `Ms. Laine (Mr. Ferry for Ms. Laine, 11:00 a.m.)` (Nov 18). No other arrival/departure notes seen in the sampled roll calls.
- Remote attendance is not marked (header says "TRPA/ZOOM").
- Ms. Hays (Presidential appointee, non-voting) is in the lists like any member; she was absent at all 5 meetings.
- Draft watermark letters leak into the text as stray short lines ("FT" between the present and absent lists on Oct 28; "T", "AF", "R", "D" on July 22).

## Motions and votes
Each action is a small block: a `Motion:` label line, then `Ms. X made a motion to approve ...` (no seconder is ever recorded), then `Ayes:` (comma list, wrapped), optional `Nays:` and `Absent:` lines, then `Motion carried.` / `Motion Failed.`.
Counts over 5 documents (excluding 5 adjournment motions, which have no vote line):
- 10 motions with a named `Ayes:` list: 5 consent calendars (one per meeting; TRPA consent), 2 TMPO consent calendars (Sep 23, Nov 18), 2 resolutions (Jul 22 7.C, Aug 26 7.A), 1 failed appeal motion (Sep 23 8.A). 4 of these also print `Absent:`; 1 prints `Nays:`.
- 9 procedural motions with no names: approval of minutes ("Motion carried by voice vote." / "Motion carried-voice vote.") and adjourn-as-TRPA/convene-as-TMPO switches ("Mr. Hoenigman moved to adjourn as the TRPA and convene as the TMPO. Motion carried by voice vote."). The minutes motions are sometimes "moved approval of ... as amended" inside a narrative sentence.
- 1 withdrawn motion with no vote (Sep 23: "Ms. Laine withdrew her motion.").
- No abstentions or recusals in the sample; no "unanimous"; no counts.
- Failed motion: Sep 23, `Ayes: Mr. Tolbert` / `Nays:` 13 names / `Motion Failed.` (capital F).
- Consent: one motion for the whole calendar, items listed above it; no per-item exceptions or pulled items in the sample (a committee chair may report a correction to an item description in narrative, Oct 28 6.D).
Validation problems a parser would meet:
- Nov 18: roll call lists `Mr. Rice` present, but both consent votes list `Absent: Ms. Leumer, Mr. Rice, Ms. Williamson` with no departure noted. This would (correctly) fail the attendance check.
- Alternates lose their "(for ...)" in some vote lists (Oct 28 roll call `Mr. Rodriguez (for Mr. Aguilar)`, Ayes `Mr. Rodriguez`) and keep it in others (Aug 26, Sep 23).
- Sep 23 TMPO consent prints `Absent: US Forest Service representative`, a TMPO-only seat not in the TRPA roll call.
- The Ayes list order follows the roll call, so sizes can be checked: Sep 23 appeal 1 aye + 13 nays = 14 present.

## Item numbering
Agenda numbering is Arabic sections with lettered items (6, 7.A, 8.B). Minutes print the section heading with the same number and title (`6. TRPA CONSENT CALENDAR`, `8. APPEAL`) and items as `A. <title>`, generally matching the agenda. Exceptions:
- Aug 26 consent items are printed `1.`, `2.`, `3.` where the agenda has A, B, C.
- Section numbers shift when the agenda adds a TMPO section (Sep 23 and Nov 18 have `7. TMPO CONSENT CALENDAR`, so later sections are 8 to 13); this follows that meeting's agenda.
- Some item headings are file names: `A. Executive Director Status Report.pdf`, `A. Briefing on Biodiversity and Recreation Threshold Updates.pdf`, and on Nov 18 item 8 has only `Best in Basin Awards.pdf` with no letter.
- Indentation of item letters varies (`A.` at column 1, 5 or 6).

## Consistency
Same template and clerk ("Clerk to the Board") in all 5; the motion block (`Motion:` / made a motion / `Ayes:` / `Nays:` / `Absent:` / `Motion carried.`) is identical across documents, draft and approved. Variation is minor: blank lines between vote lines present or not, "Motion carried-voice vote." vs "Motion carried by voice vote.", "Motion Failed." capitalised. Everything else (presentations, comments) is free narrative and would be skipped.

## Same format as
Not `slt-action-minutes` (no `Moved/Seconded:`, no `Yes:`/`No:` lines, no `Action:` result, honorific+surname lists). Very close to `trpa-advisory` (same agency template family: `Members present:` / `Members absent:`, `Ayes:` / `Nays:` lists, "Motion carried/passed"); the APC adds a seconder sentence, `Abstentions:` and "Motion 1:/Motion 2:" labels. One parser could read both with those options.

## Verdict
NEW SIMPLE FORMAT: `trpa-ayes-nays` (shared with trpa-advisory). The vote blocks are explicitly labelled and every recorded action vote names each member, so validation can run on real names, not derived ones. A parser needs: the two roll-call lists with `(for Mr. X)` alternates and the in-list substitution `(Mr. Ferry for Ms. Laine, 11:00 a.m.)`; matching "Ms./Mr. Surname" with and without the "(for ...)" suffix and the Rodriquez/Rodriguez spelling; `Motion:` then "X made a motion to ..." as mover and action text (no seconder); `Ayes:`/`Nays:`/`Absent:` lists wrapped over lines; `Motion carried.` / `Motion Failed.`; ignoring stray watermark lines; item headings `N. TITLE` and `A. Title` (with `.pdf` suffixes and the Aug 26 numeric consent items mapped back to letters, or left as exceptions). Exceptions to expect: voice-vote motions (minutes approval, TRPA/TMPO switches) have no names and should be stored as outcomes only; the Nov 18 roll-call/vote mismatch (Rice); TMPO-only seats ("US Forest Service representative"); the Nov 18 item without a letter. Long narrative between blocks is not a problem because the blocks are anchored by `Motion:` and `Ayes:`.

## Fixture excerpts
Roll call with alternates and a mid-meeting substitution (2026-11-18 draft minutes, `Draft-November-18-Governing-Board-Minutes.pdf`, PDF page 1):
```
1.   CALL TO ORDER AND DETERMINATION OF QUORUM

     Vice-chair Mr. Hoenigman called the meeting to order at 10:17 a.m.

     Members present: Ms. Aldean, Mr. Rodriguez (for Mr. Aguilar), Mr. Bass, Mr. Cannata, Ms.
     Faustinos, Ms. Holloway (for Ms. Gustafson), Mr. Guthreau, Ms. Hill, Mr. Hoenigman, Mr.
     Kieckhefer, Ms. Laine (Mr. Ferry for Ms. Laine, 11:00 a.m.), Mr. Rice

     Members absent: Ms. Hays, Ms. Leumer, Ms. Williamson
```
Consent motion whose Absent list contradicts the roll call above (Rice) (2026-11-18 draft minutes, PDF page 2):
```
    Motion:

    Ms. Laine made a motion to approve the TRPA Consent Calendar.

    Ayes: Ms. Aldean, Mr. Rodriguez, Mr. Bass, Mr. Cannata, Ms. Faustinos, Ms. Holloway, Mr.
    Guthreau, Ms. Hill, Mr. Hoenigman, Mr. Kieckhefer, Ms. Laine

    Absent: Ms. Leumer, Mr. Rice, Ms. Williamson
    Motion carried.
```
Withdrawn motion then a failed split vote (2026-09-23 draft minutes, `Draft-September-23-Governing-Board-Minutes.pdf`, PDF page 20):
```
    Motion:

    Ms. Laine made a motion to deny the appeal and uphold the Executive Director’s decision.

    Mr. St. Michel said the proper procedure on an appeal is for someone who wishes to grant the
    appeal to make a motion to grant it. Any member who agrees with granting the appeal would then
    vote in favor of that motion. Or make no motion at all.

    Ms. Williamson said let’s stay with the original motion to grant the appeal.

    Ms. Williamson asked for a motion to grant the appeal.

    Ms. Laine withdrew her motion.

    Motion:

    Mr. Tolbert made a motion to grant the appeal.

    Ayes: Mr. Tolbert

    Nays: Ms. Aldean, Mr. Aguilar, Mr. Bass, Mr. Cannata, Ms. Faustinos, Ms. Gustafson, Mr. Guthreau,
    Ms. Hill, Mr. Hoenigman, Mr. Kieckhefer, Ms. Laine, Ms. Leumer, Ms. Williamson

    Motion Failed.
```
Voice-vote minutes approval, no names (2026-09-23 draft minutes, PDF page 1):
```
       Ms. Aldean made a motion to approve the August 26, 2026 minutes as presented.
       Motion carried by voice vote.
```
