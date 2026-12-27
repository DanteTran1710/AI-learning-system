// Draft status, Word export, Product Owner approval, and Jira gate for user stories.
//
// Stories live in stories/<feature>.md, in the user-story-writing format.
// stories/register.json holds each story's status; documents/user-stories-<feature>.docx is the Word copy.
//
//   node .claude/hooks/user-stories.js status              list the stories and their status
//   node .claude/hooks/user-stories.js approve <feature> <US-nn>
//                                                          Product Owner only, in a real terminal
//   node .claude/hooks/user-stories.js pre|post|stop       hook entry points (JSON on stdin)
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const root = process.env.CLAUDE_PROJECT_DIR || path.resolve(__dirname, '../..');
const dir = path.join(root, 'stories');
const registerFile = path.join(dir, 'register.json');
const configFile = path.join(dir, 'config.json');
const SELF = 'node .claude/hooks/user-stories.js';

const readJson = (f, fallback) => (fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : fallback);
const loadRegister = () => readJson(registerFile, {});
function saveRegister(reg) {
  const sorted = Object.fromEntries(Object.keys(reg).sort().map((k) => [k, reg[k]]));
  fs.writeFileSync(registerFile, JSON.stringify(sorted, null, 2) + '\n');
}
const sourceOf = (feature) => path.join(dir, `${feature}.md`);
const wordOf = (feature) => path.join(root, 'documents', `user-stories-${feature}.docx`);
const features = () => (fs.existsSync(dir) ? fs.readdirSync(dir) : [])
  .filter((f) => /^[a-z0-9-]+\.md$/.test(f)).map((f) => f.slice(0, -3)).sort();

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
      // Status is decided by the register, never by the text.
      if (!/^\s*(?:\*\*)?Status(?:\*\*)?\s*:/i.test(line)) current.lines.push(line);
    }
  }
  for (const s of stories) {
    s.body = s.lines.join('\n').trim();
    s.hash = crypto.createHash('sha256').update([s.id, s.title, s.priority, s.body].join('\n')).digest('hex').slice(0, 16);
  }
  return stories;
}

function readStories(feature) {
  const stories = parse(fs.readFileSync(sourceOf(feature), 'utf8'));
  if (!stories.length) throw new Error(`stories/${feature}.md has no story. Each one must start with "**US-01: Title** (Must: reason)".`);
  const twice = stories.map((s) => s.id).filter((id, i, a) => a.indexOf(id) !== i);
  if (twice.length) throw new Error(`stories/${feature}.md uses these IDs more than once: ${[...new Set(twice)].join(', ')}`);
  return stories;
}

// New stories become draft. An approved story whose text changed becomes draft again.
function sync(feature) {
  const stories = readStories(feature);
  const reg = loadRegister();
  const keys = new Set(stories.map((s) => `${feature}/${s.id}`));
  for (const k of Object.keys(reg)) if (k.startsWith(`${feature}/`) && !keys.has(k)) delete reg[k];
  for (const s of stories) {
    const key = `${feature}/${s.id}`;
    const old = reg[key];
    if (old && old.hash === s.hash) continue;
    reg[key] = { title: s.title, status: 'draft', hash: s.hash };
    if (old && (old.status === 'approved' || old.note)) reg[key].note = 'Changed after approval';
  }
  saveRegister(reg);
  return { stories, reg };
}

const isApproved = (entry, story) => Boolean(entry && story && entry.status === 'approved' && entry.hash === story.hash);

// ---------- Word ----------

async function writeWord(feature, stories, reg) {
  let docx;
  try { docx = require('../skills/docx/scripts/node_modules/docx'); } catch {
    throw new Error('the docx library is missing. Run "npm install" in .claude/skills/docx/scripts');
  }
  const { Document, Packer, Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell, WidthType, ShadingType, AlignmentType, LevelFormat, Footer, PageNumber } = docx;
  const color = '1F3864';
  const runs = (s, o = {}) => s.split(/(\*\*.+?\*\*)/).filter(Boolean).map((x) => (/^\*\*.+\*\*$/.test(x)
    ? new TextRun({ ...o, text: x.slice(2, -2), bold: true }) : new TextRun({ ...o, text: x })));
  const p = (s, o = {}) => new Paragraph({ children: runs(s), ...o });
  const label = (e) => (e.status === 'approved' ? `Approved by ${e.approvedBy}, ${e.approvedAt}` : `Draft${e.note ? ` (${e.note.toLowerCase()})` : ''}`);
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
  const name = feature.replace(/-/g, ' ').replace(/^./, (c) => c.toUpperCase());
  const entry = (s) => reg[`${feature}/${s.id}`];
  const approved = stories.filter((s) => entry(s).status === 'approved').length;

  const doc = new Document({
    title: `User stories: ${name}`,
    styles: { default: { document: { run: { font: 'Calibri', size: 22 }, paragraph: { spacing: { after: 120, line: 264 } } }, title: heading(48, 0, 80), heading1: heading(28, 300, 80) } },
    numbering: { config: [{ reference: 'steps', levels: level(LevelFormat.DECIMAL, '%1.') }, { reference: 'bullets', levels: level(LevelFormat.BULLET, '•') }] },
    sections: [{
      properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1300, bottom: 1300, left: 1440, right: 1440 } } },
      footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: ['Page ', PageNumber.CURRENT, ' of ', PageNumber.TOTAL_PAGES] })] })] }) },
      children: [
        p(`User stories: ${name}`, { heading: HeadingLevel.TITLE }),
        p(`${approved} of ${stories.length} approved. A draft story must be approved by the Product Owner before a Jira ticket is created for it. This file is replaced whenever a story changes, so do not edit it here.`),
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
  const out = wordOf(feature);
  fs.mkdirSync(path.dirname(out), { recursive: true });
  try { fs.writeFileSync(out, await Packer.toBuffer(doc)); } catch (e) {
    if (['EBUSY', 'EPERM', 'EACCES'].includes(e.code)) throw new Error(`${path.basename(out)} could not be replaced; it is probably open in Word. The status is saved. Close the file, then save the stories again.`);
    throw e;
  }
  return path.relative(root, out).replace(/\\/g, '/');
}

// ---------- hooks ----------

// Path inside stories/, or null. Compared without case because Windows paths ignore it.
function inStories(file) {
  const rel = path.relative(dir, path.resolve(root, file || ''));
  return rel && !rel.startsWith('..') && !path.isAbsolute(rel) ? rel.replace(/\\/g, '/').toLowerCase() : null;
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
  const tickets = Array.isArray(batch) && batch.length ? batch : [toolInput];
  const reg = loadRegister();
  for (const ticket of tickets) {
    const text = JSON.stringify(ticket || {});
    const keys = [...new Set(text.match(/[a-z0-9-]+\/US-\d+/g) || [])];
    if (keys.length !== 1) return 'each Jira ticket must name exactly one story as <feature>/<ID>, for example "Story: checkout/US-01"';
    const [feature, id] = keys[0].split('/');
    const story = fs.existsSync(sourceOf(feature)) && readStories(feature).find((s) => s.id === id);
    if (!story) return `${keys[0]} does not exist in stories/`;
    if (!isApproved(reg[keys[0]], story)) return `${keys[0]} is a draft. The Product Owner must approve it first`;
    if (!text.includes(JSON.stringify(story.title).slice(1, -1))) return `the ticket for ${keys[0]} must use the approved title "${story.title}"`;
  }
  return null;
}

function pre(input) {
  // Another agent would not have this agent's hooks, so it could create tickets without the gate.
  if (/^(Agent|Task)$/.test(input.tool_name)) {
    const type = input.tool_input && input.tool_input.subagent_type;
    return type === 'context-researcher' ? null : 'this agent may start only the context-researcher agent';
  }
  if (createsJiraTicket(input)) return refuseTicket(input.tool_input);
  if (/^(Write|Edit)$/.test(input.tool_name)) {
    const file = inStories(input.tool_input && input.tool_input.file_path);
    if (file && file.endsWith('.json')) return 'story status is set by the hook and by the Product Owner, not by editing this file';
    if (file && !/^[a-z0-9-]+\.md$/.test(file)) return 'name the file stories/<feature>.md, with only a-z, 0-9 and "-" in <feature>';
  }
  return null;
}

async function post(input) {
  const file = inStories(input.tool_input && input.tool_input.file_path);
  if (!file || !file.endsWith('.md')) return null;
  const feature = file.slice(0, -3);
  const { stories, reg } = sync(feature);
  const out = await writeWord(feature, stories, reg);
  const list = (st) => stories.filter((s) => reg[`${feature}/${s.id}`].status === st).map((s) => s.id).join(', ') || 'none';
  return `Saved to ${out}. Draft: ${list('draft')}. Approved: ${list('approved')}.`;
}

// The agent may not finish with stories that were never saved.
function stop(input) {
  if (input.stop_hook_active) return null;
  const known = new Set(Object.keys(loadRegister()).map((k) => k.split('/')[1]));
  const lost = parse(input.last_assistant_message || '').map((s) => s.id).filter((id) => !known.has(id));
  return lost.length ? `These stories are only in your message: ${lost.join(', ')}. Write them to stories/<feature>.md so they are marked draft and added to the Word file` : null;
}

// ---------- commands ----------

function status() {
  const reg = loadRegister();
  const rows = features().flatMap((f) => readStories(f).map((s) => {
    const e = reg[`${f}/${s.id}`];
    const state = isApproved(e, s) ? `approved by ${e.approvedBy}, ${e.approvedAt}` : `draft${e && e.hash !== s.hash ? ' (changed since last save)' : ''}`;
    return `${f}/${s.id}  ${s.title}  [${state}]`;
  }));
  console.log(rows.join('\n') || 'No stories yet.');
}

async function approve(feature, id) {
  // Claude's shell has no terminal, so only a person can answer the question below.
  if (!process.stdin.isTTY) throw new Error('approval must be typed by the Product Owner in a terminal window. Claude cannot do it');
  const owner = (readJson(configFile, {}).productOwner || '').trim();
  if (!owner) throw new Error('no Product Owner is set. Create stories/config.json with {"productOwner": "<name>"}');
  if (!/^[a-z0-9-]+$/.test(feature || '') || !fs.existsSync(sourceOf(feature))) throw new Error(`usage: ${SELF} approve <feature> <US-nn>`);
  const { stories, reg } = sync(feature);
  const story = stories.find((s) => s.id === id);
  if (!story) throw new Error(`${feature}/${id} does not exist`);
  const key = `${feature}/${id}`;
  if (reg[key].status === 'approved') return console.log(`${key} is already approved.`);
  console.log(`\n${story.id}: ${story.title}${story.priority ? ` (${story.priority})` : ''}\n\n${story.body}\n`);
  const rl = require('readline').createInterface({ input: process.stdin, output: process.stdout });
  const answer = await new Promise((done) => { rl.on('close', () => done('')); rl.question('To approve this text, type the Product Owner\'s name: ', done); });
  rl.close();
  if (answer.trim() !== owner) throw new Error('the name does not match. Nothing was approved');
  const d = new Date();
  const day = [d.getFullYear(), d.getMonth() + 1, d.getDate()].map((n) => String(n).padStart(2, '0')).join('-');
  reg[key] = { title: story.title, status: 'approved', hash: story.hash, approvedBy: owner, approvedAt: day };
  saveRegister(reg);
  console.log(`Approved ${key}. Updated ${await writeWord(feature, stories, reg)}`);
}

// ---------- entry ----------

const [mode, ...rest] = process.argv.slice(2);
const refuse = (message) => { console.error(message); process.exitCode = 2; }; // exit 2 = blocking, message goes to Claude
(async () => {
  if (mode === 'status') return status();
  if (mode === 'approve') return approve(...rest);
  if (!['pre', 'post', 'stop'].includes(mode)) throw new Error(`usage: ${SELF} status | approve <feature> <US-nn>`);
  const input = JSON.parse(fs.readFileSync(0, 'utf8'));
  if (mode === 'post') {
    const text = await post(input);
    if (text) console.log(JSON.stringify({ hookSpecificOutput: { hookEventName: 'PostToolUse', additionalContext: text } }));
    return;
  }
  const reason = mode === 'pre' ? pre(input) : stop(input);
  if (reason) refuse(`${mode === 'pre' ? 'Blocked' : 'Not finished'}: ${reason}.`);
})().catch((e) => {
  // A failing check must block, never let a ticket through.
  if (['pre', 'post', 'stop'].includes(mode)) refuse(`User story hook: ${e.message}`);
  else { console.error(`Error: ${e.message}`); process.exitCode = 1; }
});
