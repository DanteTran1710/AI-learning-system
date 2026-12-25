// Tracks the owner, version, and release evaluation of every skill in a CHANGELOG.md beside its SKILL.md.
// Usage: node log.js status               list all skills; exit code 1 if any change is not logged
//        node log.js add <skill> <entry.json>   write a new version entry (format: references/entry-format.md)
//        node log.js hook                 Stop hook: ask Claude to log changes, once per set of changes
const fs = require('fs');
const os = require('os');
const path = require('path');
const crypto = require('crypto');
const { execFileSync } = require('child_process');

const ROOT = process.env.SKILLS_ROOT || path.resolve(__dirname, '..', '..');
const LOG = 'CHANGELOG.md';
const CHECKS = ['triggering', 'behavior', 'scripts', 'compatibility'];
const RESULTS = ['pass', 'fail', 'not run', 'n/a'];

const skills = () => fs.readdirSync(ROOT).filter((n) => fs.existsSync(path.join(ROOT, n, 'SKILL.md'))).sort();

function files(dir, base = '') {
  return fs.readdirSync(path.join(dir, base), { withFileTypes: true }).flatMap((e) => {
    const rel = path.posix.join(base, e.name);
    if (e.name === 'node_modules' || e.name === '.DS_Store' || rel === LOG) return [];
    return e.isDirectory() ? files(dir, rel) : [rel];
  }).sort();
}

// Line endings are ignored, because Git may change them on checkout.
function fingerprint(dir) {
  const hash = crypto.createHash('sha256');
  for (const f of files(dir)) {
    hash.update(`${f}\0${fs.readFileSync(path.join(dir, f), 'latin1').replace(/\r\n/g, '\n')}\0`, 'latin1');
  }
  return hash.digest('hex').slice(0, 16);
}

function read(skill) {
  const dir = path.join(ROOT, skill);
  const file = path.join(dir, LOG);
  const now = fingerprint(dir);
  if (!fs.existsSync(file)) return { skill, dir, now, state: 'not tracked' };
  const text = fs.readFileSync(file, 'utf8').replace(/\r\n/g, '\n');
  const row = /^\| (.+?) \| (\d+\.\d+\.\d+) \| (.+?) \| (\S+) \|$/m.exec(text);
  const logged = /<!-- fingerprint: (\w+) -->/.exec(text);
  if (!row || !logged) throw new Error(`${file} has a damaged header; restore it from Git`);
  const at = text.search(/^## \d/m);
  return { skill, dir, now, owner: row[1], version: row[2], decision: row[3], updated: row[4],
    entries: at < 0 ? '' : text.slice(at), state: logged[1] === now ? 'up to date' : 'modified' };
}

function structure(skill, dir) {
  const problems = [];
  const text = fs.readFileSync(path.join(dir, 'SKILL.md'), 'utf8').replace(/\r\n/g, '\n');
  const front = /^---\n([\s\S]*?)\n---\n/.exec(text)?.[1] || '';
  const name = /^name:\s*(.+)$/m.exec(front)?.[1].trim();
  const desc = /^description:\s*(?:[>|]-?\n)?([\s\S]*?)(?=\n\w[\w-]*:|$(?![\s\S]))/m.exec(front)?.[1].replace(/\s+/g, ' ').trim() || '';
  if (name !== skill) problems.push(`name "${name}" does not match the folder`);
  if (!desc) problems.push('no description');
  if (desc.length > 1024) problems.push(`description has ${desc.length} characters (limit 1024)`);
  const lines = text.split('\n').length;
  if (lines > 500) problems.push(`SKILL.md has ${lines} lines (limit 500)`);
  for (const f of files(dir).filter((x) => x.endsWith('.md'))) {
    const body = fs.readFileSync(path.join(dir, f), 'utf8').replace(/```[\s\S]*?```/g, '');
    for (const [, link] of body.matchAll(/\]\(([^)#\s]+)[^)]*\)/g)) {
      if (!/^[a-z]+:/i.test(link) && !fs.existsSync(path.join(dir, path.dirname(f), link))) problems.push(`${f} links to missing ${link}`);
    }
  }
  return problems.length ? ['fail', problems.join('; ')] : ['pass', `Name, description (${desc.length} characters), length (${lines} lines), and links are valid`];
}

function gitUser() {
  try { return execFileSync('git', ['config', 'user.name'], { cwd: ROOT, encoding: 'utf8' }).trim(); } catch { return ''; }
}

function bump(version, type) {
  const [a, b, c] = version.split('.').map(Number);
  return { major: `${a + 1}.0.0`, minor: `${a}.${b + 1}.0`, patch: `${a}.${b}.${c + 1}` }[type];
}

function add(skill, entryFile) {
  if (!skills().includes(skill)) throw new Error(`no skill named "${skill}"`);
  const old = read(skill);
  if (old.state === 'up to date') throw new Error(`${skill} has not changed since ${old.version}`);
  const e = JSON.parse(fs.readFileSync(entryFile, 'utf8').replace(/^\uFEFF/, ''));

  const type = old.version ? e.type : 'initial';
  if (old.version && !['major', 'minor', 'patch'].includes(type)) throw new Error('"type" must be major, minor, or patch');
  const owner = e.owner || old.owner || gitUser();
  if (!owner) throw new Error('no owner: add "owner" to the entry');
  if (!e.changedBy) throw new Error('"changedBy" is required');
  if (!Array.isArray(e.changes) || !e.changes.length) throw new Error('"changes" needs at least one item');

  const rows = [['structure', ...structure(skill, old.dir)]];
  for (const c of CHECKS) {
    const { result, evidence } = e.evaluation?.[c] || {};
    if (!RESULTS.includes(result) || !evidence) throw new Error(`evaluation.${c} needs "result" (${RESULTS.join(', ')}) and "evidence"`);
    rows.push([c, result, evidence]);
  }
  const has = (r) => rows.some((x) => x[1] === r);
  const decision = has('fail') ? 'Held' : has('not run') ? 'Released with notes' : 'Released';

  const version = old.version ? bump(old.version, type) : '1.0.0';
  const d = new Date();
  const date = [d.getFullYear(), d.getMonth() + 1, d.getDate()].map((n) => String(n).padStart(2, '0')).join('-');
  const cell = (s) => String(s).replace(/\s+/g, ' ').replace(/\|/g, '\\|').trim();
  const text = `# Changelog: ${skill}

Written by the log-tracking skill. Do not edit by hand.

| Owner | Version | Decision | Updated |
|---|---|---|---|
| ${cell(owner)} | ${version} | ${decision} | ${date} |

<!-- fingerprint: ${old.now} -->

## ${version} (${date}, ${type})

**Changed by**: ${cell(e.changedBy)}${old.owner && old.owner !== owner ? `\n\n**Owner changed**: ${old.owner} to ${cell(owner)}` : ''}

${e.changes.map((c) => `- ${cell(c)}`).join('\n')}

**Release evaluation**: ${decision}

| Check | Result | Evidence |
|---|---|---|
${rows.map((r) => `| ${r.map(cell).join(' | ')} |`).join('\n')}
${old.entries ? `\n${old.entries}` : ''}`;
  fs.writeFileSync(path.join(old.dir, LOG), text);
  console.log(`${skill} ${version}: ${decision}`);
  for (const r of rows.filter((x) => x[1] === 'fail' || x[1] === 'not run')) console.log(`- ${r[0]}: ${r[1]} (${r[2]})`);
}

function status() {
  const all = skills().map(read);
  console.log('| Skill | Owner | Version | Decision | Updated | State |\n|---|---|---|---|---|---|');
  for (const s of all) console.log(`| ${[s.skill, s.owner || '-', s.version || '-', s.decision || '-', s.updated || '-', s.state].join(' | ')} |`);
  if (all.some((s) => s.state !== 'up to date')) process.exitCode = 1;
}

function hook() {
  let input = {};
  try { input = JSON.parse(fs.readFileSync(0, 'utf8')); } catch { /* no input */ }
  if (input.stop_hook_active) return;
  const open = skills().map(read).filter((s) => s.state !== 'up to date');
  if (!open.length) return;
  // Ask once per session for the same content, so declining is respected.
  const key = open.map((s) => `${s.skill}:${s.now}`).join('\n');
  const marker = path.join(os.tmpdir(), `skill-log-${String(input.session_id || 'none').replace(/\W/g, '')}`);
  if (fs.existsSync(marker) && fs.readFileSync(marker, 'utf8') === key) return;
  fs.writeFileSync(marker, key);
  console.log(JSON.stringify({ decision: 'block', reason:
    `These skills have changes that are not logged: ${open.map((s) => `${s.skill} (${s.state})`).join(', ')}. `
    + 'Use the log-tracking skill to log them. If the work on a skill is unfinished, or the user does not want an entry, say so and stop.' }));
}

try {
  const [cmd, ...rest] = process.argv.slice(2);
  if (cmd === 'status') status();
  else if (cmd === 'add' && rest.length === 2) add(...rest);
  else if (cmd === 'hook') hook();
  else throw new Error('usage: node log.js status | add <skill> <entry.json> | hook');
} catch (e) {
  console.error(`Error: ${e.message}`);
  process.exitCode = 1;
}
