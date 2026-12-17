# ntpud: NTPUD — Board

## Sample
All manifest entries are draft minutes inside later agenda packets on ntpud.org (text layer present; `pdftotext -layout` pages N to N+24). Minutes documents read: **5**, all marked "DRAFT MINUTES":
- September 9, 2026 Special Meeting (Board training), October 13 packet page 10.
- September 9, 2026 Regular Meeting, October 13 packet pages 11–14 (not a manifest entry; it follows the special-meeting minutes in the same extract, so I read it too).
- November 3, 2026 Special Meeting, December 8 packet pages 11–12.
- November 10, 2026 Regular Meeting, December 8 packet pages 13–16.
- November 12 & 13, 2026 Special Meeting – Board Workshop, December 8 packet page 17. The manifest lists 2026-11-12 and 2026-11-13 as two meetings pointing at the same page (identical extracts); it is one minutes document covering both days.

Each minutes document ends at a page footer "Regular/Special Meeting Minutes / <date> / <packet page>"; the next packet material (a staff report "ITEM: F-3") starts on the following page.

## Roll call
A sentence in the opening paragraph under `CALL TO ORDER/ESTABLISH QUORUM`, surnames with titles: "Directors Thompson, Hughes, Coolidge, and President Daniels were present." Variants seen:
- Absence: "Director Coolidge was absent." (both September 9 meetings); "President Daniels was not present." (November 3).
- Late arrival: "Director Mourelatos arrived at 2:24 p.m." (November 10), and the vote that he missed says so explicitly.
- Redundant title inside the list: "Directors Thompson, Hughes, Director Mourelatos, and President Daniels were present."
- Remote attendance appears only for counsel ("Legal Counsel Nelson was also present via Zoom").
Staff follow in the same paragraph ("District Staff in attendance included General Manager Johnson, ..."). The board is five directors; the president is titled "President" in the roll call but "Director Daniels" when seconding.

## Motions and votes
Every recorded action is a paragraph starting `MOTION:`, in one sentence family: "MOTION: Director <X> moved to <action>. Director <Y> seconded the motion, which carried <result>." 6 motions in 5 documents (the training and workshop meetings have none):
- 4 "carried unanimously in favor" (September 9 regular: consent and tree lighting; November 3: Resolution 2026-22; November 10: Resolution 2026-23).
- 1 count with the missing member named: "which carried 4-0. Director Mourelatos was not present to vote." (November 10 consent, before his 2:24 arrival).
- 1 split vote with the dissenter named: "which carried in favor 4-1. Director Thompson opposed the motion." (November 10, F.1 public art).
No abstentions, recusals, or failed motions in the sample. Consent calendar: the items are listed, then one `MOTION:` approves "the consent calendar"; no pulled items or per-item exceptions seen. A motion made in discussion and not voted on appears as narrative without the `MOTION:` prefix ("Director Thompson moved to spend $42,000 ... but the Board wanted further discussion."), so only `MOTION:` paragraphs should be read. Typo seen inside action text: "$42,00".

## Item numbering
Lettered sections, numbered items inside, copied from the agenda: `E. CONSENT CALENDAR`, `F. GENERAL BUSINESS` / `1. Review, Discuss, and Possibly Endorse ...`. Letters shift with the meeting (consent is F on September 9, E on November 10). The district's own item references use letter-number ("ITEM: F-3" on the following staff report), so the key is letter + number. The printed titles are the agenda titles, with a narrative summary appended after an en dash on the same line ("... Art Installation – GM Johnson introduced the item ..."), so the title must be cut at the first " – " followed by narrative. No renumbering seen.

## Consistency
Identical template and phrasing across all five documents (same board secretary); minor variation only in the result clause ("carried unanimously in favor" / "carried 4-0." / "carried in favor 4-1.").

## Same format as
Not `slt-action-minutes`. The "<Title> <X> moved to ... seconded ... carried unanimously" sentence family resembles `ntcd`, `truckee-north-shore-tma`, and `ndep`, but the wording differs in each (NTPUD's `MOTION:` prefix and "which carried ... in favor" are unique). One parser with a small table of phrasings per agency could read all four; the roll calls differ completely.

## Verdict
NEW SIMPLE FORMAT (`ntpud-motion-sentence`). The minutes are short and templated, the roll-call sentence lists present and absent members with titles, every action is a `MOTION:` paragraph with mover and seconder, and the result clause is one of three regular shapes. "Unanimously" derives yes votes for the members present; "4-0. Director X was not present to vote." and "4-1. Director X opposed the motion." give the full vote when combined with the roll call. A parser needs: the roll-call sentence (present list, "was absent"/"was not present", "arrived at <time>"); `MOTION:` paragraph to the end of the sentence containing "carried"; result clause variants; section letter + item number with the title cut before the narrative dash; and the minutes boundary inside a packet (title block "DRAFT MINUTES" to the next page whose footer is not "Meeting Minutes"). Exceptions: a late arrival with a "carried unanimously" motion that does not say who was present (here the clerk did say), and any multi-day meeting like November 12 & 13 (no votes there). Since minutes are drafts in a packet that the pipeline already stores, no extra download is needed.

## Fixture excerpts
November 10, 2026, draft minutes, December 8 packet, PDF page 13 (roll call with late arrival):
```
CALL TO ORDER/ESTABLISH QUORUM
The regular meeting of the North Tahoe Public Utility District Board of Directors was held on
Tuesday, November 10, 2026, at 2:00 P.M. at the North Tahoe Event Center. Directors
Thompson, Hughes, Coolidge, and President Daniels were present. Director Mourelatos arrived
at 2:24 p.m. District Staff in attendance included General Manager Johnson, Chief Financial
Officer Grimes, Engineering and Operational Manager Pomroy, Recreation, Parks, and Facilities
```

November 3, 2026, draft minutes, December 8 packet, PDF page 11 (ordinary motion, unanimous):
```
         MOTION: Director Hughes moved to Adopt Resolution 2026-22 – Adopting a
         Mitigated Negative Declaration and Mitigation Monitoring and Reporting Program
         for the Secline Beach Enhancement Project; Approving the Project; and
         Authorizing Related Actions. Director Thompson seconded the motion, which
         carried unanimously in favor.
```

November 10, 2026, draft minutes, December 8 packet, PDF page 14 (consent with a member not yet present, then a split vote):
```
         MOTION: Director Coolidge moved to approve the consent calendar. Director
         Thompson seconded the motion, which carried 4-0. Director Mourelatos was not
         present to vote.
```
```
             MOTION: Director Mourelatos moved to Endorse the Public Art Selection
             Committee’s Recommendation for the Community Gathering Space – Public
             Art Project and authorize the General Manager to execute an agreement with
             Jake Balcom Sculpture in the amount of $75K for the procurement of the Art
             Installation, subject to the final design review by the Board of Directors before
             final fabrication. Director Hughes seconded the motion, which carried in favor
             4-1. Director Thompson opposed the motion.
```
