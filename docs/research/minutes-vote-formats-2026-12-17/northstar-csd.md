# northstar-csd: Northstar Community Services District (Board of Directors)
## Sample
5 draft minutes documents, each printed at the front of the next regular meeting's "Complete Board Packet" (EvoGov), all with a text layer:
- From the export links: September 16 (packet of October 21, PDF pages 4 to 6) and October 21 (packet of November 18, pages 4 to 6). The extracted windows run on into the "Approval of Claims & Demands" item that follows; the minutes end at "ADJOURNMENT: / The meeting adjourned at …" and the signature block.
- Added to widen the sample (the two given hold 3 motions): June 17 (packet of July 15, pages 4 to 9), July 15 (packet of August 19), and August 19 (packet of September 16), found through the site's `/meetings/year_events/?calendar_id=508&year=2026` listing. Only the first 9 pages of each packet were extracted; PDFs were deleted.
Nothing was unreadable.

## Roll call
After a sentence ("President Radanovich called the meeting to order … The Pledge of Allegiance and roll call followed."), labelled columns of surnames: "DIRECTORS PRESENT             Brown, Forni, Radanovich" (no colon) and "DIRECTORS ABSENT:             Ives, Roeder" ("None" when all attended). "STAFF PRESENT:" (surnames) and "OTHERS PRESENT:" (full names of members of the public and of other agencies' representatives) follow; OTHERS PRESENT must never be read as members, and one person listed there shares a director's surname (an NPOA representative surnamed Roeder, who also gives the NPOA update), so name matching must stay within the roll call. Departure: "Director Brown left the meeting at 10:26 A.M." on its own line between items (June 17). No arrivals, alternates, or remote attendance in the sample.

## Motions and votes
24 motions in 5 documents (Jun 17: 11, Jul 15: 4, Aug 19: 6, Sep 16: 2, Oct 21: 1), every one with a named roll-call vote, all in one wrapped paragraph (indented for item motions):
"Director Brown moved to approve the Purchase of a Fire Engine (Type 1) … Director Forni seconded; roll call was taken. Yes: Directors Brown, Forni, and Radanovich. Noes: None. Abstain: None. Absent: Ives and Roeder. The motion carried."
- Labels in order: `Yes:`, `Noes:`, `Abstain:`, `Absent:`, all inline on the same lines (no line per label), names with a leading "Directors" on the Yes list only.
- All 24 carried; every Noes and Abstain is "None" (24 of 24); 12 list absent members. The result sentence is "The motion carried." on item motions; consent motions end with the Absent list and no result sentence.
- After the June 17 departure, the three remaining motions list "Absent: Brown" and four Yes names.
- Consent calendar: "Director Forni moved to approve the following consent calendar items:" then lettered items ("a. August 19, 2026 Regular Meeting Minutes", "b. Approval of Claims and Demands – Paid and Unpaid"), then "Director Brown seconded; roll call was taken. Yes: …". No pulled items seen.
- Closed session: "President Radanovich stated there was no reportable action taken during Closed Session." No votes reported out.

## Item numbering
The minutes print no item numbers: items are capitalized titles ("APPROVAL TO PURCHASE FIRE ENGINE (TYPE 1)", "RESOLUTION 26-11 – RESOLUTION ESTABLISHING AN APPROPRIATIONS LIMIT FOR FISCAL YEAR 2026-27") under capitalized section headings (CONSENT CALENDAR, RECURRING BUSINESS, NEW BUSINESS, DIRECTOR REPORTS). The only number printed is in the closed-session heading ("CLOSED SESSION PURSUANT TO AGENDA ITEMS 12 THROUGH 13"). The agenda (`northstar-csd-board`) numbers items under the same capitalized headings, so motions must be matched to agenda items by title, as for the airport.

## Consistency
Identical template in all five (one Board Secretary). Wording is formulaic: "moved to approve …", "seconded; roll call was taken.", the four labels, "The motion carried."

## Same format as
Not `slt-action-minutes`. The labels are the shared `VOTE_LABELS` (Yes, Noes, Abstain, Absent) as in `ayes-noes-lists`, but inline in one paragraph rather than one per line, and the items are unnumbered. The airport also has unnumbered capitalized item titles; no other agency here has the inline "seconded; roll call was taken. Yes: …" paragraph.

## Verdict
NEW SIMPLE FORMAT: `inline-roll-call-votes`. Every motion in the sample (24 of 24) has a mover, a seconder, and four labelled name lists in a fixed sentence pattern, so a parser can read it by splitting the paragraph at the labels (the shared `vote_names` would then handle each part). It needs: the "DIRECTORS PRESENT"/"DIRECTORS ABSENT:" columns, "left the meeting at" notes, the consent lead-in with lettered items, title-only matching of items to the agenda (with the risk that a title differs from the agenda's; the sample titles are the agenda's in capitals), and restriction of names to the roll call. Expected exceptions: none in the sample; the likely ones are a noes or abstain list with names in a form not yet seen, and an item whose printed title does not agree with the agenda's.

## Fixture excerpts
Roll call, September 16, 2026 (draft, packet of October 21), PDF page 4:
```
DIRECTORS PRESENT             Brown, Forni, Radanovich

DIRECTORS ABSENT:             Ives, Roeder
```

Consent calendar, September 16, 2026, PDF page 4:
```
CONSENT CALENDAR
Director Forni moved to approve the following consent calendar items:
 a. August 19, 2026 Regular Meeting Minutes
 b. Approval of Claims and Demands – Paid and Unpaid

Director Brown seconded; roll call was taken. Yes: Directors Brown, Forni, and Radanovich.
Noes: None. Abstain: None. Absent: Ives, Roeder.
```

Ordinary motion, September 16, 2026, PDF page 5:
```
       Director Brown moved to approve the Purchase of a Fire Engine (Type 1) in the amount
       of $1,303,042 with the understanding that the reflected tax rate be corrected to show
       the applicable Placer County sales tax rate. Director Forni seconded; roll call was
       taken. Yes: Directors Brown, Forni, and Radanovich. Noes: None. Abstain: None.
       Absent: Ives and Roeder. The motion carried.
```

Hardest case: a departure, then a motion with the departed member absent, June 17, 2026 (draft, packet of July 15), PDF pages 7 to 8:
```
Director Brown left the meeting at 10:26 A.M.



                                                                                                  4

===== PDF page 8 =====
       Director Ives moved to approve Resolution 26-10 Adopting the Northstar Community
       Services District Fiscal Operating & Capital Budget for 2026-27. Director Forni
       seconded; roll call was taken. Yes: Directors Forni, Ives, Radanovich, and Roeder. Noes:
       None. Abstain: None. Absent: Brown. The motion carried.
```
