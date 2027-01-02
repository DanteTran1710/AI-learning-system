// Log, gates, review rounds, cost limit, Product Owner approval, Word copy, and Jira gate for business analysis.
//
// One case is one folder: solution/analysis/<problem>-<YYYYMMDD-HHmm>/
//   request.md, context.md, requirements.md, P-01-<name>.md, US-01-<name>.md, handoff-<round>.md, review-<round>.md
// This script alone writes log.md (for people), .state.json (for the gates), and user-stories.docx.
//
//   node .claude/hooks/business-analysis.js status              list the cases and their status
//   node .claude/hooks/business-analysis.js approve <case> [US-nn]
//                                          Product Owner only, in a real terminal. Without an ID: every file of the case
//   node .claude/hooks/business-analysis.js pre|post|stop <analyst|researcher|reviewer>
//                                          hook entry points (JSON on stdin)
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const root = process.env.CLAUDE_PROJECT_DIR || path.resolve(__dirname, '../..');
const dir = path.join(root, 'solution', 'analysis');
const SELF = 'node .claude/hooks/business-analysis.js';
const MAX_ROUNDS = 2;
const MAX_STARTS = { 'context-researcher': 2, 'requirement-reviewer': 3 }; // the work, plus one retry after a failed run
const MAX_HANDOFF_LINES = 40;
const DEFAULT_COST_LIMIT = 3; // dollars for one case; change it with "costLimitUsd" in config.json
// Dollars per token: input, 5-minute cache write, 1-hour cache write, cache read, output. Opus prices, as in
// solution/resource/issue_solver.py. Cheaper models are counted at the same price, so the limit is reached early, not late.
const PRICE = [4e-6, 5e-6, 8e-6, 0.2e-6, 20e-6];

const CASE = /^[a-z0-9]+(?:-[a-z0-9]+)*-\d{8}-\d{4}$/;
const WORK = /^(?:context|requirements|(?:P|US)-\d{2,}-[a-z0-9-]+)\.md$/; // files that have a status
const WRITERS = {
  analyst: /^(?:request|requirements|(?:P|US)-\d{2,}-[a-z0-9-]+|handoff-\d)\.md$/,
  researcher: /^context\.md$/,
  reviewer: /^review-\d\.md$/,
};
const ROLES = { 'business-analysis': 'analyst', 'context-researcher': 'researcher', 'requirement-reviewer': 'reviewer' };

const readJson = (f, fallback) => (fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8').replace(/^\uFEFF/, '')) : fallback);
const config = () => readJson(path.join(dir, 'config.json'), {});
const costLimit = () => (Number(config().costLimitUsd) > 0 ? Number(config().costLimitUsd) : DEFAULT_COST_LIMIT);
const two = (n) => String(n).padStart(2, '0');
function now() {
  const d = new Date();
  return `${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())} ${two(d.getHours())}:${two(d.getMinutes())}`;
}

// ---------- cases ----------

const at = (name, file) => path.join(dir, name, file);
const text = (name, file) => fs.readFileSync(at(name, file), 'utf8').replace(/^\uFEFF/, '').replace(/\r\n/g, '\n');
const load = (name) => readJson(at(name, '.state.json'), null);
const cases = () => (fs.existsSync(dir) ? fs.readdirSync(dir) : []).filter((n) => CASE.test(n) && load(n)).sort();
const names = (state, re = /./) => Object.keys(state.files).filter((f) => re.test(f));
const idOf = (file) => (/^(?:P|US)-\d+/.exec(file) || [''])[0];
const lastReview = (state) => state.reviews[state.reviews.length - 1];
const totalCost = (state) => Object.values(state.costs).reduce((a, b) => a + b, 0);

function need(name) {
  const state = CASE.test(name || '') && load(name);
  if (!state) throw new Error(`there is no case "${name}" in solution/analysis/`);
  return state;
}

// What is true for the case now, and what has to happen next.
function stage(state) {
  const all = Object.values(state.files).map((e) => e.status);
  const last = lastReview(state);
  if (state.outcome && state.outcome.result === 'FAIL') return { key: 'fail', label: `FAIL: ${state.outcome.reason}` };
  if (all.length && all.every((s) => s === 'approved')) return { key: 'done', label: 'approved by the Product Owner' };
  if (all.length && !all.includes('draft')) {
    return last && last.verdict === 'PASS' && last.round === state.reviews.length
      && Object.values(state.files).every((e) => e.status === 'approved' || e.reviewed === e.hash)
      ? { key: 'ready', label: 'approval wait (review passed, waiting for the Product Owner)' }
      : { key: 'waiting', label: 'approval wait (waiting for the reviewer)' };
  }
  if (state.outcome) return { key: 'stopped', label: `STOPPED: ${state.outcome.reason}` };
  return { key: 'draft', label: 'draft' };
}

function save(name, state) {
  fs.writeFileSync(at(name, '.state.json'), JSON.stringify(state, null, 2) + '\n');
  const cell = (s) => String(s).replace(/\s+/g, ' ').replace(/\|/g, '\\|').trim();
  const row = (...c) => `| ${c.map(cell).join(' | ')} |`;
  const order = (f) => (f === 'context.md' ? '0' : f === 'requirements.md' ? '1' : f.startsWith('P-') ? '2' : '3') + f;
  const files = names(state).sort((a, b) => order(a).localeCompare(order(b)));
  const cost = Object.keys(state.costs).length ? `$${totalCost(state).toFixed(2)}` : 'not measured yet';
  fs.writeFileSync(at(name, 'log.md'), `# Log: ${cell(state.problem)}

Written by the business-analysis hook. Do not edit by hand.

- **Status**: ${stage(state).label}
- **Review rounds**: ${state.reviews.length} of ${MAX_ROUNDS}
- **Estimated cost**: ${cost} of $${costLimit().toFixed(2)}
- **Updated**: ${now()}

| File | Description | Status | Updated |
|---|---|---|---|
${files.map((f) => row(f, state.files[f].title, state.files[f].status + (state.files[f].approvedBy ? ` by ${state.files[f].approvedBy}` : ''), state.files[f].updated)).join('\n')}

| Review | Verdict | Must fix | Time |
|---|---|---|---|
${state.reviews.map((r) => row(`review-${r.round}.md`, r.verdict, r.mustFix, r.at)).join('\n') || row('none yet', '', '', '')}
`);
}

// New and changed files become draft, also after approval.
function sync(name, state) {
  const found = fs.readdirSync(path.join(dir, name)).filter((f) => WORK.test(f));
  for (const f of names(state)) if (!found.includes(f)) delete state.files[f];
  for (const f of found) {
    const body = text(name, f);
    const hash = crypto.createHash('sha256').update(body).digest('hex').slice(0, 16);
    if (state.files[f] && state.files[f].hash === hash) continue;
    const title = (/^#\s+(.+)$/m.exec(body) || /\*\*((?:US|P)-\d+:.+?)\*\*/.exec(body) || [0, f])[1];
    state.files[f] = { title, status: 'draft', hash, updated: now() };
  }
  return state;
}

function setAll(state, from, to) {
  for (const e of Object.values(state.files)) if (e.status === from) { e.status = to; e.updated = now(); }
}

function fail(name, state, reason) {
  setAll(state, 'approval wait', 'draft');
  state.outcome = { result: 'FAIL', reason };
  save(name, state);
}

// ---------- cost ----------

// Adds up the token use of the analyst and the agents it started, from the session transcripts.
// Claude Code does not document this format. If it changes, the cost is unknown and the round and start limits still hold.
function measure(name, state, input) {
  try {
    const main = input.transcript_path;
    const folder = path.join(main.replace(/\.jsonl$/, ''), 'subagents');
    const agents = (fs.existsSync(folder) ? fs.readdirSync(folder) : []).filter((f) => f.endsWith('.meta.json'))
      .map((f) => ({ id: f.slice(6, -10), ...readJson(path.join(folder, f), {}) }));
    const self = input.agent_id;
    const files = agents.filter((a) => a.id === self || (self ? a.parentAgentId === self : ROLES[a.agentType]))
      .map((a) => path.join(folder, `agent-${a.id}.jsonl`));
    if (!self) files.push(main);
    const messages = new Map(); // one message can be logged in several lines; the last one is complete
    for (const f of files.filter((x) => fs.existsSync(x))) {
      for (const line of fs.readFileSync(f, 'utf8').split('\n')) {
        if (!line.includes('"usage"')) continue;
        let m; try { m = JSON.parse(line); } catch { continue; }
        if (m.message && m.message.usage && Date.parse(m.timestamp) >= state.createdMs) messages.set(m.message.id, m.message.usage);
      }
    }
    let sum = 0;
    for (const u of messages.values()) {
      const hour = (u.cache_creation && u.cache_creation.ephemeral_1h_input_tokens) || 0;
      const counts = [u.input_tokens, (u.cache_creation_input_tokens || 0) - hour, hour, u.cache_read_input_tokens, u.output_tokens];
      sum += counts.reduce((a, n, i) => a + (n || 0) * PRICE[i], 0);
    }
    if (messages.size) state.costs[self || input.session_id] = sum;
  } catch { /* unknown */ }
}

// ---------- stories ----------

// A story starts at "**US-01: Title** (Must: reason)". Quote marks and list or heading marks before it are allowed.
const TITLE = /^[\s>#-]*\*\*(US-\d+):\s*(.+?)\*\*\s*(?:\((.+)\))?\s*$/;

function parse(text) {
  const stories = [];
  let current = null;
  for (const raw of text.replace(/^\uFEFF/, '').split(/\r?\n/)) {
    const m = TITLE.exec(raw);
    if (m) {
      current = { id: m[1], title: m[2].trim(), priority: (m[3] || '').trim(), lines: [] };
      stories.push(current);
    } else if (/^#{1,6}\s/.test(raw)) {
      current = null; // a heading ends the story; text outside stories is not exported
    } else if (current) {
      const line = raw.replace(/^\s*>\s?/, '').trimEnd();
      // Status is decided by the log, never by the text.
      if (!/^\s*(?:\*\*)?Status(?:\*\*)?\s*:/i.test(line)) current.lines.push(line);
    }
  }
  for (const s of stories) s.body = s.lines.join('\n').trim();
  return stories;
}

function readStory(name, file) {
  const found = parse(text(name, file));
  if (found.length !== 1) throw new Error(`${file} must have exactly one story, which starts with "**US-01: Title** (Must: reason)"`);
  if (found[0].id !== idOf(file)) throw new Error(`${file} contains ${found[0].id}; the ID in the file name and in the story must match`);
  return found[0];
}

// Checks that code can do, so that the reviewer spends its time on the meaning.
function problemsIn(name, state, handoff) {
  const out = [];
  const ps = names(state, /^P-/);
  const us = names(state, /^US-/);
  if (!fs.existsSync(at(name, 'context.md')) && !/^\**No research\**:\**\s*\S/im.test(handoff)) out.push('context.md is missing. Start context-researcher, or write "**No research**: <reason>" in the handoff');
  if (!state.files['requirements.md']) out.push('requirements.md is missing');
  if (!ps.length) out.push('there is no problem statement (P-01-<name>.md)');
  if (!us.length && !/^\**Scope\**:\**\s*problems only/im.test(handoff)) out.push('there is no user story (US-01-<name>.md). If only problems were asked for, write "**Scope**: problems only" in the handoff');
  const ids = [...ps, ...us].map(idOf);
  const twice = ids.filter((id, i) => ids.indexOf(id) !== i);
  if (twice.length) out.push(`these IDs are used by two files: ${twice.join(', ')}`);
  const blocks = state.files['requirements.md'] ? text(name, 'requirements.md').split(/^(?=## )/m).filter((b) => /^## R-\d+:/.test(b)) : [];
  const rs = blocks.map((b) => /R-\d+/.exec(b)[0]);
  if (state.files['requirements.md'] && !rs.length) out.push('requirements.md has no requirement that starts with "## R-01: <title>"');
  const cited = new Set();
  for (const f of [...ps, ...us]) {
    const body = text(name, f);
    if (f.startsWith('P-') && !new RegExp(`^# ${idOf(f)}:`, 'm').test(body)) out.push(`${f} must start with "# ${idOf(f)}: <title>"`);
    if (f.startsWith('US-')) { try { readStory(name, f); } catch (e) { out.push(e.message); } }
    const source = (/^[\s>]*\*\*Source\*\*:.*$/m.exec(body) || [''])[0];
    const links = source.match(/\b(?:P|R)-\d+/g) || [];
    links.forEach((l) => cited.add(l));
    if (!links.some((l) => l.startsWith('R-'))) out.push(`${f} names no requirement in its **Source** line`);
    if (f.startsWith('US-') && !links.some((l) => l.startsWith('P-'))) out.push(`${f} names no problem in its **Source** line`);
    for (const l of links) if (!rs.includes(l) && !ps.map(idOf).includes(l)) out.push(`${f} names ${l}, which does not exist`);
  }
  for (const b of blocks) {
    const id = /R-\d+/.exec(b)[0];
    if (!cited.has(id) && !/\*\*Left out\*\*:\s*\S/.test(b)) out.push(`${id} leads to no problem or story. Link it, or add "**Left out**: <reason>" to it`);
  }
  return out;
}

// ---------- Word ----------

async function writeWord(name, state) {
  const files = names(state, /^US-/).sort();
  if (!files.length) return null;
  const stories = files.map((f) => ({ ...readStory(name, f), file: f }));
  let docx;
  try { docx = require('../skills/docx/scripts/node_modules/docx'); } catch {
    throw new Error('the docx library is missing. Run "npm install" in .claude/skills/docx/scripts');
  }
  const { Document, Packer, Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell, WidthType, ShadingType, AlignmentType, LevelFormat, Footer, PageNumber } = docx;
  const color = '1F3864';
  const runs = (s, o = {}) => s.split(/(\*\*.+?\*\*)/).filter(Boolean).map((x) => (/^\*\*.+\*\*$/.test(x)
    ? new TextRun({ ...o, text: x.slice(2, -2), bold: true }) : new TextRun({ ...o, text: x })));
  const p = (s, o = {}) => new Paragraph({ children: runs(s), ...o });
  const label = (e) => (e.status === 'approved' ? `Approved by ${e.approvedBy}, ${e.updated}` : e.status.replace(/^./, (c) => c.toUpperCase()));
  let instance = 0;
  const body = (text) => {
    let inList = false;
    return text.split('\n').filter((l) => l.trim()).map((l) => {
      const n = /^\s*\d+\.\s+(.*)/.exec(l);
      const b = /^\s*[-*]\s+(.*)/.exec(l);
      if (n && !inList) instance++;
      inList = Boolean(n);
      if (n) return p(n[1], { numbering: { reference: 'steps', level: 0, instance }, spacing: { after: 60 } });
      if (b) return p(b[1], { numbering: { reference: 'bullets', level: 0 }, spacing: { after: 60 } });
      return p(l.trim());
    });
  };
  const widths = [900, 3726, 1500, 2900];
  const row = (cells, head) => new TableRow({ tableHeader: head, cantSplit: true, children: cells.map((c, i) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA }, margins: { top: 60, bottom: 60, left: 110, right: 110 },
    shading: head ? { type: ShadingType.CLEAR, fill: 'E7ECF3' } : undefined,
    children: [new Paragraph({ keepNext: head, spacing: { after: 0 }, children: [new TextRun({ text: c, size: 20, bold: head })] })] })) });
  const heading = (size, before, after) => ({ run: { font: 'Calibri', size, bold: true, color }, paragraph: { spacing: { before, after }, keepNext: true } });
  const level = (format, text) => [{ level: 0, format, text, alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 320 } } } }];
  const entry = (s) => state.files[s.file];
  const approved = stories.filter((s) => entry(s).status === 'approved').length;

  const doc = new Document({
    title: `User stories: ${state.problem}`,
    styles: { default: { document: { run: { font: 'Calibri', size: 22 }, paragraph: { spacing: { after: 120, line: 264 } } }, title: heading(48, 0, 80), heading1: heading(28, 300, 80) } },
    numbering: { config: [{ reference: 'steps', levels: level(LevelFormat.DECIMAL, '%1.') }, { reference: 'bullets', levels: level(LevelFormat.BULLET, '•') }] },
    sections: [{
      properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1300, bottom: 1300, left: 1440, right: 1440 } } },
      footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: ['Page ', PageNumber.CURRENT, ' of ', PageNumber.TOTAL_PAGES] })] })] }) },
      children: [
        p(`User stories: ${state.problem}`, { heading: HeadingLevel.TITLE }),
        p(`${approved} of ${stories.length} approved. Only the Product Owner approves a story, and only an approved story may become a Jira ticket. This file is replaced at each handoff, review, and approval, so do not edit it here.`),
        new Table({ width: { size: 9026, type: WidthType.DXA }, columnWidths: widths, rows: [row(['ID', 'Title', 'Priority', 'Status'], true),
          ...stories.map((s) => row([s.id, s.title, s.priority.split(':')[0], label(entry(s))], false))] }),
        ...stories.flatMap((s) => [
          p(`${s.id}: ${s.title}`, { heading: HeadingLevel.HEADING_1 }),
          p(`**Status:** ${label(entry(s))}`, { keepNext: true }),
          ...(s.priority ? [p(`**Priority:** ${s.priority}`, { keepNext: true })] : []),
          ...body(s.body)]),
      ],
    }],
  });
  const out = at(name, 'user-stories.docx');
  try { fs.writeFileSync(out, await Packer.toBuffer(doc)); } catch (e) {
    if (['EBUSY', 'EPERM', 'EACCES'].includes(e.code)) throw new Error(`${path.basename(out)} could not be replaced; it is probably open in Word. The status is saved. Close the file, then run the step again.`);
    throw e;
  }
  return path.relative(root, out).replace(/\\/g, '/');
}

// ---------- hooks ----------

// { name, file } for a path inside solution/analysis/, or null.
function locate(target) {
  const rel = path.relative(dir, path.resolve(root, target || ''));
  if (!rel || rel.startsWith('..') || path.isAbsolute(rel)) return null;
  const [name, ...file] = rel.split(path.sep);
  return { name, file: file.join('/') };
}

function createsJiraTicket(input) {
  const tool = input.tool_name || '';
  if (!tool.startsWith('mcp__')) return false;
  const action = tool.split('__').pop();
  const server = (input.mcp_server && input.mcp_server.name) || '';
  return /jira|atlassian/i.test(`${tool} ${server}`) && /create/i.test(action)
    && /issue|ticket|work_?item|story|task/i.test(action) && !/link|comment|worklog|meta/i.test(action);
}

// Returns the reason a ticket is refused, or null when it may be created.
function refuseTicket(toolInput) {
  let batch = toolInput && toolInput.issues;
  if (typeof batch === 'string') batch = JSON.parse(batch);
  for (const ticket of Array.isArray(batch) && batch.length ? batch : [toolInput]) {
    const body = JSON.stringify(ticket || {});
    const keys = [...new Set(body.match(/[a-z0-9-]+\/US-\d+/g) || [])];
    if (keys.length !== 1) return 'each Jira ticket must name exactly one story as <case>/<ID>, for example "Story: checkout-20270102-0930/US-01"';
    const [name, id] = keys[0].split('/');
    const state = sync(name, need(name));
    const file = names(state, /^US-/).find((f) => idOf(f) === id);
    if (!file) return `${keys[0]} does not exist`;
    if (state.files[file].status !== 'approved') return `${keys[0]} is not approved. The Product Owner must approve it first`;
    const { title } = readStory(name, file);
    if (!body.includes(JSON.stringify(title).slice(1, -1))) return `the ticket for ${keys[0]} must use the approved title "${title}"`;
  }
  return null;
}

// Gate for starting another agent. Any other agent would not have these hooks.
function refuseAgent(input) {
  const { subagent_type: type, prompt = '' } = input.tool_input || {};
  if (!MAX_STARTS[type]) return 'this agent may start only context-researcher and requirement-reviewer';
  const name = (/^\W*Case\W+(?:solution\/analysis\/)?([a-z0-9-]+)/im.exec(prompt) || [])[1];
  if (!name || !CASE.test(name) || !load(name)) return 'the handoff must have the line "Case: <folder name>", and request.md must be saved there first';
  const state = sync(name, load(name));
  const step = stage(state);
  if (step.key === 'fail') return `this case is closed with ${step.label}. Report it; do not try again`;
  measure(name, state, input);
  if (totalCost(state) >= costLimit()) {
    fail(name, state, `cost limit reached ($${totalCost(state).toFixed(2)} of $${costLimit().toFixed(2)})`);
    return `${stage(state).label}. The case is closed. Report the result as FAIL`;
  }
  if (type === 'requirement-reviewer' && step.key !== 'waiting') {
    return `the review needs every file in "approval wait", and the case is: ${step.label}. Save handoff-${state.reviews.length + 1}.md first`;
  }
  state.starts[type] = (state.starts[type] || 0) + 1;
  if (state.starts[type] > MAX_STARTS[type]) {
    if (type === 'context-researcher') return 'context-researcher was already started twice for this case. Continue without it, and report the gap';
    fail(name, state, 'the reviewer was started 3 times without finishing the review');
    return `${stage(state).label}. The case is closed. Report the result as FAIL`;
  }
  save(name, state);
  return null;
}

function refuseWrite(input, role) {
  const place = locate(input.tool_input && input.tool_input.file_path);
  if (!place) return role === 'analyst' ? null : `this agent may write only its own file in solution/analysis/<case>/`;
  const { name, file } = place;
  const stamp = now().replace(/[-:]/g, '').replace(' ', '-');
  if (!WRITERS[role].test(file)) return `the ${role} may not write "${name}/${file}". Log and status are set by the hook and the Product Owner; the other files belong to another role or have a wrong name`;
  const state = CASE.test(name) ? load(name) : null;
  const content = (input.tool_input.content || '').replace(/\r\n/g, '\n');
  if (!state) {
    if (file !== 'request.md') return `case "${name}" does not exist. Save request.md first`;
    const slug = name.replace(/-(?:\d{8}-\d{4}|now)$/, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'problem';
    const made = /(\d{4})(\d\d)(\d\d)-(\d\d)(\d\d)$/.exec(name);
    const age = made ? Math.abs(Date.now() - new Date(made[1], made[2] - 1, made[3], made[4], made[5])) : Infinity;
    return CASE.test(name) && age < 10 * 60e3 ? null : `name the new case folder with the current time: solution/analysis/${slug}-${stamp}/request.md`;
  }
  sync(name, state);
  const step = stage(state);
  if (step.key === 'fail') return `this case is closed with ${step.label}. The result stays FAIL; new work needs a new case`;
  if (file === 'request.md') return 'request.md holds the original request and may not change. For a new request, start a new case';
  const round = state.reviews.length + 1;
  if (round > MAX_ROUNDS && role !== 'researcher') return `both review rounds are used. New work needs a new case`;

  if (role === 'reviewer') {
    if (step.key !== 'waiting') return `a review needs every file in "approval wait", and the case is: ${step.label}`;
    if (file !== `review-${round}.md`) return `this is round ${round}: save the review as review-${round}.md`;
    const verdict = (/^\*\*Verdict\*\*:\s*(PASS|FAIL)\s*$/m.exec(content) || [])[1];
    const count = /^\*\*Must fix\*\*:\s*(\d+)\s*$/m.exec(content);
    if (!verdict || !count) return 'the review needs the lines "**Verdict**: PASS" (or FAIL) and "**Must fix**: <number>"';
    if ((verdict === 'PASS') !== (Number(count[1]) === 0)) return 'the verdict is PASS only when "Must fix" is 0, and FAIL otherwise';
  }
  if (/^handoff-/.test(file)) {
    if (file !== `handoff-${round}.md`) return `this is round ${round}: save the handoff as handoff-${round}.md`;
    if (step.key === 'ready') return 'the review already passed and nothing changed. The case waits for the Product Owner';
    if (content.trim().split('\n').length > MAX_HANDOFF_LINES) return `the handoff is longer than ${MAX_HANDOFF_LINES} lines. Name the files and the points to check; do not repeat their content`;
    const wrong = problemsIn(name, state, content);
    if (wrong.length) return `the case is not ready for review:\n- ${wrong.join('\n- ')}\n`;
  }
  return null;
}

function pre(input, role) {
  if (/^(Agent|Task)$/.test(input.tool_name)) return refuseAgent(input);
  if (createsJiraTicket(input)) return refuseTicket(input.tool_input);
  if (/^(Write|Edit)$/.test(input.tool_name)) return refuseWrite(input, role);
  return null;
}

async function post(input, role) {
  const place = locate(input.tool_input && input.tool_input.file_path);
  if (!place || !CASE.test(place.name) || !WRITERS[role].test(place.file)) return null;
  const { name, file } = place;
  let state = load(name);
  if (!state) {
    const title = (/^#\s+(.+)$/m.exec(text(name, file)) || [0, name.replace(/-\d{8}-\d{4}$/, '').replace(/-/g, ' ')])[1];
    state = { problem: title, createdMs: Date.now(), files: {}, reviews: [], starts: {}, costs: {}, outcome: null };
  }
  sync(name, state);
  if (role === 'analyst') {
    state.session = input.session_id;
    if (state.outcome && state.outcome.result !== 'FAIL') state.outcome = null; // work continues after an early stop
    measure(name, state, input);
  }
  const handoff = /^handoff-/.test(file);
  const review = /^review-(\d)/.exec(file);
  if (handoff) setAll(state, 'draft', 'approval wait');
  if (review && !state.reviews[review[1] - 1]) {
    const content = text(name, file);
    const verdict = /^\*\*Verdict\*\*:\s*(PASS|FAIL)/m.exec(content)[1];
    state.reviews.push({ round: Number(review[1]), verdict, mustFix: Number(/^\*\*Must fix\*\*:\s*(\d+)/m.exec(content)[1]), at: now() });
    if (verdict === 'PASS') for (const e of Object.values(state.files)) e.reviewed = e.hash;
    else if (state.reviews.length >= MAX_ROUNDS) fail(name, state, `review round ${MAX_ROUNDS} of ${MAX_ROUNDS} did not pass`);
    else setAll(state, 'approval wait', 'draft');
  }
  save(name, state);
  if (handoff || review) await writeWord(name, state);
  return `Case ${name}: ${stage(state).label}. Review rounds used: ${state.reviews.length} of ${MAX_ROUNDS}.`;
}

// The analyst may finish only with a clear ending. A second try is let through and logged as stopped.
function stop(input, role) {
  if (role !== 'analyst') return null;
  const mine = cases().map((name) => [name, load(name)]).filter(([, s]) => s.session === input.session_id);
  const open = mine.filter(([name, s]) => ['draft', 'waiting'].includes(stage(sync(name, s)).key));
  for (const [name, s] of mine) measure(name, s, input);
  if (input.stop_hook_active) {
    for (const [name, s] of open) {
      setAll(s, 'approval wait', 'draft');
      s.outcome = { result: 'STOPPED', reason: 'the analyst ended before the review was finished' };
      save(name, s);
    }
    return null;
  }
  for (const [name, s] of mine) save(name, s);
  const known = new Set(mine.flatMap(([, s]) => names(s, /^US-/).map(idOf)));
  const lost = parse(input.last_assistant_message || '').map((s) => s.id).filter((id) => !known.has(id));
  if (lost.length) return `these stories are only in your message: ${lost.join(', ')}. Save each one in the case folder`;
  return open.length ? open.map(([name, s]) => `case ${name} is "${stage(s).label}". ${stage(s).key === 'draft' ? `Save handoff-${s.reviews.length + 1}.md` : 'Start requirement-reviewer'}, or report why you cannot`).join('; ') : null;
}

// ---------- commands ----------

function status() {
  const rows = cases().map((name) => { const s = sync(name, load(name)); return `${name}  [${stage(s).label}]\n${names(s).map((f) => `  ${f}  [${s.files[f].status}]`).join('\n')}`; });
  console.log(rows.join('\n') || 'No cases yet.');
}

async function approve(name, id) {
  // Claude's shell has no terminal, so only a person can answer the question below.
  if (!process.stdin.isTTY) throw new Error('approval must be typed by the Product Owner in a terminal window. Claude cannot do it');
  const owner = (config().productOwner || '').trim();
  if (!owner) throw new Error('no Product Owner is set. Add {"productOwner": "<name>"} to solution/analysis/config.json');
  const state = sync(name, need(name));
  const step = stage(state);
  if (step.key === 'done') return console.log(`${name} is already approved.`);
  const files = names(state, id ? new RegExp(`^${/^US-\d+$/.test(id) ? id : '(?!)'}-`) : /./).filter((f) => state.files[f].status !== 'approved');
  if (!files.length) throw new Error(`nothing to approve. Usage: ${SELF} approve <case> [US-nn]`);
  const last = lastReview(state);
  const blocked = files.filter((f) => state.files[f].status !== 'approval wait' || state.files[f].reviewed !== state.files[f].hash);
  if (step.key === 'fail' || !last || last.verdict !== 'PASS' || blocked.length) {
    save(name, state);
    throw new Error(`only files that passed the last review can be approved. Case: ${step.label}${blocked.length ? `. Not ready: ${blocked.join(', ')}` : ''}`);
  }
  for (const f of files) console.log(`\n===== ${f} =====\n\n${text(name, f).trim()}`);
  const rl = require('readline').createInterface({ input: process.stdin, output: process.stdout });
  const answer = await new Promise((done) => { rl.on('close', () => done('')); rl.question(`\nTo approve ${files.length} file(s), type the Product Owner's name: `, done); });
  rl.close();
  if (answer.trim() !== owner) throw new Error('the name does not match. Nothing was approved');
  // Approve only the text that was shown, even if a file changed while the question was open.
  const shown = Object.fromEntries(files.map((f) => [f, state.files[f].hash]));
  const fresh = sync(name, load(name));
  const changed = files.filter((f) => !fresh.files[f] || fresh.files[f].hash !== shown[f]);
  if (changed.length) throw new Error(`these files changed while you were reading: ${changed.join(', ')}. Nothing was approved`);
  for (const f of files) Object.assign(fresh.files[f], { status: 'approved', approvedBy: owner, updated: now() });
  save(name, fresh);
  console.log(`Approved: ${files.join(', ')}. Case: ${stage(fresh).label}`);
  await writeWord(name, fresh);
}

// ---------- entry ----------

const [mode, ...rest] = process.argv.slice(2);
const refuse = (message) => { console.error(message); process.exitCode = 2; }; // exit 2 = blocking, message goes to Claude
(async () => {
  if (mode === 'status') return status();
  if (mode === 'approve') return approve(...rest);
  if (!['pre', 'post', 'stop'].includes(mode)) throw new Error(`usage: ${SELF} status | approve <case> [US-nn]`);
  const input = JSON.parse(fs.readFileSync(0, 'utf8'));
  const role = ROLES[input.agent_type] || rest[0]; // the caller's own type wins, in case a parent's hook also runs for its child
  if (!WRITERS[role]) throw new Error(`unknown role "${role}"`);
  if (mode === 'post') {
    const message = await post(input, role);
    if (message) console.log(JSON.stringify({ hookSpecificOutput: { hookEventName: 'PostToolUse', additionalContext: message } }));
    return;
  }
  const reason = mode === 'pre' ? pre(input, role) : stop(input, role);
  if (reason) refuse(`${mode === 'pre' ? 'Blocked' : 'Not finished'}: ${reason}.`);
})().catch((e) => {
  // A failing check must block, never let a ticket or an approval through.
  if (['pre', 'post', 'stop'].includes(mode)) refuse(`Business analysis hook: ${e.message}`);
  else { console.error(`Error: ${e.message}`); process.exitCode = 1; }
});
