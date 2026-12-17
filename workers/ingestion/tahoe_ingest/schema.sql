CREATE TABLE IF NOT EXISTS agencies (
  id text PRIMARY KEY, name text NOT NULL, short_name text NOT NULL,
  official_url text NOT NULL, source_url text NOT NULL,
  last_checked_at timestamptz, status text NOT NULL DEFAULT 'never_checked', error text
);
CREATE TABLE IF NOT EXISTS meetings (
  id text PRIMARY KEY, agency_id text NOT NULL REFERENCES agencies(id), source_id text NOT NULL,
  title text NOT NULL, starts_at timestamptz, local_date date, timezone text NOT NULL DEFAULT 'America/Los_Angeles',
  status text NOT NULL DEFAULT 'unknown', location text, official_url text NOT NULL,
  participation jsonb NOT NULL DEFAULT '{}'::jsonb, minutes_url text, recording_url text,
  last_checked_at timestamptz, updated_at timestamptz NOT NULL DEFAULT now(),
  change text, warnings jsonb NOT NULL DEFAULT '[]'::jsonb,
  UNIQUE(agency_id, source_id)
);
ALTER TABLE meetings ADD COLUMN IF NOT EXISTS local_date date;
ALTER TABLE meetings ADD COLUMN IF NOT EXISTS observed_duration_minutes integer CHECK(observed_duration_minutes IS NULL OR observed_duration_minutes > 0);
ALTER TABLE meetings ADD COLUMN IF NOT EXISTS duration_source text;
-- Minutes links (tahoe_ingest.records): approved or draft, and for draft minutes found through a
-- later meeting's agenda, where they are ("Item 6.1 on the September 8, 2026 agenda").
ALTER TABLE meetings ADD COLUMN IF NOT EXISTS minutes_status text CHECK(minutes_status IS NULL OR minutes_status IN ('approved','draft'));
ALTER TABLE meetings ADD COLUMN IF NOT EXISTS minutes_note text;
-- Parser and capture outcomes for the operator ("… review required"), kept apart from `warnings`, which residents
-- see as written (decision 0041). core.migrate_review_notes moved the notes stored among warnings before then.
ALTER TABLE meetings ADD COLUMN IF NOT EXISTS review_notes jsonb NOT NULL DEFAULT '[]'::jsonb;
CREATE TABLE IF NOT EXISTS document_versions (
  id text PRIMARY KEY, meeting_id text NOT NULL REFERENCES meetings(id), source_document_id text NOT NULL,
  title text NOT NULL, url text NOT NULL, sha256 text NOT NULL,
  fetched_at timestamptz NOT NULL, page_count integer NOT NULL, status text NOT NULL,
  warnings jsonb NOT NULL DEFAULT '[]'::jsonb,
  UNIQUE(meeting_id, source_document_id, sha256)
);
CREATE TABLE IF NOT EXISTS document_current (
  meeting_id text NOT NULL REFERENCES meetings(id), source_document_id text NOT NULL,
  version_id text NOT NULL REFERENCES document_versions(id),
  PRIMARY KEY(meeting_id, source_document_id)
);
CREATE TABLE IF NOT EXISTS document_pages (
  document_version_id text NOT NULL REFERENCES document_versions(id),
  page_number integer NOT NULL CHECK(page_number > 0), text text NOT NULL,
  PRIMARY KEY(document_version_id, page_number)
);
-- Web links embedded in a PDF page as link annotations (a "Zoom Link" whose URL the text omits),
-- kept for the first three pages and the last page (tahoe_ingest.source.link_annotations).
ALTER TABLE document_pages ADD COLUMN IF NOT EXISTS links jsonb NOT NULL DEFAULT '[]'::jsonb;
CREATE TABLE IF NOT EXISTS agenda_items (
  id text PRIMARY KEY, meeting_id text NOT NULL REFERENCES meetings(id), source_key text NOT NULL,
  number text NOT NULL, item_order integer NOT NULL, title text NOT NULL, section text,
  source_fingerprint text NOT NULL, citations jsonb NOT NULL DEFAULT '[]'::jsonb,
  change text, active boolean NOT NULL DEFAULT true, updated_at timestamptz NOT NULL DEFAULT now(),
  classifier_version text,
  UNIQUE(meeting_id, source_key)
);
ALTER TABLE agenda_items ADD COLUMN IF NOT EXISTS active boolean NOT NULL DEFAULT true;
ALTER TABLE agenda_items ADD COLUMN IF NOT EXISTS classifier_version text;
-- The item's whole agenda text when the parser's title limit cut the title; outside source_fingerprint.
ALTER TABLE agenda_items ADD COLUMN IF NOT EXISTS full_title text;
CREATE TABLE IF NOT EXISTS summaries (
  item_id text PRIMARY KEY REFERENCES agenda_items(id), text text NOT NULL,
  status text NOT NULL, method text NOT NULL, human_reviewed boolean NOT NULL DEFAULT false,
  generated_at timestamptz NOT NULL, source_fingerprint text NOT NULL,
  citations jsonb NOT NULL DEFAULT '[]'::jsonb, error text
);
CREATE TABLE IF NOT EXISTS summary_versions (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  item_id text NOT NULL REFERENCES agenda_items(id), text text NOT NULL,
  status text NOT NULL, method text NOT NULL, human_reviewed boolean NOT NULL DEFAULT false,
  generated_at timestamptz NOT NULL DEFAULT now(), source_fingerprint text NOT NULL,
  citations jsonb NOT NULL DEFAULT '[]'::jsonb, error text
);
CREATE INDEX IF NOT EXISTS ix_summary_versions_item ON summary_versions(item_id,id DESC);
CREATE TABLE IF NOT EXISTS item_topics (
  item_id text NOT NULL REFERENCES agenda_items(id), topic_id text NOT NULL,
  source text NOT NULL, evidence jsonb, PRIMARY KEY(item_id, topic_id)
);
ALTER TABLE item_topics ADD COLUMN IF NOT EXISTS evidence jsonb;
CREATE TABLE IF NOT EXISTS topic_overrides (
  item_id text NOT NULL REFERENCES agenda_items(id), topic_id text NOT NULL,
  included boolean NOT NULL, author text NOT NULL, updated_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY(item_id, topic_id)
);
CREATE TABLE IF NOT EXISTS editorial (
  item_id text PRIMARY KEY REFERENCES agenda_items(id), suppressed boolean NOT NULL DEFAULT false,
  correction jsonb, perspective jsonb, updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS processing_runs (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  agency_id text REFERENCES agencies(id), meeting_id text REFERENCES meetings(id),
  stage text NOT NULL, status text NOT NULL, attempts integer NOT NULL DEFAULT 1,
  started_at timestamptz NOT NULL DEFAULT now(), finished_at timestamptz,
  error text, detail jsonb NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX IF NOT EXISTS ix_meetings_start ON meetings(starts_at);
CREATE INDEX IF NOT EXISTS ix_runs_status ON processing_runs(status, started_at DESC);

ALTER TABLE meetings ADD COLUMN IF NOT EXISTS declared_topics jsonb NOT NULL DEFAULT '[]'::jsonb;

ALTER TABLE document_versions ADD COLUMN IF NOT EXISTS media_type text NOT NULL DEFAULT 'application/pdf';
CREATE TABLE IF NOT EXISTS comment_periods (
  id text PRIMARY KEY,
  agency_id text NOT NULL REFERENCES agencies(id),
  source_id text NOT NULL,
  title text NOT NULL,
  opens_on date,
  closes_on date NOT NULL,
  closes_at timestamptz,
  official_url text NOT NULL,
  participation_url text,
  instructions text,
  topics jsonb NOT NULL DEFAULT '[]'::jsonb,
  source_quote text NOT NULL,
  source_text text NOT NULL,
  source_sha256 text NOT NULL,
  checked_at timestamptz NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (agency_id, source_id)
);
ALTER TABLE comment_periods ADD COLUMN IF NOT EXISTS project_title text;
ALTER TABLE comment_periods ADD COLUMN IF NOT EXISTS project_proponent text;
ALTER TABLE comment_periods ADD COLUMN IF NOT EXISTS summary text;
ALTER TABLE meetings ADD COLUMN IF NOT EXISTS quarantine_reason text;
CREATE TABLE IF NOT EXISTS meeting_source_aliases (
  agency_id text NOT NULL REFERENCES agencies(id),
  alias text NOT NULL,
  meeting_id text NOT NULL REFERENCES meetings(id),
  PRIMARY KEY (agency_id,alias)
);
-- Claude topic classifications (decision 0011). The export uses a row only while it
-- matches the item's current source fingerprint; otherwise the rule tags stand.
CREATE TABLE IF NOT EXISTS ai_topic_classifications (
  item_id text PRIMARY KEY REFERENCES agenda_items(id),
  input_sha256 text NOT NULL, source_fingerprint text NOT NULL, prompt_sha256 text NOT NULL,
  model text NOT NULL, tahoe_relevant boolean NOT NULL, topics jsonb NOT NULL, reason text NOT NULL,
  classified_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS ai_usage (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, recorded_at timestamptz NOT NULL DEFAULT now(),
  purpose text NOT NULL, model text NOT NULL, meeting_id text, ok boolean NOT NULL,
  input_tokens integer NOT NULL DEFAULT 0, output_tokens integer NOT NULL DEFAULT 0,
  cache_creation_input_tokens integer NOT NULL DEFAULT 0, cache_read_input_tokens integer NOT NULL DEFAULT 0,
  cost_usd numeric(12,6) NOT NULL, error text
);
CREATE INDEX IF NOT EXISTS ix_ai_usage_recorded ON ai_usage(recorded_at);
-- Validated public exports written by `tahoe-ingest run-scheduled` / `publish-export`.
-- The website build reads the newest row; only the latest 30 are retained.
CREATE TABLE IF NOT EXISTS public_exports (
  id bigserial PRIMARY KEY,
  schema_version integer NOT NULL,
  generated_at timestamptz NOT NULL,
  payload jsonb NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
-- Participation details Claude read from a meeting's agenda pages (tahoe_ingest.participation).
-- The export uses a row only while version_ids are still the meeting's current agenda documents.
CREATE TABLE IF NOT EXISTS ai_participation (
  meeting_id text PRIMARY KEY REFERENCES meetings(id), version_ids jsonb NOT NULL, prompt_sha256 text NOT NULL,
  model text NOT NULL, fields jsonb NOT NULL, rejected jsonb NOT NULL DEFAULT '[]'::jsonb,
  extracted_at timestamptz NOT NULL DEFAULT now()
);
-- Each agenda item's own staff report (IDEA-013, tahoe_ingest.staff_reports): only verified
-- mappings, with the official URL, page range, hash, evidence, and the text of the report's
-- first pages for summary citations. Used only while source_fingerprint matches the item.
CREATE TABLE IF NOT EXISTS item_staff_reports (
  item_id text PRIMARY KEY REFERENCES agenda_items(id), source_fingerprint text NOT NULL, method text NOT NULL,
  kind text NOT NULL, title text NOT NULL, url text NOT NULL,
  page_start integer NOT NULL CHECK(page_start > 0), page_end integer NOT NULL CHECK(page_end >= page_start),
  page_count integer NOT NULL, sha256 text NOT NULL, evidence jsonb NOT NULL, pages jsonb NOT NULL,
  mapped_at timestamptz NOT NULL DEFAULT now()
);
-- The report's own format: most are PDFs; some are agency webpages (text/html) or Word files.
ALTER TABLE item_staff_reports ADD COLUMN IF NOT EXISTS media_type text NOT NULL DEFAULT 'application/pdf';
-- Which version of a meeting's items and documents was last scanned for staff reports.
CREATE TABLE IF NOT EXISTS staff_report_scans (
  meeting_id text PRIMARY KEY REFERENCES meetings(id), items_sha256 text NOT NULL,
  status text NOT NULL CHECK(status IN ('done','retry')), report jsonb NOT NULL,
  scanned_at timestamptz NOT NULL DEFAULT now()
);
-- Claude summaries of staff reports (IDEA-016, tahoe_ingest.item_summaries). The export shows a
-- published row only while it matches the item's fingerprint and its current staff report;
-- otherwise the deterministic excerpt in `summaries` stands. Failed and skipped attempts are
-- kept so the same input is not sent again.
CREATE TABLE IF NOT EXISTS ai_item_summaries (
  item_id text PRIMARY KEY REFERENCES agenda_items(id), input_sha256 text NOT NULL,
  source_fingerprint text NOT NULL, report_sha256 text NOT NULL, prompt_sha256 text NOT NULL, model text NOT NULL,
  status text NOT NULL CHECK(status IN ('published','validation_failed','skipped')),
  text text NOT NULL DEFAULT '', citations jsonb NOT NULL DEFAULT '[]'::jsonb, error text,
  summarized_at timestamptz NOT NULL DEFAULT now()
);
-- The validator that judged the result (item_summaries.VALIDATOR_VERSION); a validation failure under an older one is retried.
ALTER TABLE ai_item_summaries ADD COLUMN IF NOT EXISTS validator_version integer NOT NULL DEFAULT 1;
-- Every file an agenda links under an item, in agenda order (IDEA-013): URL, printed name,
-- readable label, and file type; never the files themselves (decision 0004).
CREATE TABLE IF NOT EXISTS item_attachments (
  item_id text PRIMARY KEY REFERENCES agenda_items(id), source_fingerprint text NOT NULL, method text NOT NULL,
  files jsonb NOT NULL, evidence jsonb NOT NULL, mapped_at timestamptz NOT NULL DEFAULT now()
);
-- IDEA-018: who holds a meeting or runs a comment period when it is not one followed body (registry entries with
-- "meetingHost": "per-record", such as Other). Shown in place of the agency name; required under such an agency.
ALTER TABLE meetings ADD COLUMN IF NOT EXISTS host text;
ALTER TABLE comment_periods ADD COLUMN IF NOT EXISTS host text;
-- Documents the notice links, such as the draft under review: [{title, url}], shown beside the official notice.
ALTER TABLE comment_periods ADD COLUMN IF NOT EXISTS documents jsonb NOT NULL DEFAULT '[]'::jsonb;
-- Preview sources (IDEA-018, tahoe_ingest.previews): each captured version of a tracked notice or of one agency's
-- agenda planning calendar. For each (kind, key) the version with the latest published_on is current; only the
-- current and one previous version are kept. Calendar page text is stored here (decision 0004); a notice's text
-- is already in comment_periods.
CREATE TABLE IF NOT EXISTS preview_sources (
  source_kind text NOT NULL CHECK (source_kind IN ('notice','planning-calendar')),
  source_key text NOT NULL,
  sha256 text NOT NULL,
  url text NOT NULL, title text NOT NULL, published_on date NOT NULL,
  pages jsonb,
  status text NOT NULL CHECK (status IN ('valid','rejected')), error text,
  captured_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (source_kind, source_key, sha256)
);
-- One planned subject for one body on one date (or month, or pending), from one source version. Rows are keyed on
-- body and date, not meeting ID, so they reattach when a planned meeting is adopted by the captured agenda.
-- Rejected rows (rejection not null) are kept with the reason and never shown.
CREATE TABLE IF NOT EXISTS meeting_previews (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  source_kind text NOT NULL, source_key text NOT NULL, source_sha256 text NOT NULL,
  agency_id text NOT NULL REFERENCES agencies(id),
  local_date date, month date, pending boolean NOT NULL DEFAULT false,
  start_time text, location text, remote_quote text,
  subject text NOT NULL, section text, topics jsonb NOT NULL DEFAULT '[]'::jsonb,
  quote text NOT NULL, page integer,
  meeting_title text, special boolean NOT NULL DEFAULT false,
  rejection text,
  FOREIGN KEY (source_kind, source_key, source_sha256) REFERENCES preview_sources(source_kind, source_key, sha256) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_meeting_previews_meeting ON meeting_previews(agency_id, local_date);
-- Claude topic tags for preview subjects, reused across calendar versions: a subject already classified for the
-- same agency and normalized text (subject_key) is not sent again.
CREATE TABLE IF NOT EXISTS ai_subject_topics (
  agency_id text NOT NULL REFERENCES agencies(id), subject_key text NOT NULL, prompt_sha256 text NOT NULL,
  model text NOT NULL, topics jsonb NOT NULL, reason text NOT NULL, classified_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (agency_id, subject_key)
);
-- Notice readings (IDEA-018, tahoe_ingest.notices): which notice version and prompt produced which events for a
-- tracked comment period. An unchanged notice under the same prompt costs no model call.
CREATE TABLE IF NOT EXISTS notice_extractions (
  comment_period_id text PRIMARY KEY, source_sha256 text NOT NULL, prompt_sha256 text NOT NULL,
  model text NOT NULL, events jsonb NOT NULL, rejected jsonb NOT NULL DEFAULT '[]'::jsonb,
  extracted_at timestamptz NOT NULL DEFAULT now()
);
-- Earlier IDs of a comment period that moved (IDEA-018); the website redirects their pages.
ALTER TABLE comment_periods ADD COLUMN IF NOT EXISTS previous_ids jsonb NOT NULL DEFAULT '[]'::jsonb;
-- One-time data migrations init_db has applied (core.migrate_fingerprints: 'item-fingerprint-v2' carried every
-- item and the rows derived from it to a source fingerprint without document version IDs).
CREATE TABLE IF NOT EXISTS ingest_migrations (
  name text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now()
);
-- Short headlines for long agenda titles (tahoe_ingest.short_titles; decision 0035). Keyed by the hash of
-- the agenda text a headline was written from, so the same text at another meeting or in a re-posted agenda reuses
-- it; the export looks headlines up by that hash. Failed and skipped attempts are kept so the text is not sent again.
CREATE TABLE IF NOT EXISTS ai_short_titles (
  source_sha256 text PRIMARY KEY, prompt_sha256 text NOT NULL, model text NOT NULL,
  status text NOT NULL CHECK(status IN ('published','validation_failed','skipped')),
  text text NOT NULL DEFAULT '', error text, validator_version integer NOT NULL DEFAULT 1,
  generated_at timestamptz NOT NULL DEFAULT now()
);
-- The operator's override of a short headline (short_titles.set_override): {"text": null (suppressed) or the
-- replacement, "sourceSha256": the agenda text it was made for, "reason", "author", "updatedAt"}.
ALTER TABLE editorial ADD COLUMN IF NOT EXISTS short_title jsonb;
-- Voting records from minutes (IDEA-021, tahoe_ingest.votes). One scan per meeting: which minutes document (URL,
-- hash, draft or approved) was read by which parser version, and how it went. 'pending-ai' means a block that looked
-- like a vote could not be sent to Claude yet (no credentials, cost cap, or time budget); it is read again from the
-- stored text, without a download, once it can be.
CREATE TABLE IF NOT EXISTS minutes_scans (
  meeting_id text PRIMARY KEY REFERENCES meetings(id), agency_id text NOT NULL, format text NOT NULL,
  url text NOT NULL, sha256 text, minutes_status text, parser_version text NOT NULL,
  status text NOT NULL CHECK(status IN ('done','pending-ai','failed')), open_exceptions integer NOT NULL DEFAULT 0,
  result_sha256 text, report jsonb NOT NULL DEFAULT '{}'::jsonb, scanned_at timestamptz NOT NULL DEFAULT now()
);
-- The page text of each meeting's current minutes (decision 0004: the PDF itself is never kept), so a better parser
-- can re-read it without another download.
CREATE TABLE IF NOT EXISTS minutes_pages (
  meeting_id text NOT NULL REFERENCES meetings(id), page_number integer NOT NULL CHECK(page_number > 0),
  sha256 text NOT NULL, text text NOT NULL,
  PRIMARY KEY(meeting_id, page_number)
);
-- Each member a meeting's roll call names, keyed within the body by the printed name (vote_formats.member_key).
CREATE TABLE IF NOT EXISTS meeting_attendance (
  meeting_id text NOT NULL REFERENCES meetings(id), member_key text NOT NULL, name text NOT NULL, title text,
  present boolean NOT NULL, remote boolean NOT NULL DEFAULT false, sat_for text, page integer,
  method text NOT NULL CHECK(method IN ('parser','ai')),
  PRIMARY KEY(meeting_id, member_key)
);
-- One row per body and member, filled only by observation from stored attendance (never by hand). A name close to
-- another member's (a misspelling, a surname with and without initials) is flagged in near_duplicates, never merged.
CREATE TABLE IF NOT EXISTS body_roster (
  agency_id text NOT NULL REFERENCES agencies(id), member_key text NOT NULL, name text NOT NULL,
  titles jsonb NOT NULL DEFAULT '[]'::jsonb, first_seen date, last_seen date,
  meetings_seen integer NOT NULL DEFAULT 0, meetings_present integer NOT NULL DEFAULT 0,
  near_duplicates jsonb NOT NULL DEFAULT '[]'::jsonb, updated_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY(agency_id, member_key)
);
-- Each motion the minutes record: a consent motion once (its items are linked through minutes_item_actions), an
-- item's motions in order. method says how it was read ('parser' or 'ai'); derived marks votes made from "unanimous".
CREATE TABLE IF NOT EXISTS minutes_motions (
  id text PRIMARY KEY, meeting_id text NOT NULL REFERENCES meetings(id), ordinal integer NOT NULL,
  scope text NOT NULL CHECK(scope IN ('consent','item')), item_number text,
  mover_key text, mover_name text, seconder_key text, seconder_name text,
  result_text text, outcome text CHECK(outcome IS NULL OR outcome IN ('passed','failed')), tally jsonb NOT NULL,
  derived boolean NOT NULL DEFAULT false, method text NOT NULL CHECK(method IN ('parser','ai')),
  parser_version text NOT NULL, minutes_sha256 text NOT NULL, page integer, quote text,
  UNIQUE(meeting_id, ordinal)
);
-- True when the minutes print no result line and the outcome was read from the votes (more yes than no: passed).
ALTER TABLE minutes_motions ADD COLUMN IF NOT EXISTS outcome_inferred boolean NOT NULL DEFAULT false;
-- Each member's vote on a motion. item_number '' is the whole motion; a consent motion's printed per-item exception
-- ("No: Robbins (item 6)") is a row with that item's number, which replaces the member's vote for that item only.
CREATE TABLE IF NOT EXISTS minutes_votes (
  motion_id text NOT NULL REFERENCES minutes_motions(id) ON DELETE CASCADE, item_number text NOT NULL DEFAULT '',
  member_key text NOT NULL, name text NOT NULL,
  vote text NOT NULL CHECK(vote IN ('yes','no','abstain','recused','absent')), derived boolean NOT NULL DEFAULT false,
  PRIMARY KEY(motion_id, item_number, member_key)
);
-- What the minutes record under each agenda item, in order: the verbatim action text (null for an item a motion
-- covers without printing one), the record numbers it prints, and the motion it belongs to (null for an action
-- without a vote, such as "Received and Filed" outside the consent agenda).
CREATE TABLE IF NOT EXISTS minutes_item_actions (
  meeting_id text NOT NULL REFERENCES meetings(id), ordinal integer NOT NULL, item_number text NOT NULL,
  agenda_item_id text, printed_title text, text text, records jsonb NOT NULL DEFAULT '[]'::jsonb, page integer,
  motion_id text REFERENCES minutes_motions(id) ON DELETE CASCADE,
  PRIMARY KEY(meeting_id, ordinal)
);
-- Blocks that looked like a vote but did not yield one that passed validation, for improving the parsers: the block's
-- text, the parser's reason, and whether Claude was called and its answer accepted. A later parser version that reads
-- the block closes it.
CREATE TABLE IF NOT EXISTS vote_exceptions (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, meeting_id text NOT NULL REFERENCES meetings(id),
  minutes_sha256 text NOT NULL, format text NOT NULL, parser_version text NOT NULL, block text NOT NULL,
  page integer, block_text text NOT NULL, reason text NOT NULL, claude_called boolean NOT NULL DEFAULT false,
  model text, accepted boolean NOT NULL DEFAULT false, ai_reason text,
  status text NOT NULL DEFAULT 'open' CHECK(status IN ('open','closed')),
  created_at timestamptz NOT NULL DEFAULT now(), closed_at timestamptz,
  UNIQUE(meeting_id, minutes_sha256, parser_version, block)
);
