# ntcd: NTCD — Board

## Sample
4 approved minutes PDFs from ntcd.org (listing PDFs, text layer present): April 27 (4 pages), August 12 (5), September 28 (4; the file is named `2026.09.26-NTCD-Board-Minutes.pdf` but the minutes are dated September 28), November 17 (5), 2026. Each is the posted agenda reproduced as a table (item number | agenda text | packet page) with minutes text written into the item cells, plus the agenda's legal boilerplate on page 1.

## Roll call
A two-column header block, not a sentence: supervisors in the left column, staff and guests in the right column, so `pdftotext -layout` interleaves them on the same line:
```
Present: Supervisor Sarnoff               D. Olson, Assistant District Manager
         Supervisor Araujo                M. Kelly, District Manager
...
Absent:  Supervisor Bacon
```
"Supervisor <Surname>" one per line; Present and Absent both listed (8 seats; 5 present each time). Alternates appear as "V. Busse, Alternate for / Supervisor Hill" (November 17, wrapped over two lines), while "Supervisor Hill" is also in the Absent list. Hazard: the District Manager is "M. Kelly" (staff, right column) and there is a "Supervisor Kelly" on the board; on November 17 Supervisor Kelly was absent and District Manager Kelly present, and the minutes mention "District Manager Kelly" in item text. The right column wraps too ("K. Hoffman, Washoe County Deputy District" / "Attorney"). No arrivals, departures, or remote notes (all meetings were on Teams; November 17 hybrid, not per person). A "2 Supervisor Roll Call" agenda item has no text.

## Motions and votes
One sentence per motion at the end of the item cell: "Motion to <action>, presented by Supervisor <X> and seconded by Supervisor <Y>. Carried unanimously." (April and August use "presented by"; September and November use "moved by"). 18 motions in 4 documents (5, 5, 4, 4); **all 18 "Carried unanimously."** No counts, no named votes, no abstentions, recusals, or failed motions. Consent calendar: one motion sentence printed under the consent-calendar boilerplate, before the table of consent items (lettered A–H under item 5); item 6 "Consent Calendar Items Pulled for Further Discussion" was empty in every sample. Deferrals are prose ("This action has been deferred and a motion to create a sub committee ... will be agendized for next meeting.", September 28) and tabling is a motion ("Motion to table the item for future discussion", November 17).

## Item numbering
The minutes are the agenda table, so numbers and titles match the agenda by construction (items 1–15, consent sub-items A–H, agency reports A–D). But in the extracted text the item number sits in the left column at the vertical middle of its cell, so it often lands in the middle of the item's paragraph rather than beside its title ("7   stream restoration on the Pat Willis property ...", "8   the employer-paid HSA contribution. The new fiscal year opens ... 99", August 12), and the packet page number appears at the right end of the same line. The title is the "For Possible Action: ..." line that starts the cell. A parser must assign each number to the cell containing it.

## Consistency
Same agenda-table template every time; minor wording variation ("presented by"/"moved by"; heading "Board Meeting Minutes" vs "Board of Supervisors Meeting Minutes"); column widths vary, which moves the interleaving.

## Same format as
Not `slt-action-minutes`. The motion sentence ("Motion to ..., moved by X and seconded by Y. Carried unanimously.") is close to `truckee-north-shore-tma` ("It was moved by X and seconded by Y to ... Motion carried unanimously.") and to `ndep` and `ntpud`; a single sentence-family parser could cover them with per-agency phrasings, but NTCD's two-column roll call and table layout need their own code.

## Verdict
NEW SIMPLE FORMAT (`ntcd-agenda-table`). Votes are always "Carried unanimously" with mover and seconder named, and attendance lists both Present and Absent, so per-member yes votes can be derived for every motion under the existing rule (5 present, no arrivals or departures in the sample). A parser needs: split the Present/Absent block by column (supervisors only; "Supervisor <Surname>" lines and the "Alternate for / Supervisor <X>" pair), the motion sentence with "presented by"/"moved by", the item-number-in-cell layout, and the consent motion above the consent table. Exceptions: alternates (the alternate is present, the member is listed absent: stored as whoever is present, as the plan says), the Kelly name collision (only "Supervisor Kelly" may match the roster), and any non-unanimous vote whose wording is not yet seen. Value is modest: every recorded vote in the sample is unanimous, and the board meets every one to three months.

## Fixture excerpts
November 17, 2026, approved minutes, PDF page 1 (roll call with alternate and staff interleaved):
```
     Present: Supervisor Felton               D. Olson, Assistant District Manager
                Supervisor Araujo                  M. Kelly, District Manager
                Supervisor Martin                  K. Hoffman, Washoe County Deputy District Attorney
                Supervisor Tarkanian               M. Jenkins, DCNR Conservation Districts Program
                V. Busse, Alternate for            J. Hartley, Supervisor-elect
                Supervisor Hill
      Absent:   Supervisor Sarnoff
                Supervisor Bacon
                Supervisor Hill
                Supervisor Kelly
```

November 17, 2026, approved minutes, PDF page 4 (ordinary motions; item number 9 in the middle of its cell):
```
     Motion to approve the NTCD Financial Report for October 2026, moved by Supervisor Araujo and
     seconded by Supervisor Felton. Carried unanimously.
     For Possible Action: Discussion of and Potential Action Regarding Incline Village General
     Improvement District Letter Dated September 24th, 2026
     Discussion of Incline Village General Improvement District’s General Counsel’s letter requesting a
     public retraction of a statement regarding non-compliance with the restrictive deed covenants
     contained in Washoe County Document No. 3765889. IVGID Board Meeting where this is
9    discussed can be found here: https://ivgid.portal.civicclerk.com/event/745/media                       31
     Deputy District Attorney Hoffman recommended that the board take no action and hold no
     discussion on this item today, and that it be set for a future closed attorney-client session. Staff
     will send a poll to schedule that meeting.
     Motion to table the item for future discussion, moved by Supervisor Felton and seconded by
     Supervisor Tarkanian. Carried unanimously.
```

August 12, 2026, approved minutes, PDF page 2 (hardest case: consent motion printed before the consent table, items lettered with the cell letter mid-text):
```
Motion to approve the Consent Calendar presented by Supervisor Sarnoff and seconded by Supervisor
Araujo. Carried unanimously.
                                                 Agenda Item                                                   Page
5    Discussion/ For Possible Action (Business)
          For Possible Action: Approval of the Board of Supervisors Meeting Minutes for April
     A                                                                                                           5
          27, 2026
          For Possible Action: Approval of the NTCD Financial Report for April 2026
          As of 4/30/26, the District’s fund balance was $316,386. This represents the District’s
          available spendable resources (assets minus liabilities). The April financial report reflects
     B    a deficit of $9,890. A Health Savings Account employer contribution of $1,500 for each                 9
```
