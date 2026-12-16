import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import { JSDOM } from 'jsdom';
import ts from 'typescript';

// What the minutes record under an agenda item (IDEA-021): the formatting helpers, then the rendered meeting page.
const root = resolve(fileURLToPath(new URL('..', import.meta.url)));
const source = await readFile(resolve(root, 'src/lib/minutes-actions.ts'), 'utf8');
const javascript = ts.transpileModule(source, { compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.ES2022 } }).outputText;
const lib = await import(`data:text/javascript;base64,${Buffer.from(javascript).toString('base64')}`);

const vote = (name, value, derived = false) => ({ name, vote: value, derived });
const counted = (votes) => Object.fromEntries(lib.VOTE_ORDER.map((v) => [v, votes.filter((x) => x.vote === v).length]));
function motion(votes, fields = {}) {
  return { scope: 'item', mover: 'Robbins', seconder: 'Jinkens', result: 'Passed Resolution 2026-104', outcome: 'passed', method: 'parser',
    derived: false, votes, counts: counted(votes), ...fields };
}
const action = (m, fields = {}) => ({ text: 'Passed Resolution 2026-104 extending the reduced tax rate.', records: [{ kind: 'Resolution', number: '2026-104' }],
  page: 4, url: 'https://slt.example.org/minutes.pdf#page=4', minutesStatus: 'approved', motion: m, ...fields });
const SPLIT = [vote('Bass', 'absent'), vote('Horgan', 'yes'), vote('Jinkens', 'yes'), vote('Robbins', 'yes'), vote('Roberts', 'no')];

test('the one-line result counts yes and no and names the rest in words', () => {
  assert.equal(lib.resultLine(action(motion(SPLIT))), 'Passed 3–1, one absent · Resolution 2026-104');
  const allYes = [vote('Bass', 'absent'), vote('Horgan', 'yes'), vote('Jinkens', 'yes'), vote('Robbins', 'yes'), vote('Roberts', 'yes')];
  assert.equal(lib.resultLine(action(motion(allYes))), 'Passed 4–0, one absent · Resolution 2026-104');
  const mixed = [vote('A', 'yes'), vote('B', 'yes'), vote('C', 'recused'), vote('D', 'abstain'), vote('E', 'absent'), vote('F', 'absent')];
  assert.equal(lib.tallyLine(motion(mixed)), 'Passed 2–0, one abstained, one recused, two absent');
  assert.equal(lib.tallyLine(motion([vote('A', 'no'), vote('B', 'no'), vote('C', 'yes')], { outcome: 'failed' })), 'Failed 1–2');
  assert.equal(lib.tallyLine(motion([vote('A', 'yes')], { outcome: null })), 'Voted 1–0');
  assert.equal(lib.countWord(12), '12');
});

test('record numbers join, and a number the minutes left blank is left out', () => {
  const two = action(motion(SPLIT), { records: [{ kind: 'Ordinance', number: '2026-1211' }, { kind: 'Resolution', number: '2026-098' }] });
  assert.equal(lib.resultLine(two), 'Passed 3–1, one absent · Ordinance 2026-1211, Resolution 2026-098');
  assert.equal(lib.resultLine(action(motion(SPLIT), { records: [{ kind: 'Motion', number: null }] })), 'Passed 3–1, one absent');
});

test('the names are grouped under each vote in a fixed order', () => {
  assert.deepEqual(lib.voteGroups(motion(SPLIT)).map((g) => [g.label, g.names]),
    [['Yes', ['Horgan', 'Jinkens', 'Robbins']], ['No', ['Roberts']], ['Absent', ['Bass']]]);
});

test('a consent motion says it was voted with the consent agenda and quotes its result', () => {
  const consent = motion(SPLIT, { scope: 'consent', mover: 'Horgan', seconder: 'Jinkens', result: 'Passed the Consent Agenda, excluding item 7' });
  assert.equal(lib.motionLine(consent), 'Voted with the consent agenda, moved by Horgan and seconded by Jinkens.');
  assert.equal(lib.consentResult(consent), 'Passed the Consent Agenda, excluding item 7');
  assert.equal(lib.motionLine(motion(SPLIT)), 'Moved by Robbins, seconded by Jinkens.');
  assert.equal(lib.consentResult(motion(SPLIT)), null, "an item motion's result is its action text, shown once");
  assert.equal(lib.motionLine(motion(SPLIT, { mover: null, seconder: null })), null);
  // A consent item the motion covers without printing an action of its own quotes nothing.
  assert.equal(lib.actionText(action(consent, { text: null })), null);
  assert.equal(lib.actionText(action(motion(SPLIT), { text: null })), 'Passed Resolution 2026-104');
});

test('derived votes say how the minutes put it, not that the minutes named each member', () => {
  const derived = [vote('A', 'yes', true), vote('B', 'yes', true), vote('C', 'absent', true)];
  const unanimous = motion(derived, { derived: true, printed: { unanimous: true } });
  assert.equal(lib.tallyLine(unanimous), 'Passed unanimously (2–0), one absent');
  assert.match(lib.tallyNote(unanimous), /^The minutes record this vote as unanimous without naming each member; the names below come from the roll call\.$/);
  const count = motion(derived, { derived: true, printed: { yes: 2, no: 0, abstain: 0 } });
  assert.match(lib.tallyNote(count), /as 2–0 without naming each member/);
  // A count that could not be assigned to members: the printed count, and no names.
  const countOnly = motion([], { printed: { yes: 4, no: 1, abstain: 0 } });
  assert.equal(lib.tallyLine(countOnly), 'Passed 4–1');
  assert.equal(lib.tallyNote(countOnly), 'The minutes record this vote as 4–1 without naming how each member voted.');
  assert.deepEqual(lib.voteGroups(countOnly), []);
  assert.equal(lib.tallyLine(motion([], { printed: { unanimous: true } })), 'Passed unanimously');
  // Names printed beside a count need no note.
  assert.equal(lib.tallyNote(motion(SPLIT, { printed: { yes: 3, no: 1, abstain: 0 } })), null);
});

test('draft minutes are labelled as drafts in the heading and the link', () => {
  const approved = [action(motion(SPLIT))];
  assert.equal(lib.minutesHeading(approved), 'What the minutes record');
  assert.deepEqual(lib.minutesLink(approved), { href: 'https://slt.example.org/minutes.pdf#page=4', label: 'Read in the minutes', detail: 'Page 4 · official PDF' });
  const draft = [action(motion(SPLIT), { minutesStatus: 'draft' })];
  assert.equal(lib.minutesHeading(draft), 'What the draft minutes record');
  assert.equal(lib.minutesLink(draft).label, 'Read in the draft minutes');
  assert.equal(lib.minutesLink([]), null);
});

test('the collapsed item shows one motion\'s count, a count of several motions, or nothing for an action without a vote', () => {
  assert.equal(lib.outcomeBadge({ minutesActions: [action(motion(SPLIT))] }), 'Passed 3–1');
  assert.equal(lib.outcomeBadge({ minutesActions: [action(motion(SPLIT)), action(motion(SPLIT))] }), 'Two motions passed');
  assert.equal(lib.outcomeBadge({ minutesActions: [action(motion(SPLIT)), action(motion(SPLIT, { outcome: 'failed' }))] }), 'Two motions');
  const noVote = action(null, { text: 'Received and Filed', records: [] });
  assert.equal(lib.outcomeBadge({ minutesActions: [noVote] }), null);
  assert.equal(lib.resultLine(noVote), null);
  assert.equal(lib.actionText(noVote), 'Received and Filed');
  assert.equal(lib.outcomeBadge({}), null);
});

test('the meeting page shows the recorded result apart from the proposed action, with a counted minutes link', async () => {
  const { record } = await import('./helpers/site.mjs');
  const { meetingFile } = await import('./helpers/meeting-paths.mjs');
  const meeting = record('slt:2001');
  const document = new JSDOM(await readFile(await meetingFile(meeting), 'utf8')).window.document;
  const voted = document.querySelector(`[data-item-id="${meeting.items.find((i) => i.number === '2').id}"]`);
  assert.equal(voted.querySelector('.outcome-badge').textContent, 'Minutes: Passed 3–1');
  const block = voted.querySelector('.minutes-record');
  assert.equal(block.querySelector('.minutes-record-label').textContent, 'What the minutes record');
  assert.equal(block.getAttribute('aria-labelledby'), block.querySelector('.minutes-record-label').id);
  assert.equal(block.querySelector('.minutes-result').textContent, 'Passed 3–1, one absent · Resolution 2026-104');
  assert.deepEqual([...block.querySelectorAll('.minutes-votes dt')].map((dt) => dt.textContent), ['Yes', 'No', 'Absent']);
  assert.match(block.querySelector('.minutes-action-text').textContent, /^Passed Resolution 2026-104 directing staff/);
  // The agenda's own links stay, before the recorded result.
  assert.ok(voted.querySelector('.agenda-source-links').compareDocumentPosition(block) & 4);
  const link = block.querySelector('a.minutes-link');
  assert.equal(link.getAttribute('href'), 'https://slt.example.org/meetings/2001/minutes.pdf#page=3');
  assert.equal(link.dataset.goatcounterClick, 'outbound-minutes');
  const filed = document.querySelector(`[data-item-id="${meeting.items.find((i) => i.number === '3').id}"]`);
  assert.equal(filed.querySelector('.outcome-badge'), null);
  assert.equal(filed.querySelector('.minutes-result'), null);
  assert.equal(filed.querySelector('.minutes-action-text').textContent, 'Received and Filed');
  // Items with nothing recorded are unchanged.
  const other = document.querySelector(`[data-item-id="${meeting.items.find((i) => i.number === '5').id}"]`);
  assert.equal(other.querySelector('.minutes-record'), null);
});
