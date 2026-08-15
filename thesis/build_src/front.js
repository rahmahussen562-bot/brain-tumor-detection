const S = require("./style");
const {
  Paragraph, TextRun, AlignmentType, PageBreak, TableOfContents,
  Table, TableRow, TableCell, WidthType, ShadingType, VerticalAlign, HeadingLevel,
} = require("docx");
const { FONT, frontHeading, p, spacer, table } = S;

const TITLE =
  "AdaptiveScan: A Decoupled Parallel Multi-Pathway Architecture for Resilient " +
  "Brain-Tumour MRI Classification, Weakly-Supervised Localisation and " +
  "Human-in-the-Loop Clinical Reporting";

const c = (text, opts = {}) => new Paragraph({
  alignment: AlignmentType.CENTER,
  spacing: { after: opts.after ?? 120 },
  children: [new TextRun({
    text, font: FONT, size: opts.size ?? 24,
    bold: opts.bold, italics: opts.italics,
  })],
});

/* ------------------------------------------------------------- title page */
function titlePage() {
  return [
    spacer(200),
    c("[University Name]", { size: 28 }),
    c("[Faculty / College Name]", { size: 28, after: 200 }),
    c("[Department of Computer Science]", { size: 26, after: 900 }),
    c(TITLE, { size: 32, bold: true, after: 900 }),
    c("By", { size: 24, after: 160 }),
    c("[Author Name]", { size: 28, bold: true, after: 60 }),
    c("[Department / Affiliation]", { size: 22, italics: true, after: 700 }),
    c("Under the supervision of", { size: 26, bold: true, after: 200 }),
    c("[Supervisor Name]", { size: 26, bold: true, after: 60 }),
    c("[Supervisor Affiliation]", { size: 22, italics: true, after: 200 }),
    c("[Co-Supervisor Name]", { size: 26, bold: true, after: 60 }),
    c("[Co-Supervisor Affiliation]", { size: 22, italics: true, after: 800 }),
    c("A thesis submitted in partial fulfilment of the requirements for the degree of",
      { size: 22, bold: true, after: 160 }),
    c("[Degree Title]", { size: 24, bold: true, after: 700 }),
    c("[City]  [Date]", { size: 24, bold: true }),
    new Paragraph({ children: [new PageBreak()] }),
  ];
}

/* ------------------------------------------------- committee approval page */
function committeePage() {
  const cell = (t, { bold = false, shade = null, span = 1, w } = {}) => new TableCell({
    width: { size: w, type: WidthType.DXA },
    columnSpan: span > 1 ? span : undefined,
    verticalAlign: VerticalAlign.CENTER,
    shading: shade ? { type: ShadingType.CLEAR, fill: shade, color: "auto" } : undefined,
    margins: { top: 90, bottom: 90, left: 100, right: 100 },
    children: [new Paragraph({
      alignment: AlignmentType.CENTER,
      children: [new TextRun({ text: t, font: FONT, size: 22, bold })],
    })],
  });
  const W = [2900, 3900, 2560];
  const blank = "";
  const rows = [
    new TableRow({
      children: [cell("Rank and Degree", { bold: true, shade: "D9E2F3", w: W[0] }),
                 cell("Name", { bold: true, shade: "D9E2F3", w: W[1] }),
                 cell("Signature", { bold: true, shade: "D9E2F3", w: W[2] })],
    }),
    new TableRow({ children: [cell("Discussion Committee", { bold: true, shade: "F2F2F2", span: 3, w: W[0] + W[1] + W[2] })] }),
    new TableRow({ children: [cell("[Rank / Degree]", { w: W[0] }), cell("[Committee Member 1]", { w: W[1] }), cell(blank, { w: W[2] })] }),
    new TableRow({ children: [cell("[Rank / Degree]", { w: W[0] }), cell("[Committee Member 2]", { w: W[1] }), cell(blank, { w: W[2] })] }),
    new TableRow({ children: [cell("[Rank / Degree]", { w: W[0] }), cell("[Committee Member 3]", { w: W[1] }), cell(blank, { w: W[2] })] }),
    new TableRow({ children: [cell("Reviewer", { bold: true, shade: "F2F2F2", span: 3, w: W[0] + W[1] + W[2] })] }),
    new TableRow({ children: [cell("[Rank / Degree]", { w: W[0] }), cell("[Reviewer Name]", { w: W[1] }), cell(blank, { w: W[2] })] }),
    new TableRow({ children: [cell("Head of Postgraduate Studies", { bold: true, shade: "F2F2F2", span: 3, w: W[0] + W[1] + W[2] })] }),
    new TableRow({ children: [cell("[Rank / Degree]", { w: W[0] }), cell("[Name]", { w: W[1] }), cell(blank, { w: W[2] })] }),
  ];

  return [
    spacer(200),
    c("[University Name]", { size: 28 }),
    c("[Department of Computer Science]", { size: 26, after: 500 }),
    c(TITLE, { size: 28, bold: true, after: 400 }),
    c("By", { size: 24, after: 120 }),
    c("[Author Name]", { size: 26, bold: true, after: 400 }),
    c("Under the supervision of", { size: 24, bold: true, after: 120 }),
    c("[Supervisor Name]", { size: 24, bold: true, after: 60 }),
    c("[Co-Supervisor Name]", { size: 24, bold: true, after: 300 }),
    c("A thesis submitted in partial fulfilment of the requirements for the degree of",
      { size: 21, bold: true, after: 100 }),
    c("[Degree Title]", { size: 23, bold: true, after: 200 }),
    c("Date of Discussion:  [Date]", { size: 23, bold: true, after: 320 }),
    new Paragraph({
      spacing: { after: 160 },
      children: [new TextRun({ text: "Statement of committee approval", font: FONT, size: 24, bold: true, italics: true })],
    }),
    new Table({ columnWidths: W, width: { size: 9360, type: WidthType.DXA }, rows }),
    spacer(300),
    c("[City]  [Date]", { size: 23, bold: true }),
    new Paragraph({ children: [new PageBreak()] }),
  ];
}

/* ------------------------------------------------------------------ abstract */
function abstract() {
  return [
    frontHeading("Abstract"),
    p("Automated brain-tumour MRI systems commonly couple lesion classification and localisation within a single dependent forward path, so that an attention drift in the classifier propagates into the localisation stage and corrupts every downstream artefact — the mask, the morphometric measurements and the generated report. We term this failure an *attention cascade*, and it is clinically consequential because it produces a set of mutually consistent panels that are all wrong, leaving the reader no internal disagreement to notice. A second, quieter problem affects the public four-class benchmarks used throughout this literature: they carry label noise that inflates reported accuracy and misattributes the residual error to model capacity."),
    p("This thesis presents AdaptiveScan, a decoupled parallel multi-pathway architecture in which classification and localisation run as independent, simultaneously initiated checkpoints over the same MRI slice and are combined only at the output by a structured payload builder. The classification pathway is a dual-backbone late-fusion network (EfficientNet-B2 and Xception) with adaptive decision-level probability fusion. Training is preceded by a non-destructive audit that scores every glioma training image with a held classifier: 6.93% of the glioma training folder is flagged as suspect, of which exactly one image meets the strict 0.90-confidence threshold for automated quarantine, applied to the training split only. The localisation pathway is a four-tier segmentation engine — a clinician-verified perceptual-hash cache, an Attention U-Net, a MedSAM delineation prompted by a context-bounded Compact-Blob box, and an intensity fallback — that never consumes the classifier’s attention map."),
    p("On a seeded, stratified, image-level held-out split of 800 images, the production model attains 94.88% accuracy with macro precision 0.951, macro recall 0.949, macro F1 0.948 and macro ROC-AUC 0.988; five-fold cross-validation gives 92.75% ± 0.61% with macro AUC 0.992. A full confusion-matrix and per-class ROC analysis shows that the tumour-free and pituitary classes are classified with perfect recall, meningioma reaches 0.965, and glioma is the binding constraint at 0.830 recall with the highest precision of any class. Dual-backbone fusion did not improve on the single cleaned backbone, a negative result reported in full. Segmentation is deployed as a standalone service behind a clinician brush canvas; a nearest-neighbour alignment step reconciles the canvas and MRI-matrix resolutions to give pixel-faithful overlap metrics, and a patient-keyed registry archives every evaluation and quantifies *learning velocity*, the rate at which the system aligns to clinician corrections. Throughout, localisation is characterised as a weak, not clinically validated signal, and classification is reported on an explicitly image-level split, so that the system’s honest capabilities and its clearly stated limitations are what the reader receives."),
    spacer(200),
    new Paragraph({
      alignment: AlignmentType.JUSTIFIED,
      spacing: { before: 200 },
      children: [
        new TextRun({ text: "Keywords: ", font: FONT, size: 24, bold: true }),
        new TextRun({
          text: "brain-tumour MRI, EfficientNet, late fusion, decision fusion, label-noise audit, " +
                "weakly-supervised localisation, MedSAM, explainable AI, human-in-the-loop, " +
                "active learning, clinical decision support.",
          font: FONT, size: 24,
        }),
      ],
    }),
    new Paragraph({ children: [new PageBreak()] }),
  ];
}

/* ----------------------------------------------------------- acknowledgments */
function acknowledgments() {
  return [
    frontHeading("Acknowledgments"),
    p("I would like to express my sincere gratitude to my supervisor, [Supervisor Name], and my co-supervisor, [Co-Supervisor Name], for their guidance, for holding this work to the proper level of rigour, and for their thoughtful comments and recommendations throughout its development."),
    p("I am grateful to the staff of [Department of Computer Science] for their technical and administrative support, and to the members of the examination committee for the time they have given to reviewing this thesis and attending its defence."),
    p("I would also like to acknowledge the maintainers of the public brain-tumour MRI datasets used in this study, and the open-source communities behind TensorFlow, Keras, scikit-learn, FastAPI and Streamlit, without which this work would not have been possible."),
    p("Finally, I thank my family for their patience and unfailing support during the course of this work."),
    spacer(500),
    new Paragraph({
      alignment: AlignmentType.RIGHT,
      children: [new TextRun({ text: "[Author Name]", font: FONT, size: 24, italics: true })],
    }),
    new Paragraph({
      alignment: AlignmentType.RIGHT,
      children: [new TextRun({ text: "[City]  [Date]", font: FONT, size: 24, italics: true })],
    }),
    new Paragraph({ children: [new PageBreak()] }),
  ];
}

/* ---------------------------------------------------------------- contents */
function contents() {
  return [
    frontHeading("Contents", { toc: false }),
    new TableOfContents("Contents", {
      hyperlink: true,
      headingStyleRange: "1-3",
      stylesWithLevels: [],
    }),
    new Paragraph({ children: [new PageBreak()] }),
  ];
}

/* --------------------------------------------------------- abbreviations */
const ABBREVIATIONS = [
  ["aHash", "Average hash (perceptual image hash)"],
  ["API", "Application programming interface"],
  ["AUC", "Area under the receiver operating characteristic curve"],
  ["BN", "Batch normalisation"],
  ["CAM", "Class activation mapping"],
  ["CBAM", "Convolutional block attention module"],
  ["CNN", "Convolutional neural network"],
  ["CV", "Cross-validation"],
  ["Dice", "Dice similarity coefficient"],
  ["FN", "False negative"],
  ["FP", "False positive"],
  ["GAP", "Global average pooling"],
  ["Grad-CAM", "Gradient-weighted class activation mapping"],
  ["HITL", "Human-in-the-loop"],
  ["IoU", "Intersection over union"],
  ["LLM", "Large language model"],
  ["MBConv", "Mobile inverted bottleneck convolution"],
  ["MedSAM", "Medical Segment Anything Model"],
  ["MONAI", "Medical Open Network for Artificial Intelligence"],
  ["MRI", "Magnetic resonance imaging"],
  ["Otsu", "Otsu automatic thresholding method"],
  ["ReLU", "Rectified linear unit"],
  ["RGB", "Red-green-blue (three-channel colour)"],
  ["ROC", "Receiver operating characteristic"],
  ["SAM", "Segment Anything Model"],
  ["SE", "Squeeze-and-excitation"],
  ["TN", "True negative"],
  ["TP", "True positive"],
  ["TTA", "Test-time augmentation"],
  ["ViT", "Vision transformer"],
  ["WHO", "World Health Organization"],
];

function abbreviations() {
  return [
    frontHeading("List of Abbreviations"),
    ...ABBREVIATIONS.map(([k, v]) => new Paragraph({
      spacing: { after: 70, line: 240 },
      tabStops: [{ type: "left", position: 1800 }],
      children: [
        new TextRun({ text: k, font: FONT, size: 22, bold: true }),
        new TextRun({ text: "\t", font: FONT }),
        new TextRun({ text: v, font: FONT, size: 22 }),
      ],
    })),
    new Paragraph({ children: [new PageBreak()] }),
  ];
}

module.exports = { TITLE, titlePage, committeePage, abstract, acknowledgments, contents, abbreviations };
