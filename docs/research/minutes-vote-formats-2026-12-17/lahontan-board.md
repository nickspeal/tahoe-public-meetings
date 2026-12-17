# lahontan-board: Lahontan Regional Water Quality Control Board
## Sample
Two approved minutes PDFs from the board's agenda/minutes listing on waterboards.ca.gov, read from the pipeline's `pdftotext -layout` extract: 2026-05-06 (a two-day meeting, May 6-7, 7 pages) and 2026-08-06 (6 pages). Both have text layers. Minutes are posted only once adopted at the next meeting (the August minutes say "Adopted" October 1), so they lag about two months; no drafts. Only two documents existed for 2026 in the export.

## Roll call
No roll-call item and no present/absent statement. Page 1 prints a two-column "Water Board Members" block with full names, honorific and home town ("Kimberly Cox, Ph.D., Helendale", "Rick Dever, Crestline"), then State Water Board counsel/liaison and staff blocks. May lists 4 members, August 5 (Edwin Alonzo added); the board has more seats, and members not listed (vacant or absent) are not mentioned. Attendance is otherwise visible only in each roll-call vote. No alternates. Teleconference participation is mentioned only as a procedure.

## Motions and votes
Every action item: `Motion: Moved by Member Dr. Cox, seconded by Member Dr. Pearce, to adopt the order as presented. Board Clerk called for a roll call vote and the motion carried by the following votes:` then one line per member, title + surname + vote: `Member Dr. Cox  Aye`, `Member Dever  Aye`, `Member Alonzo  Abstain`, `Vice Chair Dr. Pearce  Aye`, `Chair Dr. Loux  Aye`.
Counts: May 6-7, 3 motions (minutes, items 4 and 5); August 6, 3 (minutes, items 4 and 5). 6 motions, all carried, all named roll calls: 27 Aye, 1 Abstain (a new member abstaining on minutes of a meeting before his term). No Nay, recusal, failure, or "unanimous". Mover naming varies ("Moved by Member Dr. Cox", "Moved by Member Dever, seconded by Dr. Cox", "Moved by Dr. Cox, seconded by Dr. Pearce"). A vote list can split across a page header (August item 4: three names on page 2, two on page 3 after "Board Meeting Minutes -3- August 6, 2026"). No consent calendar in the sample. Informational items have "PUBLIC COMMENTS" / "COMMENTS BY WATER BOARD" narrative and no motion. Closed session: "The Water Board members did not enter Closed Session."

## Item numbering
Arabic numbers in agenda order, continuous across the two days of the May meeting (1-8 on May 6, 9-13 on May 7). The stored agenda layouts (fixtures `lahontan-board--2026-05-06` and `--2026-08-06`) have the same numbers. Titles are upper case and differ in wording from the agenda's: "4. AMENDED WASTE DISCHARGE REQUIREMENTS FOR MP OPERATIONS LLC MOUNTAIN PASS MINE AND MILL OPERATIONS, SAN BERNARDINO COUNTY" versus agenda "Amended Waste Discharge Requirements for Mountain Pass Mine and Mill"; "5. WASTE DISCHARGE REQUIREMENTS FOR THE DEATH VALLEY …" versus agenda "Adoption of Waste Discharge Requirements for …"; August item 4 has a leading asterisk ("4. *REVISED …"). Title agreement must be tolerant (token overlap, not equality).

## Consistency
Same template and clerk in both (header block, "View the full Agenda and listen to the audio of this meeting", item headings, motion paragraph, vote table, "Prepared by … Adopted" footer). Minor variation in mover wording only.

## Same format as
Not `slt-action-minutes`; nothing else in this survey. Its own parser (the other California Water Boards regions may use the same clerk template; unverified).

## Verdict
NEW SIMPLE FORMAT: `lahontan-roll-call-ayes`. Every motion is a named roll call, which is the best case for validation. The parser needs: attendance from the "Water Board Members" block (full names, honorifics, towns; map to surnames) or, more robustly, from the union of names in each meeting's roll-call votes; item headings `N. TITLE` (titles wrap over 2-3 lines); the `Motion: Moved by … seconded by …` sentence; vote lines `(Member|Vice Chair|Chair) (Dr. )?<Surname>  Aye|Nay|Abstain|Recused|Absent`, joined across page headers. Exceptions: members who are neither listed nor voting (cannot be marked absent; store present members only), multi-day meetings in one document (one meeting row in the database), title matching. Volume is small (about six meetings a year) and only approved minutes exist.

## Fixture excerpts
2026-08-06 approved minutes, PDF page 1 (member list, the only attendance printed):
```
                                Water Board Members
   Kimberly Cox, Ph.D., Helendale                Jeff Loux, Ph.D., Truckee
   Rick Dever, Crestline                         Robert Pearce, Ph.D., Chalfant
   Edwin Alonzo, Victorville
```
2026-05-06 approved minutes, PDF page 3 (ordinary motion):
```
   Motion: Moved by Member Dever, seconded by Dr. Cox, to adopt the order as
   presented. Board Clerk called for a roll call vote and the motion carried by the
   following votes:
      Member Dr. Cox                     Aye
      Member Dever                       Aye
      Vice Chair Dr. Pearce              Aye
      Chair Dr. Loux                     Aye
```
2026-08-06 approved minutes, PDF page 2 (abstention):
```
2. MINUTES
   Motion: Moved by Member Dr. Cox, seconded by Member Dever, to approve May 6-
   7, 2026, meeting Minutes as presented. Board Clerk called for a roll call vote and the
   motion carried by the following votes:
      Member Dr. Cox                    Aye
      Member Dever                      Aye
      Member Alonzo                     Abstain
      Vice Chair Dr. Pearce             Aye
      Chair Dr. Loux                    Aye
```
2026-08-06 approved minutes, PDF pages 2-3 (vote list split by a page header):
```
   Motion: Moved by Member Dr. Cox, seconded by Member Dever, to adopt the order
   as presented. Board Clerk called for a roll call vote and the motion carried by the
   following votes:
      Member Dr. Cox                    Aye
      Member Dever                      Aye
      Member Alonzo                     Aye

===== PDF page 3 =====
Board Meeting Minutes                     -3-                             August 6, 2026

      Vice Chair Dr. Pearce              Aye
      Chair Dr. Loux                     Aye
```
