# IDEA-022: Agenda attachments that arrive only by email

Status: inbox
Stage: unassigned

## Problem and audience
The South Shore Transportation Management Association (`south-shore-tma`) posts only a one-page agenda on ss-tma.org. Its board packet attachments go out by email to its mailing list as file attachments. The emails have no "view in browser" link and no public URLs. So readers see only the agenda's wording and never the material behind it, which is the main reason the entry's coverage note says staff reports are not published.

## Smallest useful version
Option A, which needs no code, comes first: ask SSTMA to post the attachments next to each agenda on its board meetings page. Existing discovery would then capture them.

If SSTMA declines, read the emails with the pipeline:

- **A dedicated inbox subscribes to SSTMA's list directly** (not forwarded by a person), so the original sender authentication headers survive. The ingestion job reads it with a free API, such as the Gmail API on a project-owned account, during its scheduled run.
- **Only authenticated mail counts.** A message is accepted only if its sender domain is listed for the agency in `agencies.json` and DKIM passes for that domain. Everything else is ignored and noted in the run summary. Anyone can send mail to the address, so a spoofed agenda must never publish.
- **Attachments are processing inputs like any PDF or DOCX** (decision 0004). Text and provenance are stored: sender, message ID, received time, file name, and SHA-256. The file is not kept.
- **They are matched to a meeting** by the date in the subject or the agenda text, and attach only to a meeting that discovery already stored. Email never creates a meeting, which keeps decision 0033 intact.
- **The meeting page names the source** ("Sent by SSTMA to its email list; not posted online") and shows the extracted text, because there is no official link to send readers to.
- Configured per agency by format name, for example `"emailDocuments": {"format": "list-attachments", "senders": ["ss-tma.org"]}`, never by agency ID (decision 0027).

Deferred: any other agency, legacy `.doc` files, and replies or corrections sent later in a thread.

## Evidence and dependencies
- The maintainer receives SSTMA agendas and attachments by email (2026-12-17); they are attachments only.
- Needs a new decision: documents with no public URL break the "link to official documents" principle and the source-first provenance model.
- SSTMA's permission to republish the extracted text is advisable before launch, even though the material goes to a public mailing list.
- Cost: inbox and API are free; extra summarization for about one meeting a month is well under $0.10.

## Acceptance criteria
- An authentic SSTMA email's attachments appear on the matching stored meeting within one scheduled run, with the email provenance shown.
- A message that fails DKIM, comes from an unlisted domain, or matches no stored meeting publishes nothing and is reported.
- No attachment file persists after processing.

## Open questions
- Will SSTMA post the files itself (option A)?
- Which account owns the inbox, and where do its credentials live (Secret Manager on the ingestion job)?
- Should readers get a way to request the original file, such as SSTMA's contact address?

## Links and updates
- Decisions 0004, 0014, 0027, 0033, 0040.
- 2026-12-17: recorded after the maintainer asked how to include emailed SSTMA agendas and attachments.
