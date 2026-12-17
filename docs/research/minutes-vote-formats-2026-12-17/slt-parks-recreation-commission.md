# slt-parks-recreation-commission: City of South Lake Tahoe — Parks and Recreation Commission
## Sample
Three minutes documents, all with a text layer:
- 2026-08-19, approved: listing PDF (slt.granicus.com MinutesViewer, view 6, the same listing as the City Council). 5 pages: minutes on pages 1 to 4, and an e-signature audit page on page 5 (left out).
- 2026-10-21, draft: in the November 18, 2026 agenda packet, pages 4 to 6. The extracted pages 7 to 9 are staff reports for the next meeting, not minutes.
- 2026-11-18, draft: in the December 16, 2026 agenda packet, pages 4 to 6. Pages 7 onward are a staff report and a survey report.

The 2026-09-16 meeting has no minutes link in the export.

## Roll call
Before the roll call, a roster block lists the commission with full names, title, and term ("Jerry Bindel, Chair (02/2028)", "David Gregorich, Co-Chair (02/2028)", "Peter Fink (02/2027)"). Under "Roll Call", attendance is printed as two labelled lines, not sentences, followed by staff:
```
Present: Chair Bindel participated remotely at above address, Co-Chair Gregorich Commissioners
Fink and Morgan
Absent: Commissioners Costigan, Kovarik-Maxhimer and Ramierz -Thomas
Also, Present were John Stark, Director of Parks and Recreation and Kylee Finnegan, ...
```
- Surnames with titles (Chair, Co-Chair, Commissioner(s)).
- Punctuation between title groups is often missing ("Chair Bindel Co-Chair Gregorich Commissioners Cade-Bauer, ...").
- Remote attendance is written inline ("participated remotely at above address"), with a notice of the remote location at the top of the minutes.
- "Also, Present were" has a comma.
- The surname "Ramirez Thomas" is printed three ways: "Ramierz -Thomas" in all three roll calls, "Ramirez -Thomas" (October 21 absent line), and "Ramirez Thomas" in the roster block and the other vote lines. Other misspellings: "Cade-Baue" (once), "Kovarik- Maxhimer" and "Co- Chair" with stray spaces.
- No alternates on the dais (subcommittee "ALT" assignments appear only in the reports section).
- No late arrivals or departures in the sample.
- An "Oath of Office" section precedes the roll call when a member is sworn in (October 21).

## Motions and votes
Same labels as `slt-action-minutes`, with differences. Each voted item has:
- optionally, "Requested Action / Suggested Motions: Pass a motion to ..." (the agenda's suggestion) or a sentence "A motion was made to ...";
- `Action: Moved/Seconded: Fink/ Bindel`;
- `Yes: Commissioners Bindel, Gregorich, Fink and Morgan` (titles inside the list);
- `Abstained: Commissioners Kovarik-Maxhimer & Cade-Bauer` ("&" as a separator);
- `Absent: Commissioner Costigan, Ramirez Thomas and Kovarik-Maxhimer`;
- then `Public Comment: <names/None>`.

Two motions print the vote line as `Vote: Yes: Commissioners ...` (August 19, item 4).

The key difference: there is no result line. No motion prints "Action: Passed Motion ..." or any outcome, so whether a motion passed is never stated. (All six had only yes votes and abstentions, so passage can be inferred but is not printed.)

Counts: 6 motions in 3 documents.
- August 19: 4 (items 1 and 2, and two under item 4). October 21: 1. November 18: 1.
- All six have named votes, with only `Yes:` and `Absent:` lines; 2 of them (October 21 and November 18) also have `Abstained:` (minutes approvals by members absent from the earlier meeting).
- No `No:` votes, no recusals, no counts or "unanimous".
- Non-voted items: 8 `Action: Receive & File` (August 3, October 3, November 2).
- No consent calendar: minutes approval is item 1 under "New Business".

## Item numbering
Items are numbered "1." to "6." under "New Business" and "Unfinished Business". The October and November numbers and titles match the stored agenda.

August 19 does not match. The minutes insert "3. Parks & Recreation Proposed Budget", which the stored agenda lacks, and renumber the rest:
| Minutes | Stored agenda |
| --- | --- |
| 4. Nonprofit User Fee & Schedule Prioritization | 3 |
| 5. Parks Foundation Update | 4 |
| 6. Recreation Programs Update | 5 |

So in August, minutes numbers and agenda numbers disagree for every item after 2, including item 4, which holds two motions.

Subcommittee reports use lettered lines "a." to "g.". Item 1's title ends with a period ("Parks and Recreation Commission Meeting Minutes.").

## Consistency
Minor variation across the three, all from one template (the same header, NOTE paragraph, roster block, and section names; signed by the Recreation Manager as attest). The variation is in punctuation and spelling of the roll call and vote lines: "Vote: Yes:" against "Yes:", "&" against "and", titles inside lists, misspelled names. This looks like hand typing into the template rather than different layouts.

## Same format as
It is the City's action-minutes template (the same NOTE paragraph, "Roll Call", "Also present", "Action: Moved/Seconded:", "Yes:/Absent:" lines, "Updates and Announcements - City Staff"). But `slt-action-minutes` does not read it as-is. Run on the three documents with the exported agendas, `slt_action.parse` plus `vote_check.check` stored 0 motions; every document failed at the roll call:
- August 19: roll call name 'Chair Bindel participated remotely at above address' not understood;
- October 21: roll call name 'Morgan Absent: Commissioners Ramierz -Thomas Also' not understood;
- November 18: roll call name 'Ramierz -Thomas Absent: Commissioners Morgan' not understood.

The causes:
- "Present:"/"Absent:" lines have no closing period, so they run together, and "Also, Present" (with a comma) is not recognised as the staff line;
- "Co-Chair" is not in the shared title list;
- remote attendance is written inline.

With attendance supplied by hand, the parser then read 2 of the 6 motions (August item 1, November item 1). The rest failed because:
- August item 3 is not on the stored agenda, so the parser distrusts item 2 ("looks like item 3 but its title does not match the agenda"), and items 4 to 6 fall into a region ("vote text outside a numbered agenda item");
- "Commissioner Ramirez -Thomas" in a vote line is "not understood" (October item 1);
- the `Vote: Yes:` lines are not vote lines to the parser.

None of the Douglas bodies in this survey use this layout.

## Verdict
NEW SIMPLE FORMAT: `slt-commission-action-minutes`. Best done as a variant inside `slt_action.py` rather than a new module: the same block parser, and only the roll call and line tolerances differ.

It needs:
- a line-based "Present:/Absent:" roll call that splits on title words when commas are missing and strips "participated remotely ..." as a remote flag;
- "Co-Chair" as a title;
- "Also, Present" as the staff line;
- `Vote: Yes:` and `Abstained:` with "&";
- name normalisation that ignores hyphens and spaces inside names ("Ramirez -Thomas", "Kovarik- Maxhimer"). "Ramierz" against "Ramirez" is a transposition, edit distance 2 by the current rule, so the roster would otherwise split this member;
- motions with no result line: the outcome stays unknown, or is derived as passed only when yes votes outnumber no votes (a decision for the maintainer).

Expected exceptions:
- meetings whose minutes add or renumber items against the stored agenda (August 19); title matching could re-link by title alone, but under the current two-signal rule those items stay exceptions;
- the roll-call misspelling itself if normalisation is not added.

The volume is small: about one meeting a month, and 1 to 4 motions each, nearly all minutes approvals.

## Fixture excerpts
2026-08-19 approved minutes, listing PDF, PDF page 1 (roll call: remote member inline, missing punctuation, misspelled surname):
```
Roll Call
Present: Chair Bindel participated remotely at above address, Co-Chair Gregorich Commissioners
Fink and Morgan
Absent: Commissioners Costigan, Kovarik-Maxhimer and Ramierz -Thomas
Also, Present were John Stark, Director of Parks and Recreation and Kylee Finnegan, Recreation
Supervisor.
```

2026-11-18 draft minutes, December 16, 2026 agenda packet, PDF page 4 (ordinary motion with an abstention; no result line; misspelled "Cade-Baue"):
```
New Business
1. Parks and Recreation Commission Meeting Minutes.
    Requested Action / Suggested Motions: Pass a motion to approve the Parks &
    Recreation Commission Meeting Minutes for October 21, 2026.
    Action: Moved/Seconded: Cade-Bauer / Kovarik- Maxhimer
    Yes: Commissioners Bindel, Cade-Baue, Fink and Kovarik-Maxhimer
    Abstained: Commissioners Ramirez Thomas
    Absent: Co- Chair Gregorich and Commissioner Morgan
Unfinished Business
2. Recreation Programs Update
```

2026-08-19 approved minutes, listing PDF, PDF page 2 (hardest case: item 4 in the minutes is item 3 on the stored agenda; two motions under one item with "Vote: Yes:" and no result line):
```
Unfinished Business

4.   Nonprofit User Fee & Schedule Prioritization
     John Stark presented the proposed user prioritization policy and the subcommittee’s
     recommendations regarding nonprofit user fees. Commissioners discussed the appropriate
     discount rate, ranging from 35% to 55%, as well as criteria for determining which youth-serving
     nonprofits would qualify.

     A motion was made to approve the user prioritization policy as presented.
     Action: Moved/Seconded: Fink/Morgan
     Vote: Yes: Commissioners Bindel, Gregorich, Fink, and Morgan
     Absent: Commissioners Costigan, Ramirez Thomas, and Kovarik-Maxhimer
     Public Comment: None

     A motion was made to recommend a 40% nonprofit user-fee discount.
     Action: Moved/Seconded: Bindel/Fink
     Vote: Yes: Commissioners Bindel, Gregorich, Fink, and Morgan
     Absent: Commissioners Costigan, Ramirez Thomas, and Kovarik-Maxhimer
```

2026-10-21 draft minutes, November 18, 2026 agenda packet, PDF page 4 (two abstentions joined by "&"; "Ramirez -Thomas" not understood by the current vote-name reader):
```
1.      Parks and Recreation Commission Meeting Minutes.
        Requested Action / Suggested Motions: Pass a motion to approve the Parks &
        Recreation Commission Meeting Minutes for August 19, 2026.
        Action: Moved/Seconded: Gregorich/Fink
        Yes: Commissioners Bindel, Gregorich, Fink and Morgan
        Abstained: Commissioners Kovarik-Maxhimer & Cade-Bauer
        Absent: Commissioner Ramirez -Thomas
```
