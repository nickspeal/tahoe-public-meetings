# ovpsd: Olympic Valley Public Service District Board of Directors
## Sample
Three draft minutes, all "Item E-1" on the following meeting's agenda page (a WordPress post on ovpsd.org). The agenda page links each item's exhibit PDF; E-1 is the draft minutes:
- 2026-09-29: `https://ovpsd.org/wp-content/uploads/2026/10/E-1_2026-09-29_RegularMeetingMinutes_DRAFT.pdf` (7 pages, minutes #958)
- 2026-10-27: `.../2026/11/E-1_2026-10-27_RegularMeetingMinutes_DRAFT.pdf` (7 pages)
- 2026-11-17: `.../2026/12/E-1_2026-11-17_RegularMeetingMinutes_Draft.pdf` (10 pages, minutes #960)
The link is found on the agenda page as the `href` whose file name starts `E-1_` (the item's own link in the ordered list). With curl the uploads answer HTTP 403 from the site's Cloudflare edge (as the source review SR-049 already records); with Python urllib and the project's user agent (the pipeline's fetcher) they download normally. All three have a text layer (`Producer: Microsoft: Print To PDF`) and were extracted with `pdftotext -layout`; PDFs deleted after extraction. Approved copies were not sought.

## Roll call
Under "A. Call to Order, Roll Call, and Pledge of Allegiance": `Directors Present: Dale Cox, Katy Hover-Smoot, Bill Hudson, Richard Koffler, and Joshua Toub` and `Directors Absent: None` (or a full name), then `Staff Present:` (name, title) and `Others Present:` (public). Full names in the roll call; surnames with "Director" in the text, bare surnames in vote lines. Remote attendance is marked with an asterisk and footnote (`Dale Cox*` / `*Joined via noticed teleconference.`, November 17). No alternates. No arrival or departure is noted anywhere in the sample, yet see the September 29 F-4 vote below.

## Motions and votes
Every motion has a prose sentence naming mover and seconder and the outcome, followed by a named roll-call line for all five directors:
`Director Toub moved to approve the financial consent agenda, which Director Koffler seconded, and the motion passed unanimously.` / `Cox – Yes | Hover-Smoot – Yes | Hudson – Yes | Koffler – Yes | Toub – Yes` (en dash, pipe separators, always in the same alphabetical order).
Outcome wording varies: "passed unanimously", "the motion passed", "passed by roll call", "was approved via roll-call vote", "The resolution was adopted following a roll call vote", "The Resolution was adopted by roll-call …". Mover phrasing varies too ("moved to", "motioned to", "made a motion, seconded by Director X to adjourn").
Counts: September 29, 7 motions; October 27, 9; November 17, 7. 23 motions in 3 documents, all with a named five-member vote line. Values: Yes, Absent (9 lines on October 27 for the absent Hover-Smoot; 1 unexplained on September 29), Abstain (2 on November 17: Hover-Smoot on the minutes of a meeting she missed, Koffler on his own nomination). No No votes, no failed motions, no recusals. Each item also opens with a summary sentence of the action ("The Board reviewed the item, accepted public comment, and adopted Resolution 2026-20.").
Consent: "D. Financial Consent Agenda Items" (D-1 to D-15 or so, check register and progress payments) is approved by one motion under the D heading; no per-item exceptions or pulled items in the sample. Adjournment (H) also has a recorded vote each time. Items with direction but no motion ("The Board directed staff to allow automatic renewal … with no Board action required") have no vote line.

## Item numbering
Lettered sections A-H with hyphenated item numbers (B-1…B-5, D, E-1, F-1…F-7, G-1…G-7), the same labels the agenda page's ordered list prints and that the stored agenda items carry (see SR-049, `html_ordered_list.py`). Titles match the agenda's. "A. Call to Order …" is printed twice (once with the roll call, once for the pledge).

## Consistency
Identical template and the same board secretary in all three ("By, J. Asher"); footer "OVPSD Board Minutes – <date> Page N of M"; header "EXHIBIT E-1 / N Pages". Minor wording variation in the prose only.

## Same format as
Not `slt-action-minutes` and no other agency in this survey. Closest in spirit to `stpud` (every member named in one line) but a different syntax. One own parser.

## Verdict
NEW SIMPLE FORMAT: `ovpsd-pipe-roll-call`. The `Name – Vote | …` line is the vote of record and names every director, so a parser needs only: the Directors Present/Absent lines (strip `*`), lettered/hyphenated item headings, the mover/seconder sentence (two or three phrasings; "Director X moved … Director Y seconded"), and the pipe line with values Yes/No/Abstain/Absent. Getting the document is the extra step: the draft minutes are not in a packet; the pipeline must follow the next agenda page's E-1 item link (currently "a draft link to an agenda item is not read"). Exceptions to expect: a vote line marking a member "Absent" who is in the roll call with no departure noted (September 29 F-4, Hudson; he votes Yes on the next item), which validation should reject or treat as an unnoted departure/return.

## Fixture excerpts
2026-09-29 draft (E-1 exhibit of the October 27 agenda), PDF page 1 (roll call):
```
A.     Call to Order, Roll Call, and Pledge of Allegiance.
Director Cox called the meeting to order at 8:30 a.m.

Directors Present: Dale Cox, Katy Hover-Smoot, Bill Hudson, Richard Koffler, and Joshua Toub

Directors Absent: None
```
2026-09-29 draft, PDF page 2 (financial consent agenda motion):
```
Director Toub moved to approve the financial consent agenda, which Director Koffler seconded, and the
motion passed unanimously.
Cox – Yes | Hover-Smoot – Yes | Hudson – Yes | Koffler – Yes | Toub – Yes
```
2026-09-29 draft, PDF page 5 (hardest: member present at roll call recorded Absent with no departure noted):
```
F-4     Review of Policy 3085 – Disposal of Surplus Property
The Board reviewed the item, accepted public comment, and adopted Resolution 2026-22 approving
revisions to the District’s Disposal of Surplus Property Policy

Ms. Asher reviewed the Board Report and proposed revisions to Policy 3085.

Public Comment – None.

Director Hover-Smoot moved to waive the reading and adopt Resolution 2026-22, which Director Toub
seconded. The resolution was adopted following a roll call vote.
Cox – Yes | Hover-Smoot – Yes | Hudson – Absent | Koffler – Yes | Toub – Yes
```
2026-11-17 draft (E-1 exhibit of the December 15 agenda), PDF page 1 (remote member) and PDF page 3 (abstention):
```
Directors Present: Dale Cox*, Katy Hover-Smoot, Bill Hudson, Richard Koffler, and Joshua Toub
*Joined via noticed teleconference.
```
```
Director Koffler moved to approve the Board of Directors meeting minutes for October 27th, 2026, which
Director Toub seconded and passed by roll call vote.
Cox – Yes | Hover-Smoot – Abstain | Hudson – Yes | Koffler – Yes | Toub – Yes
```
