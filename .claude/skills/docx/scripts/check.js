// Checks a Word file's structure: XML, relationships, content types, tables, leftover placeholders.
// Usage: node check.js <file.docx>
const path = require('path').posix;
const { parseXml, openZip, textParts, all, kids, args, run } = require('./lib');

run(async () => {
  const { pos: [file] } = args();
  if (!file) throw new Error('usage: node check.js <file>');
  const zip = await openZip(file);
  const names = Object.keys(zip.files).filter((n) => !zip.files[n].dir);
  const problems = [];
  const docs = {};
  for (const n of names.filter((x) => /\.(xml|rels)$/.test(x))) {
    try { docs[n] = parseXml(await zip.file(n).async('string'), n); } catch (e) { problems.push(e.message); }
  }
  for (const n of ['[Content_Types].xml', '_rels/.rels', 'word/document.xml']) if (!zip.file(n)) problems.push(`missing ${n}`);

  for (const [n, doc] of Object.entries(docs).filter(([x]) => x.endsWith('.rels'))) {
    const base = path.dirname(path.dirname(n));
    const ids = new Set();
    for (const r of all(doc, 'Relationship')) {
      ids.add(r.getAttribute('Id'));
      if (r.getAttribute('TargetMode') === 'External') continue;
      const t = decodeURI(r.getAttribute('Target'));
      const target = t.startsWith('/') ? t.slice(1) : path.join(base, t);
      if (!zip.file(target)) problems.push(`${n}: ${r.getAttribute('Id')} points to missing ${target}`);
    }
    const owner = docs[path.join(base, path.basename(n, '.rels'))];
    if (owner) for (const el of all(owner, '*')) for (const a of ['r:id', 'r:embed', 'r:link']) {
      const v = el.getAttribute(a);
      if (v && !ids.has(v)) problems.push(`${path.basename(n, '.rels')}: ${el.nodeName} uses unknown relationship ${v}`);
    }
  }
  const ct = docs['[Content_Types].xml'];
  if (ct) {
    const ext = new Set(all(ct, 'Default').map((d) => d.getAttribute('Extension').toLowerCase()));
    const over = new Set(all(ct, 'Override').map((o) => o.getAttribute('PartName').slice(1)));
    for (const n of names) {
      if (n !== '[Content_Types].xml' && !over.has(n) && !ext.has(n.split('.').pop().toLowerCase())) problems.push(`no content type for ${n}`);
    }
  }
  for (const n of textParts(zip).filter((x) => docs[x])) {
    for (const tc of all(docs[n], 'w:tc')) if (kids(tc).pop()?.nodeName !== 'w:p') problems.push(`${n}: a table cell does not end with a paragraph`);
    for (const p of all(docs[n], 'w:p')) {
      const left = all(p, 'w:t').map((t) => t.textContent).join('').match(/\{\{.*?\}\}|<<.+?>>|\[(?:TODO|TBD|INSERT)[^\]]*\]/gi);
      if (left && !/\.dotx$/i.test(file)) problems.push(`${n}: unfilled placeholder ${left.join(', ')}`);
    }
  }
  if (problems.length) throw new Error(`${problems.length} problem(s)\n- ${[...new Set(problems)].join('\n- ')}`);
  console.log('OK');
});
