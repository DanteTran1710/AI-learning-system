# Editing the XML

Use this for changes that `fill.js` cannot make.

```bash
node .claude/skills/docx/scripts/package.js unpack <input> <temp>/unpacked
# edit the files under <temp>/unpacked/word/
node .claude/skills/docx/scripts/package.js pack <temp>/unpacked documents/<name>.docx
```

The body is `word/document.xml`. Headers, footers, comments, and styles are separate files beside it. Unpacking puts each paragraph, run, and table row on its own line, so the Edit tool can work on them.

Change as little as possible: copy a nearby element of the same kind and change its text. The copy keeps the document's own styles.

## Basic structure

```xml
<w:p>
  <w:pPr><w:pStyle w:val="Heading1"/></w:pPr>
  <w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">Text </w:t></w:r>
</w:p>
```

- `w:pPr` comes first in a paragraph, and `w:rPr` first in a run.
- Style names are the `w:styleId` values in `word/styles.xml`. They can differ from the names shown in Word, especially in other languages.
- Text with a space at either end needs `xml:space="preserve"`.
- Write `&`, `<`, and `>` as `&amp;`, `&lt;`, and `&gt;`.
- Every table cell must end with a `w:p`, even an empty one.
- Keep the last `w:sectPr` as the final element of `w:body`.

## Tracked changes

Replace whole runs, and copy the original `w:rPr` into both parts. Give each change a unique `w:id`.

```xml
<w:del w:id="901" w:author="Claude" w:date="2026-01-31T09:00:00Z">
  <w:r><w:delText xml:space="preserve">30 days</w:delText></w:r>
</w:del>
<w:ins w:id="902" w:author="Claude" w:date="2026-01-31T09:00:00Z">
  <w:r><w:t xml:space="preserve">45 days</w:t></w:r>
</w:ins>
```

- To delete a whole paragraph, also mark its end: `<w:pPr><w:rPr><w:del w:id="903" w:author="Claude" w:date="..."/></w:rPr></w:pPr>`.
- To accept a change by hand, remove the `w:del` element with its content, and replace `w:ins` with its content. To reject it, do the opposite and rename `w:delText` to `w:t`.
- To reject only part of someone else's insertion, put your `w:del` inside their `w:ins`. Do not alter their text.

## Images

To replace an image, overwrite the file in `word/media/` with one of the same format. If the proportions differ, change `cx` and `cy` in both `wp:extent` and `a:ext` (914400 = 1 inch).

To add an image:

1. Copy the file to `word/media/`.
2. Add a `Relationship` with a new `Id` to `word/_rels/document.xml.rels`: `Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/photo.png"`.
3. Add `<Default Extension="png" ContentType="image/png"/>` to `[Content_Types].xml` if that extension is missing.
4. Copy an existing `w:drawing`, and set `r:embed` to the new `Id` and `wp:docPr` to a new `id`.

## Comments

If `word/comments.xml` exists, add the comment there with a new `w:id`:

```xml
<w:comment w:id="5" w:author="Claude" w:date="2026-01-31T09:00:00Z" w:initials="C">
  <w:p><w:r><w:t>Please confirm this date.</w:t></w:r></w:p>
</w:comment>
```

Then mark the text in `document.xml`. The markers go beside runs, never inside one:

```xml
<w:commentRangeStart w:id="5"/>
<w:r><w:t>1 March</w:t></w:r>
<w:commentRangeEnd w:id="5"/>
<w:r><w:commentReference w:id="5"/></w:r>
```

If the file does not exist, create it with a `w:comments` root that declares `xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"`, and also add:

- in `word/_rels/document.xml.rels`: a relationship of type `http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments` with target `comments.xml`
- in `[Content_Types].xml`: `<Override PartName="/word/comments.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml"/>`
