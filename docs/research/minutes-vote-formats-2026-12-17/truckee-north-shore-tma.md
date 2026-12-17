# truckee-north-shore-tma: Truckee North Tahoe Transportation Management Association

## Sample
2 approved minutes PDFs from tnttma.com (Word documents saved as PDF, text layer present, 4 pages each): July 9 and October 1, 2026. Prepared by a contracted recording secretary ("Respectfully submitted, ... Recording Secretary, THE PAPER TRAIL SECRETARIAL & BUSINESS SOLUTIONS" on October 1). Page footers read "Page of 4" (the page number field is lost).

## Roll call
Two headed lists, one member per line as "Full Name, Seat": `Board members present` / `Board members absent`, e.g. "Gordon Shaw, Tahoe Basin At Large", "Jared Deck, Placer County". 11 present and 4 absent on July 9 (15 seats); 9 present and 6 absent on October 1. Late arrival appended to the line: "Linda Meckel, Resort Triangle At Large arrived at 8:44 AM" (October 1). The presiding member is named in the call to order with a short first name ("Pat Fraser called the meeting to order" vs "Patrick Fraser" in the list). A third paragraph, "Others participating included ...", lists staff, agency staff and members of the public by name; it is not attendance of members. Remote attendance (meetings are "And via Zoom") is not marked per person.

## Motions and votes
One sentence family: "It was moved by <Surname> and seconded by <Surname> to <action>. Motion carried unanimously." 13 motions in 2 documents (4 and 9): 12 "Motion carried unanimously.", 1 "Motion carried with Doyle abstaining." (October 1, item 2). Surnames only, no titles. No counts, named yes/no lists, recusals, or failed motions. An electronic vote outside the meeting is reported in prose ("there were nine votes in favor of the action and three opposed. Because electronic votes must be unanimous, this is being brought forward today") and then ratified by an ordinary motion. No consent calendar: the agenda, prior minutes, and bills are numbered action items with their own motions. Clerical errors are common in the action text (October 1 item "2. Approval of the September 3, 2026 Minutes" with the motion "to approve the June 4, 2025 minutes"; item "3. Approval of the August 2026 Bills" with "payment of the May 2026 bills"; "Approval of the July 9,, 2026 Agenda"; "DISCUSSION/ACTON ITEMS"; "1 Review" without the period).

## Item numbering
Numbering restarts in each section: `ACTION ITEMS` 1–3, then `DISCUSSION/PRESENTATION/ACTION ITEMS` 1–7, then `PRESENTATION` 1–3, `REPORTS` 1–7, `AREA REPORTS` 1–2, so "1." occurs five times per document; items added at the meeting are titled "ADDITION: ..." and numbered after the existing ones (October 1 items 6 and 7), and a deleted item keeps its number ("2. ... This item was deleted from today's agenda."). Titles follow the agenda. Whether the pipeline's stored agenda items use section-qualified numbers for this body would decide whether numbers can be matched at all.

## Consistency
Same template and secretary in both documents; free text between the motion sentences, but the motion sentence itself is identical every time.

## Same format as
Not `slt-action-minutes`. The motion sentence is close to `ntcd` ("Motion to ..., moved by X and seconded by Y. Carried unanimously."), `ndep` ("X moved to ... The motion was seconded by Y. The motion carried unanimously.") and `ntpud`; one sentence-family parser with per-agency phrasings could read the motions of all four, but the roll calls and item numbering all differ.

## Verdict
NEW SIMPLE FORMAT (`tma-moved-seconded`), low priority. The motion sentence and the present/absent lists are regular enough to parse, and "unanimously" plus the roll call derives yes votes; "with <Surname> abstaining" gives one named abstention. What a parser would need: the two member lists (full name, comma, seat; strip "arrived at <time>"), surname matching to full names, the one motion sentence, and section-qualified item numbers (section heading + number) because numbers repeat. Exceptions would be heavy: a late arrival without times on motions makes every "unanimous" motion on that day unplaceable (October 1: all 9 motions, unless the parser infers presence from the arriving member moving or seconding a later motion, which the rules do not allow); the repeated item numbers may not match the agenda; and clerical mismatches between item title and motion text (wrong dates) would fail the title check only if titles are compared with the motion text rather than the heading. With 2 documents a quarter-year apart and nearly all votes unanimous, the yield is small.

## Fixture excerpts
October 1, 2026, approved minutes, PDF page 1 (roll call with late arrival):
```
Board members present
Gordon Shaw, Tahoe Basin At Large
Eric DesLauriers, Homewood/Westshore
Alfred Knotts, Town of Truckee
Zoe Najim, Tahoe City/West Shore
Andy Chapman, Travel North Tahoe Nevada
Jared Deck, Placer County
Rebecca Cremeen, Rotating RTPA Seat
Joy Doyle, Resort Triangle At Large
Linda Meckel, Resort Triangle At Large arrived at 8:44 AM

Board members absent
Ryan Smith, Northstar California/Hwy 267
Alexis Hill, Washoe County
Larry Finney, Truckee Tahoe Airport District
Jenna Prescott, Donner Summit
Danielle Hughes, Kings Beach/Tahoe Vista
Patrick Fraser, Palisades Tahoe/Highway 89
```

July 9, 2026, approved minutes, PDF page 1 (ordinary motions):
```
ACTION ITEMS
1. Approval of the July 9,, 2026 Agenda
It was moved by Meckel and seconded by Smith to approve today’s agenda as presented. Motion carried
unanimously.

2. Approval of the June 4, 2026 Minutes
It was moved by Deck and seconded by Meckel to approve the June 4, 2025 minutes as presented. Motion
carried unanimously.
```

October 1, 2026, approved minutes, PDF pages 1–2 (hardest case: abstention by surname, and a motion whose text names different minutes and bills than the item title):
```
2. Approval of the September 3, 2026 Minutes
Truckee North Tahoe Transportation Management Association   October 1, 2026​            Page of 4

===== PDF page 2 =====
It was moved by Shaw and seconded by Cremeen to approve the June 4, 2025 minutes as presented.
Motion carried with Doyle abstaining.

3. Approval of the August 2026 Bills
It was moved by Shaw and seconded by DesLauriers to approve payment of the May 2026 bills as
submitted. Motion carried unanimously.
```
