# washoe-planning: Washoe County — Planning Commission
## Sample
4 minutes documents read, all approved and signed, from the county's own Planning Commission archive (`www.washoecounty.gov/csd/planning_and_development/board_commission/planning_commission/meeting_archive.php`, files under `2026/Files/`): January 6 (`010626_PC_minutes.pdf`, 22 pages), February 3 (`020326_minutes_wsig.pdf`, 11 pages), March 3 (`030326_PC_minutes_wsig.pdf`, 7 pages) and April 7, 2026 (`040726_pc_min_wsig.pdf`, 17 pages). All have a text layer. Text (with page markers) is in `minutes/washoe-planning/extra/<date>.paged.txt`; the March 3 agenda was also fetched to compare numbering.

Not read: the five sampled links. All point at a later agenda ("Item 7 on the ... agenda") and the extracted text is agenda pages, not minutes: April 7 → the May 5 agenda on the county site (the draft minutes were a separate file, `040726_draft_minutes.pdf`; the signed version was read instead); September 1, October 6, November 4 → Legistar agendas (from mid-2026 the Commission publishes through Legistar, and the draft minutes are an attachment of item 7, e.g. "090126_PC Minutes_Draft - TMP 12407" at `washoe-nv.legistar1.com/washoe-nv/attachments/a2564554-...`). Every Legistar host returned an Akamai "Access Denied" 403 to this environment on 2026-12-17, so no minutes after April 2026 could be read. The manifest's November 9 row is a duplicate of November 4's link (same December 1 agenda); it looks like a sampling or data error, not a separate meeting's minutes.

## Roll call
Under item "1. *Determination of Quorum": "Chair Lazzareschi called the meeting to order at 6:00 p.m. The following Commissioners and staff were present:", then a two-column list: `Commissioners present:` with one full name per line ("R. Michael Flick", "Daniel Lazzareschi, Chair", "Rob Pierce, Vice Chair"), remote members marked "(Zoom)"; `Commissioners absent:` with a name ("Linda Kennedy (excused absence)") or "None", or omitted when no one is absent (April 7); then `Staff present:`. The masthead lists all seven members. Elsewhere members are "Chair Lazzareschi", "Vice Chair Pierce", "Commissioner Kennedy". No alternates. Arrivals and departures not seen. April 7 holds two meetings in one document: the Commission sitting as the Capital Improvements Advisory Committee, whose roll call adds an eighth member ("Matthew Robinson, CIAC"), then the Planning Commission with its own roll call of seven.

## Motions and votes
Narrative, one formulaic sentence per vote. Hearings use a `MOTION:` paragraph: `MOTION: Vice Chair Pierce moved that Abandonment Case Number WAB26-0001 ... be approved ...` then `Commissioner Kennedy seconded the motion, which passed unanimously with a vote of seven for, zero against.` Procedural items (agenda, minutes, consent) have the same sentence without the `MOTION:` label: `Vice Chair Pierce moved to approve the agenda ... Commissioner Owens seconded the motion, which passed unanimously with a vote of seven for, none against.` Counts are in words; members voting no and absent are named: `... passed with a vote of five for, one against, with Vice Chair Pierce voting no and Commissioner Kennedy absent.`; `... with Commissioner Kennedy voting in opposition.`
- 32 votes in 4 documents (31 motions plus one re-vote on an amended motion): 17 "passed unanimously", 15 "passed with a vote of ..."; 2 split (5-1 with the no voter named; 7-1 on the CIAC with the no voter named); 16 name an absent member; no failed motions, abstentions or recusals.
- Yes voters are never listed; they are the members present minus those named voting no or absent, which the roll call allows.
- Variations a parser must allow: the seconder's sentence carrying extra text ("Vice Chair Pierce seconded the motion, not being able to find the following finding: ..."), the result in a separate sentence ("The motion passed unanimously with a vote of six for, zero against, with Commissioner Kennedy absent."), discussion between motion and second (an amendment proposed before "Commissioner Nelson seconded the motion"), an amended motion re-voted ("Commissioner Owens seconded the amended motion, which passed ..."), a maker who "further moved that ..." inside one motion, and page footers that fall inside the vote sentence ("... Meeting Minutes Page 2 of 22" between "which" and "passed", January 6), which must be stripped before matching. Recesses print attendance on return ("The Planning Commission reconvened with Commissioner Kennedy absent").
- Consent agenda: "Chair Lazzareschi moved that the Consent Agenda be approved." + the seconding sentence (February 3); the consent items are listed before it.
- Public commenters are named ("Mr. ... wondered about ..."): replace in fixtures.

## Item numbering
Minutes follow the agenda's numbers: `1.` to `11.` with lettered sub-items under Public Hearings (`7. Public Hearings` then `A. Abandonment Case Number WAB25-0008 (Florence Place) [For possible action]`), matching the March 3 agenda exactly (5 agenda, 6 minutes, 7.A-7.D hearings; 7E and 7F pulled and announced under item 5). Numbering shifts between meetings (Public Hearings is 7 in March, 8 in February and in the Legistar-era agendas, 9 on April 7), so the parser must read numbers, not assume them. The Legistar-era agendas (September onward) number items the same way ("7. Approval of the ... Draft Minutes", "8. Public Hearings" "A.").

## Consistency
Minor variation: the same template and sentence wording in all four (written by recording secretaries and a contractor, "Respectfully submitted by ..."), with layout differences in indentation and in whether the absent list is printed. Lengthy narrative around the votes (January 6 runs 22 pages because of public comment), but every vote uses the same sentence. Whether the Legistar-era drafts (September onward) keep the template could not be checked.

## Same format as
Not `slt-action-minutes` and not El Dorado's Legistar block. Closest to `washoe-commissioners` (count plus named dissenters and absentees, derived from attendance), but with different wording ("passed with a vote of six for, none against" in words vs "duly carried on a 5-0 vote"); a shared module with two sentence patterns is possible, but they are separate templates.

## Verdict
NEW SIMPLE FORMAT: `washoe-pc-motion-sentences`. A parser needs: the "Commissioners present/absent" columns (full names; strip ", Chair", ", Vice Chair", "(Zoom)", "(excused absence)"); item headings `<n>.` and `<letter>.` under the numbered section; a motion as "<Title Surname> moved (that|to) ..." up to "<Title Surname> seconded the (amended )?motion"; the result "passed (unanimously )?with a vote of <word> for, <word|none|zero> against[, with <names> voting no|in opposition][ and <names> absent]", possibly in its own sentence; then per-member votes derived from attendance (the counts must equal the members present). Exceptions to expect: the combined CIAC/Planning Commission meeting (an extra member and a separate item list outside the Commission's agenda), interleaved amendments, and re-votes. The sample is the January-April 2026 signed minutes; later 2026 drafts live only on Legistar, which was blocked here, so they should be checked once reachable.

## Fixture excerpts
March 3, 2026, signed minutes, PDF page 1 (roll call):
```
1. *Determination of Quorum
Chair Lazzareschi called the meeting to order at 6:00 p.m. The following Commissioners
and staff were present:
Commissioners            Jim Barnes
present:                 R. Michael Flick
                         Linda Kennedy (Zoom)
                         Daniel Lazzareschi, Chair
                         Kate Nelson (Zoom)
                         Amy Owens
                         Rob Pierce, Vice Chair
Commissioners            None
absent:
```

March 3, 2026, signed minutes, PDF page 3 (ordinary motion):
```
MOTION: Commissioner Kennedy moved that Abandonment Case Number
WAB25-0008 for Maurice Shaylor be approved with the conditions included as
Exhibit A to this matter, having made all three findings in accordance with
Washoe County Code Section 110.806.20.
Vice Chair Pierce seconded the motion, which passed unanimously with a vote
of seven for, zero against.
```

February 3, 2026, signed minutes, PDF page 9 (split vote with an absence and an amendment between motion and second):
```
MOTION: Chair Lazzareschi moved that guidelines d, e, and h be removed from
the proposed code amendment for Section 110.403.15, and that WDCA25-05 be
approved to amend Washoe County Chapter 110 (Development Code) within
Articles 302, 406, and establishing new Article 403 as amended. He further
moved that the Chair be authorized to sign the resolution contained in
Attachment A on behalf of the Washoe County Planning Commission, and staff
be directed to present a report of this Commission’s recommendation to the
Washoe County Board of County Commissioners within 60 days of today’s date.
This recommendation for approval is based on all of the four findings in
accordance with Washoe County Code Section 110.818.15(e).
Commissioner Nelson proposed an amendment for an additional guideline that
would set a height limit of 35 feet on mixed-use development, with additional
height allowable in applicable zones with a special use permit.
Commissioner Nelson seconded the motion, which passed with a vote of five
for, one against, with Vice Chair Pierce voting no and Commissioner Kennedy
absent.
```

April 7, 2026, signed minutes, PDF page 4 (the Commission sitting as the CIAC, eight members, 7-1):
```
MOTION: Chair Lazzareschi moved that the Washoe County Capital Improvements
Advisory Committee recommend adoption of the 8th Edition of the Regional Road
Impact Fee General Administrative Manual, the 8th Edition of the RRIF Capital
Improvement Plan, and revised fees for unincorporated Washoe County to the
Washoe County Board of County Commissioners, and that the Chair be authorized
to sign the resolution on behalf of the CIAC.
Commissioner Nelson seconded the motion, which passed with a vote of seven
for, one against, with Commissioner Kennedy voting in opposition.
```
