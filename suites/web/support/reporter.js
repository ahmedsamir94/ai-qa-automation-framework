import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';

const ROOT = path.resolve(import.meta.dirname, '../../..');
const BUILD = path.resolve(ROOT, process.env.QA_BUILD ?? 'build');
const VERDICTS = { passed: 'PASS', failed: 'FAIL', timedOut: 'FAIL', skipped: 'SKIPPED' };
const COLOURS = new RegExp(String.fromCharCode(27) + '\\[[0-9;]*m', 'g');

// Writes the browser results in the same format as the Python suites (see qa_kit/results.py),
// so one gate and one report cover all of them.
export default class ResultsReporter {
  rows = [];

  // `playwright test --list` runs nothing. The plan gate uses it to learn which tests exist.
  onBegin(config, suite) {
    this.listing = process.env.QA_LIST;
    if (this.listing) writeFileSync(this.listing, JSON.stringify(suite.allTests().map(idOf)));
  }

  onTestEnd(test, result) {
    const notes = (type) =>
      test.annotations
        .concat(result.annotations ?? [])
        .filter((note) => note.type === type)
        .map((note) => note.description);
    const rules = [...new Set(notes('rule'))].map((note) => JSON.parse(note));
    if (rules.length === 0) return;
    const project = test.parent.project().name;
    // Hooks and fixtures only open and close the browser, so they are not steps of the test.
    const steps = result.steps.filter((step) => step.category !== 'hook').flatMap(withInner);
    this.rows.push({
      id: idOf(test),
      title: `${test.title[0].toUpperCase()}${test.title.slice(1)} (${project})`,
      rules,
      verdict: VERDICTS[result.status] ?? 'BLOCKED',
      checks: steps.filter((step) => step.category === 'expect').map(asCheck),
      data: Object.fromEntries(
        [...new Set(notes('data'))].map((note, at) => [`item ${at + 1}`, note]),
      ),
      steps: steps
        .filter((step) => step.category === 'pw:api')
        .map((step) => `${step.title} ${step.subtitle ?? ''}`.trim()),
      evidence: result.attachments
        .filter((one) => one.name === 'screenshot' && one.path)
        .map((one, at) => keep(`web-${test.id}-${at + 1}.png`, readFileSync(one.path))),
      problem: plain(result.error)
        .split('\n')[0]
        .replace(/^Error: /, ''),
      seconds: result.duration / 1000,
    });
  }

  onEnd() {
    if (this.rows.length === 0) return;
    const counts = {};
    for (const row of this.rows) counts[row.verdict] = (counts[row.verdict] ?? 0) + 1;
    mkdirSync(path.join(BUILD, 'results'), { recursive: true });
    const content = {
      suite: 'web',
      version: version(),
      finished: new Date().toISOString().replace(/\.\d+Z$/, '+00:00'),
      counts,
      rows: this.rows,
    };
    writeFileSync(path.join(BUILD, 'results', 'web.json'), JSON.stringify(content, null, 1));
  }
}

const withInner = (step) => [step, ...step.steps.flatMap(withInner)];
const plain = (error) => (error?.message ?? '').replace(COLOURS, '');

function idOf(test) {
  const file = path.relative(ROOT, test.location.file).split(path.sep).join('/');
  return `${file}::${test.title} [${test.parent.project().name}]`;
}

// Playwright gives the received value only when a check fails. After a pass it is the expected one.
function asCheck(step) {
  const expected = String(step.params?.expected ?? 'yes');
  const received = /Received[^:]*:\s*"?(.*?)"?$/m.exec(plain(step.error))?.[1];
  const actual = step.error ? (received ?? 'no') : expected;
  return { what: step.title, expected, actual, ok: !step.error };
}

function keep(name, content) {
  mkdirSync(path.join(BUILD, 'evidence'), { recursive: true });
  writeFileSync(path.join(BUILD, 'evidence', name), content);
  return { file: `evidence/${name}`, sha256: createHash('sha256').update(content).digest('hex') };
}

function version() {
  try {
    const command = ['describe', '--always', '--dirty'];
    const quiet = ['ignore', 'pipe', 'ignore'];
    return execFileSync('git', command, { cwd: ROOT, encoding: 'utf8', stdio: quiet }).trim();
  } catch {
    return 'not under version control';
  }
}
