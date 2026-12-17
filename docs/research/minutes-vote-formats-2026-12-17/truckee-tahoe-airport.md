# truckee-tahoe-airport: Truckee Tahoe Airport District (Board of Directors)
## Sample
6 draft minutes documents, all with a text layer. The export's 5 links point to page 2 of the next meeting's agenda PDF ("Item 2 on the September 23, 2026 agenda", and so on), whose text is only the agenda's consent list ("1. Minutes: August 26, 2026, Regular Meeting ---- TAB 01"); no minutes text is in the agenda. The minutes themselves are separate attachments of that meeting, listed on the meeting's attachments page, `https://truckeetahoeairport.com/board_meetings/<id>/attachments` (the bare `/board_meetings/<id>` answers 404), as files named by TAB: "TAB 02 - SEPTEMBER 3, 2026 SPECIAL MEETING MINUTES.pdf", downloaded from `/board_meetings/<id>/view_file?file=tab+02+-+september+3%2C+2026+special+meeting+minutes.pdf`. Read this way:
- meeting 409 (September 23 agenda): August 26 regular (TAB 01, 6 pages), September 3 special (TAB 02, 4 pages; budget workshop);
- meeting 412 (October 21 agenda): September 23 special (TAB 01, 2 pages), September 23 regular (TAB 02, 4 pages);
- meeting 411 (December 2 agenda): October 16 special (TAB 02, 6 pages; budget workshop), October 21 regular (TAB 03, 8 pages).
PDFs were deleted after extraction. Nothing was unreadable. The pipeline does not read these today: a draft link to an agenda item is skipped, and the minutes file would have to be found on the attachments page by its TAB and the "MINUTES" name (the `airport-tab-files` staff report rule already reads that page and the agenda's TAB column).

## Roll call
A vertical labelled list with full names and titles: "DIRECTORS PRESENT: President David Diamond / Vice President Greg Horvath / Director Mary Hetherington / Director Teresa O’Dette / Director Kat Rohlf", and "DIRECTORS ABSENT: Vice President Greg Horvath" when someone is absent (August 26, October 21). Remote attendance: "(via Teleconference)" after the name (September 23). Late arrival: "(arrived at 1:02 PM)" after the name (September 3). Departure: a separate line, "Vice President Horvath left meeting at 4:31 PM" (September 23; note "left meeting", without "the", which the shared `presence_notes` pattern does not match). Visitors are counted, not named ("VISITORS’ PRESENT: 23"). Every line of every page is numbered in the left margin (pleading-paper line numbers, "42   MOTION #1 …"), which a parser must strip.

## Motions and votes
15 motions in 6 documents (Aug 26: 4, Sep 3: 1, Sep 23 special: 1, Sep 23 regular: 2, Oct 16: 1, Oct 21: 6), 4 of them motions to adjourn. Each starts with a numbered, dated label and names mover and seconder: "MOTION #2 AUGUST 26, 2026: Director Hetherington motioned to approve … Director Rohlf seconded the motion." Two vote styles:
- Summary sentence, 13 motions: "President Diamond and Directors Hetherington, O’Dette, and Rohlf voted in favor of the motion. Motion passed." (titles shared across a list: "Directors Hetherington, O’Dette, and Rohlf"; or "President Diamond, Vice-President Horvath, Director Hetherington, and Director Rohlf"; once "Director Hetherington, and Rohlf"). A no vote is a second sentence: "President Diamond opposed the motion." (August 26, MOTION #3).
- Per member, 2 motions (September 23 regular): "President Diamond, yes. Director Hetherington, no. Director Rohlf, yes. Director O’Dette, yes. Motion passes."
- Split votes: 2 of 15 (August 26 #3, 3–1, Diamond opposed; September 23 #1, 3–1, Hetherington no). No abstentions or recusals seen.
- Members not voting are simply not named: on September 23 Horvath, present at the 3:00 PM roll call, left at 4:31 PM and is absent from both motions, with no "absent" in the vote.
- Consent: one motion naming TAB numbers, not item numbers: "to approve the Consent Items Tabs 01 – 06 and Tab 08" (October 21; TAB 07 was removed under "MODIFICATION OF AGENDA").
- Numbering errors: October 21 has two "MOTION #5" (the PI 204 policy and the adjournment).

## Item numbering
The minutes print no item numbers. Each item is a capitalized title, sometimes with its TAB: "CONVENIENCE FEE CHARGE FOR CREDIT CARD USE (TAB 05)", "AIRPORT OFFICE BUILDING LEASE"; consent items are bullets with dashed TAB leaders like the agenda's. The agenda (`truckee-tahoe-airport-board`) numbers items 1 to 17 and prints a TAB for some of them; TAB numbers are not item numbers (presentations and reports without a TAB shift them), and the minutes' own item order can differ (September 23: the lease item was moved ahead of public comment and consent). Matching a motion to an agenda item therefore needs the title, with the TAB, where printed, mapped through the agenda's TAB column as a second signal. The README's validation ("item number must match a stored item") cannot be met as written.

## Consistency
One template and clerk across all six documents ("The following is a condensed version of …", "THIS SET OF MINUTES IS A CONDENSED VERSION …", the numbered-motion label, line numbers in the margin). Vote wording varies between the summary sentence and per-member lines; special meetings (budget workshops) hold only an adjournment motion.

## Same format as
None. Not `slt-action-minutes` (no Moved/Seconded line or Yes:/No: lines), and no other agency in this survey uses "MOTION #n <DATE>:" with "voted in favor of the motion" sentences. Northstar CSD shares only the unnumbered capitalized item headings.

## Verdict
NEW SIMPLE FORMAT: `ttad-numbered-motions`, after two prerequisites: reaching the minutes (the TAB attachment of the next meeting, not the agenda page the export links), and title-based item matching. The motions themselves are highly regular: every one has the "MOTION #n DATE:" label, a mover, a seconder, and either a "voted in favor" sentence (plus an "opposed the motion" sentence for no votes) or per-member "Name, yes/no." pairs, and a "Motion passed/passes." result; 15 of 15 in the sample. A parser needs: margin line numbers stripped, the vertical roll call with "(arrived at …)" and "(via Teleconference)", "left meeting at" notes, title-sharing name lists ("Directors Hetherington, O’Dette, and Rohlf"), and item headings matched by title (TAB as a second signal). Expected exceptions: any member present but not named in a vote and with no departure noted (they become an unexplained gap, correctly rejected), duplicate motion numbers (harmless if the number is not used as a key), and consent motions identified by TAB lists.

## Fixture excerpts
Roll call with a late arrival, September 3, 2026 special meeting (draft, TAB 02 of the September 23 meeting), PDF page 1:
```
 6   DIRECTORS PRESENT: President David Diamond
 7                     Vice President Greg Horvath (arrived at 1:02 PM)
 8                     Director Mary Hetherington
 9                     Director Teresa O’Dette
10                     Director Kat Rohlf
```

Ordinary motion, August 26, 2026 regular meeting (draft, TAB 01 of the September 23 meeting), PDF page 3:
```
104   MOTION #2 AUGUST 26, 2026: Director Hetherington motioned to approve the amendment to
105   the Master Fee Schedule, effective September 1, 2026, to include a 3% fee for the use of credit
106   card payments. Director Rohlf seconded the motion. President Diamond and Directors
107   Hetherington, O’Dette, and Rohlf voted in favor of the motion. Motion passed.
```

Split vote in summary style, August 26, 2026, PDF page 4:
```
118   MOTION #3 AUGUST 26, 2026: Director Hetherington motioned to approve Version 1 with the
119   addition of the Employee of the Month Program of Policy Instruction 110. Director O’Dette
120   seconded the motion. Directors Hetherington, O’Dette, and Rohlf voted in favor of the motion.
121   President Diamond opposed the motion. Motion passed.
```

Hardest case: departure after the roll call, then a split vote named per member without the departed member, September 23, 2026 regular meeting (draft, TAB 02 of the October 21 meeting), PDF pages 1 to 2:
```
31   CALL MEETING TO ORDER: 4:30 PM
32   Vice President Horvath left meeting at 4:31 PM
33   VISITORS’ PRESENT: 23
34   SPECIAL ORDERS OF BUSINESS: None.
35   MODIFICATION OF AGENDA: President Diamond requested to move the Airport Office Building
36   Lease ahead of Public Comments and the Consent Calendar. There was consensus of support for
37   President Diamond’s request.
38   AIRPORT OFFICE BUILDING LEASE


                                                                                        Page 1 of 4

===== PDF page 2 =====
39   Mr. Robb Etnyre, General Manager, reviewed the staff report on the proposed final Airport Office
40   Building Lease.
41   PUBLIC COMMENT: None
42   MOTION #1 SEPTEMBER 23, 2026: Director O’Dette motioned to approve the Airport Office
43   Building lease to Truckee River Ventures as written, starting October 1, 2026. Director Rohlf
44   seconded the motion. President Diamond, yes. Director Hetherington, no. Director Rohlf, yes.
45   Director O’Dette, yes. Motion passes.
```
