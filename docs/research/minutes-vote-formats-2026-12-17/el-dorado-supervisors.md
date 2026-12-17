# el-dorado-supervisors: El Dorado County — Board of Supervisors
## Sample
5 minutes documents, all read from the listing PDFs (`eldorado.legistar1.com/.../<id>_M_Board_of_Supervisors_<date>_MINUTES.pdf`, as the export links them): October 20, October 27, November 3, November 17 (approved, "Minutes - Final") and December 1, 2026 (draft). 16 to 23 pages each, all with a text layer. Pages 1-3 of every document are boilerplate (masthead with member list, participation and public-comment rules); the business starts on page 4 (page 3 or 5 when closed session items are printed first). Nothing failed to read. Re-downloading was not possible during the survey: every Legistar host (`eldorado.legistar.com`, `eldorado.legistar1.com`, `webapi.legistar.com`) returned an Akamai "Access Denied" 403 to this environment on 2026-12-17 (not the agent proxy), so the survey used the text already fetched.

## Roll call
Printed once, under "9:00 A.M. - CALLED TO ORDER", as Legistar's generated roll-call block: `Present: 4- Supervisor Laine, Supervisor Parlin, Supervisor Turnboo and Supervisor Ferrero` and `Absent: 1- Supervisor Veerkamp` (count, a dash, then "Supervisor <Surname>" joined by commas and "and"; long lists wrap onto a second indented line). Present in all 5 documents; 3 of 5 have one absence (Veerkamp twice, Ferrero once). No late arrivals, early departures, remote attendance, or alternates appear in the sample (the body has no alternates). The masthead on page 1 lists full names with titles and districts ("Brooke Laine, Chair, District V"), which could seed the roster's full names; the roll call and votes use surnames only.

## Motions and votes
Every motion is Legistar's generated block: `A motion was made by Supervisor <A>, seconded by Supervisor <B> to <action text>` followed by `Yes: N- <surnames>`, then `Noes: N- <surnames>` and `Absent: N- <surnames>` when non-empty (no "Supervisor" prefix in vote lines). Every member is named on every motion.
- 21 motions in 5 documents, all with named votes: 19 unanimous among those present, 2 split (`Noes: 1- Laine`, October 20 item 29; `Noes: 1- Parlin`, November 17). No abstentions, recusals, or failed motions in the sample (Legistar would print `Abstain:`/`Recused:` lines in the same block; the Planning Commission sample shows `Abstained:`).
- Consent calendar: one motion under "APPROVAL OF THE CONSENT CALENDAR" (5 of the 21), with the action text naming changes ("Continue items 1, 19 and 27 to October 27, 2026"); each consent item then ends with `This matter was Approved on the Consent Calendar.` or `This matter was Approved and Resolution 166-2026 was Adopted upon Approval of the Consent Calendar.` (about 90 of the 96 "This matter was ..." result lines in the sample) or `... Continued to October 27, 2026 upon Approval of the Consent Calendar.` No per-item vote exceptions in the sample.
- Items with no vote: `No Action Reported.`, `This matter was Continued ...`, `This matter was Continued off Calendar.`, `The Board received and filed a presentation on ...`.
- Closed session: 3 reported actions are narrative, not blocks: `On a 5-0 vote, the Board authorized ...` (twice, October 27) and `On a 3-1 vote with Supervisor Parlin voting No and Supervisor Ferrero being absent, the Board voted to accept ...` (December 1).
- Public comment speakers are printed as initials and surnames ("Public Comment:" followed by initials and surnames): fixtures must replace them.

## Item numbering
Each item is `<n>. <file number> <title>` ("23. 26-0984 Supervisor Laine recommending the Board: ..."), the agenda's own number and Legistar file number, in agenda order, with section headings (CLOSED SESSION, CONSENT CALENDAR, DEPARTMENT MATTERS, time-certain HEARING) between them. Numbers and titles are the agenda's (both documents are generated from the same Legistar records). Two wrinkles: addendum items are reprinted after `ADJOURNED AT ...` under an `ADDENDUM` heading (October 20 reprints item 1; October 27 prints closed session item 28 and consent item 29 there), and an item may appear twice (October 20 item 1). The file number gives a second key besides number and title.

## Consistency
Identical across all 5 documents: one Legistar-generated template, the same clerk's office, the same block labels and spacing. Only the action text inside each motion is free text.

## Same format as
Not `slt-action-minutes` (different labels: "A motion was made by ..., seconded by ..." and `Yes: N- names` vs SLT's `Moved/Seconded: A/B` and `Yes:` lines). Same generated template as `el-dorado-planning` (one parser reads both; Planning prefixes vote names with "Commissioner" and sometimes omits the roll call). Probably the same as any other Legistar "Minutes - Final" report from a body whose clerk records votes in Legistar; none other in this group (Washoe writes its own minutes).

## Verdict
NEW SIMPLE FORMAT: `legistar-minutes`. The roll call, every motion's mover and seconder, and every member's vote are printed as fixed labelled blocks, so a parser needs: the `Present:/Absent:` block (with wrapped lines and "Supervisor " prefixes stripped); item headings `<n>. <yy-nnnn>`; for each motion block, `A motion was made by ... seconded by ... to` up to the first `Yes:`; `Yes:/Noes:/Abstain(ed):/Recused:/Absent:` lines with counts that must equal the names; the consent motion applied to items whose last line says "on the Consent Calendar" / "upon Approval of the Consent Calendar"; and stopping at `ADJOURNED AT` (or de-duplicating the addendum reprint). Exceptions to expect: closed-session narrative votes ("On a 3-1 vote with Supervisor Parlin voting No ..."), which are outside the block format, and any future consent item pulled and voted separately (none in the sample). The Legistar Web API may carry the same votes directly (see legistar-api.md; it could not be reached from here).

## Fixture excerpts
October 20, 2026, Minutes - Final, PDF page 4 (roll call):
```
9:00 A.M. - CALLED TO ORDER

                      Present:   4-   Supervisor Laine, Supervisor Parlin, Supervisor Turnboo and Supervisor Ferrero

                      Absent:    1-   Supervisor Veerkamp
```

October 20, 2026, Minutes - Final, PDF page 17 (ordinary motion):
```
    23. 26-0984                 Supervisor Laine recommending the Board:
                                1) Approve and authorize the Chair to sign a Proclamation recognizing
                                October 23, 2026, as Deputy Brian "Ish" Ishmael Day; and
                                2) Authorize an exception to Board of Supervisors Policy F-4-Lowering
                                of Flags, to honor the ultimate sacrifice given of Deputy Brian Ishmael
                                by lowering our County Flag each year on October 23rd.

                                FUNDING: N/A
                                Supervisor Laine read the Proclamation.

                                A motion was made by Supervisor Parlin, seconded by Supervisor Ferrero to
                                Approve this matter.

                         Yes:   4-   Laine, Parlin, Turnboo and Ferrero

                      Absent:   1-   Veerkamp
```

October 20, 2026, Minutes - Final, PDF page 21 (split vote, item 29, after the hearing text):
```
                                Supervisor Laine opened the public hearing and upon hearing from staff and
                                the public closed the hearing.

                                A motion was made by Supervisor Parlin, seconded by Supervisor Turnboo to:
                                1) Find Ordinance 5269 exempt from the California Environmental Quality Act
                                (CEQA) under Sections 15060(c)(2) and 15378 of the CEQA Guidelines; and
                                2) Approve and adopt Ordinance 5269 (Attachment B), amending Section
                                130.41.100.4.C of Title 130 of the El Dorado County Ordinance to remove the
                                ability to reduce setbacks for commercial cannabis outdoor/mixed-light
                                cultivation as detailed in the Ordinance (Alternative A).

                         Yes:   3-   Parlin, Turnboo and Ferrero

                       Noes:    1-   Laine

                      Absent:   1-   Veerkamp
```

December 1, 2026, Minutes (draft), PDF page 6 (closed session narrative vote, the exception case):
```
    3.     26-1847     Pursuant to Government Code Section 54957- Public Employment.
                       Title: Director of Planning & Building.
                       On a 3-1 vote with Supervisor Parlin voting No and Supervisor Ferrero being
                       absent, the Board voted to accept the notice of retirement submitted by Karen
                       Garner, Director of Planning and Building, with a retirement date of May 28,
                       2027.
```
