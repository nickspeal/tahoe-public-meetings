# washoe-commissioners: Washoe County — Board of Commissioners
## Sample
1 minutes document for 2026, plus 1 older one to check the template:
- October 27, 2026, draft: item 7.A.1 of the December 8, 2026 agenda. Read from the December 8 agenda packet that the county posts on its own site (`www.washoecounty.gov/bcc/board_committees/2026/files/12.8.26 BCC AGENDA PACKET.pdf`, 797 pages), packet pages 23-57 (minutes pages 1-34 plus the signature page). Text layer present. Saved as `minutes/washoe-commissioners/extra/2026-10-27-minutes.txt`.
- April 23, 2024, approved ("F" = final), from the county's `clerk_minutes` archive, used only to confirm the template is stable.

Not read: the three sampled links (September 8, September 15, October 27) all point at the later meeting's Legistar agenda PDF (`#page=5` / `#page=8`), and the extracted text is the agenda's item list ("8.A.1. Approval of minutes ... Attachments: 2026-10-13 Staff Report, 2026-08-25 W, 2026-09-08 W"), not minutes. The minutes are Word-derived Legistar attachments of that item (the staff-report fixture names them: "2026-09-08 W" at `washoe-nv.legistar1.com/washoe-nv/attachments/3438bb9f-...`). Every Legistar host (`washoe-nv.legistar.com`, `washoe-nv.legistar1.com`, `webapi.legistar.com`) returned an Akamai "Access Denied" 403 to this environment on 2026-12-17, so the September minutes could not be fetched; only the October 27 minutes were reachable, through the county's copy of the December 8 packet. The county archive page links no 2025-2026 minutes, only that packet.

## Roll call
A `PRESENT:` list at the top, one member per line as "Full Name, Title" ("Clara Andriola, Chair", "Mariluz Garcia, Vice Chair", "Alexis Hill, Commissioner"), then staff (Deputy County Clerk, Assistant County Manager, Chief Deputy District Attorney), then `ABSENT:` with the same layout when someone is absent (2024 sample: "Mariluz Garcia, Commissioner"). A late arrival is marked with an asterisk on the roll call ("Michael Clark, Commissioner*") and a timestamped line where it happened ("*10:09 a.m. Commissioner Clark arrived at the meeting."); recesses print who was absent on return ("11:00 a.m. The Board reconvened with Commissioner Garcia absent.", 2024). Staff absences are noted too ("Chief Deputy District Attorney (CDDA) Michael Large was absent for this vote.") and must not be read as member absences. Text elsewhere uses "Chair Andriola", "Vice Chair Garcia", "Commissioner Hill" (title + surname). No alternates (the body has none); remote attendance not seen.

## Motions and votes
Clerk-written narrative with one fixed sentence per vote: `On motion by <Title Surname>, seconded by <Title Surname>, which motion duly carried on a 5-0 vote, it was ordered that Agenda Item 10 be approved, authorized, and directed.` Dissenters and absentees are named inside the sentence: `... carried on a 3-2 vote, with Commissioner Clark and Commissioner Herman voting no, ...`; `... carried on a 4-0 vote with Commissioner Garcia absent, ...` (2024). Failed motions use a different order: `On motion by Chair Hill seconded by Commissioner Andriola to <action>, the motion failed on a 2-2 vote with Commissioner Garcia absent and Vice Chair Herman and Commissioner Clark voting no.` (2024).
- October 27, 2026: 14 motions; 13 "carried on a 5-0 vote", 1 "carried on a 3-2 vote" naming the two no votes. 2024 sample: 11 motions; 4-0 with the absent member named (9), one 3-1 naming the no vote and the absent member, one failed 2-2; an abstention was discussed but the vote sentence still read 3-1 with the absent member named.
- Counts only plus named exceptions: yes votes are never listed by name; they are the members present minus those named "voting no"/"abstaining"/"absent". With the PRESENT list and the arrival/departure timestamps (which sit in the narrative in meeting order), every member's vote is derivable.
- Consent: one sentence for a range, `... it was ordered that Consent Agenda Items 7A1 through 7H1 be approved.`; donations as a group, `... Agenda Items 6A1 through 6A3 be accepted.` Discussion of a consent item (7F1) is printed before the consent motion without pulling it. No per-item consent exceptions in the sample.
- Items with no vote: public comment, announcements, presentations; ordinance first readings ("Bill No. 1964 was introduced by Commissioner Hill, and legal notice for final action of adoption was directed."). Board appointments print each member's announced choices ("Commissioner Herman announced her votes for Kim Toulouse and ...") before the motion.
- Public speakers are named in full throughout the public comment sections; fixtures must replace them.

## Item numbering
Each item starts at the left margin with the Legistar file number and the agenda number: `26-0754 AGENDA ITEM 10 Recommendation to ...` for regular items, `26-0736 7A1 Approval of minutes ...` for consent and donation items (dots dropped from the agenda's `7.A.1.`), under a heading `CONSENT AGENDA ITEMS – 7A1 THROUGH 7H1`. Numbers and titles match the October 27 agenda (7.A.1 to 7.H.1, then 8 to 22) once dots are normalised; the file number is a second key. Consent ranges must be expanded against the stored agenda.

## Consistency
The same clerk template in 2024 and 2026 (header, PRESENT/ABSENT lists, "On motion by ..., seconded by ..., which motion duly carried on a N-N vote ... it was ordered that ..." sentence, timestamped arrivals and recesses). Long narrative around it (34 pages for one meeting), but the vote sentence itself is formulaic.

## Same format as
Not `slt-action-minutes`, not the El Dorado Legistar block. Close in spirit to `washoe-planning` (counts in words plus named dissenters and absentees), but the wording differs ("which motion duly carried on a 5-0 vote" vs "which passed with a vote of six for, none against"); one parser could hold both sentence patterns, but they are different clerks' templates.

## Verdict
NEW SIMPLE FORMAT: `washoe-bcc-motion-sentences`. Reading is a regular expression over a single sentence (`On motion by X, seconded by Y, which motion duly carried|the motion failed on a N-M vote[, with ... voting no][ and ... absent|abstaining], it was ordered that (Consent )?Agenda Item(s) A( through B)? ...`) inside items found by `^\d\d-\d{4}\s+(AGENDA ITEM )?<number>`. Per-member votes are derived from the PRESENT list minus named no/absent/abstaining members, so the parser must track arrivals, departures and recesses by their timestamped lines (all placed in order in the narrative) and treat a count that disagrees with attendance as an exception. Exceptions to expect: sentences that wrap the vote around a long action text, failed motions, consent ranges spanning sections, staff absences, and appointments decided by announced choices. Only one 2026 document could be read, so the template's stability rests on the 2024 comparison.

## Fixture excerpts
October 27, 2026 draft minutes, December 8 packet page 23 (minutes page 1) (roll call):
```
                      BOARD OF COUNTY COMMISSIONERS
                         WASHOE COUNTY, NEVADA

TUESDAY                                10:00 A.M.                    OCTOBER 27, 2026

PRESENT:
                                Clara Andriola, Chair
                              Mariluz Garcia, Vice Chair
                              Alexis Hill, Commissioner
                            Michael Clark, Commissioner*
                            Jeanne Herman, Commissioner


                      Evonne Strickland, Deputy County Clerk
                      David Solaro, Assistant County Manager
```
and packet page 25: `*10:09 a.m.    Commissioner Clark arrived at the meeting.`

October 27, 2026 draft minutes, packet page 45 (ordinary motion):
```
              There was no response to the call for public comment.

               On motion by Commissioner Herman, seconded by Commissioner Hill,
which motion duly carried on a 5-0 vote, it was ordered that Agenda Item 10 be approved,
authorized, and directed.
```

October 27, 2026 draft minutes, packet page 38 (consent range):
```
              On motion by Commissioner Hill, seconded by Vice Chair Garcia, which
motion duly carried on a 5-0 vote, it was ordered that Consent Agenda Items 7A1 through
7H1 be approved. Any and all Resolutions or Interlocal Agreements pertinent to Consent
Agenda Items 7A1 through 7H1 are attached hereto and made a part of the minutes thereof.
```

October 27, 2026 draft minutes, packet page 56 (split vote) and April 23, 2024 final minutes, PDF page 18 (failed motion):
```
               On motion by Chair Andriola, seconded by Commissioner Hill, which
motion duly carried on a 3-2 vote, with Commissioner Clark and Commissioner Herman
voting no, it was ordered that Ordinance No. 1770, Bill No. 1961, be adopted, approved,
and published in accordance with NRS 244.100.
```
```
              On motion by Chair Hill seconded by Commissioner Andriola to
acknowledge receipt of the Registrar of Voters’ selection of the Early Voting and Election
Day locations and schedule for the 2024 Primary Election, as required by NRS
293.3561(2)(b), the motion failed on a 2-2 vote with Commissioner Garcia absent and Vice
Chair Herman and Commissioner Clark voting no.
```
