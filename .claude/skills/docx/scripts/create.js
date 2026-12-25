// Builds a .docx from a definition file: module.exports = (docx) => new docx.Document({...})
// Usage: node create.js <definition.js> <out.docx> [--force]
const path = require('path');
const { writeOutput, args, run } = require('./lib');

run(async () => {
  const { pos: [def, out], flags } = args();
  if (!def || !out) throw new Error('usage: node create.js <definition.js> <out.docx> [--force]');
  const docx = require('docx');
  const doc = await require(path.resolve(def))(docx);
  writeOutput(out, await docx.Packer.toBuffer(doc), flags.has('--force'));
  console.log(`Created ${out}`);
});
