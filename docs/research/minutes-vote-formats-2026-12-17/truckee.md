# truckee: Town of Truckee
## Sample
5 approved minutes documents, all Town Council, from the public export's links (each a Laserfiche DocView HTML page on portal.laserfiche.com, repository `r-6a91ddbc`, folder `\Town Council\Meeting Minutes\2026\`): September 22 (regular, 6 pages), October 13 (special, 4 pages), October 13 (joint meeting with the Tahoe Forest Hospital District board, 6 pages), October 27 (regular, 6 pages), November 10 (regular, 5 pages). None are drafts.

How the text was reached: the DocView page is a JavaScript viewer with no document text in its HTML. The PDF download (`/Portal/ElectronicFile.aspx?docid=…&repo=…`) answers HTTP 403 with a Cloudflare "Just a moment..." challenge page, so a plain HTTP client cannot download a PDF. `/Portal/GeneratePDF10.aspx?key=<id>&PageRange=…&repo=…` answers with a job token, but retrieving the generated PDF was not established (follow-up requests failed at the connection level, and probing was stopped). What works without a browser: two JSON POSTs to `https://portal.laserfiche.com/Portal/DocumentService.aspx/`:
- `GetBasicDocumentInfo` with `{"repoName":"r-6a91ddbc","entryId":<id>}` gives the page count, name ("2026-09-22 - Regular"), and metadata fields (Meeting Body, Meeting Date, Meeting Type); `edocUrl` is null and `hasImagedPages` is true (the documents are stored as page images plus a text layer).
- `GetTextHtmlForPage` with `{"repoName":"r-6a91ddbc","documentId":<id>,"pageNum":N,"showAnn":false,"searchUuid":""}` returns that page's stored text as HTML with `<br>` line breaks.

All 27 pages of the 5 documents were read this way; the text is clean (it carries the DocuSign envelope ID line of the signed original, so it comes from the signed PDF, not OCR). It is not `pdftotext -layout` output: there is no column layout, and some bullet characters come through as blanks or "o". Using this agency needs a Laserfiche text fetch in the votes step (POST JSON per page) instead of a PDF download; nothing else in the pipeline reads Laserfiche today.

## Roll call
Printed as item 2 on one line: "2. Roll Call: Council Members; Polivy, Romack, Zabriskie, Vice Mayor Henderson, and Mayor Klovstad." (note the semicolon after "Council Members"). Absences follow on their own line: "Absent: Council Member Polivy." (October 27, November 10). Surnames with titles (Council Member, Vice Mayor, Mayor). Staff follow under "Staff Present:" and are not members.
- Late arrival: a time in parentheses in the roll call, "Vice Mayor Henderson (4:12 p.m.)", plus a note later, "Council Member Henderson arrived at 4:12 p.m. during presentations." (October 13 special; the note uses a different title for the same member).
- Early departure: a line between items, "Vice Mayor Henderson left the meeting at 6:48 p.m." (November 10), after which the vote lists name her as absent.
- Joint meeting (October 13): the roll call has two blocks, "Town of Truckee: Council Members: Dave Polivy, Lindsay Romack, …" and "Tahoe Forest Hospital District: Directors: Mary Brown (Zoom), …", with full names; each body votes separately on the same item.
- No alternates. Remote attendance appears only for the hospital board member in the joint meeting ("(Zoom)").

## Motions and votes
13 motions in 5 documents, every one with a named vote: Sep 22: 2, Oct 13 special: 2, Oct 13 joint: 2 (one by the Council, one by the hospital board), Oct 27: 3, Nov 10: 4.
- Mover and seconder in a sentence: "It was moved by Vice Mayor Henderson, and seconded by Council Member Zabriskie, to approve the Consent Calendar Items …" (consent) or "The staff recommendation was moved by Council Member Romack, seconded by Council Member Zabriskie, and adopted with the following vote:" (items). The joint meeting's hospital motion reads "moved by Board Member Darzynkiewicz, seconded by Board Member Wong".
- Then one line each, in this order: `Ayes:`, `Noes:`, `Absent:`, `Abstained:`, names with titles ("Council Member Zabriskie, Council Member Romack, Vice Mayor Henderson, and Mayor Klovstad."), "None." when empty. The Ayes list wraps mid-name across lines ("Vice Mayor" / "Henderson"), so a continuation rule must join lines until the next label, not only after a trailing comma.
- Result line: "The motion passed unanimously." (6 motions, Sep 22 and Oct 13) or "The motion passed 4-0." / "3-0." (7 motions, Oct 27 and Nov 10). The count always equals the Ayes list.
- No noes, abstentions, recusals, or failed motions in the sample (13 of 13 unanimous among those present). Absent lists: 7 motions name absent members (Polivy; Polivy and Henderson after her departure).
- Consent calendar: one motion; the motion sentence names the items covered ("Items 6.1 through 6.6 and 6.8 through 6.11"), each item is printed with what it did in the past tense ("6.1 Approved the minutes of …"), then "The Consent Calendar … carried with the following vote:". A pulled item is noted first ("Council Member Zabriskie pulled Item 6.7 for further discussion.") and gets its own motion later. No per-item exceptions in vote lines.
- Items with direction only ("Council Direction:" bullets) have no motion; there are several each meeting.
- Clerk errors seen: "Vice Mayor Klovstad" in the Ayes of both October 13 special motions (she is Mayor); "Council Member Henderson" for the Vice Mayor (October 13, twice); on September 22, item 6.7's motion is followed by a stray "The Consent Calendar carried with the following vote:" before its vote lines. Titles therefore cannot be trusted to identify members; surnames can.

## Item numbering
Minutes print the agenda's numbers: sections "6. Consent Calendar", "7. Discussion Items", items "6.7", "7.1" with the agenda title and "Recommended Action:". Consent items are printed with their numbers and an action-style restatement rather than the agenda title (e.g. "6.4 Adopted Resolution 2026-48 amending …"), so title agreement for consent items needs the looser overlap. No renumbering seen.

## Consistency
One template across all five (same clerk office; Deputy Town Clerk signs). Minor variation: consent motion wording, "passed unanimously" vs "passed 4-0", the joint meeting's two roll-call blocks. Text extraction (via Laserfiche) is uniform.

## Same format as
Not `slt-action-minutes`: no "Roll Call" heading with "Present were" sentences, no `Moved/Seconded:` line, and no `Action:` lines. The vote lines themselves (`Ayes:`/`Noes:`/`Absent:`/`Abstained:`) use labels the shared `VOTE_LABELS` already knows. The same "moved … seconded … then labelled name lists" shape appears at tdpud (`ACTION:`/`AYES:`/`NAYS:`/`ABSTAIN:`/`ABSENT:`), ttsa (`MOTION by … SECOND by …` / `AYES:`/`NOES:`/`ABSENT:`/`ABSTAIN:`), tfhd (`ACTION: Motion made by …` / `AYES:`/`Abstention:`/`NAYS:`/`Absent:`), and tdrpd's consent votes. One parser with configurable mover sentence and roll-call labels could read Truckee, tdpud, ttsa, and tfhd.

Outside this set, north-tahoe-fire (surveyed separately, proposed `ntfire-ayes-noes`) prints the same `Ayes:`/`Noes:`/`Abstain:`/`Absent:` lines after an "Upon motion by Director X, seconded by Director Y" sentence and would fit the same format.

## Verdict
NEW SIMPLE FORMAT: `ayes-noes-lists` (shared with tdpud, ttsa, tfhd), plus a Laserfiche text fetch. The vote structure is as regular as South Lake Tahoe's: every motion in the sample has a mover, seconder, and four labelled name lists, and the result line's count always matches. A parser needs: the one-line roll call with "Council Members;" and an "Absent:" line, an arrival time in parentheses, "left the meeting at" notes between items, "moved by X, (and) seconded by Y" sentences, vote lines that wrap mid-name, consent item ranges ("6.1 through 6.6 and 6.8 through 6.11") and "pulled Item 6.7", and match members by surname while ignoring titles (titles are wrong in 4 places). Exceptions to expect: the joint meeting (two bodies, two roll calls; the hospital board's vote belongs to tfhd, not Truckee, and should be skipped or routed), the stray consent line on September 22 (harmless if the parser takes the nearest preceding motion sentence). The blocker is not the layout but the source: the votes step must fetch page text through the Laserfiche DocumentService instead of downloading a PDF, because the PDF link is behind a Cloudflare challenge.

## Fixture excerpts
Roll call with a late arrival, October 13, 2026 special meeting, Laserfiche page 1 (DocumentService text):
```
1. Call to Order: Mayor Klovstad called the meeting to order at 4:02 p.m.
2. Roll Call: Council Members; Polivy, Romack, Zabriskie, Vice Mayor Henderson (4:12 p.m.), and
Mayor Klovstad.
```

Ordinary motion, October 27, 2026 regular meeting, Laserfiche page 3:
```
The staff recommendation, with Council’s additional direction, was moved by Vice Mayor
Henderson, seconded by Council Member Romack, and adopted with the following vote:
Ayes: Council Member Zabriskie, Council Member Romack, Vice Mayor
Henderson, and Mayor Klovstad.
Noes:  None.
Absent:  Council Member Polivy.
Abstained: None.
The motion passed 4-0.
```

Consent vote, then a departure that changes later votes (the next three motions list "Absent: Council Member Polivy and Vice Mayor Henderson." and "passed 3-0"), November 10, 2026, Laserfiche page 2:
```
The Consent Calendar carried with the following vote:
Ayes: Council Member Zabriskie, Council Member Romack, Vice Mayor
Henderson, and Mayor Klovstad.
Noes:  None.
Absent:  Council Member Polivy.
Abstained: None.
The motion passed 4-0.
Vice Mayor Henderson left the meeting at 6:48 p.m.
```

Hardest case (stray consent line between a pulled item's motion and its votes), September 22, 2026, Laserfiche page 3:
```
The staff recommendation was moved by Council Member Zabriskie, seconded by Council
Member Romack, and adopted with the following vote:

The Consent Calendar carried with the following vote:
Ayes: Council Member Zabriskie, Council Member Polivy, Council Member
Romack, Vice Mayor Henderson, and Mayor Klovstad.
Noes:  None.
Absent:  None.
Abstained: None.
The motion passed unanimously.
```
