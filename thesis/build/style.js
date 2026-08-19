/* Shared formatting helpers — mirror the reference thesis conventions:
   figure captions BELOW (bold, centred, "Fig. (C.N)"), table captions ABOVE
   (bold, centred, "Table (C.N)"), chapter-scoped numbering, IEEE citations. */
const fs = require("fs");
const path = require("path");
const {
  Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType,
  AlignmentType, HeadingLevel, ShadingType, BorderStyle, VerticalAlign,
  Bookmark, PageReference, PositionalTab, PositionalTabAlignment,
  PositionalTabLeader,
} = require("docx");

const IMG = path.join(__dirname, "img");
const FONT = "Times New Roman";
const SZ = 24;          // 12 pt (half-points)
const LINE = 360;       // 1.5 line spacing (240 = single)

// ---- registries so the List of Figures / Tables can be built automatically
const figures = [];
const tables = [];

const bm = (s) => s.replace(/[^A-Za-z0-9]/g, "_");

/* ---------------------------------------------------------------- headings */
function chapterTitle(n, title) {
  return [
    new Paragraph({ text: "", spacing: { before: 480 } }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      heading: HeadingLevel.HEADING_1,
      spacing: { after: 120 },
      children: [new TextRun({ text: `Chapter ${n}`, bold: true, font: FONT, size: 32 })],
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 360 },
      children: [new TextRun({ text: title, bold: true, font: FONT, size: 32 })],
    }),
  ];
}

/* front-matter heading (Abstract, Contents, References …) */
function frontHeading(title, { toc = true } = {}) {
  return new Paragraph({
    alignment: AlignmentType.CENTER,
    heading: toc ? HeadingLevel.HEADING_1 : undefined,
    spacing: { before: 240, after: 320 },
    children: [new TextRun({ text: title, bold: true, font: FONT, size: 32 })],
  });
}

function h2(num, text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_2,
    spacing: { before: 320, after: 160 },
    children: [new TextRun({ text: `${num}\t${text}`, bold: true, font: FONT, size: 26 })],
  });
}

function h3(num, text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_3,
    spacing: { before: 260, after: 140 },
    children: [
      new TextRun({ text: `${num}\t${text}`, bold: true, italics: true, font: FONT, size: 24 }),
    ],
  });
}

/* bold run-in sub-heading (matches "First stage" / "Precision" in the template) */
function runIn(text) {
  return new Paragraph({
    spacing: { before: 220, after: 100 },
    children: [new TextRun({ text, bold: true, font: FONT, size: SZ })],
  });
}

/* ------------------------------------------------------------------- body */
// rich(): "*bold*" inline marker only. Underscore is NOT a marker, because the
// body text is full of mathematical subscripts (g_A, p_c, τ_s) that would
// otherwise be swallowed as italic spans.
function rich(text, base = {}) {
  const out = [];
  const re = /(\*[^*\n]+\*)/g;
  let last = 0, m;
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index), font: FONT, size: SZ, ...base }));
    const tok = m[0];
    out.push(new TextRun({ text: tok.slice(1, -1), font: FONT, size: SZ, ...base, bold: true }));
    last = m.index + tok.length;
  }
  if (last < text.length) out.push(new TextRun({ text: text.slice(last), font: FONT, size: SZ, ...base }));
  return out;
}

function p(text, { indent = true, spacing = { after: 160, line: LINE } } = {}) {
  return new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    spacing,
    indent: indent ? { firstLine: 480 } : undefined,
    children: rich(text),
  });
}

function bullet(text, level = 0) {
  return new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    numbering: { reference: "bullets", level },
    spacing: { after: 100, line: LINE },
    children: rich(text),
  });
}

// Each ordered list needs its own numbering *instance*, otherwise the counter
// runs on across chapters (1…5 then 6…12 instead of restarting at 1).
let _listInstance = 0;

function numbered(text, level = 0, instance = 0) {
  return new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    numbering: { reference: "numbers", level, instance },
    spacing: { after: 100, line: LINE },
    children: rich(text),
  });
}

/** orderedList(items) — a self-contained list that restarts at 1. */
function orderedList(items) {
  const inst = ++_listInstance;
  return items.map((t) => numbered(t, 0, inst));
}

/* ---------------------------------------------------------------- equations */
function eq(body, num) {
  return new Paragraph({
    spacing: { before: 160, after: 160 },
    tabStops: [{ type: "center", position: 4320 }, { type: "right", position: 9020 }],
    children: [
      new TextRun({ text: "\t", font: FONT, size: SZ }),
      new TextRun({ text: body, font: "Cambria Math", size: SZ, italics: true }),
      new TextRun({ text: "\t", font: FONT, size: SZ }),
      new TextRun({ text: `(${num})`, font: FONT, size: SZ }),
    ],
  });
}

/* ------------------------------------------------------------------ figures */
function figure(file, num, caption, widthCm = 14.5) {
  const abs = path.join(IMG, file);
  const data = fs.readFileSync(abs);
  // read PNG dimensions from the IHDR chunk to preserve aspect ratio
  const w = data.readUInt32BE(16), h = data.readUInt32BE(20);
  const wPx = Math.round((widthCm / 2.54) * 96);
  const hPx = Math.round((wPx * h) / w);
  const id = bm(`fig_${num}`);
  figures.push({ num, caption, id });
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 240, after: 80 },
      children: [new ImageRun({ type: "png", data, transformation: { width: wPx, height: hPx } })],
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 260 },
      children: [
        new Bookmark({
          id,
          children: [new TextRun({ text: `Fig. (${num}) ${caption}`, bold: true, font: FONT, size: 22 })],
        }),
      ],
    }),
  ];
}

/* ------------------------------------------------------------------- tables */
const TW = 9360; // usable width in DXA for 1" margins on A4

function tcell(text, { bold = false, shade = null, align = AlignmentType.CENTER, width, size = 20, italics = false } = {}) {
  return new TableCell({
    width: { size: width, type: WidthType.DXA },
    verticalAlign: VerticalAlign.CENTER,
    shading: shade ? { type: ShadingType.CLEAR, fill: shade, color: "auto" } : undefined,
    margins: { top: 60, bottom: 60, left: 90, right: 90 },
    children: String(text).split("\n").map((line) => new Paragraph({
      alignment: align,
      spacing: { after: 0, line: 240 },
      children: [new TextRun({ text: line, bold, italics, font: FONT, size })],
    })),
  });
}

/**
 * table(num, caption, headers, rows, widths, opts)
 *  - headers: array of strings (or null to omit the header row)
 *  - rows: array of arrays; a cell may be {t, bold, shade, span, align}
 */
function table(num, caption, headers, rows, widths, opts = {}) {
  const { size = 20, headShade = "D9E2F3", firstColLeft = true } = opts;
  const total = widths.reduce((a, b) => a + b, 0);
  const scaled = widths.map((w) => Math.round((w / total) * TW));
  const id = bm(`tab_${num}`);
  tables.push({ num, caption, id });

  const trs = [];
  if (headers) {
    trs.push(new TableRow({
      tableHeader: true,
      children: headers.map((hd, i) => tcell(hd, { bold: true, shade: headShade, width: scaled[i], size })),
    }));
  }
  for (const r of rows) {
    const cells = [];
    let col = 0;
    for (const c of r) {
      const o = typeof c === "object" && c !== null ? c : { t: c };
      const span = o.span || 1;
      let w = 0;
      for (let k = 0; k < span; k++) w += scaled[col + k] || 0;
      cells.push(new TableCell({
        width: { size: w, type: WidthType.DXA },
        columnSpan: span > 1 ? span : undefined,
        verticalAlign: VerticalAlign.CENTER,
        shading: o.shade ? { type: ShadingType.CLEAR, fill: o.shade, color: "auto" } : undefined,
        margins: { top: 60, bottom: 60, left: 90, right: 90 },
        children: String(o.t).split("\n").map((line) => new Paragraph({
          alignment: o.align || (col === 0 && firstColLeft ? AlignmentType.LEFT : AlignmentType.CENTER),
          spacing: { after: 0, line: 240 },
          children: [new TextRun({ text: line, bold: !!o.bold, italics: !!o.italics, font: FONT, size })],
        })),
      }));
      col += span;
    }
    trs.push(new TableRow({ children: cells }));
  }

  return [
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 260, after: 100 },
      children: [
        new Bookmark({
          id,
          children: [new TextRun({ text: `Table (${num}) ${caption}`, bold: true, font: FONT, size: 22 })],
        }),
      ],
    }),
    new Table({
      columnWidths: scaled,
      width: { size: TW, type: WidthType.DXA },
      rows: trs,
    }),
    new Paragraph({ text: "", spacing: { after: 220 } }),
  ];
}

/* --------------------------------------------- List of Figures / Tables rows */
function listOf(entries, kind) {
  const head = new Paragraph({
    spacing: { after: 160 },
    tabStops: [{ type: "right", position: 9020, leader: "none" }],
    children: [
      new TextRun({ text: `${kind} No.`, bold: true, font: FONT, size: 22 }),
      new TextRun({ text: "\t", font: FONT }),
      new TextRun({ text: "Page No.", bold: true, font: FONT, size: 22 }),
    ],
  });
  const rows = entries.map((e) => new Paragraph({
    spacing: { after: 80, line: 240 },
    tabStops: [{ type: "right", position: 9020, leader: "dot" }],
    children: [
      new TextRun({ text: `${kind === "Fig." ? "Fig." : "Table"} (${e.num}) ${e.caption}`, font: FONT, size: 22 }),
      new TextRun({ text: "\t", font: FONT }),
      new PageReference(e.id),
    ],
  }));
  return [head, ...rows];
}

const spacer = (after = 200) => new Paragraph({ text: "", spacing: { after } });

module.exports = {
  FONT, SZ, LINE, TW, IMG,
  figures, tables,
  chapterTitle, frontHeading, h2, h3, runIn,
  p, bullet, numbered, orderedList, eq, figure, table, listOf, spacer, rich, tcell,
};
