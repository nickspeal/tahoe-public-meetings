# Minutes formats for votes

Each module here reads one publishing format of minutes into attendance, motions, and votes (IDEA-021). An agency picks
a format by name in its registry entry, never the other way around:

```json
"votes": {"format": "slt-action-minutes"}
```

| Format | Module | Used by | Reads |
| --- | --- | --- | --- |
| `slt-action-minutes` | `slt_action.py` | `slt`, `slt-planning` | "Roll Call" sentences (also one whose period was left off before "Mayor Bass was present …"), `Moved/Seconded:` and `Yes:`/`No:`/`Abstain:`/`Recused:`/`Absent (Recused):`/`Absent:` lines, consent exceptions such as `No: Robbins (item 6)`, `Action:` results |

## How a format works

A module exposes `FORMATS = {"name": VoteFormat(version, parse)}`. `parse(pages, *, agenda)` is deterministic: no model,
no network, no database. It returns the roll call and one block per consent agenda and numbered item, with what it read
or the reason it could not (the shapes are in `__init__.py`). It does not judge the votes: `tahoe_ingest.vote_check`
validates every motion, however it was read:

- every name is in the roll call (a printed name one letter from a single member's, such as "Jinkins" for Jinkens,
  counts as that member);
- every member present has one vote (yes, no, abstain, or recused) on each item the motion covers, and every member
  absent is listed absent;
- a printed count agrees with the names; a passed motion has more yes votes than no votes;
- each item number is a stored agenda item whose title agrees with the printed title;
- a consent motion covers the consent section's items except those pulled or carrying their own motion, and its
  per-item exceptions name only items it covers.

"Carried unanimously" or a count with no names becomes yes votes for the members present (marked derived) only when the
roll call was read, the count equals the members present, and no arrival, departure, or recusal is noted that cannot be
placed before or after the motion. Otherwise the motion keeps its outcome and no per-member votes.

A block that fails is an exception: nothing of it is stored. `tahoe_ingest.votes` sends the roll call, the consent
agenda, or an item that failed to Claude; an answer is kept only if every quote is verbatim in the block and it passes
the same checks. A passage outside any numbered item that looks like a vote is logged and never sent.

## Changing or adding a format

1. Find the failures: `python3 scripts/project.py worker vote-exceptions` lists open exceptions by format and reason,
   with the passage, whether Claude was called, and whether its answer was accepted. Accepted answers show what the
   parser should learn.
2. Change the module and add a fixture under `tests/fixtures/minutes/` (page text from the project's own PDF extraction;
   leave out signature audit pages and the names of members of the public) with a test in `tests/test_votes.py`.
3. Bump the module's `VERSION`. The next run reads minutes that left exceptions again from their stored text, with no
   download; `read-votes --force` reads every stored document again.

A new layout gets its own module and format name. Bodies whose minutes look alike share one format.
