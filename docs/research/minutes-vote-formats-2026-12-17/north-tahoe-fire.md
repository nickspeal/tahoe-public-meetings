# north-tahoe-fire: North Tahoe Fire Protection District — Board of Directors

## Sample
5 minutes documents, all with a text layer:
- June 23, July 28, August 25, September 22, 2026: approved minutes PDFs linked from ntfire.net (Squarespace `static1.squarespace.com`), 6, 2, 6, 6 pages.
- October 27, 2026 (draft): the manifest link is the December 8 agenda ("Item 7 on the December 8, 2026 agenda"), whose text is only the agenda. The agenda PDF ("LINKED") carries a link per item; item 7 links to `https://www.ntfire.net/s/7-CL-Approval-of-MinutesOctober-2026.pdf`, which I downloaded (6 pages, text layer) and extracted to `minutes/north-tahoe-fire/extra/oct/2026-10-27-minutes.txt`. It is the draft minutes, with no "DRAFT" marking in the text.

## Roll call
Under item `1. Call to Order`, a fixed block: `Roll Call` / `Attending:` / `Board Present` / "Directors Baffone, Doyle, Fielding, Kromydas, and Ragan. A quorum was established." then `Staff Present` (one per line, title + full name) and `Public` (names of members of the public, or "None"). Surnames with the plural title "Directors". Variants:
- Absent directors are **not listed in the roll call**; they are simply missing from "Board Present" (July 28 Fielding; August 25 Kromydas; October 27 Baffone and Kromydas). They appear only in each vote's `Absent:` line.
- Late arrival inline: "Directors Baffone, Doyle, Fielding, and Ragan (arrived at 3:16 p.m.)." (August 25).
- Remote: "Directors Baffone (via telephonic), Doyle, Kromydas, and Ragan." (July 28), and the same parenthesis is repeated in that meeting's Ayes line.
- Staff arrivals/departures are noted per line ("(left meeting at 3:09 p.m.)"), not relevant to votes.
Five directors.

## Motions and votes
Every motion is a named roll-call vote in one template, 23 motions in 5 documents (7, 1, 6, 3, 6):
```
Upon motion by Director <X>, seconded by Director <Y>, the Board <action>. A roll call vote was taken. The vote was <number word> in favor:

Ayes:   Directors <list>
Noes:   None | <names>
Abstain: None | <names>
Absent: None | Director(s) <names>
```
All 23 passed with "Noes: None" and "Abstain: None"; 10 had "Absent: None" (5–0), 13 named absentees (July 28: 1; August 25: 6; October 27: 6). The count word matches the Ayes list ("five", "four", "three"). No split vote, abstention, recusal, or failed motion in the sample, so the notation for those is only implied by the empty labels. Irregularities seen: "Upon motion by Ragan," without title (October 27 item 8); "Director Fieldling" (June 23 item 9); "Absent: Director Kromydas and Ragan" (singular title for two names, August 25 item 6) beside "Absent: Directors Kromydas and Ragan" (item 18). Agenda approval is sometimes a motion (July 28) and sometimes prose ("The agenda was approved as presented.", June 23; an agenda change with no motion, October 27). There is no consent calendar; minutes approval and finance reports are ordinary numbered items with their own motion. Items with no action say so ("This item was for informational purposes, and no Board action was required.", "No nomination was made, and no action was taken.").

## Item numbering
Plain numbers matching the agenda exactly (the October 27 draft's items 1–19 follow the agenda; item 9 "This item was postponed"), sub-items `12.1`–`12.4`, closed-session sub-items `a.`, `b.`. Item headings are the agenda titles ("10. Consider Resolution 11-2026 to Approve ..."), sometimes wrapping two lines. No renumbering.

## Consistency
Identical template in all five documents (same Clerk of the Board). Only whitespace in the label column varies.

## Same format as
Not `slt-action-minutes` in wording, but structurally the closest in this survey to it and to `ivgid` (per-motion labelled name lists). The labels (`Ayes:/Noes:/Abstain:/Absent:`), "Directors" prefix, and "Upon motion by ..., seconded by ..." sentence are unique to this agency; `slt-action-minutes` uses `Yes:/No:/Abstain:/Absent:` with `Moved/Seconded: X/Y`, so a shared module would need both mover/seconder grammars and both label sets.

## Verdict
NEW SIMPLE FORMAT (`ntfire-ayes-noes`). This is the easiest agency in my set: every motion names every director under Ayes/Noes/Abstain/Absent, so no vote needs to be derived, and the item numbers are the agenda's. A parser needs: the "Board Present" sentence (with "(arrived at ...)" and "(via telephonic)" stripped and recorded), the "Upon motion by [Director] X, seconded by Director Y, the Board <action>." sentence, the four labelled lines (names may wrap), and the number word cross-checked against Ayes. The one systematic difficulty is attendance: the roll call omits absent directors, so absence must be built from the votes' `Absent:` lines (or from the roster); a strict "every absent member is listed absent in the roll call" check would fail for 3 of 5 meetings. Exceptions: August 25, where Ragan, present after 3:16, is "Absent" on the last vote (item 18, after closed session) with no departure noted, and "Absent" on item 6 because he had not arrived — both are consistent with the vote lines but not with a roll call taken once. About one meeting a month, roughly 4–6 votes each.

## Fixture excerpts
August 25, 2026, approved minutes, PDF page 1 (roll call: late arrival, absent director not named):
```
        Roll Call

              Attending:
              Board Present
              Directors Baffone, Doyle, Fielding, and Ragan (arrived at 3:16 p.m.). A quorum
              was established.

              Staff Present
              Legal Counsel Steve Gross
              Fire Chief Steve Leighton
```

June 23, 2026, approved minutes, PDF page 2 (ordinary motion):
```
        Upon motion by Director Ragan, seconded by Director Fielding, the Board adopted the
        Preliminary Budget for Fiscal Year 2026–2027 in the amount of $26,298,202. A roll call
        vote was taken. The vote was five in favor:

        Ayes:             Directors Baffone, Doyle, Fielding, Kromydas, and Ragan
        Noes:             None
        Abstain:          None
        Absent:           None
```

July 28, 2026, approved minutes, PDF page 1 (remote attendance and an absent director only in the vote):
```
        Upon motion by Director Kromydas, seconded by Director Ragan, the Board approved
        the Agenda as presented. A roll call vote was taken. The vote was four in favor:

        Ayes:             Directors Baffone (via telephonic), Doyle, Kromydas, and Ragan
        Noes:             None
        Abstain:          None
        Absent:           Director Fielding
```

August 25, 2026, approved minutes, PDF page 2 (hardest case: item 6, the late-arriving director listed absent, with the singular "Director" for two names; he is absent again on item 18, PDF page 6, with no departure noted):
```
        Upon motion by Director Baffone, seconded by Director Doyle, the Board approved the
        Minutes from the Regular Board meetings held June 23, 2026, and the Regular Board
        meeting held July 28, 2026. A roll call vote was taken. The vote was three in favor:

        Ayes:             Directors Baffone, Doyle, and Fielding
        Noes:             None
        Abstain:          None
        Absent:           Director Kromydas and Ragan
```
