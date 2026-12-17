# tdrpd: Truckee-Donner Recreation and Park District (Board of Directors)
## Sample
3 draft minutes documents from the export links, each printed in the next meeting's agenda packet (CivicPlus Agenda Center), all with a text layer: September 24 regular (packet of October 22, PDF pages 21 to 25), October 22 regular (packet of November 18, pages 20 to 23), November 18 special (packet of December 10, pages 75 to 77). The 25-page windows run on into the packets' next items; each set of minutes ends with "Adjournment – The meeting was adjourned at …" and blank signature lines, and every page has the footer "Board Minutes, September 24, 2026 Page 1". The district posts no separate minutes (its Agenda Center lists none). Nothing was unreadable. The sample is small (16 motions); a larger one would come from earlier packets.

## Roll call
"Roll Call –" heading, then labelled lines of surnames: "Directors Present: Wasley, Tanner, Hansford" and "Directors Absent: Marquette, Smith" (the absent line is printed empty, "Directors Absent:", when all attended). Officer titles are not in the roll call but appear in motions and consent votes (Chair Wasley, Vice-Chair Smith, Secretary Hansford, Director Tanner/Marquette). "Others Present:" and "Staff:" follow; "Others Present" mixes staff with members of the public (the October 22 list names 11 residents), so it must never be read as members. No late arrivals, departures, alternates, or remote attendance in the sample.

## Motions and votes
16 motions in 3 documents (Sep 24: 7, Oct 22: 4, Nov 18: 5), all passed, no noes, abstentions, or recusals. Three patterns:
- Inline count with names, 7 motions: "Secretary Hansford motioned to approve …, seconded by Director Tanner. 3 Ayes (Tanner, Hansford, Wasley) and 2 Absent (Marquette, Smith)." The count and the parenthesized surnames follow the motion sentence directly, wrapped across lines.
- Separate "Roll Call for …" paragraph, 6 motions: "Roll Call for Policy #248 – Bereavement Leave. 5 Ayes (Tanner, Marquette, Wasley, Hansford, and Smith)." (no "Absent" clause when nobody was absent). The title it repeats is not reliable: on October 22, item 6.4's roll call quotes the title of a different resolution (the September Community Resilience Centers grant), and on September 24 it reads "Roll Call for Resolution # Resolution #2026-362".
- Consent calendar, 3 motions: "It was moved by Secretary Hansford and seconded by Director Tanner, to approve the Consent Calendar Items 6.1 and 6.3.", the approved items listed, then "The Consent Calendar carried out with the following vote:" and `Ayes:` / `Noes:` / `Absent:` / `Abstained:` lines with titles ("Chair Wasley, Director Tanner, and Secretary Hansford"; "Director Marquette and Vice-Chair Smith").
- Pulled consent items: noted first ("The Accounting Manager asked to pull item 6.2 for discussion."), excluded from the consent motion by listing only the approved numbers, then printed after the consent vote either with their own motion (2 cases: one inline, one "Roll Call for") or "No Board action taken on 6.4." (3 cases).
- Items with no action say so: "No Board action taken on item 6.2." / "No Board Action taken on item 4.4." (7 in the sample).
- Typo: "It was moved by Director Maquette" (October 22; one letter from Marquette).

## Item numbering
Minutes print the agenda's numbers with the agenda title: sections "5. New Business", "6. Consent Calendar", items "5.1 Discussion/Possible Action Adopting Resolution #2026-362 …", consent items "6.1 Approval of the minutes …". This matches the `tdrpd-board` layout (NUM plus "5.1"-style sub-items). Section numbers differ between meetings (New Business is 5 in September, 6 in October, 4 in November), as they do on the agendas. No renumbering seen. Sections 1 and 2 (call to order, roll call) are unnumbered in the minutes; numbering starts at "3. Public Comment".

## Consistency
One template and clerk across the three; the inline-count vs "Roll Call for" paragraph choice varies within a meeting (September 24 uses both) and the November special meeting used the "Roll Call for" form for every item motion.

## Same format as
Not `slt-action-minutes`. The consent vote block (`Ayes:`/`Noes:`/`Absent:`/`Abstained:` with titles) is the same as truckee's and would be read by `ayes-noes-lists`. The item motions ("N Ayes (names) and N Absent (names)") match no other agency in this survey; a count followed by parenthesized names is a distinct pattern, simple to read with one regular expression.

## Verdict
NEW SIMPLE FORMAT: `ayes-in-parentheses` (item motions) with consent blocks read like `ayes-noes-lists`. Every motion in the sample names every member's vote: the parenthesized names give per-member votes directly and the count is a check. A parser needs: the "Roll Call –" labelled lists (allowing an empty "Directors Absent:"), "X motioned to …, seconded by Y." with titles before names, the "N Ayes (…) and N Absent (…)" tally whether inline or in a "Roll Call for …" paragraph (ignoring the repeated title, which is unreliable), the consent motion's list of approved item numbers, pulled items, and "No Board action taken" notes. Noes, abstentions, and recusals have not been seen; "N Noes (…)" and "N Abstain (…)" are the obvious forms, and anything else should be an exception. The sample is small (3 documents, 16 motions), so a few more months of packets should be checked before building.

## Fixture excerpts
Roll call, September 24, 2026 (draft, packet of October 22), PDF page 21:
```
Roll Call –
Directors Present: Wasley, Tanner, Hansford
Directors Absent: Marquette, Smith
```

Ordinary motion, inline count with names, September 24, 2026, PDF page 22:
```
Secretary Hansford motioned to approve transfer of Impact Fees to the Capital Fund for Fiscal Year
2025/2026 in the amount of $327,066.64, seconded by Director Tanner. 3 Ayes (Tanner, Hansford,
Wasley) and 2 Absent (Marquette, Smith).
```

Consent calendar with pulled items, September 24, 2026, PDF page 23:
```
6. Consent Calendar
The Accounting Manager asked to pull item 6.2 for discussion. The Human Resources
Manager/District Clerk asked to pull item 6.4 for discussion.

It was moved by Secretary Hansford and seconded by Director Tanner, to approve the Consent
Calendar Items 6.1 and 6.3.

6.1    Approval of the minutes of the regular Board meeting of August 27, 2026

6.3    Adoption of an update to Policy #201 – Classification of Employees

The Consent Calendar carried out with the following vote:
Ayes: Chair Wasley, Director Tanner, and Secretary Hansford
Noes: none
Absent: Director Marquette and Vice-Chair Smith
Abstained: none
```

Hardest case: a "Roll Call for" paragraph on the next page that repeats the wrong resolution title, October 22, 2026 (draft, packet of November 18), PDF pages 21 to 22:
```
Director Marquette motioned to adopt Resolution #2026-363 Authorizing Signatories for CalOES
Cybersecurity Grant, seconded by Chair Wasley.



                                                       Board Minutes, October 22, 2026 Page 2

===== PDF page 22 =====
Roll Call for Resolution #2026-363 Authorizing Application to the California Strategic Growth Council
for a Community Resilience Centers Program Round 2 Planning Grant. 3 Ayes (Tanner, Marquette,
Wasley) and 2 Absent (Hansford, Smith).
```
