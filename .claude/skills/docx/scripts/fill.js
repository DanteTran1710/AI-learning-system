// Replaces text in a Word file while keeping its formatting, even when Word split the text over several runs.
// Usage: node fill.js <in.docx|in.dotx> <changes.json> <out.docx> [--track] [--author=Name] [--force]
// changes.json:
//   { "replace": { "{{name}}": "Lan", "old text": "new text" },
//     "rows": [ { "{{item}}": "Pen", "{{qty}}": "2" }, { "{{item}}": "Book", "{{qty}}": "1" } ] }
// "rows" repeats the table row that contains the keys of its first entry, once per entry.
// For several tables use an array of arrays.
const fs = require('fs');
const { parseXml, toXml, openZip, saveZip, textParts, all, kids, closest, args, run } = require('./lib');

const runText = (r) => kids(r).map((n) => (n.nodeName === 'w:t' ? n.textContent
  : n.nodeName === 'w:tab' ? '\t' : /^w:(br|cr)$/.test(n.nodeName) ? '\n' : '')).join('');

const ownRuns = (p) => all(p, 'w:r').filter((r) => closest(r, 'w:p') === p && !closest(r, 'w:del'));
const parText = (p) => ownRuns(p).map(runText).join('');

function setText(t, text) {
  t.textContent = text;
  t.setAttribute('xml:space', 'preserve');
}

function newRun(like, text) {
  const doc = like.ownerDocument;
  const r = doc.createElementNS(like.namespaceURI, 'w:r');
  const rPr = kids(like, 'w:rPr')[0];
  if (rPr) r.appendChild(rPr.cloneNode(true));
  String(text).split('\n').forEach((line, i) => {
    if (i) r.appendChild(doc.createElementNS(like.namespaceURI, 'w:br'));
    const t = doc.createElementNS(like.namespaceURI, 'w:t');
    setText(t, line);
    r.appendChild(t);
  });
  return r;
}

// One content element per run, so a match can be cut out at run boundaries.
function flatten(p) {
  for (const r of ownRuns(p)) {
    const content = kids(r).filter((n) => n.nodeName !== 'w:rPr');
    const rPr = kids(r, 'w:rPr')[0];
    for (const n of content.slice(0, -1)) {
      const part = r.cloneNode(false);
      if (rPr) part.appendChild(rPr.cloneNode(true));
      part.appendChild(n);
      r.parentNode.insertBefore(part, r);
    }
  }
}

function splitAt(p, offset) {
  let pos = 0;
  for (const r of ownRuns(p)) {
    const text = runText(r);
    if (offset > pos && offset < pos + text.length) {
      const left = r.cloneNode(true);
      setText(kids(left, 'w:t')[0], text.slice(0, offset - pos));
      setText(kids(r, 'w:t')[0], text.slice(offset - pos));
      r.parentNode.insertBefore(left, r);
      return;
    }
    pos += text.length;
  }
}

function replaceIn(p, regex, map, used, track) {
  const matches = [...parText(p).matchAll(regex)];
  if (!matches.length) return;
  flatten(p);
  for (const m of matches.reverse()) { // from the end, so earlier offsets stay valid
    const start = m.index, end = start + m[0].length;
    splitAt(p, start);
    splitAt(p, end);
    let pos = 0;
    const hit = ownRuns(p).filter((r) => {
      const at = pos, len = runText(r).length;
      pos += len;
      return len && at >= start && at + len <= end;
    });
    const value = map[m[0]];
    const added = String(value) === '' ? null : newRun(hit[0], value);
    if (track) {
      if (hit.some((r) => closest(r, 'w:ins'))) {
        throw new Error(`"${m[0]}" is inside an existing tracked insertion; edit it by hand (references/editing.md)`);
      }
      const mark = (tag) => {
        const el = p.ownerDocument.createElementNS(p.namespaceURI, tag);
        el.setAttribute('w:id', String(track.id++));
        el.setAttribute('w:author', track.author);
        el.setAttribute('w:date', track.date);
        return el;
      };
      if (added) hit[0].parentNode.insertBefore(mark('w:ins'), hit[0]).appendChild(added);
      for (const r of hit) {
        const del = r.parentNode.insertBefore(mark('w:del'), r);
        for (const t of kids(r, 'w:t')) {
          const d = p.ownerDocument.createElementNS(p.namespaceURI, 'w:delText');
          setText(d, t.textContent);
          r.replaceChild(d, t);
        }
        del.appendChild(r);
      }
    } else {
      if (added) hit[0].parentNode.insertBefore(added, hit[0]);
      for (const r of hit) r.parentNode.removeChild(r);
    }
    used.set(m[0], (used.get(m[0]) || 0) + 1);
  }
}

function matcher(map) {
  const keys = Object.keys(map).filter(Boolean).sort((a, b) => b.length - a.length);
  return keys.length && new RegExp(keys.map((k) => k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|'), 'g');
}

function apply(node, map, used, track) {
  const regex = matcher(map);
  if (regex) for (const p of all(node, 'w:p')) replaceIn(p, regex, map, used, track);
}

run(async () => {
  const { pos: [input, changes, out], flags } = args();
  if (!input || !changes || !out) throw new Error('usage: node fill.js <in> <changes.json> <out> [--track] [--author=Name] [--force]');
  const { replace = {}, rows = [] } = JSON.parse(fs.readFileSync(changes, 'utf8').replace(/^\uFEFF/, ''));
  const tables = rows.length && !Array.isArray(rows[0]) ? [rows] : rows;
  const author = [...flags].find((f) => f.startsWith('--author='))?.slice(9) || 'Claude';
  const zip = await openZip(input);
  const parts = new Map();
  for (const n of textParts(zip)) parts.set(n, parseXml(await zip.file(n).async('string'), n));

  let track = null;
  if (flags.has('--track')) {
    const ids = [...parts.values()].flatMap((d) => all(d, '*')).map((n) => Number(n.getAttribute('w:id')) || 0);
    track = { id: ids.reduce((a, b) => Math.max(a, b), 0) + 1, author, date: new Date().toISOString().slice(0, 19) + 'Z' };
  }

  const used = new Map();
  const missing = [];
  for (const data of tables) {
    if (!data.length) continue;
    const keys = Object.keys(data[0]);
    const row = [...parts.values()].flatMap((d) => all(d, 'w:tr'))
      .filter((tr) => { const s = all(tr, 'w:p').map(parText).join('\n'); return keys.every((k) => s.includes(k)); })
      .pop(); // the innermost row when tables are nested
    if (!row) { missing.push(`row with ${keys.join(', ')}`); continue; }
    for (const entry of data) {
      const copy = row.cloneNode(true);
      row.parentNode.insertBefore(copy, row);
      apply(copy, entry, used, null);
    }
    row.parentNode.removeChild(row);
  }
  for (const doc of parts.values()) apply(doc, replace, used, track);
  missing.push(...Object.keys(replace).filter((k) => !used.has(k)));
  if (missing.length) {
    throw new Error(`not found, nothing written: ${missing.map((m) => JSON.stringify(m)).join(', ')}. Run read.js to see the exact text.`);
  }
  for (const [n, doc] of parts) zip.file(n, toXml(doc));
  await saveZip(zip, out, flags.has('--force'));
  for (const [k, n] of used) console.log(`${n}x ${JSON.stringify(k)}`);
  console.log(`Saved ${out}`);
});
