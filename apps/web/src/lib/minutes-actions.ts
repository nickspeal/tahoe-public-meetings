import type { AgendaItem, MinutesAction, MinutesMotion, MinutesVote } from '../../../../packages/domain/public';

// What the minutes record under an agenda item (IDEA-021): the recorded outcome, kept apart from the agenda's
// proposed action. Every sentence here describes what the minutes printed; the action text itself is shown verbatim.

const WORDS = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'];
/** "one", "two", … "ten", then digits. */
export const countWord = (n: number) => (n >= 0 && n < WORDS.length ? WORDS[n] : String(n));

export const VOTE_ORDER: MinutesVote[] = ['yes', 'no', 'abstain', 'recused', 'absent'];
const VOTE_LABELS: Record<MinutesVote, string> = { yes: 'Yes', no: 'No', abstain: 'Abstained', recused: 'Recused', absent: 'Absent' };

type Tally = { yes: number; no: number; abstain: number; recused: number; absent: number };

/** The count to show: the members' votes, else the count the minutes printed without names, else null ("unanimously"). */
function tally(motion: MinutesMotion): Tally | null {
  if (motion.votes.length) return motion.counts;
  const printed = motion.printed;
  if (printed && 'yes' in printed) return { yes: printed.yes, no: printed.no, abstain: printed.abstain, recused: 0, absent: 0 };
  return null;
}

const unanimous = (motion: MinutesMotion) => Boolean(motion.printed && 'unanimous' in motion.printed);

function outcomeWord(motion: MinutesMotion) {
  return motion.outcome === 'passed' ? 'Passed' : motion.outcome === 'failed' ? 'Failed' : 'Voted';
}

/** The headline count, e.g. "Passed 4–1" or "Passed unanimously". */
export function shortTally(motion: MinutesMotion): string {
  const counted = tally(motion);
  if (unanimous(motion)) return `${outcomeWord(motion)} unanimously${counted ? ` (${counted.yes}–${counted.no})` : ''}`;
  return counted ? `${outcomeWord(motion)} ${counted.yes}–${counted.no}` : outcomeWord(motion);
}

/** "Passed 4–0, one absent", "Passed 3–0, one recused, one absent", "Passed unanimously (5–0)". */
export function tallyLine(motion: MinutesMotion): string {
  const counted = tally(motion);
  const parts = [shortTally(motion)];
  if (counted) {
    if (counted.abstain) parts.push(`${countWord(counted.abstain)} abstained`);
    if (counted.recused) parts.push(`${countWord(counted.recused)} recused`);
    if (counted.absent) parts.push(`${countWord(counted.absent)} absent`);
  }
  return parts.join(', ');
}

/** The record numbers the action prints, e.g. "Ordinance 2026-1211, Resolution 2026-098"; blanks are left out. */
export function recordsLabel(action: Pick<MinutesAction, 'records'>): string {
  return action.records.filter((record) => record.number).map((record) => `${record.kind} ${record.number}`).join(', ');
}

/** The one-line result: "Passed 4–0, one absent · Resolution 2026-104". Null for an action without a vote. */
export function resultLine(action: MinutesAction): string | null {
  if (!action.motion) return null;
  return [tallyLine(action.motion), recordsLabel(action)].filter(Boolean).join(' · ');
}

/** "Voted with the consent agenda, moved by Horgan and seconded by Jinkens." or "Moved by Robbins, seconded by Jinkens." */
export function motionLine(motion: MinutesMotion): string | null {
  const { mover, seconder } = motion;
  if (motion.scope === 'consent') {
    const by = mover && seconder ? `, moved by ${mover} and seconded by ${seconder}` : mover ? `, moved by ${mover}` : '';
    return `Voted with the consent agenda${by}.`;
  }
  if (mover && seconder) return `Moved by ${mover}, seconded by ${seconder}.`;
  if (mover) return `Moved by ${mover}.`;
  if (seconder) return `Seconded by ${seconder}.`;
  return null;
}

/**
 * Says how the minutes recorded a vote they did not print name by name, as they put it. Null when the minutes named
 * each member's vote.
 */
export function tallyNote(motion: MinutesMotion): string | null {
  const printed = motion.printed;
  if (!printed || (motion.votes.length && !motion.derived)) return null;
  const asPrinted = 'unanimous' in printed ? 'as unanimous' : `as ${printed.yes}–${printed.no}${printed.abstain ? ` with ${countWord(printed.abstain)} abstaining` : ''}`;
  if (motion.derived) return `The minutes record this vote ${asPrinted} without naming each member; the names below come from the roll call.`;
  return `The minutes record this vote ${asPrinted} without naming how each member voted.`;
}

/** The names under each vote, in the order yes, no, abstained, recused, absent; empty groups left out. */
export function voteGroups(motion: MinutesMotion): { vote: MinutesVote; label: string; names: string[] }[] {
  return VOTE_ORDER.map((vote) => ({ vote, label: VOTE_LABELS[vote], names: motion.votes.filter((v) => v.vote === vote).map((v) => v.name) }))
    .filter((group) => group.names.length > 0);
}

/**
 * The consent agenda's own result line, verbatim, when it adds something ("Passed the Consent Agenda, excluding item 7").
 * An item motion's result is the action text itself, shown once.
 */
export function consentResult(motion: MinutesMotion): string | null {
  return motion.scope === 'consent' && motion.result ? motion.result : null;
}

/** The action text to quote: the item's own action, else an item motion's printed result. */
export function actionText(action: MinutesAction): string | null {
  return action.text ?? (action.motion?.scope === 'item' ? action.motion.result : null);
}

const isDraft = (actions: MinutesAction[]) => actions.some((action) => action.minutesStatus === 'draft');

/** The block's label, which says whose record it is and whether the minutes are a draft. */
export function minutesHeading(actions: MinutesAction[]): string {
  return isDraft(actions) ? 'What the draft minutes record' : 'What the minutes record';
}

/** The link to the minutes at the first recorded action's page. */
export function minutesLink(actions: MinutesAction[]): { href: string; label: string; detail: string } | null {
  const first = actions.find((action) => action.page) ?? actions[0];
  if (!first) return null;
  return {
    href: first.url,
    label: isDraft(actions) ? 'Read in the draft minutes' : 'Read in the minutes',
    detail: first.page ? `Page ${first.page} · official PDF` : 'Official PDF',
  };
}

/**
 * The compact result in the collapsed item, e.g. "Passed 4–1": one motion's count, "2 motions passed" for several,
 * or null when the minutes record no vote on the item.
 */
export function outcomeBadge(item: Pick<AgendaItem, 'minutesActions'>): string | null {
  const motions = (item.minutesActions ?? []).flatMap((action) => (action.motion ? [action.motion] : []));
  if (motions.length === 0) return null;
  if (motions.length === 1) return shortTally(motions[0]);
  const outcomes = new Set(motions.map((motion) => motion.outcome));
  const word = outcomes.size === 1 && outcomes.has('passed') ? ' passed' : outcomes.size === 1 && outcomes.has('failed') ? ' failed' : '';
  return `${countWord(motions.length).replace(/^./, (c) => c.toUpperCase())} motions${word}`;
}
