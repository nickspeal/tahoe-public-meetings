# douglas-commissioners: Douglas County — Board of Commissioners
## Sample
Five minutes documents, all read in full from text (no scans):
- 2026-10-01, approved (header "APPROVED NOVEMBER 5, 2026"), listing PDF via the Granicus MinutesViewer, 29 pages.
- 2026-10-15, approved, listing PDF, 66 pages.
- 2026-11-05, approved, listing PDF, 26 pages.
- 2026-11-13 special meeting, draft ("DRAFT" at top), December 17, 2026 agenda packet: the minutes are packet pages 7 to 18 (12 pages). The extracted range (7 to 31) runs on into the November 19 draft minutes (pages 19 to 31), which were not counted twice.
- 2026-11-19, draft, same December 17 packet, pages 19 to 39 (21 pages); pages 40 onward are agenda item cover pages ("AGENDA ITEM NO. 7. ... COVER PAGE"), not minutes.

Why the PDFs are long: they are minutes alone, with no attachments. Every page carries the running header "DOUGLAS COUNTY BOARD OF COMMISSIONERS / MEETING OF <DATE>" and a date footer, and each document ends with the adjournment time and signature block ("Respectfully submitted ... ATTEST"). The length comes from transcription: the opening paragraph says "When applicable, the minutes below have been transcribed", and the body is a near-verbatim transcript ("Chairman Gardner speaks:", 113 to 375 speaker turns per document) with the agenda item text reprinted and a structured vote table after each action.

## Roll call
Printed at the top under "1. CALL TO ORDER" (unnumbered "CALL TO ORDER" at the November 13 special meeting) as a list, one member per line, full name, comma, title:
- `COMMISSIONERS PRESENT:` then `Mark Gardner, Chair`, `Nathan E Tolbert, Vice Chair`, `Wesley Rice, Commissioner – via Zoom`, and so on. Remote attendance is a suffix on the line: "– via Zoom", "- via Zoom", or "Commissioner- via Zoom" (dash style varies).
- `COMMISSIONERS ABSENT:` appears only when someone is absent (November 19: `Mark Gardner, Chair`).
- `STAFF PRESENT:` follows, in the same "Name, Title" form. It matters for votes: the Sheriff (Dan Coverley) sits on the Liquor Board and votes on liquor items, but he is listed only under STAFF PRESENT.
- Late arrivals: October 1 lists Commissioner Hales as present, but she joined later. A one-line note in the body records it ("Commissioner Hales joined the meeting via Zoom.", page 8). The four votes before it list four AYES.
- Early departures: no structured note. On October 15, Commissioner Rice is missing from the last vote (item 13) and the only trace is in the transcript after the vote ("I would normally go to Commissioner Rice but he's out right now").
- No alternates (elected board).
- Names in roll call and votes are full names with a middle initial and no period ("Nathan E Tolbert"). The transcript uses titles and surnames ("Vice Chairman Tolbert", "Commissioner Rice").

## Motions and votes
Every action is a fixed-layout vote table after the transcript of the item:
```
MOTION TO: <motion text>; carried.
     RESULT:     APPROVED [UNANIMOUS]
     MOVER:      <Full Name>, <Title>
     SECONDER:   <Full Name>, <Title>
     AYES:       <Full Name>, <Full Name>, ...
     NAYES:      <Full Name>        (only when someone voted no)
```
Every member's vote is named. Items with no vote get a one-line `RESULT: PRESENTATION HELD` (or "PRESENTATION HELD.") with no MOTION TO.

Counts over the 5 documents, with each draft counted only within its own page range:
- 31 motions (10-01: 7, 10-15: 8, 11-05: 7, 11-13: 2, 11-19: 7), plus 17 "PRESENTATION HELD" results (10-01: 4, 10-15: 7, 11-05: 3, 11-13: 0, 11-19: 3).
- 30 have `RESULT: APPROVED [UNANIMOUS]` or `ADOPTED [UNANIMOUS]`. 1 is split: November 5, item 13.1, `RESULT: APPROVED` with `AYES:` 4 and `NAYES: Wesley Rice`.
- "[UNANIMOUS]" means no one voted no. It does not mean every member voted. In 12 of the 30 unanimous motions, AYES names fewer than the five commissioners:
  - 7 on November 19 (Gardner absent per roll call; consistent);
  - 4 on October 1 (before Hales joined; the "joined the meeting" note places them);
  - 1 on October 15, item 13 (Rice out; only the transcript shows it).
- Liquor Board items (agenda item 7 between "RECESS AS BOARD ... CONVENE AS DOUGLAS COUNTY LIQUOR BOARD" and "ADJOURN AS ..."): 4 motions where AYES adds `Dan Coverley`, the Sheriff, who is not in COMMISSIONERS PRESENT (10-01: 1, 10-15: 2, 11-19: 1). On November 5 the Sheriff was not present and the liquor vote lists the five commissioners.
- No ABSTAIN, RECUSED, or ABSENT lines in this body's sample. A disclosure (November 5 consent item O, by the County Manager, a non-voter) appears only in the transcript.
- Consent calendar: one table under the heading "CONSENT CALENDAR", printed before "9. CONSENT ITEMS" and the lettered items A, B, C, and so on. The motion text names what it covers ("Approve the Consent Calendar Items A-H"; November 5: "Approve the Consent Calendar with the notation of the omission of Item E listed on the agenda and Items L and N pulled from the agenda"). There are no per-item vote exceptions. "10. ITEM(S) PULLED FROM THE CONSENT AGENDA WILL BE HEARD AT THIS TIME" was "- none" or empty in every sample.
- Failed motions: none in this body's sample (the Planning Commission sample shows `RESULT: DENIED` in the same layout).
- Each "MOTION TO" text ends "; carried."

## Item numbering
Minutes print the agenda's own numbering and full agenda text: "4. APPROVAL OF AGENDA", "5. For possible action. Discussion to approve the minutes ...", "6. RECESS AS ...", "7." (Liquor Board item), "9. CONSENT ITEMS" with letters A–U, then "11.1", "11.2", "12", "13.1", "13.2", and so on. This matches the stored agenda (`9.A` ... `9.U`, `11.1`, `13.2`), including the procedural numbered items (call to order, pledge, public comment). No renumbering seen. The transcript itself contains numbered sentences and lists, so a heading must be confirmed against the agenda title, as `slt-action-minutes` already does. The vote table comes after a long transcript, sometimes many pages after the heading (October 15, item 12: heading around page 39, motion on page 59).

## Consistency
The vote tables are identical across all five documents, approved and draft alike. Only the label column width differs, and the AYES list wraps onto an indented continuation line ("Nathan" / "E Tolbert"). The page header and footer are constant (one header misspelled "COMMISISONERS" on November 13). No vote table splits across a page in the sample. The transcript between tables is free-form, but the parser never needs it except for presence notes.

## Same format as
Not `slt-action-minutes`. Everything differs: the list roll call (not sentences), a "MOTION TO / RESULT / MOVER / SECONDER / AYES / NAYES" table (not `Action: Moved/Seconded:` with `Yes:`/`No:` lines), full names, and the result before the votes. The same table and roll-call layout is used by `douglas-planning` and `douglas-transportation` (all Douglas County Granicus minutes). One parser would read all three, and likely any other Granicus client using this minutes template.

## Verdict
NEW SIMPLE FORMAT: `granicus-vote-table` (shared with `douglas-planning` and `douglas-transportation`).

The vote tables are rigid, and every vote is named, so per-member votes need no derivation. A parser needs to handle:
- the list roll call with "PRESENT" and "ABSENT" sections and "- via Zoom" suffixes;
- full names with middle initials, keyed consistently (surname-only matching is enough within this board);
- AYES/NAYES continuation lines and the page footer date;
- "PRESENTATION HELD" as an action without a vote;
- the consent table placed before the "CONSENT ITEMS" heading, covering lettered items less those named as omitted or pulled in the motion text;
- headings confirmed against agenda titles, because the transcript contains numbered sentences.

Expected exceptions under current validation:
1. Liquor Board votes, where the Sheriff votes without being in the members' roll call. About 1 in 8 motions. Read STAFF PRESENT for the Sheriff, or treat the Liquor Board as an ex-officio addition the format knows.
2. Unanimous motions whose AYES omit a member who stepped out without a structured note (1 in 31; October 15, item 13). These should stay exceptions; inventing "absent" would be a guess.

The October 1 late arrival is handled by the existing "joined the meeting" presence rule.

## Fixture excerpts
2026-11-19 draft minutes, December 17, 2026 agenda packet, PDF page 19 (roll call with an absent member and remote attendance):
```
1. CALL TO ORDER
The meeting was called to order at 10:00 AM.

COMMISSIONERS PRESENT:
Nathan E Tolbert, Vice Chair
Wesley Rice, Commissioner - via Zoom
Danny Tarkanian, Commissioner - via Zoom
Sharla Hales, Commissioner

COMMISSIONERS ABSENT:
Mark Gardner, Chair

STAFF PRESENT:
Dan Coverley, Sheriff
Jenifer Davidson, County Manager
Doug Ritchie, Chief Civil Deputy District Attorney
Amber Lane, Deputy Clerk
```

2026-10-01 approved minutes, listing PDF, PDF page 3 (ordinary motion):
```
5.    For possible action. Discussion to approve the minutes of the regular meeting on September
      3, 2026, of the Board of County Commissioners.

MOTION TO: Approve the minutes of the regular meeting on September 3, 2026, of the Board of
County Commissioners; carried.
     RESULT:              APPROVED [UNANIMOUS]
     MOVER:               Wesley Rice, Commissioner
     SECONDER:            Danny Tarkanian, Commissioner
     AYES:                Wesley Rice, Mark Gardner, Danny Tarkanian, Nathan E Tolbert
```

2026-11-05 approved minutes, listing PDF, PDF page 20 (split vote; the only one in the sample):
```
MOTION TO: Approve the renewal of employee and retiree medical insurance and binding coverage
with Anthem for calendar year 2027 at a 19.5 percent premium increase for both the high deductible
health plan and preferred provider organization plan and authorize the Human Resources Director to
execute any required agreements and documents to bind coverage; carried.
  RESULT:                   APPROVED
  MOVER:                    Nathan E Tolbert, Vice Chair
  SECONDER:                 Danny Tarkanian, Commissioner
  AYES:                     Sharla Hales, Mark Gardner, Danny Tarkanian, Nathan E Tolbert
  NAYES:                    Wesley Rice
```

2026-10-15 approved minutes, listing PDF, PDF page 63 (hardest case: "[UNANIMOUS]" with four AYES while the roll call lists five present, and no departure note; Rice is not named anywhere in the table):
```
MOTION TO: Adopt Ordinance 2026-1672, an ordinance creating Chapter 20.850 of the Douglas
County Code, pertaining to Art in Public Places; and a zoning text amendment to Section 20.660.050(N)
of the Douglas County Code, decategorizing “murals” as a “use of community significance” based on the
ability to make the required findings as demonstrated in the Staff Report, presentations, Public Comments,
and the unanimous recommendation of the Planning Commission and discussion by the County
Commissioners; carried.
  RESULT:                  ADOPTED [UNANIMOUS]
  MOVER:                   Mark Gardner, Chair
  SECONDER:                Sharla Hales, Commissioner
  AYES:                    Sharla Hales, Mark Gardner, Danny Tarkanian, Nathan E Tolbert
```
