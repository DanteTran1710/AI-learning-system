// Prints a Word file as Markdown-like text, including headers, footers, notes, comments and tracked changes.
// Usage: node read.js <file.docx|file.dotx>
const { parseXml, openZip, textParts, all, kids, args, run } = require('./lib');

function inline(node) {
  let s = '';
  for (const n of kids(node)) {
    switch (n.nodeName) {
      case 'w:t': s += n.textContent; break;
      case 'w:delText': s += n.textContent; break;
      case 'w:tab': s += '\t'; break;
      case 'w:br': case 'w:cr': s += '\n'; break;
      case 'w:noBreakHyphen': s += '-'; break;
      case 'w:ins': s += `{++${inline(n)}++}`; break;
      case 'w:del': s += `{--${inline(n)}--}`; break;
      case 'w:drawing': case 'w:pict': {
        const text = all(n, 'w:p').map(inline).join(' / ');
        const alt = all(n, 'wp:docPr')[0]?.getAttribute('descr') || '';
        s += text ? `[text box: ${text}]` : `[image: ${alt}]`;
        break;
      }
      case 'mc:AlternateContent': s += kids(n, 'mc:Choice').map(inline).join(''); break;
      case 'w:commentReference': s += `[comment ${n.getAttribute('w:id')}]`; break;
      case 'w:footnoteReference': s += `[footnote ${n.getAttribute('w:id')}]`; break;
      case 'w:endnoteReference': s += `[endnote ${n.getAttribute('w:id')}]`; break;
      case 'w:pPr': case 'w:rPr': case 'w:instrText': break;
      default: s += inline(n);
    }
  }
  return s;
}

function paragraph(p, styles) {
  const pPr = kids(p, 'w:pPr')[0];
  const id = pPr && kids(pPr, 'w:pStyle')[0]?.getAttribute('w:val');
  const style = (id && (styles[id] || id)) || '';
  const text = inline(p);
  const level = /^heading (\d)/i.exec(style);
  if (level) return `${'#'.repeat(+level[1])} ${text}`;
  if (/^title$/i.test(style)) return `# ${text}`;
  if (pPr && kids(pPr, 'w:numPr')[0]) return `- ${text}`;
  return text;
}

function blocks(node, styles) {
  const out = [];
  for (const n of kids(node)) {
    if (n.nodeName === 'w:p') out.push(paragraph(n, styles));
    else if (n.nodeName === 'w:tbl') out.push(table(n, styles));
    else if (['w:sdt', 'w:sdtContent', 'w:ins', 'w:customXml'].includes(n.nodeName)) out.push(...blocks(n, styles));
  }
  return out.filter((t) => t.trim());
}

function table(tbl, styles) {
  const rows = kids(tbl, 'w:tr').map((tr) =>
    `| ${kids(tr, 'w:tc').map((tc) => blocks(tc, styles).join('<br>').replace(/\n/g, ' ')).join(' | ')} |`);
  if (rows.length) rows.splice(1, 0, `|${'---|'.repeat(rows[0].split(' | ').length)}`);
  return rows.join('\n');
}

run(async () => {
  const { pos: [file] } = args();
  if (!file) throw new Error('usage: node read.js <file>');
  const zip = await openZip(file);
  const load = async (n) => zip.file(n) && parseXml(await zip.file(n).async('string'), n);

  const styles = {};
  const sx = await load('word/styles.xml');
  if (sx) for (const s of all(sx, 'w:style')) styles[s.getAttribute('w:styleId')] = kids(s, 'w:name')[0]?.getAttribute('w:val');

  for (const name of textParts(zip)) {
    const root = (await load(name)).documentElement;
    const notes = kids(root).filter((n) => /^w:(foot|end)note$/.test(n.nodeName) && !n.getAttribute('w:type'));
    const text = name === 'word/document.xml' ? blocks(kids(root, 'w:body')[0], styles)
      : notes.length || /notes\.xml$/.test(name) ? notes.map((n) => `[${n.getAttribute('w:id')}] ${blocks(n, styles).join(' ')}`)
        : blocks(root, styles);
    if (text.length) console.log(`<!-- ${name} -->\n${text.join('\n\n')}\n`);
  }
  const comments = await load('word/comments.xml');
  if (comments) {
    const list = all(comments, 'w:comment').map((c) =>
      `[comment ${c.getAttribute('w:id')}] ${c.getAttribute('w:author')}: ${blocks(c, styles).join(' ')}`);
    if (list.length) console.log(`<!-- word/comments.xml -->\n${list.join('\n')}\n`);
  }
});
