# ltusd: Lake Tahoe Unified School District Board of Education
## Sample
Five links, all `ViewMeeting.aspx?S=36030287&MID=<id>&T=1` (the Simbli meeting page on its Minutes tab), status approved. With a browser user agent the host answers with an Incapsula challenge page (that is what the survey fetch stored). With the project's own user agent the page is served, but it is a script shell like the agenda view: the minutes are not in the HTML and there is no minutes PDF.

Where the minutes are: the page's Angular code calls `/Services/api/GetMeetingMinutes/?sct=<sToken>&endid=<enDID>&enmid=<enMeetingID>&enuid=&enajs=&searchText=&matchType=`, using the same per-page tokens (`sToken`, `enDID`, `enMeetingID`) that `board_portal_discovery.agenda_tree_url` already reads for `GetAgendaTree`. It returns JSON (about 0.5 MB, mostly CKEditor boilerplate): `AttendessHtml` (a "Voting Members" list), and `LstItemMinutes`, one entry per agenda item with `EncrId` (the same encrypted ID as the agenda tree's `ID`), `Title` (the agenda line, e.g. "11. CONSENT AGENDA"), `Minutes` (an HTML fragment of narrative text), `ChildMinutesLst` (sub-items), and `MeetingOnlineVotings[0].VotingHTML`, a list of HTML fragments "Motion made by: …", "Motion seconded by: …", and `<li>Yes: <full name></li>` per member. So the minutes are text (structured, not scanned).

Read: 2026-09-10 (MID 82096), 2026-09-24 (86200), 2026-10-08 (86186). Not read: 2026-10-22 (90187) and 2026-11-12 (91500): on that pass the meeting page came back as the Incapsula challenge page (no tokens), so the API could not be called; a retry was not attempted. Text below is my HTML-to-text rendering of the API fields.

## Roll call
Item "1.b Roll Call" has a `Minutes` fragment with one line per member, title + surname + status: `President Kemper - present`, `Trustee Mansfield - present`, `Trustee Camacho - absent`. Typos occur (`Trustee Anderson - -present`, October 8). Separately `AttendessHtml` lists "Voting Members" with full name and office ("Lauri Kemper, Board President", "Jon Hetherton, Board Clerk", "Bob  Anderson, Board Member"); it lists only the members present (Kemper missing on September 10 when absent; three names on October 8 when two were absent). The student board member is mentioned in reports but is not a voting member and is not in either list. No alternates; no late arrivals or departures in the sample. Remote attendance not indicated.

## Motions and votes
Every motion is a structured vote block on the item: mover, seconder, and one `Yes: <Full Name>` per member voting (names as stored in Simbli, with a double space in "Bob  Anderson"). Absent members are simply omitted from the vote list (not printed "Absent"). The `Minutes` fragment holds the staff recommendation ("It is staff's recommendation that the Board approve …") and discussion; it does not restate the result.
Counts: September 10, 6 motions (2 adopt agenda, 9a, 9b, 9c, 10a, 11 consent); September 24, 2 (2, 7 consent); October 8, 3 (2, 11d, 15 consent). 11 motions in 3 documents, 43 named Yes votes, no No, Abstain, Absent or Recused entry, no failed motion, no "unanimous" wording. (Simbli can print other vote values; none occur in the sample.)
Consent: one vote block on the parent item ("11. CONSENT AGENDA"); children a-f carry no minutes or votes. No pulled item or per-item exception in the sample. Closed session report: "No action was taken."
Items with discussion and no action (reports, first readings, the October 8 bond presentation 13a) have narrative only and no vote block.

## Item numbering
The minutes are keyed by the agenda tree itself: `EncrId` equals the agenda tree item `ID`, and `Title` is the agenda line ("9. BUSINESS SERVICES & OPERATIONS", "a. Wellness Policy Update"). Numbers and titles therefore match the stored agenda exactly; no renumbering is possible.

## Consistency
Identical structure in all three (it is the portal's data model). Narrative wording repeats a template ("Trustee Hetherton called the meeting to order at 5:00 p.m.", "This item may be viewed on the District's YouTube Channel …").

## Same format as
Nothing else in the survey; not `slt-action-minutes`. Would apply to any other Simbli site.

## Verdict
NEW SIMPLE FORMAT: `simbli-minutes-api`. Not a PDF/text parser: the step would load the meeting page (as capture already does), call `GetMeetingMinutes` with the page's tokens, and read attendance from the "1.b Roll Call" fragment (or the Voting Members list), motions from `VotingHTML` (mover, seconder, `Yes:/No:/Abstain:` lines) and the item from `EncrId` against the agenda tree. Names need mapping between "Trustee Camacho" (roll call) and "Ellen Camacho" (votes): match on surname. Validation: absent members are implied, not printed, so "absent" comes from the roll call. Risks: the Incapsula wall answers some requests with a challenge page (2 of 5 here), which the step must treat as a retryable failure, not as "no minutes"; a roll-call fragment typo ("- -present") needs tolerant parsing. The stored minutes text would be the JSON rendered to text, not PDF pages.

## Fixture excerpts
2026-10-08 (MID 86186), GetMeetingMinutes, item "1.b Roll Call" `Minutes` and `AttendessHtml` (rendered):
```
ATTENDEES: Voting Members
Valerie Mansfield, Board Member
Lauri Kemper, Board President
Bob Anderson, Board Member
## b. Roll Call
President Kemper - present
Trustee Mansfield - present
Trustee Camacho - absent
Trustee Anderson - -present
Trustee Hetherton - absent
```
2026-10-08 (MID 86186), item "2. ADOPT AGENDA", raw `VotingHTML` array:
```
"<span class='latoBold'>Motion made by:</span>&nbsp;Valerie Mansfield",
"<span class='latoBold'>Motion seconded by:</span>&nbsp;Bob  Anderson",
"<li class='d-block w-100 font15'>Yes: Valerie Mansfield</li><li class='d-block w-100 font15'>Yes: Lauri Kemper</li><li class='d-block w-100 font15'>Yes: Bob  Anderson</li>"
```
2026-09-10 (MID 82096), item "11. CONSENT AGENDA" (rendered; children a-f have no minutes or votes; President Kemper absent and not listed):
```
# 11. CONSENT AGENDA
It is staff's recommendation that the Board approve the Consent Agenda as submitted.
Motion made by: Valerie Mansfield
Motion seconded by: Ellen Camacho
Yes: Valerie Mansfield
Yes: Jon Hetherton
Yes: Bob Anderson
Yes: Ellen Camacho
## a. Payment Order No. 2026-27 03
## b. Board of Education Minutes
```
