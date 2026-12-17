# tfhd: Tahoe Forest Hospital District (Board of Directors)
## Sample
4 draft minutes documents from 3 export links, all printed in the next regular meeting's agenda packet on tfhd.com, all with a text layer:
- September 24 regular (packet of October 22, PDF pages 56 to 58) and September 24 special (same packet, pages 59 to 60; held concurrently with the regular meeting, closed session only);
- October 22 regular (packet of November 19, "V2-redacted", pages 88 to 94);
- November 19 regular (packet of December 17, "revised", pages 118 to 123).
Each 25-page window runs on into the next packet item; the minutes end at "ADJOURN / Meeting Adjourned at: …". Every page carries "-smj-" (clerk's initials), a "DRAFT <date> MINUTES – Continued" header, and "Page N of 250" from the packet. Nothing was unreadable. The October 13 joint meeting with the Town of Truckee is in the truckee sample (Town Clerk's minutes).

## Roll call
"2. ROLL CALL" then one labelled paragraph with full names, each followed by the officer title: "Board in Attendance: Mary Brown, Treasurer; Dale Chamblin, Board Member; Alyce Wong, Secretary; Dr. Robert Darzynkiewicz, Vice Chair; Michael McGarry, Chair;". Order varies between meetings. No "absent" line in the sample (all five attended every meeting). Remote attendance: "(zoom)" after the title ("Mary Brown, Treasurer (zoom)") and a separate bracketed note "Board Member Mary Brown [attending via teleconference due to Just Cause. …]" (October 22, November 19), repeated when open session reconvenes. Departure: "Director Brown departed the meeting at 6:18 p.m." before the vote it affects (October 22). Staff are under "Staff in attendance:", counsel under "Other:". The roll call is printed before closed session; open session reconvenes later ("7. OPEN SESSION – CALL TO ORDER") with no second roll call.

## Motions and votes
14 open-session motions in 4 documents (Sep 24 regular: 1, Sep 24 special: 0, Oct 22: 8, Nov 19: 5), all passed, none split. Two layouts:
- List style, 9 motions (September 24 and October 22): "ACTION: Motion made by Director Darzynkiewicz to approved the Medical Executive Committee Consent Agenda as presented, seconded by Director Brown." then `AYES: Directors Brown, Chamblin, Darzynkiewicz, Wong, McGarry.`, `Abstention: None`, `NAYS: None`, `Absent: None` (or `Absent: Brown`). October 22's MEC motion has "Roll Call Vote:" before AYES.
- Per-member style, 5 motions (November 19): "ACTION: Motion made by …, seconded by …" then "Roll Call Vote:" and one line per member, "Director Brown – AYE" … "Chair McGarry – AYE", with no Abstention/NAYS/Absent lines.
- No result line ("Motion passed") in either style; the outcome must be inferred from the votes.
- After the departure on October 22, all 8 motions list 4 AYES and "Absent: Brown", so the absent list differs from the roll call; the departure note (it uses "departed", which `presence_notes` already reads) places it before the first of them.
- One motion puts its text after the seconder, as an indented resolution paragraph: "ACTION: Motion made by Director Darzynkiewicz, seconded by Director Wong." followed by two paragraphs of motion text, then AYES (October 22, item 15.4).
- Clerk errors: "Motion made by Director 2026-07 to approve Resolution 2026-07" (October 22, item 15.6: the mover's name is missing), "seconded by Director Darzykiewicz" (November 19; one letter from Darzynkiewicz).
- Consent calendar: one motion, "to approve the Consent Agenda as presented", after the list of items; the Medical Executive Committee consent agenda is a separate item with its own motion. "DISCUSSION OF CONSENT CALENDAR ITEMS PULLED, IF NECESSARY" was "None." / "n/a" in all three regular meetings, so no pulled items or per-item exceptions were seen.
- Closed-session report-outs with counts only, outside any motion, 4 times: "Medical Staff Credentials, item 5.1, was approved with a vote of 5-0." (Sep 24 regular), "the Board had approved a settlement with a 5-0 vote." (Sep 24 special), "Item 5.2 through 5.5 were accepted or approved with a 5-0 vote." (Oct 22), "approved with a roll call vote of 5-0" twice in one paragraph (Nov 19; it calls the credentials item "5.4" where the minutes list it as 5.5).

## Item numbering
Minutes print the agenda's numbers and titles, including sub-items ("15.1. True North Governance Recommendation Report …", "14.1.1. 08/27/2026 Regular Meeting") and the agenda's description of each action item. The October 22 minutes print the Medical Executive Committee item as "8. MEDICAL STAFF EXECUTIVE COMMITTEE / 8.1. Medical Executive Committee (MEC) Meeting Consent Agenda" between 12 and 14, where the agenda number is 13 (13.1 in September and November order): a parser matching number and title would reject that motion, which is the right outcome but leaves it as an exception every time the clerk carries a stale number. Section numbers otherwise follow the agenda (1 to 22 or 23).

## Consistency
One template and one clerk across the sample, but the vote layout changed between October (AYES list) and November (one line per member, no Abstention/NAYS/Absent lines); both must be supported. Running header, "-smj-" initials line, and packet page footer must be dropped.

## Same format as
Not `slt-action-minutes`. The list style is the same as tdpud's (`ACTION: Motion made by Director X …, seconded by Director Y.` then `AYES:`/`NAYS:`/`ABSTAIN`-type/`Absent:` lines; tfhd prints "Abstention:" and "Directors" before the AYES names), and shares the labelled-list shape with truckee and ttsa. The per-member "Director Brown – AYE" lines resemble truckee-fire's "Roll call vote: Director Botto – yes, …", which is on one wrapped line there. One parser (`ayes-noes-lists`) could read tdpud and tfhd's list style; it would need an extra rule for "Title Name – AYE/NAY/ABSTAIN" lines.

Outside this set, north-tahoe-fire (proposed `ntfire-ayes-noes`) has the same labelled lines and would fit the same format.

## Verdict
NEW SIMPLE FORMAT: `ayes-noes-lists` (shared with tdpud, truckee, ttsa), with a per-member "Name – AYE" line variant. Votes are named for every motion and draft minutes sit in stored packet text. The parser needs: the "Board in Attendance:" roll call of "Full Name, Title;" pairs (titles after names, "Dr." prefix), "(zoom)" and the bracketed teleconference note, "departed the meeting at" notes, the `ACTION: Motion made by … seconded by …` sentence (including the form with the motion text after the seconder), both vote layouts, no explicit result line (passed = more AYES than NAYS), and numbered items with sub-items. Expected exceptions: closed-session "5-0" report-outs (outside any motion; they name closed-session items, which are agenda items, so they could become count-only motions later), a mover printed as "Director 2026-07", and an item printed under a stale number ("8." for 13).

## Fixture excerpts
Roll call with remote attendance, October 22, 2026 (draft, packet of November 19), PDF page 88:
```
2. ROLL CALL
Board in Attendance: Mary Brown, Treasurer (zoom); Alyce Wong, Secretary; Dr. Robert
Darzynkiewicz, Vice Chair; Michael McGarry, Chair; Dale Chamblin, Board Member

Board Member Mary Brown [attending via teleconference due to Just Cause. “[a] caregiving need.”
(Gov. Code, § 54953.8.3, subd. (c)(2).]
```

Ordinary motion, list style, October 22, 2026, PDF page 92:
```
    ACTION: Motion made by Director Wong to accept the FY 2026 Culture of Safety report as
    presented, seconded by Director Darzynkiewicz.
    AYES: Directors Chamblin, Darzynkiewicz, Wong, McGarry.
    Abstention: None
    NAYS: None
    Absent: Brown
```

Departure before a vote (hardest case: absent list differs from the roll call), October 22, 2026, PDF page 90:
```
    Discussion was held.

    Director Brown departed the meeting at 6:18 p.m.

    ACTION: Motion made by Director Wong to approve the Medical Executive Committee
    Consent Agenda as presented, seconded by Director Darzynkiewicz.
    Roll Call Vote:
    AYES: Directors Chamblin, Darzynkiewicz, Wong, McGarry.
    Abstention: None
    NAYS: None
    Absent: Brown
```

Per-member vote lines, November 19, 2026 (draft, packet of December 17), PDF page 122:
```
    ACTION: Motion made by Director Chamblin to approve the Fiscal Year 2025-2026 Audited
    Financial Statements as presented, seconded by Director Wong.
    Roll Call Vote:
    Director Brown – AYE
    Director Chamblin – AYE
    Director Darzynkiewicz – AYE
    Director Wong – AYE
    Chair McGarry – AYE
```
