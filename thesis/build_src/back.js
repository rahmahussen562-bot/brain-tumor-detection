const S = require("./style");
const { Paragraph, TextRun, AlignmentType, PageBreak } = require("docx");
const { FONT, frontHeading, p, spacer } = S;
const REFS = require("./refs");

const AR = "Arial";

/* Arabic paragraph (RTL) */
const ar = (text, opts = {}) => new Paragraph({
  bidirectional: true,
  alignment: opts.align || AlignmentType.JUSTIFIED,
  spacing: { after: opts.after ?? 160, line: 360 },
  children: [new TextRun({
    text, font: AR, size: opts.size ?? 24, rightToLeft: true,
    bold: opts.bold, italics: opts.italics,
  })],
});

/* ------------------------------------------------------------- references */
function references() {
  return [
    frontHeading("References"),
    ...REFS.map((r, i) => new Paragraph({
      alignment: AlignmentType.JUSTIFIED,
      spacing: { after: 120, line: 260 },
      indent: { left: 620, hanging: 620 },
      children: [
        new TextRun({ text: `[${i + 1}]\t`, font: FONT, size: 22 }),
        new TextRun({ text: r, font: FONT, size: 22 }),
      ],
    })),
    new Paragraph({ children: [new PageBreak()] }),
  ];
}

/* ------------------------------------------------------------ publications */
function publications() {
  const items = [
    "[Author Name], [Co-author], and [Supervisor Name], “AdaptiveScan: A decoupled parallel multi-pathway architecture for resilient brain-tumour MRI classification, weakly-supervised localisation and human-in-the-loop clinical reporting,” [Conference / Journal Name], [Year]. (under review)",
  ];
  return [
    frontHeading("Publications"),
    ...items.map((r, i) => new Paragraph({
      alignment: AlignmentType.JUSTIFIED,
      spacing: { after: 140, line: 260 },
      indent: { left: 620, hanging: 620 },
      children: [
        new TextRun({ text: `[${i + 1}]\t`, font: FONT, size: 22 }),
        new TextRun({ text: r, font: FONT, size: 22 }),
      ],
    })),
    spacer(240),
    new Paragraph({
      alignment: AlignmentType.JUSTIFIED,
      spacing: { after: 120 },
      children: [new TextRun({
        text: "Note: complete this list with the publication record associated with the thesis before final binding.",
        font: FONT, size: 20, italics: true,
      })],
    }),
    new Paragraph({ children: [new PageBreak()] }),
  ];
}

/* --------------------------------------------------------- Arabic abstract */
function arabicAbstract() {
  return [
    new Paragraph({
      bidirectional: true,
      alignment: AlignmentType.CENTER,
      spacing: { before: 240, after: 320 },
      children: [new TextRun({ text: "ملخص الرسالة", font: AR, size: 32, bold: true, rightToLeft: true })],
    }),
    ar("تعتمد الأنظمة الآلية لتحليل صور الرنين المغناطيسي لأورام المخ في معظمها على ربط مرحلتي التصنيف وتحديد موقع الورم في مسار واحد متسلسل، بحيث تُستخدم خريطة تنشيط الفئات الناتجة عن المُصنِّف كنقطة انطلاق لمرحلة التجزئة. ويترتب على هذا الربط أن أي انحراف في انتباه المُصنِّف — وهو أمر متكرر في البيانات غير المتجانسة، وخاصة في المقاطع السهمية التي تظهر فيها أنسجة الرقبة وقاعدة الجمجمة عالية الإشراق — لا يبقى محصورًا في مكانه، بل ينتقل إلى قناع التجزئة، ثم إلى القياسات الهندسية، ثم إلى التقرير النهائي. ونطلق على هذا النمط من الفشل اسم “تتابع الانتباه”، وهو خطير سريريًا لأنه ينتج مجموعة من المخرجات المتوافقة ظاهريًا والخاطئة جميعها."),
    ar("تقدم هذه الرسالة نظام AdaptiveScan، وهو معمارية متوازية متعددة المسارات ومفصولة الارتباط، يعمل فيها مسار التصنيف ومسار تحديد الموقع بشكل مستقل تمامًا على المقطع نفسه، ولا يتم دمج مخرجاتهما إلا في نهاية المعالجة داخل مُنشئ سجل موحد. ويتكون مسار التصنيف من شبكة دمج متأخر ثنائية العمود الفقري تجمع بين EfficientNet-B2 وXception مع دمج احتمالي تكيفي على مستوى القرار. ويسبق التدريبَ تدقيقٌ غير إتلافي للضوضاء في التسميات، حيث تبيّن أن 6.93% من صور الورم الدبقي في مجموعة التدريب مشتبه بها، واستوفت صورة واحدة فقط عتبة الثقة الصارمة البالغة 0.90 للعزل الآلي، وقد طُبِّق العزل على مجموعة التدريب دون غيرها."),
    ar("أما مسار تحديد الموقع فيتكون من محرك تجزئة رباعي المستويات — ذاكرة مؤقتة معتمدة من الطبيب مبنية على البصمة الإدراكية، وشبكة Attention U-Net، ونموذج MedSAM مُوجَّهًا بصندوق محدد السياق، ومستوى احتياطي قائم على شدة الإضاءة — ولا يستهلك أي من هذه المستويات خريطة انتباه المُصنِّف."),
    ar("وباستخدام تقسيم اختباري ثابت البذرة وطبقي على مستوى الصور يضم 800 صورة، حقق النموذج المعتمد دقة قدرها 94.88% بمتوسط كلي للضبط 0.951 والاستدعاء 0.949 ومقياس F1 يبلغ 0.948 ومساحة تحت المنحنى 0.988، كما بلغ التحقق المتقاطع الخماسي 92.75% ± 0.61%. ويوضح تحليل مصفوفة الالتباس ومنحنيات ROC لكل فئة أن فئتي “لا يوجد ورم” والورم النخامي صُنِّفتا باستدعاء كامل، وبلغ الورم السحائي 0.965، بينما مثّل الورم الدبقي القيد الحاكم باستدعاء 0.830 مع أعلى قيمة ضبط بين الفئات جميعها."),
    ar("ويُنشر مسار التجزئة كخدمة مستقلة خلف لوحة رسم تفاعلية يستخدمها الطبيب لتصحيح القناع، مع خطوة محاذاة بأقرب جار تضمن دقة مقاييس التطابق على مستوى البكسل، ويحتفظ سجل سريري مفهرس بالمريض بكل عملية تقييم ويقيس “سرعة التعلم” أي معدل توافق النظام مع تصحيحات الطبيب. وتلتزم الرسالة في جميع أجزائها بوصف تحديد الموقع بأنه إشارة ضعيفة غير مُتحقَّق منها سريريًا، وبعرض نتائج التصنيف على أساس تقسيم على مستوى الصور وليس على مستوى المرضى، بما يضمن أن ما يصل إلى القارئ هو القدرات الحقيقية للنظام وحدوده المعلنة بوضوح."),
    new Paragraph({ children: [new PageBreak()] }),
  ];
}

/* ------------------------------------------------------- Arabic title page */
function arabicTitlePage() {
  const cc = (t, opts = {}) => new Paragraph({
    bidirectional: true,
    alignment: AlignmentType.CENTER,
    spacing: { after: opts.after ?? 140 },
    children: [new TextRun({
      text: t, font: AR, size: opts.size ?? 26,
      bold: opts.bold, italics: opts.italics, rightToLeft: true,
    })],
  });
  return [
    spacer(400),
    cc("[اسم الجامعة]", { size: 30, bold: true }),
    cc("[اسم الكلية]", { size: 28, bold: true }),
    cc("[قسم علوم الحاسب]", { size: 26, after: 900 }),
    cc("نظام متوازٍ متعدد المسارات ومفصول الارتباط لتصنيف أورام المخ في صور الرنين المغناطيسي وتحديد مواقعها وإعداد التقارير السريرية بمشاركة الطبيب",
      { size: 30, bold: true, after: 800 }),
    cc("رسالة مقدمة من", { size: 24, after: 160 }),
    cc("[اسم الباحث]", { size: 28, bold: true, after: 700 }),
    cc("للحصول على درجة", { size: 24, after: 120 }),
    cc("[اسم الدرجة العلمية]", { size: 28, bold: true, after: 700 }),
    cc("تحت إشراف", { size: 24, bold: true, after: 160 }),
    cc("[اسم المشرف]", { size: 26, bold: true, after: 60 }),
    cc("[جهة العمل]", { size: 22, after: 200 }),
    cc("[اسم المشرف المشارك]", { size: 26, bold: true, after: 60 }),
    cc("[جهة العمل]", { size: 22, after: 800 }),
    cc("[المدينة]  [التاريخ]", { size: 26, bold: true }),
  ];
}

module.exports = { references, publications, arabicAbstract, arabicTitlePage };
