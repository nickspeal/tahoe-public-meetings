# ndep: Nevada Board for Financing Water Projects

## Sample
4 approved minutes PDFs from ndep.nv.gov (text layer present): May 20 (6 pages), June 3 (3), August 19 (7) board meetings, and the November 10, 2026 "Priority List Public Workshop" (2 pages). The workshop is a staff-run NDEP workshop: no board members attend, there is no roll call of members and no motion ("ACTION – Clean Water State Revolving Fund Priority List – Effective November 2026 has been finalized."); its footer even repeats "Meeting Minutes of the Board for Financing Water Projects — August 19, 2026". So 3 documents carry board votes.

## Roll call
A two-column header block, interleaved by `pdftotext -layout`: left column "Members present:" then one member per line as "Full Name[, Chair|, Vice Chair]", then "Legal counsel present:" and "Public present:"; right column "NDEP staff present:" (and part of the public list). Example: "Bruce Scott, Chair    Benjamin Miller" (a member and a staff member on one line). Absent members are never listed: the membership varies (May 20: six members including Hutchings and Grant; June 3: five, no Hutchings; August 19: five, no Grant), so absence can only be inferred from a roster. August 19 adds "Non-Voting Member present: Linh Kieu" (must be excluded from votes) and a letterhead listing "Board Members:" with a different first name ("Abigail Yacoben" vs "Abbe Yacoben" in the roll call). No arrivals, departures or remote notes. In the text members are "Chairman Scott", "Vice Chairman Belanger", "Board Member Workman", "Board Member Abbe Yacoben", and once "Mr. Grant".

## Motions and votes
Sentences in narrative paragraphs, mover then seconder, no named vote lists. 17 motions in 3 board documents (May 20: 8, June 3: 1, August 19: 8):
- 13 end "The motion carried unanimously." / "The motion passed unanimously." / "seconded the motion, and it passed unanimously." / "... seconded by Board Member Workman and carried unanimously."
- 1 abstention with a count: "The motion passed with four votes in favor and one abstention from Board Member Belanger." (August 19, item 13; announced earlier: "Chairman Scott noted that Board Member Belanger would abstain.")
- 1 contradictory: "Vice Chairman Belanger abstained from the vote. The motion carried unanimously." (May 20, item 11)
- 2 with no outcome at all: "Board Member Belanger approved minutes. Board Member Workman seconded the motion." (August 19, items 4 and 5)
Mover phrasing varies ("Board Member X moved to approve ...", "With no further public comment, Board Member X moved ...", "Vice Chairman Belanger moved ..."), as does the seconder ("The motion was seconded by ...", "seconded by Board Member ...", "Board Member Y seconded the motion"). No consent calendar, no failed motion, no recusal wording.

## Item numbering
"N) Title" items in agenda order; on August 19 indented with "(For Possible Action)"/"(Discussion)" suffixes copied from the agenda. Titles in May/June are shortened from the agenda ("8) Nye County School District – Amargosa Elementary School Arsenic Treatment"). August 19 skips 14 because the agenda did ("there was an error on the agenda. The meeting moved from agenda item 13 directly to item 15"), so numbers do follow the agenda.

## Consistency
Minor-to-moderate variation: same header block, but the August 19 minutes are written differently (indented numbering, agenda suffixes, "With no further ... comments" openers, different result phrasings) from May/June, suggesting a different writer. Narrative between motions is long.

## Same format as
Not `slt-action-minutes`. The motion sentences belong to the same family as `ntpud`, `ntcd`, and `truckee-north-shore-tma` (mover, seconder, "carried unanimously"), but with more phrasing variants than any of them; the header block is unique.

## Verdict
NEW SIMPLE FORMAT (`bfwp-moved-seconded`), low priority and borderline. The motion sentences are findable with a handful of patterns and 13 of 17 are plain "unanimously", but derived votes depend on attendance and the minutes list only who was present, never who was absent, and include a non-voting member; a configured roster would be needed to record absences. A parser would need: the two-column header split (left column only, stop at "Legal counsel present:"), exclusion of "Non-Voting Member", first-name variants, about six mover/seconder/result phrasings, and "N)" item numbers. Exceptions: the contradictory "abstained ... carried unanimously" (May 20 item 11) must fail the count check rather than be stored as unanimous; the minutes approvals with no outcome (August 19 items 4–5) have no result; and workshops have nothing to read. This is a statewide body that meets quarterly, with almost no divided votes, so its value for voting records is small compared with its parsing variance.

## Fixture excerpts
August 19, 2026, approved minutes, PDF page 1 (roll call; left column is members, right column staff):
```
 Members present:                                  NDEP staff present:
 Bruce Scott, Chair                                Melissa Starr
 Andrew Belanger, Vice Chair                       Sheryl Fontaine
 Mike Workman                                      Chris Flores
 Abbe Yacoben                                      Relinda Hawxhurst
 Jeremy Hutchings                                  Sara Murphy
 Non-Voting Member present:                        Matthew Livingston
 Linh Kieu                                         Daniel Morgan
 Legal counsel present:                            Ross Cooper
 Katie Armstrong, Deputy Attorney General
```

June 3, 2026, approved minutes, PDF page 3 (ordinary motion):
```
Board Member Workman moved to approve the regulatory petition LCB file number R124-24,
with NDEP proposed edits. The motion was seconded by Vice Chairman Belanger. The motion
carried unanimously.
```

May 20, 2026, approved minutes, PDF page 5 (hardest case: abstention and "unanimously" in the same motion):
```
Board Member Workman moved to approve Resolution D11‑0526 Coyote Crossing Water Well
Association for their booster pump loan commitment. The motion was seconded by Board
Member Yacoben. Vice Chairman Belanger abstained from the vote. The motion carried
unanimously.
```

August 19, 2026, approved minutes, PDF pages 2 and 6 (minutes approvals with no outcome; an abstention with a count):
```
  4)      Approval of Minutes – May 20, 2026, Meeting (For Possible Action)
No questions or comments from board or public. Board Member Belanger approved minutes. Board
Member Workman seconded the motion.
  5)      Approval of Minutes – June 3, 2026, Meeting (For Possible Action)
No questions or comments from board or public. Board Member Yacoben approved minutes. Board
Member Workman seconded the motion.
```
```
With no further board or public comments, Board Member Workman moved to approve Resolution G13-
0826, Las Vegas Valley Water District – Blue Diamond System Letter of Intent Approval, as required by
NAC 349.485, with terms and conditions outlined in the staff report and resolution. Board Member
Yacoben seconded the motion. The motion passed with four votes in favor and one abstention from
Board Member Belanger.
```
