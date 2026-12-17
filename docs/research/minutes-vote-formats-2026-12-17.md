# Minutes vote formats across followed agencies (2026-12-17)

The survey from phase 3 of [IDEA-021](../ideas/IDEA-021-voting-records.md). It covers every followed agency other than South Lake Tahoe's City Council and Planning Commission whose meetings carry a minutes link, and asks how simple each one's minutes are to read with a deterministic parser. Six Opus agents read the minutes in parallel, one group of agencies each, and wrote one report per agency. Those reports are in [`minutes-vote-formats-2026-12-17/`](minutes-vote-formats-2026-12-17/) and hold the counts, the wording, the parser's needs, and verbatim fixture excerpts. Names of members of the public are replaced with `[member of the public]`.

## Method and limits

- **Input.** The input was the published export (`/data/public-export.json`, generated 2026-12-17), not the database: this survey ran without production credentials. It held 397 meetings, 37 surveyed agencies with a `minutesUrl`, and 1 to 14 links each. Up to the five most recent links per agency were read with the pipeline's own extractor (`pdftotext -layout`). A packet link (`#page=N`) was read from page N for 25 pages. PDFs were deleted after extraction; no text was committed beyond the excerpts in the reports. Where the export had too few motions, agents read earlier packets or minutes from the same official listing (TDPUD, Northstar, TTSA, Truckee Fire, Washoe's Planning Commission archive).
- **Scanned minutes.** The pipeline has no OCR. To judge the layout anyway, the agents ran `tesseract` on one or two scanned documents per agency, and the reports mark those excerpts as OCR.
- **Network.** Twenty hosts were added to the development environment's allowlist for this survey. Every Legistar host, including `webapi.legistar.com`, returned an Akamai 403 to the development environment (not the agent proxy). Washoe's Legistar attachments and the Legistar API could not be read from here.
- **Not surveyed.** 17 followed agencies have no minutes link in the export, so they are not surveyed: the three Placer County bodies (HTTP 403 since October), the South Shore TMA, the South Tahoe Transit JPA, TTUSD, NTRPA, the CTC, LTVA's Marketing Services Committee, SLTTID, the Tahoe Blue Event Center stakeholders, California Fish and Game, both state parks entries, and the three federal entries. The federal and state parks entries are notice sources that post no minutes.

## Ranking

No agency is ready for `slt-action-minutes` as it stands; the SLT Parks and Recreation Commission comes closest. Every motion in a "named" format lists each member's vote. In a "derived" format the per-member votes have to come from the roll call under the existing "unanimous"/count rule, so they are worth less and fail more often.

### Ready for an existing format, with a variant

| Agency | Sample | Votes | Format |
| --- | --- | --- | --- |
| [SLT Parks and Recreation Commission](minutes-vote-formats-2026-12-17/slt-parks-recreation-commission.md) | 3 documents (1 approved, 2 drafts in packets), 6 motions | named `Yes:`/`Absent:` | `slt-commission-action-minutes`, a variant inside `slt_action.py` |

This is the city's own template, but today's parser stores nothing from it. Every roll call fails on "Present:"/"Absent:" lines with no period, "Co-Chair", and "Also, Present". The surname "Ramirez Thomas" is misspelled beyond the one-letter rule. The `Vote: Yes:` lines are not recognized. One item is added to the minutes and renumbers the rest. No result line is printed.

### New simple formats, in proposed build order

Grouped by publishing style; one module per style. Within a tier, agencies whose minutes are already in stored packet text (no new download) come first.

| Order | Proposed format | Agencies (sample) | Votes | What it needs beyond a parser |
| --- | --- | --- | --- | --- |
| 1 | `ayes-noes-lists` | [TDPUD](minutes-vote-formats-2026-12-17/tdpud.md) (8 drafts, 31 motions), [TTSA](minutes-vote-formats-2026-12-17/ttsa.md) (6, 28), [TFHD](minutes-vote-formats-2026-12-17/tfhd.md) (4, 14), [Town of Truckee](minutes-vote-formats-2026-12-17/truckee.md) (5, 13) | named | Truckee: page text from the Laserfiche portal's `DocumentService.aspx` JSON (the PDF download is behind a Cloudflare challenge). TFHD: a one-line-per-member variant. |
| 2 | `ntfire-ayes-noes` (likely a variant of 1) | [North Tahoe Fire](minutes-vote-formats-2026-12-17/north-tahoe-fire.md) (5, 23) | named | Absent directors appear only in vote lines, so attendance comes from them. |
| 3 | `legistar-minutes` | [El Dorado Supervisors](minutes-vote-formats-2026-12-17/el-dorado-supervisors.md) (5, 21), [El Dorado Planning](minutes-vote-formats-2026-12-17/el-dorado-planning.md) (5, 10) | named | Legistar's generated minutes. Stop at `ADJOURNED` (addendum items reprinted). Planning has no Present/Absent block in 2 of 5 documents and items out of agenda order. Closed-session votes in sentences stay exceptions. |
| 4 | `granicus-vote-table` | [Douglas Commissioners](minutes-vote-formats-2026-12-17/douglas-commissioners.md) (5, 31), [Douglas Planning](minutes-vote-formats-2026-12-17/douglas-planning.md) (3, 14), [Douglas RTC](minutes-vote-formats-2026-12-17/douglas-transportation.md) (1, 4) | named | Long transcripts with a fixed MOTION/RESULT/MOVER/SECONDER/AYES/NAYES table. RESULT overrides the motion text. The Sheriff votes on the Liquor Board. The RTC meets jointly with the Board, so only RTC motions belong to it. |
| 5 | `trpa-ayes-nays` | [TRPA Governing Board](minutes-vote-formats-2026-12-17/trpa-governing.md) (5, 10 named + 9 voice), [TRPA APC](minutes-vote-formats-2026-12-17/trpa-advisory.md) (3, 5) | named, voice votes unnamed | Alternates `(for Mr. X)`. No seconder on the Governing Board. Some lists don't cover everyone present (2 APC votes, a Nov 18 consent vote): exceptions. |
| 6 | `ivgid-yeas-nays` | [IVGID](minutes-vote-formats-2026-12-17/ivgid.md) (5, 30; 7 split) | named | Stop at ADJOURNMENT (written public comment is appended). Wrapped YEAS lists, renumbered items ("Formerly H.2"). The most split votes in the survey. |
| 7 | `stpud-slash-votes` | [South Tahoe PUD](minutes-vote-formats-2026-12-17/stpud.md) (3, 10) | named | Approved copies are copier scans; read the drafts from the next packet (text layer). |
| 8 | `slc-voting-record` | [State Lands Commission](minutes-vote-formats-2026-12-17/state-lands.md) (9 records, 40 tallies) | named | Read the "Voting Record" section of each meeting's own HTML page (already the stored agenda document), not the minutes link. The export's link for Aug 25 points at Oct 21's page. |
| 9 | `roll-call-dash-votes`, `ovpsd-pipe-roll-call` | [Truckee Fire](minutes-vote-formats-2026-12-17/truckee-fire.md) (6, 31; 12 "unanimously 4/0"), [OVPSD](minutes-vote-formats-2026-12-17/ovpsd.md) (3, 23) | named, some derived | OVPSD: the E-1 attachment link on the agenda page. |
| 10 | `inline-roll-call-votes`, `ayes-in-parentheses`, `lahontan-roll-call-ayes` | [Northstar CSD](minutes-vote-formats-2026-12-17/northstar-csd.md) (5, 24), [TDRPD](minutes-vote-formats-2026-12-17/tdrpd.md) (3, 16), [Lahontan Water Board](minutes-vote-formats-2026-12-17/lahontan-board.md) (2, 6) | named | Northstar: unnumbered items, matched by title. Lahontan: no roll call, approved minutes only, two months late. TDRPD: a small sample. |
| 11 | `ttad-numbered-motions` | [Truckee Tahoe Airport](minutes-vote-formats-2026-12-17/truckee-tahoe-airport.md) (6, 15) | named | The minutes are the next meeting's "TAB nn" attachment, not the agenda page the export links. No item numbers, so items are matched by title. |
| 12 | `simbli-minutes-api` | [LTUSD](minutes-vote-formats-2026-12-17/ltusd.md) (3 of 5, 11) | named | Not a text parser: Simbli's `GetMeetingMinutes` returns structured minutes with `VotingHTML` per agenda-tree item. Two meetings hit the Incapsula bot wall. |
| 13 | derived only | [TTD](minutes-vote-formats-2026-12-17/ttd.md) and [TTD RTCPC](minutes-vote-formats-2026-12-17/ttd-rtcpc.md) `ttd-motion-second` (7, 27), [Washoe Commissioners](minutes-vote-formats-2026-12-17/washoe-commissioners.md) `washoe-bcc-motion-sentences` (1, 14), [Washoe Planning](minutes-vote-formats-2026-12-17/washoe-planning.md) `washoe-pc-motion-sentences` (4, 32), [NTPUD](minutes-vote-formats-2026-12-17/ntpud.md) `ntpud-motion-sentence` (5, 6), [NTCD](minutes-vote-formats-2026-12-17/ntcd.md) `ntcd-agenda-table` (4, 18), [LTVA](minutes-vote-formats-2026-12-17/ltva.md) and [TDVA](minutes-vote-formats-2026-12-17/tdva.md) `moved-seconded-tally` (5, 31), [TNT-TMA](minutes-vote-formats-2026-12-17/truckee-north-shore-tma.md) `tma-moved-seconded` (2, 13), [NDEP water financing board](minutes-vote-formats-2026-12-17/ndep.md) `bfwp-moved-seconded` (3, 17) | "unanimous", counts, or named dissent only | Yes votes are never named. Each needs a full roll call and placed arrivals and departures to derive votes. TTD and NDEP also need a configured voting roster (non-voting seats; absent members never listed). Washoe's drafts are Legistar attachments, blocked from the development environment. The county's own site has the Commissioners' packets and the Planning Commission's signed minutes. NTPUD, NTCD, TNT-TMA, and NDEP share one motion grammar with per-agency roll calls. |

### Too narrative for a parser

None. Even Douglas County's near-verbatim transcripts and TRPA's narrative minutes put each vote in a labelled block.

### Not readable

| Agency | Why |
| --- | --- |
| [Tahoe City PUD](minutes-vote-formats-2026-12-17/tcpud.md) | Paper scans, no text layer. Through OCR the layout is one line per motion (`Motion to …: Pang / Wilkins / 5-0`), which would be a simple derived format if OCR were added. |
| [TCPUD Parks and Recreation Committee](minutes-vote-formats-2026-12-17/tcpud-parks-recreation-committee.md) | Scans. Even through OCR there are no votes: the two-member committee records recommendations. No `votes` entry recommended. |
| [PCTPA](minutes-vote-formats-2026-12-17/placer-transportation.md) | Scans. Through OCR it is a simple action-minutes form ("passed unanimously", "with X opposed"), covering four bodies in one document. |
| [Tahoe RCD](minutes-vote-formats-2026-12-17/trcd.md) | No minutes published. The links point at the next agenda's consent line; the packet is not posted. |

## Findings across agencies

- **Shared reading of name lists.** Most named formats are labelled lists (`Ayes:`/`AYES:`/`Yes:`/`YEAS:`, `Noes:`/`NAYS:`/`No:`, `Abstain:`/`Abstentions:`, `Absent:`). They differ mainly in the mover and seconder sentence and in the roll call. One shared helper for labelled name lists and surname matching against full-name roll calls would serve formats 1 to 10.
- **Drafts in stored packets are the better source in several places.** STPUD's and TTSA's approved minutes are scans or poor scanned text, and their drafts in the next packet are clean text. The phase 1 design has an approved copy with different text replace the draft's rows. An approved scan with no text, or one with worse text, should not wipe a clean draft.
- **Links that are not minutes.** For Washoe (both bodies), the airport, TRCD, and some TRPA meetings, `minutesUrl` points at an agenda item or agenda page, not the minutes document. State Lands' link names the wrong meeting. Washoe Planning's November 9 row repeats November 4's link. The `votes` step can only read these once `draft-minutes` or `meeting-records` follows the item to its attachment.
- **Items without numbers.** The airport and Northstar print no item numbers, and several bodies print items out of agenda order or with stale numbers (TDPUD, El Dorado Planning, TTD, Truckee Fire). The phase 1 rule that a heading carries a stored agenda number and comes after the previous one would reject them. Matching by title alone, or by title plus a second signal such as a TAB number, is needed for these.
- **Motions outside agenda items.** Douglas Planning's approval of the agenda and of minutes sits under unnumbered headings (6 of 14 motions). Closed-session report-outs appear in TFHD, El Dorado, and TDPUD. As designed these are logged and not stored.
- **No printed outcome.** SLT Parks and Recreation and two NDEP motions print votes or a motion but no result line.
- **Body membership.** Douglas County's Liquor Board adds the Sheriff as a voter. The Douglas RTC meets jointly with the Board. TTD's NDEP and Caltrans seats and NDEP's board include non-voting members. NTCD has a board member and a District Manager with the same surname.
- **Legistar API.** Unverified. Every Legistar host refused the development environment. El Dorado's minutes are Legistar's generated report, so its votes and roll calls are probably in the API. Washoe's minutes are Word files, so probably not. The El Dorado PDFs are regular enough that the API would be a cross-check, not a requirement. See the [API note](minutes-vote-formats-2026-12-17/legistar-api.md) for the queries to run from the Cloud Run job (event 5287, El Dorado Board of Supervisors, October 20).

## Questions for the maintainer

Decided on 2026-12-17 (recorded in [IDEA-021](../ideas/IDEA-021-voting-records.md)): 1 yes, 2 yes, 3 no, 4 yes, 5 agreed, 6 yes. The Legistar API is not to be queried.


1. May items with no printed number be matched by title alone, when the title agrees with exactly one agenda item of the meeting (airport, Northstar, Lahontan)?
2. When minutes print votes but no outcome, should the outcome be inferred from the votes (more yes than no is "passed"), or left unstated?
3. Should a vote under an unnumbered procedural heading (approval of the agenda or minutes) be stored against the meeting with no agenda item, or keep being logged only?
4. Should an approved copy that yields no text, or worse text than the draft, keep the draft's rows instead of replacing them? (Proposed: yes; keep the draft until the approved copy reads at least as well.)
5. OCR is outside the current design. It would unlock Tahoe City PUD and PCTPA, and the approved STPUD and TTSA copies. Proposed: no OCR now; read drafts from packets where they exist.
6. The format names above are proposals. Should one module serve several closely related layouts (formats 1 and 2, and the four derived "moved/seconded … unanimously" agencies), as the README's "bodies whose minutes look alike share one format" allows?
