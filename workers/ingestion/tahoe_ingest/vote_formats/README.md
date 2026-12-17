# Minutes formats for votes

Each module here reads one publishing format of minutes into attendance, motions, and votes (IDEA-021). An agency picks
a format by name in its registry entry, never the other way around:

```json
"votes": {"format": "slt-action-minutes"}
```

| Format | Module | Used by | Reads |
| --- | --- | --- | --- |
| `slt-action-minutes` | `slt_action.py` | `slt`, `slt-planning` | "Roll Call" sentences (also one whose period was left off before "Mayor Bass was present …"), `Moved/Seconded:` and `Yes:`/`No:`/`Abstain:`/`Recused:`/`Absent (Recused):`/`Absent:` lines, consent exceptions such as `No: Robbins (item 6)`, `Action:` results |
| `slt-commission-action-minutes` | `slt_action.py` | `slt-parks-recreation-commission` | `Present:`/`Absent:` roll-call lines without a period, `Vote: Yes:` lines, no result line (the outcome is inferred), an item added to the minutes that renumbers the rest (matched by title) |
| `ayes-noes-lists` | `ayes_noes.py` | `tdpud`, `tfhd` | `Directors Present:`/`Absent:` or `Board in Attendance:` roll calls, `ACTION: Motion made by … seconded by …` or `MOTION by …, SECOND by …`, `AYES`/`NOES`/`ABSTAIN`/`ABSENT` lists or one line per member (`Director Brown – AYE`), recusal notes naming items |
| `upon-motion-ayes-noes` | `ayes_noes.py` | `north-tahoe-fire` | a roll call naming only those present (an `Absent:` vote list names the absent), late arrivals left unplaced, "The vote was four in favor" checked against the `Ayes` names |
| `granicus-vote-table`, `granicus-vote-table-rtc` | `granicus_vote_table.py` | `douglas-commissioners`, `douglas-planning`; `douglas-transportation` | transcribed minutes with `MOTION TO`/`RESULT`/`MOVER`/`SECONDER`/`AYES`/`NAYES`/`ABSTAIN` tables (`RESULT` decides the outcome); the `-rtc` variant takes the "REGIONAL TRANSPORTATION COMMISSIONERS PRESENT" list as the roll call and leaves out the Board's motions at a joint meeting; a voter outside the roll call (the Sheriff on the Liquor Board) is an exception |
| `trpa-ayes-nays` | `trpa.py` | `trpa-governing`, `trpa-advisory` | `Members present:`/`Members absent:` with alternates `(for Mr. X)` and unplaced arrivals, motion and seconder sentences, `Ayes`/`Nays`/`Abstentions`/`Absent` lists, voice votes as actions without votes, the TMPO consent calendar apart from TRPA's |
| `ivgid-yeas-nays` | `ivgid.py` | `ivgid` | roll-call sentences (late arrivals placed by their item note), `Moved By`/`Seconded By` blocks with `YEAS`/`NAYS`/`ABSTAIN` lists and counts, consent motions naming their items, renumbered items ("Formerly H.3"); stops at `ADJOURNMENT` (written comment is appended) |
| `stpud-slash-votes` | `stpud.py` | `stpud` | `ROLL CALL: Board of Directors:` and `Absent:` lines, `Moved X/Second Y/<Name> Yes/…` chains (no result line), consent items pulled to another item; reads drafts in later packets, since the approved copies are scans |

## How a format works

A module exposes `FORMATS = {"name": VoteFormat(version, parse)}`. `parse(pages, *, agenda)` is deterministic: no model,
no network, no database. It returns the roll call and one block per consent agenda and item heading (its number as printed, or None), with what it read
or the reason it could not (the shapes are in `__init__.py`). It does not judge the votes: `tahoe_ingest.vote_check`
validates every motion, however it was read:

- every name is in the roll call (`match_member`: the same name; a surname for a full name or the reverse, "Smith" or
  "J. Smith" for Jane Smith, "Ramirez Thomas" for Maria Ramirez-Thomas; a first-name variant of the only member with
  that surname; a printed name one letter from a single member's, such as "Jinkins" for Jinkens. Two members with the
  same surname are told apart only by a first name or initial, never guessed);
- every member present has one vote (yes, no, abstain, or recused) on each item the motion covers, and every member
  absent is listed absent;
- a printed count agrees with the names; a passed motion has more yes votes than no votes;
- each item heading matches one stored numbered agenda item (`AgendaItems.match`): its number and title agree with
  that item's, wherever the minutes print it (items heard out of agenda order keep their numbers); or, when the heading
  prints no number (the block's `number` is None) or a stale one, its title agrees with exactly one agenda item. The
  title always has to agree, so numbered lists of speakers and announcements are never items;
- a consent motion covers the consent section's items except those pulled or carrying their own motion, and its
  per-item exceptions name only items it covers.

A motion that names the votes but prints no result line gets the outcome the votes give (more yes than no: passed;
otherwise failed), stored and exported as inferred (`outcome_inferred`, `outcomeInferred`). A count without names
infers nothing unless it becomes derived votes.

"Carried unanimously" or a count with no names becomes yes votes for the members present (marked derived) only when the
roll call was read, the count equals the members present, and no arrival, departure, or recusal is noted that cannot be
placed before or after the motion. Otherwise the motion keeps its outcome and no per-member votes.

A block that fails is an exception: nothing of it is stored. `tahoe_ingest.votes` sends the roll call, the consent
agenda, or an item that failed to Claude; an answer is kept only if every quote is verbatim in the block and it passes
the same checks. A block the format marks `noClaude` (a voter outside the roll call, whom Claude could only drop) is
logged and never sent. A passage outside any agenda item that looks like a vote is logged and never sent. That includes a
vote under a heading that matches no single agenda item: a procedural heading such as "Approval of the Agenda" or
"Approval of Minutes" that the agenda does not list, a title that agrees with several items, or two headings matched to
one item. Such votes are not stored (the maintainer's decision of 2026-12-17). When the agenda does list the item
("Approval of Minutes of the November 4 Meeting") and the title agrees with it alone, the vote is stored under it.

An approved copy of minutes already read as a draft replaces the draft's rows unless it reads worse: no text (a scan),
or, read by the parser alone, fewer motions than the draft stored or a roll call that fails where the draft's was
read. Then the draft's rows stay and link to the draft, and the approved copy's URL and hash are recorded with the
reason so it is not downloaded again (`keptDraft` in the scan's report and in the run summary).

## Shared helpers

`__init__.py` holds what more than one layout needs, so a new format is mostly its own headings and motion sentence:

- `read_lists(lines, start, end, labels=VOTE_LABELS, stop=None)` reads labelled name lists (`Ayes:`/`AYES:`/`Yes:`/
  `YEAS:`, `Noes:`/`NAYS:`/`No:`, `Abstain:`/`Abstentions:`, `Absent:`, `Recused:`, and any label table a format
  passes) into `{vote: [names]}` and vote dicts, with the quote to store. Lists may wrap across lines (after a comma,
  "and", or a title, or as a line of names), share a line ("ABSENT: Wilson ABSTAIN: None"), and use semicolons; "None"
  is an empty list.
- `clean_name` drops titles (`TITLES`, including "Board President" and "Co-Chair"), courtesy titles (Ms., Mr., Dr.),
  and remote markers ("(via Zoom)", "(via telephonic)", "(zoom)") from a printed name.
- `apply_names` applies a body's `votes.names` (a misprinted spelling to the member's name) to a parse; the registry
  binds it to the agency's format, so formats never see it.
- `match_member` maps a printed name to a roll-call member as described above; `vote_check` uses it for every name.
- `AgendaItems` matches a heading to the agenda; a format can use `by_title` to tell an unnumbered item heading from
  other text, and leaves the matching itself to `vote_check` by giving the heading's number as printed, or None.

## Changing or adding a format

1. Find the failures: `python3 scripts/project.py worker vote-exceptions` lists open exceptions by format and reason,
   with the passage, whether Claude was called, and whether its answer was accepted. Accepted answers show what the
   parser should learn.
2. Change the module and add a fixture under `tests/fixtures/minutes/` (page text from the project's own PDF extraction,
   as published: leave out only e-signature audit pages and pages appended after the minutes) with tests in the format's own `tests/test_votes_<module>.py`.
3. Bump the module's `VERSION`. The next run reads minutes that left exceptions again from their stored text, with no
   download; `read-votes --force` reads every stored document again.

A new layout gets its own module and format name. Bodies whose minutes look alike share one format, and one module
may serve several closely related layouts (the maintainer's decision of 2026-12-17).
