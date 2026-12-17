# douglas-planning: Douglas County — Planning Commission
## Sample
Three minutes documents, all approved, all listing PDFs from the Douglas County Granicus MinutesViewer, all with a text layer:
- 2026-07-14 (59 pages; header "APPROVED AUGUST 11, 2026")
- 2026-08-11 (21 pages)
- 2026-10-13 (54 pages)

No drafts were in the sample. Why the PDFs are long: they are minutes alone, with no attachments. Every page carries the header "DOUGLAS COUNTY PLANNING COMMISSION / MEETING OF <DATE>" and a date footer, and each ends with "There being no further business to come before the Planning Commission, the meeting adjourned at ...". The length is transcription: "When applicable, the minutes below have been transcribed", with 158 to 451 "<Title> <Name> speaks:" turns per document, including full public comment.

## Roll call
Same list layout as the Board of Commissioners. Under "CALL TO ORDER" (unnumbered here), `COMMISSIONERS PRESENT:` lists one member per line as full name, comma, title:
```
Paul A. Bruno, Chair
Maureen Casey, Vice Chair
Kirk E. Walder, Member
...
```
Then `STAFF PRESENT:`.
- Titles: Chair, Vice Chair, Member.
- Middle initials are printed inconsistently ("Kirk E. Walder" with a period; "Laurie K Lile", "James R McKalip" without). "Daniel M St. John" has a two-word surname with a period.
- All six members were present at all three meetings: no absences, late arrivals, departures, remote attendance, or alternates in the sample. The Board of Commissioners minutes show the forms these would take ("COMMISSIONERS ABSENT:", "- via Zoom").
- The transcript calls members "Member McKalip", "Vice Chairwoman Casey", "Chairman Bruno".

## Motions and votes
The same vote table as the Board of Commissioners:
```
MOTION TO: <text>; carried.
  RESULT:
  MOVER:
  SECONDER:
  AYES:
  NAYES:
  ABSTAIN:
```
Each line names members in full. An item without a vote gets `RESULT: PRESENTATION HELD.` or `RESULT: CONTINUED` with no MOTION TO.

Counts:
- 15 vote tables (07-14: 5, 08-11: 4, 10-13: 6). They hold 14 distinct motions, because one motion is printed twice (see below). There are also 2 result-only lines: 1 PRESENTATION HELD (07-14, item 3) and 1 CONTINUED (10-13, item 3).
- 13 tables `APPROVED [UNANIMOUS]`. One of them has an `ABSTAIN: Paul A. Bruno` line (07-14 minutes approval; he had been absent from the meeting being approved). So "[UNANIMOUS]" again means "no nays", not "all yes".
- 2 failed, split motions (10-13, item 4, a cell tower design review): `RESULT: DENIED`, `AYES` 3 / `NAYES` 3 (a tie), and `AYES` 2 / `NAYES` 4. The first still ends its MOTION TO text with "; carried." while RESULT says DENIED, so the RESULT line, not the motion text, gives the outcome.
- Every member's vote is named; no counts-only or derived votes are needed.
- Items heard together: on 10-13, item 2 says "Public Hearings Item 2 was heard and discussed with Public Hearings Item 1." The single motion covering both ordinances is printed in full twice: once under item 1 (page 15) and again after item 2's heading (page 16). Item 4 "was heard before Public Hearings Item 1" but is printed in agenda order.
- 6 of the 14 motions (approval of the agenda and approval of minutes, at every meeting) sit under unnumbered headings ("APPROVAL OF AGENDA", "APPROVAL OF MINUTES"). The stored agenda numbers only the public hearing items, so these would fall outside any numbered item.
- No consent calendar in this body's sample. No recusals.

## Item numbering
Only public hearing items are numbered ("1.", "2.", ...) and they match the stored agenda's numbers (1 to 4) and text: the minutes reprint the agenda text, "For possible action. Discussion on ...". Procedural sections are unnumbered capitals ("APPROVAL OF AGENDA", "PUBLIC HEARINGS", "PUBLIC COMMENT", "ADJOURNMENT").

Two hazards for a heading parser:
- "PUBLIC COMMENT" also appears as a sub-heading inside an item, before that item's motion (08-11, item 2's motion follows a "PUBLIC COMMENT" sub-heading), so it must not end the item.
- The transcript contains numbered sentences ("6. And I just want to be clear ...", 07-14 page 47).

## Consistency
The tables are identical across the three documents and identical to the Board of Commissioners' and the joint meeting's. Only label column widths and the AYES wrap differ. The transcript between tables is free-form.

## Same format as
Same as `douglas-commissioners` and `douglas-transportation`. One parser reads all three. Not `slt-action-minutes`.

## Verdict
NEW SIMPLE FORMAT: `granicus-vote-table` (shared with `douglas-commissioners` and `douglas-transportation`).

Every vote is named in a rigid table; the roll call is a short list; the RESULT line gives the outcome (APPROVED, DENIED, CONTINUED, PRESENTATION HELD). In the sample nothing about the votes would need Claude.

Planning-specific needs:
- trust RESULT over the "; carried." text;
- read ABSTAIN;
- treat a motion printed twice, under consecutive items whose text says they were "heard and discussed with" each other, as one motion covering both items (otherwise it is stored twice);
- not end an item at a "PUBLIC COMMENT" sub-heading.

The approval-of-agenda and approval-of-minutes motions have no numbered agenda item. Under the current design they would be logged as vote text outside a numbered item and not stored, unless the format maps those two headings to an item. That loss is acceptable but should be a decided default.

## Fixture excerpts
2026-07-14 approved minutes, listing PDF, PDF page 1 (roll call):
```
CALL TO ORDER
The meeting was called to order at 1:00 PM.

COMMISSIONERS PRESENT:
Paul A. Bruno, Chair
Maureen Casey, Vice Chair
Kirk E. Walder, Member
Laurie K Lile, Member
Daniel M St. John, Member
James R McKalip, Member

STAFF PRESENT:
Tom Dallaire, Community Development Director
AJ Hames, Deputy District Attorney
```

2026-07-14 approved minutes, listing PDF, PDF page 3 (ordinary motion, with an abstention under "[UNANIMOUS]"):
```
MOTION TO: Approve the minutes of the May 12, 2026 meeting of the Planning Commission; carried.
  RESULT:                  APPROVED [UNANIMOUS]
  MOVER:                   Maureen Casey, Vice Chair
  SECONDER:                James R McKalip, Member
  AYES:                    Maureen Casey, Kirk E. Walder, Laurie K Lile, Daniel M St. John,
                           James R McKalip
  ABSTAIN:                 Paul A. Bruno
```

2026-10-13 approved minutes, listing PDF, PDF page 46 (failed tie vote whose motion text still says "carried"):
```
MOTION TO: Approve Major Design Review application DP 26-0042, subject to conditions in the Staff
Report based on the ability to make the required findings pursuant to 20.614.040 A-H listed in the Staff
Report; carried.
  RESULT:                    DENIED
  MOVER:                     Kirk E. Walder, Member
  SECONDER:                  Maureen Casey, Vice Chair
  AYES:                      Maureen Casey, Kirk E. Walder, James R McKalip
  NAYES:                     Paul A. Bruno, Laurie K Lile, Daniel M St. John
```

2026-10-13 approved minutes, listing PDF, PDF pages 15 to 16 (items heard together: the same motion is printed under item 1 on page 15 and again after item 2's heading on page 16):
```
2.    For possible action. Discussion on Ordinance 2026-1674, a Zoning Text Amendment amending
      Douglas County Code, Title 20, by revising Chapter 20.440, adding definitions applicable to
      the Chapter, revising the conditions that apply to density bonus and affordable housing
      agreements, and modifying the findings required for approval of such agreements.

Public Hearings Item 2 was heard and discussed with Public Hearings Item 1.
```
```
MOTION TO: Recommend approval of Ordinance 2026-1673 and Ordinance 2026-1674 with clarifying
language to the Board of County Commissioners based on the ability to meet the findings, as set forth in
the Staff Report, presentations, and Planning Commission discussion; carried.
     RESULT:                 APPROVED [UNANIMOUS]
     MOVER:                  Daniel M St. John, Member
     SECONDER:               James R McKalip, Member
     AYES:                   Maureen Casey, Kirk E. Walder, Paul A. Bruno, Laurie K Lile,
                             Daniel M St. John, James R McKalip
```
