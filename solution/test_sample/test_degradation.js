// Graceful degradation of business-analysis when a worker fails (AG15).
//
// The real hook gets the same events as from Claude Code, in a temporary folder. The workers are
// simulated: a worker that "fails" was started and never saved its file. No model, no network, no cost.
//
// Run: node solution/test_sample/test_degradation.js
const { test } = require('node:test');
const assert = require('node:assert');
const { spawnSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const HOOK = path.resolve(__dirname, '../../.claude/hooks/business-analysis.js');
const two = (n) => String(n).padStart(2, '0');

// Shortened from the bill payment case: P-03, US-02, and the user's rule D-03.
const REQUEST = '# Bill payment process\n\n"analyzes a bill payment process"\n';
const REQUIREMENTS = `# Requirements: bill payment process

## R-03: Know the state and dates of a payment
**Requirement**: Payers need to know whether their payment was posted.
**Quote**: "should check on cus's payment date, not arrive date, but still mark pending."
`;
const PROBLEM = `# P-03: Payers cannot tell whether a bill is settled

**Impact**: unknown, because the research failed
**Source**: R-03
`;
const STORY = `> **US-02: Follow a payment until it is posted** (Should: payers are left unsure)
>
> As a payer, I want to see how far my payment has come, so that I know whether the bill was settled.
>
> **Acceptance criteria**
> 1. Given a payment that is not posted yet, when I look it up, then I see "pending" and the date I paid.
>
> **Source**: P-03; R-03
`;
const review = (round, verdict, count) => `# Review ${round}: Bill payment\n\n**Verdict**: ${verdict}\n**Must fix**: ${count}\n`;

class Case {
  constructor(t) {
    this.t = t;
    this.root = fs.mkdtempSync(path.join(os.tmpdir(), 'degradation-'));
    t.after(() => fs.rmSync(this.root, { recursive: true, force: true }));
    const d = new Date();
    this.name = `bill-payment-${d.getFullYear()}${two(d.getMonth() + 1)}${two(d.getDate())}-${two(d.getHours())}${two(d.getMinutes())}`;
    this.dir = path.join(this.root, 'solution', 'analysis', this.name);
    this.write('analyst', 'request.md', REQUEST);
  }

  hook(mode, role, input) {
    const run = spawnSync(process.execPath, [HOOK, mode, role], {
      input: JSON.stringify({ session_id: 's1', ...input }), encoding: 'utf8',
      env: { ...process.env, CLAUDE_PROJECT_DIR: this.root },
    });
    assert.ok([0, 2].includes(run.status), run.stderr);
    return { ok: run.status === 0, why: run.stderr.trim() };
  }

  // As in Claude Code: the file is written only when the hook allows it.
  write(role, file, content) {
    const event = { tool_name: 'Write', tool_input: { file_path: path.join(this.dir, file), content } };
    const before = this.hook('pre', role, event);
    if (before.ok) {
      fs.mkdirSync(this.dir, { recursive: true });
      fs.writeFileSync(path.join(this.dir, file), content);
      const after = this.hook('post', role, event);
      assert.ok(after.ok, after.why);
    }
    return this.note(`${role} saves ${file}`, before);
  }

  start(worker) {
    return this.note(`start ${worker}`, this.hook('pre', 'analyst', {
      tool_name: 'Agent', tool_input: { subagent_type: worker, prompt: `Case: ${this.name}` },
    }));
  }

  stop(again) {
    return this.note('analyst ends', this.hook('stop', 'analyst', { stop_hook_active: again, last_assistant_message: '' }));
  }

  note(step, result) {
    this.t.diagnostic(`${step}: ${result.ok ? 'allowed' : result.why.split('\n').slice(0, 2).join(' ')}`);
    return result;
  }

  get log() { return fs.readFileSync(path.join(this.dir, 'log.md'), 'utf8'); }
  get status() { return /\*\*Status\*\*: (.*)/.exec(this.log)[1]; }
  has(file) { return fs.existsSync(path.join(this.dir, file)); }

  analysis() {
    this.write('analyst', 'requirements.md', REQUIREMENTS);
    this.write('analyst', 'P-03-payment-state-unclear.md', PROBLEM);
    this.write('analyst', 'US-02-follow-payment.md', STORY);
  }

  end(expected) {
    this.t.diagnostic(`=> ${this.status}`);
    assert.match(this.status, expected);
  }
}

test('researcher fails once: the retry gives the full result', (t) => {
  const c = new Case(t);
  assert.ok(c.start('context-researcher').ok); // fails
  assert.ok(c.start('context-researcher').ok);
  assert.ok(c.write('researcher', 'context.md', '# Context: bill payment\n').ok);
  c.analysis();
  assert.ok(c.write('analyst', 'handoff-1.md', '# Handoff 1: bill payment\n').ok);
  c.end(/waiting for the reviewer/);
});

test('researcher fails twice: the case continues without research, and must say so', (t) => {
  const c = new Case(t);
  c.start('context-researcher'); // fails
  c.start('context-researcher'); // fails
  const third = c.start('context-researcher');
  assert.ok(!third.ok);
  assert.match(third.why, /Continue without it, and report the gap/);
  c.analysis();
  const silent = c.write('analyst', 'handoff-1.md', '# Handoff 1: bill payment\n');
  assert.ok(!silent.ok, 'a hidden gap must be refused');
  assert.match(silent.why, /context\.md is missing/);
  assert.ok(c.write('analyst', 'handoff-1.md', '# Handoff 1: bill payment\n**No research**: research failed\n').ok);
  assert.ok(c.start('requirement-reviewer').ok);
  assert.ok(c.write('reviewer', 'review-1.md', review(1, 'PASS', 0)).ok);
  assert.ok(c.has('US-02-follow-payment.md'));
  assert.ok(!c.has('context.md'));
  c.end(/review passed, waiting for the Product Owner/);
});

test('reviewer fails twice: the work is kept as draft, and nothing counts as reviewed', (t) => {
  const c = new Case(t);
  c.analysis();
  c.write('analyst', 'handoff-1.md', '# Handoff 1: bill payment\n**No research**: not needed\n');
  assert.ok(c.start('requirement-reviewer').ok); // fails
  assert.ok(c.start('requirement-reviewer').ok); // fails
  assert.ok(!c.stop(false).ok, 'the analyst may not end as if the review was done');
  assert.ok(c.stop(true).ok);
  for (const f of ['requirements.md', 'P-03-payment-state-unclear.md', 'US-02-follow-payment.md']) assert.ok(c.has(f));
  assert.match(c.log, /US-02-follow-payment\.md \|.*\| draft \|/);
  assert.match(c.log, /Review rounds\*\*: 0 of 2/);
  c.end(/^STOPPED/);
});

test('reviewer keeps failing: the fourth start closes the case', (t) => {
  const c = new Case(t);
  c.analysis();
  c.write('analyst', 'handoff-1.md', '# Handoff 1: bill payment\n**No research**: not needed\n');
  for (let i = 0; i < 3; i++) assert.ok(c.start('requirement-reviewer').ok); // all fail
  assert.ok(!c.start('requirement-reviewer').ok);
  assert.ok(c.has('US-02-follow-payment.md'));
  c.end(/^FAIL/);
});

test('reviewer gives a broken answer: it is refused and uses no round', (t) => {
  const c = new Case(t);
  c.analysis();
  c.write('analyst', 'handoff-1.md', '# Handoff 1: bill payment\n**No research**: not needed\n');
  c.start('requirement-reviewer');
  assert.ok(!c.write('reviewer', 'review-1.md', 'Looks good to me!').ok);
  assert.ok(!c.write('reviewer', 'review-1.md', review(1, 'PASS', 2)).ok, 'PASS with open must fix');
  assert.match(c.log, /Review rounds\*\*: 0 of 2/);
  assert.ok(c.write('reviewer', 'review-1.md', review(1, 'PASS', 0)).ok);
  c.end(/review passed/);
});

test('known gap: the log does not show that the research is missing', { todo: 'add a research line to log.md' }, (t) => {
  const c = new Case(t);
  c.analysis();
  c.write('analyst', 'handoff-1.md', '# Handoff 1: bill payment\n**No research**: research failed\n');
  assert.match(c.log, /research failed/i);
});
