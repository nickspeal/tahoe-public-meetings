# el-dorado-planning: El Dorado County — Planning Commission
## Sample
5 minutes documents, all from the listing PDFs (`eldorado.legistar1.com/.../<id>_M_Planning_Commission_<date>_MINUTES.pdf`): September 10, September 24, October 8, October 22 (approved) and November 12, 2026 (draft, headed "Minutes - Draft"). 5 to 7 pages each, all with a text layer; pages 1-3 are boilerplate (masthead with member list, participation instructions, public-comment protocols) and the business starts on page 4. All five were read from the text already fetched; Legistar hosts returned an Akamai 403 to this environment on 2026-12-17, so nothing could be re-downloaded.

## Roll call
Under "9:00 A.M. - CALL TO ORDER & ROLL CALL", after "Chair Frega called the meeting to order at 9:00 A.M.", the Legistar roll-call block: `Present: 4- Commissioner Frega, Commissioner Spaur, Commissioner Williams and Commissioner Costello` / `Absent: 1- Commissioner Hansen`. Printed in only 3 of 5 documents (September 10, October 22, November 12); on September 24 and October 8 the heading is followed by the call to order and no Present/Absent lines. In those two, attendance can only be recovered from the vote blocks (each lists every member as Yes/Noes/Abstained/Absent). Names are "Commissioner <Surname>" (the presiding officer too); the masthead gives full names, titles and districts. No late arrivals, departures, remote attendance or alternates in the sample. Disclosures ("Chair Frega and Commissioners, Spaur, Costello, and Williams each disclosed that they had visited the site") are narrative and do not affect votes.

## Motions and votes
Same generated block as the Board of Supervisors: `A motion was made by Commissioner <A>, seconded by Commissioner <B>, to <action>` then `Yes: N- Commissioner ...`, `Noes: N- ...`, `Absent: N- ...`, `Abstained: N- ...`; vote names keep the "Commissioner" prefix.
- 10 motions in 5 documents, all with every member named: 8 unanimous among those present, 1 split (`Noes: 1- Commissioner Frega`, October 8, a denial of a conditional use permit), 1 with an abstention (`Abstained: 1- Commissioner Frega` on the September 24 consent calendar, the approval of minutes of a meeting he missed). No recusals or failed motions.
- Consent calendar: one motion per meeting (5 of the 10) "to Approve the Consent Calendar with no changes"; each consent item ends `This item was approved on the consent calendar.` (6 such lines). No pulled items or per-item exceptions in the sample.
- Items with no vote: "The Planning Commission received a presentation from staff and provided comments." (November 12 items 3 and 4).
- A motion block can contain narrative between the motion and the tally ("Commissioner Costello made note that his vote for denial was due in part to ...", October 8).
- Public commenters are printed by initial and surname ("Public Comment:" followed by initials and surnames): replace in fixtures.

## Item numbering
`<n>. <file number> <title>` with the agenda's numbers (consent item 1 is the minutes, then numbered agenda items), titles as on the agenda. Items are printed in the order heard, not always in agenda order: on October 22 item 3 is printed before item 2 with the note "Item #3 was heard before item #2."; on November 12 items stay in agenda order with "Item #3 was heard after Item #4." A parser that requires items in agenda order (as `slt-action-minutes` does) must allow this.

## Consistency
One Legistar-generated template, identical across the sample except that the Present/Absent block is omitted in 2 of 5 documents and the label for abstentions is `Abstained:`.

## Same format as
Same template as `el-dorado-supervisors` (one parser reads both: strip an optional "Supervisor "/"Commissioner " prefix in vote lines, accept "This item was approved on the consent calendar"). Not `slt-action-minutes`.

## Verdict
NEW SIMPLE FORMAT: `legistar-minutes` (shared with `el-dorado-supervisors`). Every vote is named in a fixed block. What the parser must add beyond the Board's needs: attendance from the first vote block when no Present/Absent block is printed (the union of Yes, Noes, Abstained, Recused and Absent names, which equals the 5-member body in every block of the sample), `Abstained:` as abstain, and items heard out of agenda order. Expected exceptions: none in this sample; a pulled consent item or a narrative vote would be the first.

## Fixture excerpts
September 10, 2026, Minutes, PDF page 4 (roll call and consent motion):
```
9:00 A.M. - CALL TO ORDER & ROLL CALL

                                 First Vice-Chair Hansen called the meeting to order at 9:00 A.M.
                      Present:   4-   Commissioner Spaur, Commissioner Williams, Commissioner Hansen and
                                      Commissioner Costello
                      Absent:    1-   Commissioner Frega

PLEDGE OF ALLEGIANCE

PUBLIC COMMENT ON THE CONSENT CALENDAR

                                 Public Comment: None

APPROVAL OF THE CONSENT CALENDAR

                                 A motion was made by Commissioner Williams, seconded by Commissioner
                                 Costello, to Approve the Consent Calendar with no changes.

                         Yes:    4-   Commissioner Spaur, Commissioner Williams, Commissioner Hansen and
                                      Commissioner Costello

                      Absent:    1-   Commissioner Frega
```

September 24, 2026, Minutes, PDF page 4 (no roll call printed; consent motion with an abstention):
```
APPROVAL OF THE CONSENT CALENDAR

                                A motion was made by Commissioner Hansen, seconded by Commissioner
                                Williams, to Approve the Consent Calendar with no changes.

                         Yes:   3-   Commissioner Williams, Commissioner Hansen and Commissioner Costello

                      Absent:   1-   Commissioner Spaur

                 Abstained:     1-   Commissioner Frega
```

October 8, 2026, Minutes, PDF page 5 (split vote, narrative inside the block):
```
                              A motion was made by Commissioner Spaur, seconded by Commissioner
                              Williams, to deny the Conditional Use Permit based on the finding that the
                              proposed project is not an appropriate use within the Research and
                              Development Zone.

                              Commissioner Costello made note that his vote for denial was due in part to the
                              fact that there are several self-storage facilities within 1 mile radius.

                       Yes:   4-   Commissioner Spaur, Commissioner Williams, Commissioner Hansen and
                                   Commissioner Costello

                      Noes:   1-   Commissioner Frega
```

October 22, 2026, Minutes, PDF page 5 (item heard out of agenda order; public commenters removed):
```
    3.     26-1602              Hearing to consider APPEAL ADM-A26-0001 received from Richard C.
                                Nicolos appealing the approval of Administrative Permit, ADM26-0083
                                Black Rice Road Gate submitted by Curt Wylde for a solar security gate
                                at the cul-de-sac within Black Rice Road.
[...]
                                Public Comment: [members of the public]

                                Item #3 was heard before item #2. Chair Frega opened the hearing and upon
                                hearing from staff and the public, Chair Frega closed the hearing.

                                A motion was made by Commissioner Spaur, seconded by Commissioner
                                Williams, to continue the item to a date certain of December 10, 2026.

                         Yes:   4-   Commissioner Frega, Commissioner Spaur, Commissioner Williams and
                                     Commissioner Costello

                      Absent:   1-   Commissioner Hansen
```
