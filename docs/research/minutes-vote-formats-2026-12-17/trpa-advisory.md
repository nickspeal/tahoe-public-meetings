# trpa-advisory: TRPA — Advisory Planning Committee

## Sample
3 minutes documents read, all draft, all TRPA text-layer PDFs (pdftotext -layout):
- 2026-03-11 and 2026-05-13: the manifest links are the next meeting's agenda (May 13 and July 8, `#page=1`, 4 pages each, agenda only; the "page 5" they cite is not in that file and the agenda PDFs carry no link to the minutes). I found the minutes on trpa.gov at the same naming pattern as the July 8 file: `DRAFT-March-11-2026-APC-Minutes.pdf` (51 pages) and `DRAFT-May-13-2026-APC-Minutes.pdf` (40 pages); extracted with page markers to `minutes/trpa-advisory/extra/links/March-11.txt` and `May-13.txt`. A future pipeline would need the same guess or the meeting-materials page; the agenda link alone does not reach them.
- 2026-07-08: listing PDF `DRAFT-July-8-2026-APC-Minutes.pdf` (32 pages).
Documents are long, near-verbatim narrative (presentations slide by slide, every commissioner's remarks); vote content is a handful of short blocks.

## Roll call
Under `I. CALL TO ORDER AND DETERMINATION OF QUORUM`, two comma lists, honorific + surname, wrapped:
`Members present: Mr. Alling, Mr. Altman (arr. 9:42. a.m.), Ms. Carr, ...` / `Members absent: Mr. Hill, Chief Drennan`.
- Names are "Mr./Ms. Surname", plus two title-style names: `Chief Drennan`, `Chairman Smokey` (Washoe Tribe seat).
- Alternates: `Mr. Hitchcock (for Mr. Thomas)` (Mar 11), `Ms. Sullivan (for Ms. Ferris)` (Jul 8); later in the same document Hitchcock appears without the suffix, and on May 13 and Jul 8 Hitchcock is listed bare.
- Late arrivals inside the present list: `(arr. 9:39 a.m.)` (3 members on Jul 8). Early departure only in narrative after the vote: "Chair Ferry advised that Commissioner Alling had to leave early, but had requested that his support for the project and motion was noted."
- Remote attendance not marked (meetings are "Zoom").
- Mar 11 lists `Mr. Teshara` both present and absent (clerical error).

## Motions and votes
Block form: optional `Motion:` / `Motion 1:` / `Motion 2:` label, `Mr. X made a motion to ...` or `Mr. X moved to ...`, a separate sentence `Ms. Y seconded the motion.`, then `Ayes:` list, optional `Nays:` and `Abstentions:` lists, then `Motion passed.`
Counts over 3 documents (excluding 3 adjournments "Mr. Young moved to adjourn.", which have no vote):
- 3 approvals of minutes: mover + seconder, `Abstentions:` list (2 of 3) and `Motion passed.`, with no Ayes list (the yes votes are implied: all present minus abstentions).
- 5 action motions with named `Ayes:` (May 13: 4, two per code amendment item, labelled Motion 1/Motion 2; Jul 8: 1). 1 has `Abstentions: Mr. Erlich`, 1 has `Nays: Ms. Sullivan`.
- Mar 11 had no action items (two informational planning items).
- No recusals, no failed motions, no "unanimous", no counts, no consent calendar (the APC agenda has none).
Validation problems a parser would meet:
- May 13 4.B Motion 1 and Motion 2 each list 12 ayes when 14 are present; Mr. Young and Ms. Ferris are missing with no departure noted.
- Jul 8 4.C: 13 ayes + 1 nay = 14 of 17 present; Alling's early departure is reported only after the vote, Drew and Chairman Smokey are unaccounted for.
- Arrivals ("arr. 9:42") would have to be placed against motions; the minutes approval happens before the late arrivals.
So named lists are explicit, but a third of action motions would fail the "every member present votes" check as written.

## Item numbering
Agenda: Arabic sections 1 to 7, items 4.A, 4.B, 4.C. Minutes mix numerals: sections I, II, III (and IV on Mar 11) are Roman, then `4.B.`, `5.`, `6.`, `7.` Arabic in the same document (Jul 8 has `I.` then `2.`, `3.`). Items are announced as `Agenda Item No. 4.A. <title>` (also `Agenda Item No 4.A.` without period, `Agenda Item No. IV.A.`), sometimes with the number repeated at the margin (`4.B.   Agenda Item No. 4.B. ...`). The item number in the "Agenda Item No." phrase matches the agenda; Roman section numerals map 1:1 to agenda sections. Section 3 is titled "DISPOSITION OF MINUTES" where the agenda says "APPROVAL OF MINUTES".

## Consistency
Same template in all 3 (header "Meeting Minutes", Members present/absent, mover/seconder sentences, Ayes/Nays/Abstentions, "Motion passed."). Minor variation in the numerals, "made a motion" vs "moved", and label lines. Ayes lists are in a different order each motion (not roll-call order).

## Same format as
Same family as `trpa-governing` (Members present/absent lists, `Ayes:`/`Nays:` lists of "Mr./Ms. Surname"); differs by recording a seconder sentence, using `Abstentions:`, `Motion passed.` rather than `Motion carried.`, and the "Agenda Item No. X.Y." item anchor. One parser can read both with small options. Not `slt-action-minutes`.

## Verdict
NEW SIMPLE FORMAT: `trpa-ayes-nays` (shared with trpa-governing). The vote blocks are labelled and name members, so a deterministic parser is straightforward: roll-call lists with `(for Mr. X)` and `(arr. h:mm a.m.)` annotations, mover from "made a motion to"/"moved to", seconder from "Y seconded the motion.", `Ayes:`/`Nays:`/`Abstentions:` wrapped lists, `Motion passed.`, item anchor `Agenda Item No. 4.B.` with mixed Roman/Arabic section numbers. Expected exceptions: minutes approvals that list only abstentions (could be derived as "all present minus abstentions" only if arrivals are placed, otherwise outcome only); action votes whose lists are shorter than the roll call with no departure noted (2 of 5 action items in the sample); the Mar 11 present-and-absent contradiction. Low volume (about one action item per meeting, many meetings with none).

## Fixture excerpts
Roll call with alternate and late arrivals (2026-07-08 draft minutes, `DRAFT-July-8-2026-APC-Minutes.pdf`, PDF page 1):
```
I.     CALL TO ORDER AND DETERMINATION OF QUORUM

       Chair Ferry called the meeting to order at 9:32 a.m.

       Members present: Mr. Alling, Mr. Altman (arr. 9:42. a.m.), Ms. Carr, Mr. Drew, Mr. Erlich, Mr.
       Ferry, Ms. Sullivan (for Ms. Ferris), Ms. Foster, Ms. Jacobsen, Mr. Letton, Ms. Moroles-O’Neil,
       Ms. Sibr, Mr. Swenson, Mr. Teshara (arr. 9:39 a.m.), Mr. Hitchcock (arr. 9:40 a.m.), Chairman
       Smokey, Mr. Young

       Members absent: Mr. Hill, Chief Drennan
```
Minutes approval with abstentions and no Ayes list (2026-07-08 draft minutes, PDF page 1):
```
3.     DISPOSITION OF MINUTES

       Ms. Carr moved approval of the May 13, 2026, meeting minutes.
       Ms. Foster seconded the motion.

       Abstentions: Ms. Sullivan, Mr. Alling

       Motion passed.
```
Two motions on one item, one with an abstention (2026-05-13 draft minutes, `DRAFT-May-13-2026-APC-Minutes.pdf`, PDF page 17):
```
      Motion 1:

      Mr. Hitchcock made a motion to recommend that the TRPA Governing Board approve the
      required findings (Attachment A), including a Finding of No Significant Effect, for adoption of
      proposed amendments to Chapters 37 and 90 of the TRPA Code of Ordinances.

      Mr. Young seconded the motion.

      Ayes: Mr. Letton, Mr. Swenson, Ms. Moroles-O’Neil, Mr. Hitchcock, Mr. Altman, Mr. Erlich, Ms.
      Jacobsen, Mr. Teshara, Ms. Carr, Mr. Young, Ms. Foster, Ms. Sibr, Ms. Ferris, Mr. Ferry.

      Motion passed.


      Motion 2:

      Mr. Hitchcock made a motion to recommend that the Governing Board adopt Ordinance 2026-
      __ (Attachment B), amending Chapters 37 and 90 of the TRPA Code of Ordinances.

      Mr. Young seconded the motion.

      Ayes: Ms. Foster, Ms. Ferris, Ms. Sibr, Mr. Young, Mr. Teshara, Ms. Carr, Mr. Altman, Ms.
      Jacobsen, Mr. Swenson, Ms. Moroles-O’Neil, Mr. Hitchcock, Mr. Letton, Mr. Ferry

      Abstentions: Mr. Erlich

      Motion passed.
```
Split vote where the lists do not cover everyone present, and a departure noted after the vote (2026-07-08 draft minutes, PDF pages 30 to 31):
```
      Ms. Foster moved to approve the Community Design Standards Scoping Project work plan, as
      presented and contained in the staff report, that also contemplates the points summarized in
      the minutes above, that resulted from APC Member discussion of Agenda Item No. 4.C. in the
      July 8, 2026 APC Agenda.

===== PDF page 31 =====
ADVISORY PLANNING COMMISSION
July 8, 2026


        Mr. Teshara seconded the motion.


        APC Discussion:

        Ms. Sullivan requested Mr. Hester to read the portion addressing local government
        involvement. Mr. Hester identified the item as “direct meetings with local government staffs.”

        Ayes: Mr. Letton, Mr. Swenson, Ms. Moroles-O’Neil, Mr. Hitchcock, Mr. Altman, Mr. Erlich, Ms.
        Jacobsen, Mr. Teshara, Ms. Carr, Mr. Young, Ms. Foster, Ms. Sibr, Mr. Ferry

        Nays: Ms. Sullivan

        Motion passed.
```
