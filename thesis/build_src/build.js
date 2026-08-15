const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, AlignmentType, Footer, PageNumber,
  NumberFormat, LevelFormat, HeadingLevel, PageBreak, convertInchesToTwip,
} = require("docx");

const S = require("./style");
const front = require("./front");
const back = require("./back");
const { FONT } = S;

/* Chapters must be built BEFORE the lists, so the figure/table registries
   are populated by the time listOf() is called. */
const body = [
  ...require("./ch1")(),
  ...require("./ch2")(),
  ...require("./ch3")(),
  ...require("./ch4")(),
  ...require("./ch5")(),
];

const pageFooter = (fmt) => new Footer({
  children: [new Paragraph({
    alignment: AlignmentType.CENTER,
    children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 22 })],
  })],
});

const A4 = { width: 11906, height: 16838 };
const MARGIN = {
  top: convertInchesToTwip(1), bottom: convertInchesToTwip(1),
  left: convertInchesToTwip(1.15), right: convertInchesToTwip(1.0),
};

const listPage = (title, entries, kind) => [
  S.frontHeading(title),
  ...S.listOf(entries, kind),
  new Paragraph({ children: [new PageBreak()] }),
];

const doc = new Document({
  creator: "[Author Name]",
  title: front.TITLE,
  description: "Graduation thesis — AdaptiveScan",
  features: { updateFields: true },
  styles: {
    default: {
      document: { run: { font: FONT, size: 24 } },
      heading1: { run: { font: FONT, size: 32, bold: true, color: "000000" },
                  paragraph: { spacing: { before: 240, after: 160 } } },
      heading2: { run: { font: FONT, size: 26, bold: true, color: "000000" },
                  paragraph: { spacing: { before: 280, after: 140 } } },
      heading3: { run: { font: FONT, size: 24, bold: true, italics: true, color: "000000" },
                  paragraph: { spacing: { before: 240, after: 120 } } },
    },
  },
  numbering: {
    config: [
      {
        reference: "bullets",
        levels: [
          { level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
            style: { paragraph: { indent: { left: 720, hanging: 360 } } } },
          { level: 1, format: LevelFormat.BULLET, text: "◦", alignment: AlignmentType.LEFT,
            style: { paragraph: { indent: { left: 1440, hanging: 360 } } } },
        ],
      },
      {
        reference: "numbers",
        levels: [
          { level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
            style: { paragraph: { indent: { left: 720, hanging: 360 } } } },
        ],
      },
    ],
  },
  sections: [
    /* 1 — title + committee, no page numbers */
    {
      properties: { page: { size: A4, margin: MARGIN } },
      children: [...front.titlePage(), ...front.committeePage()],
    },
    /* 2 — front matter, lower-case roman numerals */
    {
      properties: {
        page: {
          size: A4, margin: MARGIN,
          pageNumbers: { start: 1, formatType: NumberFormat.UPPER_ROMAN },
        },
      },
      footers: { default: pageFooter() },
      children: [
        ...front.abstract(),
        ...front.acknowledgments(),
        ...front.contents(),
        ...listPage("List of Figures", S.figures, "Fig."),
        ...listPage("List of Tables", S.tables, "Table"),
        ...front.abbreviations(),
      ],
    },
    /* 3 — body, arabic numerals restarting at 1 */
    {
      properties: {
        page: {
          size: A4, margin: MARGIN,
          pageNumbers: { start: 1, formatType: NumberFormat.DECIMAL },
        },
      },
      footers: { default: pageFooter() },
      children: [
        ...body,
        ...back.references(),
        ...back.publications(),
        ...back.arabicAbstract(),
        ...back.arabicTitlePage(),
      ],
    },
  ],
});

const OUT = process.argv[2] || path.join(__dirname, "AdaptiveScan_Thesis.docx");
Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync(OUT, buf);
  console.log(`wrote ${OUT}  (${(buf.length / 1024 / 1024).toFixed(2)} MB)`);
  console.log(`figures registered: ${S.figures.length}`);
  console.log(`tables  registered: ${S.tables.length}`);
});
