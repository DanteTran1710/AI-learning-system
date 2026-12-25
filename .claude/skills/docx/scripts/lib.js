// Shared helpers for the docx skill scripts.
const fs = require('fs');
const path = require('path');

let JSZip, xmldom;
try {
  JSZip = require('jszip');
  xmldom = require('@xmldom/xmldom');
} catch {
  console.error(`Dependencies missing. Run "npm install" in ${__dirname}`);
  process.exit(1);
}

const MAIN = 'application/vnd.openxmlformats-officedocument.wordprocessingml.';

function parseXml(text, name) {
  const fail = (level, msg) => {
    if (level !== 'warning') throw new Error(`${name}: ${msg}`);
  };
  return new xmldom.DOMParser({ onError: fail }).parseFromString(text.replace(/^\uFEFF/, ''), 'text/xml');
}

const toXml = (doc) => new xmldom.XMLSerializer().serializeToString(doc);

async function openZip(file) {
  const data = fs.readFileSync(file);
  if (data.subarray(0, 2).toString() !== 'PK') {
    throw new Error(`${file} is not a .docx/.dotx package (legacy .doc or password-protected files must be re-saved from Word first)`);
  }
  return JSZip.loadAsync(data);
}

// Existing files are kept unless --force is given, so a source document is never lost by accident.
function writeOutput(out, data, force) {
  if (fs.existsSync(out) && !force) {
    throw new Error(`${out} already exists. Choose another name, or pass --force to replace it.`);
  }
  fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
  fs.writeFileSync(out, data);
}

async function saveZip(zip, out, force) {
  // Word refuses a file whose extension and main content type disagree (.dotx saved as .docx).
  const types = await zip.file('[Content_Types].xml').async('string');
  const kind = /\.dotx$/i.test(out) ? 'template' : 'document';
  zip.file('[Content_Types].xml', types.replace(`${MAIN}template.main+xml`, `${MAIN}${kind}.main+xml`)
    .replace(`${MAIN}document.main+xml`, `${MAIN}${kind}.main+xml`));
  const buf = await zip.generateAsync({ type: 'nodebuffer', compression: 'DEFLATE' });
  writeOutput(out, buf, force);
}

// Parts that hold visible text: body, headers, footers, notes.
const textParts = (zip) => Object.keys(zip.files)
  .filter((n) => /^word\/(document|header\d*|footer\d*|footnotes|endnotes)\.xml$/.test(n))
  .sort((a, b) => (b === 'word/document.xml') - (a === 'word/document.xml') || a.localeCompare(b));

const all = (node, tag) => Array.from(node.getElementsByTagName(tag));
const kids = (node, tag) => Array.from(node.childNodes).filter((n) => n.nodeType === 1 && (!tag || n.nodeName === tag));

function closest(node, tag) {
  for (let n = node.parentNode; n; n = n.parentNode) if (n.nodeName === tag) return n;
  return null;
}

// Splits "--flag" arguments from positional ones.
function args(argv = process.argv.slice(2)) {
  return { pos: argv.filter((a) => !a.startsWith('--')), flags: new Set(argv.filter((a) => a.startsWith('--'))) };
}

function run(main) {
  main().catch((e) => { console.error(`Error: ${e.message}`); process.exitCode = 1; });
}

module.exports = { parseXml, toXml, openZip, saveZip, writeOutput, textParts, all, kids, closest, args, run };
