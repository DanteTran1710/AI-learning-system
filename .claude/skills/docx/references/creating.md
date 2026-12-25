# Creating a document

`create.js` runs a definition file: a function that receives the [`docx`](https://docx.js.org) library and returns a `Document`.

## Starting point

Adapt this example. It covers the parts most documents need: styles, page setup, header, footer, lists, and a table.

```js
module.exports = (docx) => {
  const { Document, Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell, WidthType,
    ShadingType, AlignmentType, LevelFormat, Header, Footer, PageNumber } = docx;

  const p = (text, options = {}) => new Paragraph({ children: [new TextRun(text)], ...options });
  const heading = (text, level = 1) => p(text, { heading: HeadingLevel[`HEADING_${level}`] });
  const bullet = (text) => p(text, { numbering: { reference: 'bullets', level: 0 } });

  const table = (widths, rows) => new Table({
    width: { size: widths.reduce((a, b) => a + b), type: WidthType.DXA },
    columnWidths: widths,
    rows: rows.map((cells, r) => new TableRow({
      tableHeader: r === 0,
      cantSplit: true,
      children: cells.map((text, c) => new TableCell({
        width: { size: widths[c], type: WidthType.DXA },
        margins: { top: 80, bottom: 80, left: 120, right: 120 },
        shading: r === 0 ? { type: ShadingType.CLEAR, fill: 'E7ECF3' } : undefined,
        children: [new Paragraph({ children: [new TextRun({ text, bold: r === 0 })] })],
      })),
    })),
  });

  return new Document({
    title: 'Project report',
    styles: {
      default: {
        document: { run: { font: 'Calibri', size: 22 }, paragraph: { spacing: { after: 120, line: 276 } } },
        title: { run: { size: 48, bold: true, color: '1F3864' }, paragraph: { spacing: { after: 240 } } },
        heading1: { run: { size: 32, bold: true, color: '1F3864' }, paragraph: { spacing: { before: 320, after: 120 }, keepNext: true } },
        heading2: { run: { size: 26, bold: true, color: '1F3864' }, paragraph: { spacing: { before: 240, after: 80 }, keepNext: true } },
      },
    },
    numbering: {
      config: [{
        reference: 'bullets',
        levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 720, hanging: 360 } } } }],
      }],
    },
    sections: [{
      properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } },
      headers: { default: new Header({ children: [p('Project report', { alignment: AlignmentType.RIGHT })] }) },
      footers: { default: new Footer({ children: [new Paragraph({
        alignment: AlignmentType.CENTER,
        children: [new TextRun({ children: ['Page ', PageNumber.CURRENT, ' of ', PageNumber.TOTAL_PAGES] })],
      })] }) },
      children: [
        p('Project report', { heading: HeadingLevel.TITLE }),
        heading('Summary'),
        p('One paragraph with the main result.'),
        bullet('First finding'),
        heading('Costs', 2),
        table([6026, 3000], [['Item', 'Cost'], ['Design', '$500']]),
      ],
    }],
  });
};
```

## Units and page sizes

- Widths, margins, and spacing are in DXA: 1440 = 1 inch, 567 = 1 cm. Font sizes are in half-points: 22 = 11 pt.
- A4 is 11906 × 16838. US Letter is 12240 × 15840. Choose by the reader's country.
- Column widths must add up to the page width minus the side margins: 9026 for A4 with 1-inch margins.

## Rules that prevent broken output

- Use heading styles, not large bold text. The table of contents and navigation depend on them.
- Use `numbering` for lists. For a numbered list that restarts at 1, add another config entry with a new `reference`.
- Give table widths in DXA, both in `columnWidths` and on each cell. Percentages display differently between programs.
- Use `ShadingType.CLEAR` for cell colors; `SOLID` can turn the cell black.
- Do not put `\n` in a `TextRun`; use another `Paragraph`, or `new TextRun({ text, break: 1 })`.
- A `PageBreak` goes inside a `Paragraph`. To start a section on a new page, `pageBreakBefore: true` on the heading is simpler.
- For landscape, give the portrait width and height, and add `orientation: docx.PageOrientation.LANDSCAPE`. The library swaps them.

## Images, contents, and other elements

```js
const fs = require('fs');

new Paragraph({ children: [new docx.ImageRun({
  type: 'png', // required
  data: fs.readFileSync('C:/path/logo.png'),
  transformation: { width: 200, height: 80 }, // pixels; keep the original proportions
  altText: { name: 'logo', title: 'Logo', description: 'Company logo' },
})] });

new docx.TableOfContents('Contents', { hyperlink: true, headingStyleRange: '1-3' }); // render with -UpdateFields

new docx.ExternalHyperlink({ link: 'https://example.com', children: [new TextRun({ text: 'Example', style: 'Hyperlink' })] });
```

## Making a template

Build it as a normal document with `{{lowercase_name}}` placeholders, and save it with a `.dotx` extension. Put one row of placeholders in each table that should grow, so `fill.js` can repeat it with `rows`.
