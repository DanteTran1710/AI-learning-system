// Unpacks a Word file for direct XML editing, and packs it again.
// Usage: node package.js unpack <in.docx> <new-dir>
//        node package.js pack <dir> <out.docx> [--force]
const fs = require('fs');
const path = require('path');
const JSZip = require('jszip');
const { openZip, saveZip, args, run } = require('./lib');

run(async () => {
  const { pos: [cmd, from, to], flags } = args();
  if (cmd === 'unpack' && from && to) {
    if (fs.existsSync(to) && fs.readdirSync(to).length) throw new Error(`${to} is not empty`);
    const root = path.resolve(to);
    for (const f of Object.values((await openZip(from)).files)) {
      if (f.dir) continue;
      const dest = path.resolve(root, f.name);
      if (!dest.startsWith(root + path.sep)) throw new Error(`unsafe path in archive: ${f.name}`);
      fs.mkdirSync(path.dirname(dest), { recursive: true });
      let data = await f.async('nodebuffer');
      if (/^word\/[^/]+\.xml$/.test(f.name)) {
        // One paragraph, run or row per line. Word ignores whitespace here, and text never contains tags.
        data = data.toString('utf8').replace(/>(?=<w:(p|r|tbl|tr|sectPr)[ >])/g, '>\n');
      }
      fs.writeFileSync(dest, data);
    }
    console.log(`Unpacked to ${to}`);
  } else if (cmd === 'pack' && from && to) {
    const zip = new JSZip();
    zip.file('[Content_Types].xml', fs.readFileSync(path.join(from, '[Content_Types].xml')));
    for (const e of fs.readdirSync(from, { recursive: true, withFileTypes: true })) {
      if (!e.isFile()) continue;
      const full = path.join(e.parentPath, e.name);
      zip.file(path.relative(from, full).split(path.sep).join('/'), fs.readFileSync(full), { createFolders: false });
    }
    await saveZip(zip, to, flags.has('--force'));
    console.log(`Packed ${to}`);
  } else throw new Error('usage: node package.js unpack <in> <new-dir> | pack <dir> <out> [--force]');
});
