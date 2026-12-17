/** Public export v2. No credentials, private notes, or write operations. */
export interface Citation {
  documentId: string;
  page: number;
  quote: string;
}
export interface AgendaItem {
  id: string;
  number: string;
  order: number;
  title: string;
  /**
   * The item's whole agenda text, present only when the agenda parser cut `title` short
   * (a line or character limit). `title` is then the start of this text.
   */
  fullTitle?: string;
  /**
   * A short headline for a long item (whole agenda text over 200 characters), written by Claude from the
   * agenda's own words and validated against them, or the operator's replacement (decision 0035). Shown in place
   * of the title, marked as shortened; `title` and `fullTitle` keep the agenda's text. Absent when the operator
   * suppressed the headline.
   */
  shortTitle?: string;
  section: string | null;
  topics: string[];
  summary: { text: string; status: 'published' | 'validation_failed' | 'pending'; method: string; generatedAt: string; citations: Citation[] } | null;
  citations: Citation[];
  change: 'new' | 'revised' | null;
  updatedAt: string;
  suppressed?: boolean;
  /** The agenda says this item will not be heard before this time (meeting's local time), with the source line that says so. */
  timeCertain?: { time: string; quote: string; documentId: string | null; page: number | null } | null;
  /** The item's own staff report, present only when its mapping was verified (IDEA-013). */
  staffReport?: StaffReport;
  /** Every file the agenda links under this item, in agenda order, when their positions were verified. */
  attachments?: ItemAttachment[];
  /**
   * What the meeting's minutes record under this item, in the minutes' order (IDEA-021): the outcome, not the
   * proposed action. Present only once the minutes were read and something recorded matched this item; absent from
   * older exports and from items whose minutes are unread or record nothing. An item can have several entries (two
   * motions, or an action and a motion).
   */
  minutesActions?: MinutesAction[];
}
/** One thing the minutes record under an agenda item: an action, a vote, or both. */
export interface MinutesAction {
  /**
   * The action as the minutes print it under the item, verbatim (decision 0024), e.g. "Passed Resolution 2026-104 …"
   * or "Received and Filed". Null for an item a motion covers without printing an action of its own.
   */
  text: string | null;
  /** Record numbers the action prints, e.g. `{ kind: 'Resolution', number: '2026-104' }`; `number` is null when the minutes leave it blank. */
  records: { kind: string; number: string | null }[];
  /** Page of the minutes the action is printed on. */
  page: number | null;
  /**
   * The minutes (always a PDF) opened at `page`: the meeting's `minutesUrl` with its `#page=` replaced, or the draft's
   * link when the draft's reading was kept over an approved copy that read worse (then `minutesStatus` is `draft`).
   */
  url: string;
  /** The minutes read were a draft or the approved copy (decision 0025); a draft must be labelled as one. */
  minutesStatus: 'approved' | 'draft';
  /** The vote, or null for an action taken without one ("Received and Filed" outside the consent agenda). */
  motion: MinutesMotion | null;
}
/** A motion the minutes record and how each member voted on it, as it applies to this item. */
export interface MinutesMotion {
  /** `consent`: the consent agenda's single motion, which covers this item; `item`: a motion on this item alone. */
  scope: 'consent' | 'item';
  /** Names as the minutes print them, usually surnames. Null when not printed. */
  mover: string | null;
  seconder: string | null;
  /** The motion's result line as printed, e.g. "Passed the Consent Agenda, excluding item 7"; null when not printed. */
  result: string | null;
  /**
   * Read from `result`. When the minutes print no result line but name the votes, the votes decide it (more yes than
   * no: passed, otherwise failed) and `outcomeInferred` is true; null when neither says.
   */
  outcome: 'passed' | 'failed' | null;
  /** True when `outcome` was inferred from the votes because the minutes print no result line; absent otherwise. */
  outcomeInferred?: true;
  /**
   * `parser`: read by the format's deterministic parser; `ai`: read with Claude's help where the minutes departed from
   * their usual layout. Both passed the same validation against the roll call and the agenda, so the site shows them alike.
   */
  method: 'parser' | 'ai';
  /**
   * True when the minutes printed a tally rather than names ("carried unanimously", "Vote: 5-0") and each member the
   * roll call lists as present was counted as voting yes (absent members as absent). `printed` says what the minutes printed.
   */
  derived: boolean;
  /**
   * Each member's vote on this item, by printed name. A consent motion's per-item exceptions ("No: Robbins (item 6)")
   * are already applied. Empty when the minutes printed only a count that could not be assigned to members.
   */
  votes: { name: string; vote: MinutesVote; derived: boolean }[];
  /** `votes` counted. All zero when `votes` is empty. */
  counts: Record<MinutesVote, number>;
  /** The tally the minutes printed in place of (or beside) names; absent when they printed names only. */
  printed?: { unanimous: true } | { yes: number; no: number; abstain: number };
}
export type MinutesVote = 'yes' | 'no' | 'abstain' | 'recused' | 'absent';
export interface ItemAttachment {
  url: string;
  /** The file name as printed in the agenda. */
  name: string;
  /** The printed name made readable, e.g. "Staff report: Paradise Ave Abandonment". */
  label: string;
}
/**
 * An agenda item's own staff report: a separate official PDF (`page` 1), a page range of the
 * agenda packet, an agency webpage (a Legistar file's legislation text), or a Word file. Summaries
 * with method `claude-staff-report-v1` cite it by `id`; `pages` holds only the pages those
 * citations quote (numbered text sections when the report is not a PDF).
 */
export interface StaffReport {
  id: string;
  kind: 'executive-summary' | 'staff-report' | 'staff-memo';
  title: string;
  url: string;
  mediaType:
    | 'application/pdf'
    | 'text/html'
    | 'application/msword'
    | 'application/vnd.openxmlformats-officedocument.wordprocessingml.document';
  /** First page of the report in the document at `url`. */
  page: number;
  pageEnd: number;
  pageCount: number;
  sha256: string;
  fetchedAt: string;
  pages: { number: number; text: string }[];
}
export interface PublicDocument {
  id: string;
  title: string;
  url: string;
  sha256: string;
  fetchedAt: string;
  /** HTML, text, and Word documents use numbered source sections, not PDF pages. */
  mediaType?: "application/pdf" | "text/html" | "text/plain" | "application/vnd.openxmlformats-officedocument.wordprocessingml.document";
  pageCount: number;
  status: string;
  warnings: string[];
  pages: { number: number; text: string }[];
}
/**
 * When this site first found an official document (`added`) or a copy of it with
 * different text (`revised`). Not the agency's posting time; oldest first.
 */
export interface MeetingHistoryEvent {
  at: string;
  change: 'added' | 'revised';
  /** Document title as published with that version. */
  document: string;
}
/** Meeting length. Estimates are long-biased and must be labelled as estimates wherever shown. */
export interface MeetingDuration {
  minutes: number;
  source: 'published' | 'observed' | 'estimated';
  /** Human-readable explanation of where the length came from. */
  basis: string;
}
/** How an expected meeting was derived from an agency's usual schedule. */
export interface MeetingForecast {
  /** Label of the schedule rule that produced this date. */
  ruleLabel: string;
  /** Plain-language pattern, e.g. "Usually the first Wednesday at 3:00 PM". */
  basis: string;
  /** `configured` by an operator, or `learned` from stored meeting records. */
  source: 'configured' | 'learned';
}
/**
 * A subject an official source says is planned for a future meeting, before its agenda is posted (IDEA-018).
 * Sources are a tracked public notice or one agency's agenda planning calendar. Always subject to change.
 */
export interface MeetingPreview {
  subject: string;
  /** Agenda section the source names, e.g. "New business", "Public hearing", "Consent". */
  section: string | null;
  topics: string[];
  source: {
    kind: 'notice' | 'planning-calendar';
    /** Document title as the source gives it, e.g. "Agenda Planning Calendar" or the notice title. */
    title: string;
    url: string;
    /** Local date the source was published or updated (YYYY-MM-DD). */
    publishedOn: string;
    /** The source line the subject was read from, verbatim. */
    quote: string;
    /** Page of the source document, when it is a PDF. */
    page: number | null;
  };
}
export interface Meeting {
  id: string;
  agencyId: string;
  sourceId: string;
  /**
   * Who holds the meeting when it is not the followed body itself, e.g. "TRPA and El Dorado County" for a
   * co-hosted open house. Required for meetings under an agency with "meetingHost": "per-record" (Other), where it
   * replaces the agency name wherever that is shown. Absent from exports written before 2026-10-29.
   */
  host?: string | null;
  /**
   * True for a planned meeting: a stored record created because a preview named a date with no stored meeting
   * for that body. It keeps kind 'confirmed' because an official document states it; it is dropped from the export
   * once no current preview supports it and nothing has been captured for it.
   */
  planned?: boolean;
  /** Current previews for this meeting, shown only while its agenda is not posted; empty or absent otherwise. */
  previews?: MeetingPreview[];
  /**
   * Set only when a notice preview named a project and the posted agenda's item titles do not contain that
   * project name: the meeting page says "Not on the posted agenda." Absent otherwise.
   */
  previewNotOnAgenda?: string[];
  /**
   * `confirmed`: a stored agency record (its agenda may not be posted yet).
   * `forecast`: an expected date derived at export time from the agency's usual
   * schedule, with no documents, items, topics, meeting page, or calendar file.
   */
  kind: 'confirmed' | 'forecast';
  /** Present only when `kind` is `forecast`. */
  forecast?: MeetingForecast;
  title: string;
  /** Operator-assigned topics from a meeting notice, independent of agenda items. */
  topics?: string[];
  startsAt: string | null;
  /** Verified local meeting date, including when an exact start time is unknown. */
  date?: string | null;
  timezone: string;
  status: 'scheduled' | 'canceled' | 'rescheduled' | 'unknown';
  location: string | null;
  officialUrl: string;
  /** Source adapter values first, then details read from the agenda (`fromAgenda`), then the agency's standing instructions. */
  participation: {
    instructions: string | null; url: string | null; remoteUrl: string | null; deadline: string | null;
    watchUrl?: string | null; phone?: string | null; email?: string | null; fromAgenda?: boolean;
  };
  /** Approved minutes, or a draft: on the agency's listing, or in a later meeting's agenda or packet (decision 0025). */
  minutesUrl: string | null;
  /** Absent from exports written before minutes links were added. */
  minutesStatus?: 'approved' | 'draft' | null;
  /** Where draft minutes found through a later agenda are, e.g. "Item 6.1 on the September 8, 2026 agenda". */
  minutesNote?: string | null;
  /** YouTube when the agency posts there, otherwise the agency's own video host. */
  recordingUrl: string | null;
  lastCheckedAt: string | null;
  updatedAt: string;
  change: 'new' | 'revised' | 'rescheduled' | 'canceled' | null;
  /** Known, specific issues, shown to residents as written (decisions 0039, 0041). */
  warnings: string[];
  /**
   * Parser and capture outcomes for the operator ("… numbering is not sequential …; review required."), not shown
   * to residents as written (decision 0041). Absent from forecasts and from exports written before the field was added,
   * whose `warnings` still mixed both kinds.
   */
  reviewNotes?: string[];
  documents: PublicDocument[];
  /** Absent from exports written before the history was added. */
  history?: MeetingHistoryEvent[];
  items: AgendaItem[];
  duration: MeetingDuration;
}
export interface PublicCommentPeriod {
  id: string;
  agencyId: string;
  title: string;
  opensOn: string | null;
  closesOn: string;
  /** Optional exact deadline, with a verified timezone. */
  closesAt: string | null;
  officialUrl: string;
  participationUrl: string | null;
  instructions: string | null;
  /** Project details and summary copied from the official notice; absent in exports before 2026-10-29. */
  projectTitle?: string | null;
  projectProponent?: string | null;
  summary?: string | null;
  /** Who runs the period when it is not the followed body itself (see Meeting.host). */
  host?: string | null;
  /** Meetings about this comment period (IDEA-018), linked from its page; stored and forecast meeting IDs. */
  meetingIds?: string[];
  /** Earlier IDs of this period (e.g. before it moved to another agency); the website redirects their pages. */
  previousIds?: string[];
  /** Documents the notice links, such as the draft under review; official links, not archived copies. */
  documents?: { title: string; url: string }[];
  topics: string[];
  sourceQuote: string;
  sourceSha256: string;
  lastCheckedAt: string;
  updatedAt: string;
}
export interface PublicData {
  /** v2: meetings carry `kind`, and `meetings` can include forecast entries after confirmed records. */
  schemaVersion: 2;
  generatedAt: string;
  mode: 'fixture' | 'live';
  coverageNote: string;
  agencies: { id: string; name: string; shortName: string; officialUrl: string; sourceUrl: string; lastCheckedAt: string | null; status: 'ok' | 'error' | 'never_checked' | 'blocked'; error: string | null;
    /** A durable limitation of this website for the body (registry `coverageNote`), shown on the Coverage page. */
    coverageNote?: string }[];
  topics: { id: string; name: string; description: string }[];
  meetings: Meeting[];
  commentPeriods?: PublicCommentPeriod[];
}
