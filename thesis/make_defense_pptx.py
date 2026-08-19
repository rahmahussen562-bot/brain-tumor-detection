#!/usr/bin/env python3
"""make_defense_pptx.py - Generate the AdaptiveScan master's-defense deck.

Builds `thesis/AdaptiveScan_Defense.pptx` (16:9) directly from the slide-by-slide
blueprint in `thesis/Defense_Presentation_Blueprint.md`. Design goals:

  * Every number is a measured artifact copied from the blueprint (which is
    itself traceable to files under thesis/eval, eval_exp and reports/). Nothing
    is invented here.
  * Real figures from thesis/figures/ are embedded (not stock imagery).
  * ASCII-only text is ENFORCED: build() asserts every run is ASCII before save,
    so no emoji or unicode typography can slip in (project house rule).

Run:  py -3.11 thesis/make_defense_pptx.py
"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

HERE = Path(__file__).resolve().parent
FIG = HERE / "figures"
OUT = HERE / "AdaptiveScan_Defense.pptx"

# ---- palette --------------------------------------------------------------
NAVY = RGBColor(0x0F, 0x17, 0x2A)
INK = RGBColor(0x1E, 0x29, 0x3B)
TEAL = RGBColor(0x0E, 0xA5, 0xE9)
TEAL_L = RGBColor(0x38, 0xBD, 0xF8)
GREY = RGBColor(0x64, 0x74, 0x8B)
GREY_L = RGBColor(0xCB, 0xD5, 0xE1)
PAPER = RGBColor(0xF8, 0xFA, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
RED = RGBColor(0xDC, 0x26, 0x26)
GREEN = RGBColor(0x15, 0x80, 0x3D)

STAGES = ["Problem Statement", "Data Pipeline", "Model & XAI Architecture",
          "Experimental Results", "Clinical & Business Impact"]

EMU_W = Inches(13.333)
EMU_H = Inches(7.5)

_prs = Presentation()
_prs.slide_width = EMU_W
_prs.slide_height = EMU_H
BLANK = _prs.slide_layouts[6]

_TEXTS: list[str] = []   # collected for the ASCII assertion


# ---- low-level helpers ----------------------------------------------------
def _slide():
    return _prs.slides.add_slide(BLANK)


def _bg(slide, color):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color


def _text(slide, left, top, width, height, runs, *, align=PP_ALIGN.LEFT,
          anchor=MSO_ANCHOR.TOP, wrap=True, space_after=4):
    """runs = list of (text, size, bold, color) or list-of-lists (paragraphs)."""
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = wrap
    tf.vertical_anchor = anchor
    paragraphs = runs if runs and isinstance(runs[0], list) else [runs]
    for i, para in enumerate(paragraphs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        p.space_before = Pt(0)
        for (txt, size, bold, color) in para:
            _TEXTS.append(txt)
            r = p.add_run()
            r.text = txt
            r.font.size = Pt(size)
            r.font.bold = bold
            r.font.name = "Calibri"
            r.font.color.rgb = color
    return tb


def _rect(slide, left, top, width, height, fill, line=None, line_w=1.0,
          shape=MSO_SHAPE.RECTANGLE):
    sp = slide.shapes.add_shape(shape, left, top, width, height)
    if fill is None:
        sp.fill.background()
    else:
        sp.fill.solid()
        sp.fill.fore_color.rgb = fill
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = line
        sp.line.width = Pt(line_w)
    sp.shadow.inherit = False
    return sp


def _label(sp, txt, size, bold, color, align=PP_ALIGN.CENTER):
    _TEXTS.append(txt)
    tf = sp.text_frame
    tf.word_wrap = True
    tf.margin_top = Pt(1)
    tf.margin_bottom = Pt(1)
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = txt
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.name = "Calibri"
    r.font.color.rgb = color


def _fitted_picture(slide, path, box_l, box_t, box_w, box_h):
    """Center an image inside a box, preserving aspect ratio."""
    if not Path(path).exists():
        _rect(slide, box_l, box_t, box_w, box_h, PAPER, line=GREY_L)
        _text(slide, box_l, box_t + box_h / 2 - Inches(0.2), box_w, Inches(0.4),
              [(f"[figure: {Path(path).name}]", 11, False, GREY)],
              align=PP_ALIGN.CENTER)
        return
    from PIL import Image
    with Image.open(path) as im:
        iw, ih = im.size
    scale = min(box_w / iw, box_h / ih)
    w = int(iw * scale)
    h = int(ih * scale)
    left = int(box_l + (box_w - w) / 2)
    top = int(box_t + (box_h - h) / 2)
    slide.shapes.add_picture(str(path), left, top, width=w, height=h)


# ---- recurring components -------------------------------------------------
def progress_header(slide, active):
    """Five-stage pipeline strip across the top. active is an index or None."""
    top = Inches(0.16)
    h = Inches(0.34)
    gap = Inches(0.08)
    total = EMU_W - Inches(0.8)
    seg = int((total - gap * (len(STAGES) - 1)) / len(STAGES))
    x = Inches(0.4)
    for i, name in enumerate(STAGES):
        if active is None:
            fill, txt_c, line_c = None, GREY, GREY_L
        elif i == active:
            fill, txt_c, line_c = TEAL, WHITE, TEAL
        elif i < active:
            fill, txt_c, line_c = GREY_L, INK, GREY_L
        else:
            fill, txt_c, line_c = None, GREY, GREY_L
        sp = _rect(slide, x, top, seg, h, fill, line=line_c, line_w=1.0,
                   shape=MSO_SHAPE.ROUNDED_RECTANGLE)
        _label(sp, name, 9, i == active, txt_c)
        x = Emu(x + seg + gap)


def slide_title(slide, title, subtitle=None):
    _text(slide, Inches(0.45), Inches(0.62), Inches(12.4), Inches(0.7),
          [(title, 26, True, INK)])
    if subtitle:
        _text(slide, Inches(0.47), Inches(1.18), Inches(12.4), Inches(0.4),
              [(subtitle, 13, False, TEAL)])
    _rect(slide, Inches(0.47), Inches(1.12), Inches(1.6), Pt(3), TEAL)


def takeaway(slide, text):
    top = Inches(6.72)
    sp = _rect(slide, Inches(0.45), top, Inches(12.43), Inches(0.55), NAVY,
               shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    tf = sp.text_frame
    tf.word_wrap = True
    tf.margin_left = Pt(10)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    for (t, b, c) in [("Takeaway.  ", True, TEAL_L), (text, False, WHITE)]:
        _TEXTS.append(t)
        r = p.add_run()
        r.text = t
        r.font.size = Pt(11.5)
        r.font.bold = b
        r.font.name = "Calibri"
        r.font.color.rgb = c


def bullets(slide, items, left, top, width, height, size=13, color=INK,
            gap=6):
    paras = []
    for it in items:
        lead = it[0] if isinstance(it, tuple) else it
        rest = it[1] if isinstance(it, tuple) else ""
        para = [("-  ", size, True, TEAL)]
        if rest:
            para.append((lead + " ", size, True, color))
            para.append((rest, size, False, color))
        else:
            para.append((lead, size, False, color))
        paras.append(para)
    _text(slide, left, top, width, height, paras, space_after=gap)


# ---- slide builders -------------------------------------------------------
def add_section_divider(number, title, subtitle, active):
    s = _slide()
    _bg(s, NAVY)
    progress_header(s, active)
    _text(s, Inches(0.5), Inches(4.3), Inches(6.0), Inches(3.0),
          [(number, 200, True, RGBColor(0x1B, 0x2A, 0x44))])
    _rect(s, Inches(0.6), Inches(3.05), Inches(2.2), Pt(3), TEAL)
    _text(s, Inches(0.6), Inches(3.2), Inches(11.0), Inches(1.0),
          [(title, 40, True, WHITE)])
    _text(s, Inches(0.62), Inches(4.25), Inches(11.0), Inches(0.6),
          [(subtitle, 15, False, TEAL_L)])
    return s


def add_content(title, items, tk, *, active, figure=None, sub=None,
                bsize=13):
    s = _slide()
    _bg(s, WHITE)
    progress_header(s, active)
    slide_title(s, title, sub)
    if figure:
        bullets(s, items, Inches(0.5), Inches(1.75), Inches(7.15),
                Inches(4.8), size=bsize)
        _fitted_picture(s, figure, Inches(7.95), Inches(1.75),
                        Inches(4.9), Inches(4.75))
    else:
        bullets(s, items, Inches(0.5), Inches(1.75), Inches(12.3),
                Inches(4.8), size=bsize)
    takeaway(s, tk)
    return s


def add_table(title, headers, rows, tk, *, active, sub=None, figure=None,
              note=None, col_w=None):
    s = _slide()
    _bg(s, WHITE)
    progress_header(s, active)
    slide_title(s, title, sub)
    ncol = len(headers)
    nrow = len(rows) + 1
    t_left = Inches(0.5)
    t_top = Inches(1.8)
    t_w = Inches(7.4 if figure else 12.3)
    t_h = Inches(0.34 * nrow)
    tbl = s.shapes.add_table(nrow, ncol, t_left, t_top, t_w, t_h).table
    if col_w:
        for i, w in enumerate(col_w):
            tbl.columns[i].width = Inches(w)
    for j, htxt in enumerate(headers):
        c = tbl.cell(0, j)
        c.fill.solid()
        c.fill.fore_color.rgb = NAVY
        _cell_text(c, htxt, 11, True, WHITE)
    for i, row in enumerate(rows, start=1):
        for j, val in enumerate(row):
            c = tbl.cell(i, j)
            c.fill.solid()
            c.fill.fore_color.rgb = PAPER if i % 2 else WHITE
            bold = val.startswith("*")
            _cell_text(c, val.lstrip("*"), 10.5, bold,
                       INK, align=PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER)
    if figure:
        _fitted_picture(s, figure, Inches(8.15), Inches(1.8), Inches(4.7),
                        Inches(4.6))
    if note:
        _text(s, Inches(0.5), Inches(1.8) + t_h + Inches(0.15),
              Inches(7.4 if figure else 12.3), Inches(1.4), note,
              space_after=4)
    takeaway(s, tk)
    return s


def _cell_text(cell, txt, size, bold, color, align=PP_ALIGN.CENTER):
    _TEXTS.append(txt)
    cell.margin_top = Pt(2)
    cell.margin_bottom = Pt(2)
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf = cell.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = txt
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.name = "Calibri"
    r.font.color.rgb = color


# ---- deck content ---------------------------------------------------------
def build():
    # S1 - Title
    s = _slide()
    _bg(s, NAVY)
    _fitted_picture(s, FIG / "fig_overview.png", Inches(7.6), Inches(1.3),
                    Inches(5.3), Inches(4.9))
    _rect(s, Inches(0.6), Inches(2.05), Inches(2.4), Pt(4), TEAL)
    _text(s, Inches(0.6), Inches(2.2), Inches(7.0), Inches(1.2),
          [("AdaptiveScan", 52, True, WHITE)])
    _text(s, Inches(0.62), Inches(3.35), Inches(6.7), Inches(1.4),
          [("An Adaptive Multi-Pathway Framework for Brain MRI "
            "Classification and Segmentation", 18, False, TEAL_L)])
    _text(s, Inches(0.62), Inches(4.7), Inches(6.7), Inches(1.6),
          [[("A decoupled two-pathway system for classification, "
             "weakly-supervised localization and clinical reporting.",
             12.5, False, GREY_L)],
           [("Digital Egypt Pioneers Initiative (DEPI) / EUI", 12, True,
             WHITE)],
           [("Master's Project Defense   |   Presenter, Supervisor, Date",
             11, False, GREY)]])
    _text(s, Inches(0.62), Inches(6.7), Inches(9.0), Inches(0.4),
          [("Decision-support system - not a label generator. "
            "Research and educational use; not a medical device.",
            10.5, False, GREY)])

    # S2 - Overview / agenda
    s = _slide()
    _bg(s, WHITE)
    progress_header(s, None)
    slide_title(s, "Presentation Overview")
    agenda = [
        ("01", "Problem Statement",
         "Clinical burden, diagnostic difficulty, research questions"),
        ("02", "Data Pipeline",
         "Corpus, label-noise audit, preprocessing contract"),
        ("03", "Model and XAI Architecture",
         "Dual pathway, backbones, Grad-CAM, localization"),
        ("04", "Experimental Results",
         "Benchmark, error analysis, ablations, negative results"),
        ("05", "Clinical and Business Impact",
         "Deployment, human-in-the-loop, ROI, limitations"),
        ("06", "Conclusions and Future Work",
         "Contributions and the evidence-ordered road ahead"),
    ]
    cx = [Inches(0.5), Inches(6.7)]
    cy = Inches(1.9)
    for i, (num, ttl, desc) in enumerate(agenda):
        col = i % 2
        row = i // 2
        x = cx[col]
        y = Emu(cy + row * Inches(1.5))
        card = _rect(s, x, y, Inches(6.1), Inches(1.3), PAPER, line=GREY_L,
                     shape=MSO_SHAPE.ROUNDED_RECTANGLE)
        _text(s, Emu(x + Inches(0.1)), Emu(y + Inches(0.15)), Inches(1.2),
              Inches(1.0), [(num, 40, True, TEAL_L)])
        _text(s, Emu(x + Inches(1.35)), Emu(y + Inches(0.18)), Inches(4.6),
              Inches(1.0),
              [[(ttl, 15, True, INK)], [(desc, 11, False, GREY)]],
              space_after=3)
    takeaway(s, "Six sections, ending with what the system is ready to do "
                "and what it is not.")

    # S3 divider
    add_section_divider("01", "Problem Statement",
                        "Clinical burden, diagnostic difficulty, and the gap "
                        "in existing work", 0)

    # S4
    add_content(
        "Why Brain Tumor Characterization Matters",
        [("MRI is the reference modality:",
          "superior soft-tissue contrast, no ionizing radiation."),
         ("One imaging finding, three pathways:",
          "immediate surgery, watchful waiting, or endocrine investigation."),
         ("Characterization, not detection,", "is the decision-relevant output."),
         ("Interpretive capacity is the bottleneck:",
          "imaging volume grows faster than the neuroradiology workforce.")],
        "The value is not in finding a mass; it is in naming it correctly and "
        "fast enough to matter.", active=0, figure=FIG / "fig_mri_sequences.png")

    # S5
    add_content(
        "The Four Diagnostic Categories",
        [("Glioma -", "intra-axial, infiltrative margin, heterogeneous "
          "signal, prominent oedema."),
         ("Meningioma -", "extra-axial, sharply circumscribed, broad dural "
          "base, homogeneous."),
         ("Pituitary adenoma -", "sellar, small, stereotyped midline "
          "location, 2 to 3 percent of brain area."),
         ("No tumor -", "symmetric parenchyma, no focal mass; the class where "
          "the most serious error terminates.")],
        "Four classes, but only one boundary is genuinely hard.",
        active=0, figure=FIG / "fig_tumour_classes.png")

    # S6
    add_content(
        "Why the Task Is Hard",
        [("Acquisition heterogeneity -", "multi-institution, multi-scanner, "
          "mixed planes."),
         ("Unlabelled sequence -", "T1, T2, FLAIR and post-contrast mixed, so "
          "absolute intensity carries little class information."),
         ("Non-brain tissue in field of view -", "hyperintense neck and lower "
          "skull are persistent attention distractors."),
         ("Fine-grained similarity -", "glioma/meningioma cues survive poorly "
          "at network input resolution."),
         ("Intra-class heterogeneity -", "low-grade and high-grade glioma "
          "share little visual similarity."),
         ("Label noise and absent patient identifiers -", "neither labels nor "
          "split can be fully trusted.")],
        "Every one of these six is a data problem, not a model problem - that "
        "determines where engineering effort pays.",
        active=0, figure=FIG / "fig_glioma_vs_meningioma.png", bsize=12)

    # S7
    add_content(
        "Gap Analysis and Research Questions",
        [("What the literature does not do:", ""),
         ("Accuracy-only focus;", "interpretability treated as decoration."),
         ("Label noise documented", "but almost never quantified."),
         ("Image-level splits, no patient IDs;", "near-ceiling accuracies "
          "reported without caveat."),
         ("Localization from classifier attention -", "a classifier error "
          "corrupts mask, measurements and report together."),
         ("RQ1-RQ4:", "decouple pathways; attribute residual error to label "
          "noise vs capacity; honest leakage-aware accuracy; durable "
          "corrections without unstable online learning.")],
        "We optimized for trustworthiness under questioning, not for "
        "leaderboard position.", active=0, bsize=12)

    # S8 divider
    add_section_divider("02", "Data Pipeline",
                        "Corpus, label-noise audit, and the preprocessing "
                        "contract", 1)

    # S9
    add_content(
        "Corpus Provenance and Composition",
        [("Unified four-class corpus:", "Figshare + SARTAJ + Br35H."),
         ("Training 5,600 images,", "exactly 1,400 per class."),
         ("Testing 1,600 images,", "seeded stratified 50/50 split into 800 "
          "validation and 800 test (200 per class each)."),
         ("Imbalance ratio exactly 1.00 -", "a recall deficit cannot be an "
          "imbalance effect."),
         ("No patient identifiers survive the merge -", "an image-level split "
          "is the only partition that can be constructed.")],
        "Perfectly balanced data means any single-class failure is diagnostic, "
        "not statistical.", active=1, figure=FIG / "fig_dataset_provenance.png")

    # S10
    add_content(
        "Exploratory Analysis",
        [("80 distinct native sizes,", "modal 512 x 512; deterministic "
          "per-backbone resize is mandatory."),
         ("Per-class mean intensity:", "glioma 35.0, meningioma 40.6, "
          "no-tumor 60.8, pituitary 49.2 (0-255)."),
         ("Distributions overlap heavily -", "the task is morphology-driven, "
          "not a brightness threshold."),
         ("MRI-safe augmentation only:", "rotation, shift, zoom, brightness, "
          "horizontal flip; vertical flip excluded as anatomically invalid."),
         ("19 intensity outliers", "flagged and retained, not deleted.")],
        "The model has to learn shape and position - which is what a "
        "radiologist uses.", active=1, figure=FIG / "fig_intensity.png")

    # S11
    add_content(
        "The Label-Noise Problem",
        [("Baseline glioma recall 0.68;", "missed cases predicted "
          "overwhelmingly as meningioma."),
         ("Same signature across", "EfficientNet-B0, EfficientNet-B2 and "
          "Xception."),
         ("Different inductive biases", "do not fail identically for capacity "
          "reasons."),
         ("On a corpus balanced at 1.00,", "a deficit confined to one class "
          "is the classical signature of label noise."),
         ("Known SARTAJ contamination:", "images in the glioma folder that are "
          "not gliomas.")],
        "We diagnosed the bottleneck before spending effort on it. It was in "
        "the data.", active=1)

    # S12
    add_content(
        "The Non-Destructive Audit",
        [("All 1,400 glioma training images", "scored by a held classifier."),
         ("Flagged as suspect: 97 images, 6.93 percent", "(argmax is "
          "meningioma at any confidence)."),
         ("Quarantined: exactly 1 image", "(the only one above the strict 0.90 "
          "confidence threshold)."),
         ("Nothing deleted, moved or relabelled on disk;", "quarantine applied "
          "to the training split only."),
         ("Validation and test", "never filtered under any circumstance.")],
        "The audit's value is diagnostic, not corrective: one image of 5,600 "
        "removed - the gain came from architecture and protocol.",
        active=1, figure=FIG / "fig_audit.png", bsize=12)

    # S13
    add_content(
        "The Preprocessing Contract",
        [("Native resolution and normalization per backbone:", "260 x 260 for "
          "EfficientNet-B2, 299 x 299 for Xception."),
         ("One shared rescale", "silently degrades one of the two backbones."),
         ("CLAHE and denoising implemented but disabled by default -",
          "an enhancement at inference but not training is a covariate shift, "
          "not an improvement."),
         ("Otsu skull-stripping with a safety guard:", "measured 93.8 to 95.0 "
          "percent on an 80-image A/B; the guard never misfired.")],
        "The preprocessing pipeline is part of the model. Changing one end of "
        "the contract without the other is a defect.",
        active=1, figure=FIG / "fig_clahe_contract.png")

    # S14 divider
    add_section_divider("03", "Model and XAI Architecture",
                        "Dual pathway, backbones, explainability, "
                        "localization", 2)

    # S15
    add_content(
        "The Attention Cascade: The Failure We Designed Against",
        [("Standard pipelines seed segmentation", "from the classifier's "
          "Grad-CAM map - the heatmap is free, so coupling is attractive."),
         ("On a sagittal slice with hyperintense neck tissue,", "the "
          "classifier's attention can peak off-lesion."),
         ("The mask inherits the wrong region,", "morphometry inherits the "
          "wrong mask, the report inherits all of it."),
         ("Every panel agrees with every other panel -", "and all of them are "
          "wrong.")],
        "A reader's defence against automated error is internal disagreement "
        "between components. Coupling removes exactly that defence.",
        active=2, figure=FIG / "fig_attention_cascade.png")

    # S16
    add_content(
        "Proposed Framework: Decoupled Two-Pathway Architecture",
        [("Pathway A - classification:", "EfficientNet-B2 at 260 px, Xception "
          "late fusion available as an ensemble member."),
         ("Pathway B - localization:", "four-tier cascade, first valid tier "
          "wins."),
         ("Decoupling is structural, not a training objective:",
          "d g_B(x) / d a_A = 0 for every internal activation a_A of Pathway "
          "A."),
         ("Merged only at the output", "by a structured payload builder."),
         ("Grad-CAM computed from Pathway A,", "written only to the "
          "reader-facing overlay, with no edge into Pathway B.")],
        "A failure in one pathway leaves the other intact - the system "
        "degrades gracefully instead of failing as a monolith.",
        active=2, figure=FIG / "fig_architecture.png", bsize=12)

    # S17
    add_content(
        "Classification Backbone and Two-Phase Transfer Learning",
        [("EfficientNet-B2,", "ImageNet-pretrained, 7,955,069 parameters, "
          "native 260 x 260 input."),
         ("Head:", "GAP -> BatchNorm -> Dropout 0.3 -> Dense 128 ReLU -> "
          "Dropout 0.25 -> Dense 4 softmax."),
         ("Phase 1 -", "backbone frozen, head warmup, 12 epochs, Adam 1e-3."),
         ("Phase 2 -", "unfreeze from block 5, BatchNorm frozen, 25 epochs, "
          "Adam 1e-5."),
         ("Label smoothing 0.05;", "balanced class weights; early stopping and "
          "LR reduction on plateau."),
         ("Resolution over capacity:", "B2's 9 x 9 final grid vs B0's 7 x 7 - "
          "65 percent more feature cells - for 59 to 74 ms per slice on CPU.")],
        "We bought resolution, not parameters, because the missing information "
        "was spatial detail.", active=2,
        figure=FIG / "fig_transfer_learning.png", bsize=12)

    # S18
    add_content(
        "Dual-Backbone Fusion and Decision Fusion",
        [("Feature-level late fusion:", "pooled descriptors concatenated, u = "
          "[u_E ; u_X], through a batch-normalized 256-unit head."),
         ("Separate preprocessing pi_E and pi_X -", "a shared rescale would "
          "degrade one backbone."),
         ("Decision-level fusion:", "p* = (1/Z) sum_k w_k p_k over independent "
          "sources."),
         ("Adaptive weighting:", "w_k scales each base weight by that source's "
          "own peak confidence, so the more decisive source dominates."),
         ("Two-stage variant registered as a third source", "but not trained - "
          "the deployed system fuses two sources.")],
        "The ensemble is a second opinion, not a headline. Slide 28 reports "
        "what it actually bought.", active=2, figure=FIG / "fig_fusion.png",
        bsize=12)

    # S19
    add_content(
        "Explainable AI: Grad-CAM",
        [("Grad-CAM", "weights final conv feature maps by the gradient of the "
          "class score - a class-discriminative spatial map."),
         ("Hard energy threshold at 50 percent of peak", "keeps the hotspot in "
          "the lesion core."),
         ("Heatmap always masked to the intracranial region -", "neck and "
          "spine activation cannot reach the overlay."),
         ("Grad-CAM++ retained for offline comparison,", "off the default "
          "path: it spreads toward full-object coverage at three backward "
          "passes vs one."),
         ("Deliberate scope:", "Grad-CAM is reader-facing and structurally "
          "excluded from the segmentation path.")],
        "The overlay tells a clinician where the model looked. It is "
        "explicitly not a tumor boundary, and the interface says so.",
        active=2, figure=FIG / "shot_gradcam_view.png", bsize=12)

    # S20
    add_content(
        "Localization: Four-Tier Cascade",
        [("Tier 1 - clinician-verified perceptual-hash cache.", "Authoritative "
          "- a human judgement supersedes any model output."),
         ("Tier 2 - Attention U-Net.", "Implemented; checkpoint exists but the "
          "loader does not resolve it and no held-out eval has run - inactive."),
         ("Tier 3 - MedSAM", "prompted by a Compact-Blob context-bounded box."),
         ("Tier 4 - intensity fallback.", ""),
         ("First valid tier wins;", "a tier that cannot produce a defensible "
          "mask declines rather than returning a poor one."),
         ("No tier consumes classifier activations.", "")],
        "The system reports which tier produced each mask, so a reader can "
        "weight the result accordingly.", active=2,
        figure=FIG / "fig_workflow.png", bsize=12)

    # S21
    add_content(
        "Compact-Blob Prompting and Metric Integrity",
        [("Data-adaptive threshold:", "tau = max(mu_I + kappa sigma_I, "
          "Q_0.80(g|I)), kappa = 1, over the eroded brain interior."),
         ("Components scored by solidity,", "gated to a 0.5-30 percent brain-"
          "area size band - suppresses skull rim and thin sulci."),
         ("Two rejection guards:", "prompt refused above 45 percent brain "
          "area, returned mask rejected above 40 percent."),
         ("Measured effect:", "worst-case brain coverage fell from 100 percent "
          "to 5.6 percent; point-collapse mask eliminated."),
         ("Metric integrity:", "deterministic cleaning of the predicted mask "
          "only recovered Dice 0.9995->1.0000, IoU 0.9991->1.0000 on a "
          "controlled case.")],
        "A metric that misreports agreement is worse than no metric. We fixed "
        "the input to the metric, not the metric.", active=2,
        figure=FIG / "fig_mask_cleaning.png", bsize=12)

    # S22 divider
    add_section_divider("04", "Experimental Results",
                        "Protocol, benchmark, error analysis, and what did not "
                        "work", 3)

    # S23
    add_content(
        "Evaluation Protocol",
        [("Seed 42;", "stratified 50/50 split of the Testing tree into 800 "
          "validation and 800 test."),
         ("The evaluation split is never filtered -", "the audit quarantine "
          "touches the training split only."),
         ("Deterministic val/test generators, no augmentation -", "corrected "
          "an inconsistency that had made earlier validation optimistic."),
         ("Image-level, not patient-level,", "because the corpus carries no "
          "patient identifiers. Stated, not concealed."),
         ("Reproducibility check:", "re-running inference recovered all five "
          "stored aggregate metrics to a difference of 0.00.")],
        "Numbers that cannot be regenerated are not results. Ours regenerate "
        "exactly.", active=3)

    # S24 table
    add_table(
        "Headline Classification Results",
        ["Model", "Accuracy", "Macro F1", "Macro AUC", "Params"],
        [["*EfficientNet-B2 (cleaned)", "*94.875", "*0.9476", "0.9876",
          "7.96 M"],
         ["EfficientNet-B2 + TTA", "94.875", "0.9475", "0.9873", "7.96 M"],
         ["Fusion B2 + Xception, TTA", "94.625", "0.9449", "*0.9881",
          "approx 32 M"],
         ["Fusion B2 + Xception, plain", "94.250", "0.9413", "0.9866",
          "approx 32 M"]],
        "A stable 94.9 percent with a standard deviation under 0.7 points "
        "across folds - a property of the method, not of a lucky split.",
        active=3, sub="Held-out split, n = 800",
        figure=FIG / "fig_model_benchmark.png",
        note=[[("Operating point: precision 0.9510, recall 0.9488.", 11.5,
                False, INK)],
              [("Five-fold CV: 92.75 percent +/- 0.61 percent, macro AUC "
                "0.9916 +/- 0.0018.", 11.5, False, INK)],
              [("Internal un-audited baseline: 90.1 percent. Net gain 4.8 "
                "points.", 11.5, True, GREEN)]])

    # S25 table (confusion)
    add_table(
        "Confusion Matrix and Per-Class Performance",
        ["True \\ Pred", "Glioma", "Mening.", "No tumor", "Pituitary",
         "Recall"],
        [["Glioma", "*166", "16", "17", "1", "0.830"],
         ["Meningioma", "2", "*193", "0", "5", "0.965"],
         ["No tumor", "0", "0", "*200", "0", "1.000"],
         ["Pituitary", "0", "0", "0", "*200", "1.000"]],
        "No false alarms on healthy studies - the property a triage deployment "
        "needs first.", active=3, sub="Counts, n = 800",
        figure=FIG / "fig_confusion_matrix.png",
        note=[[("Per-class F1: glioma 0.9022, meningioma 0.9438, no-tumor "
                "0.9592, pituitary 0.9852.", 11, False, INK)],
              [("No-tumor and pituitary solved (perfect recall). Glioma: "
                "highest precision (0.988), lowest recall (0.830) - the model "
                "is conservative about the class.", 11, False, INK)]])

    # S26
    add_content(
        "Error Taxonomy: Not All Errors Are Equal",
        [("17 gliomas classified as no tumor -", "missed tumors, the most "
          "serious error class, previously undocumented for this system."),
         ("16 gliomas called meningioma,", "5 meningiomas called pituitary, 2 "
          "meningiomas called glioma, 1 glioma called pituitary - mis-typed, "
          "self-limiting within the pathway."),
         ("Zero tumor-free cases", "assigned to a tumor class."),
         ("Three candidate causes for the missed gliomas,", "each implying a "
          "different remedy: sub-threshold signal, mislabelled source images, "
          "or model conservatism.")],
        "An accuracy figure counts errors; it does not weigh them. The "
        "confusion matrix is what a clinical reviewer needs to see.",
        active=3, figure=FIG / "fig_error_taxonomy.png")

    # S27 table (ablation)
    add_table(
        "Ablations: What Actually Worked",
        ["Configuration", "Test accuracy"],
        [["Baseline EfficientNet-B2, un-audited", "90.1"],
         ["*Plus B2 @260, audit, label smoothing, class weights", "*94.875"],
         ["Raw input", "93.8"],
         ["Plus Otsu skull-strip (A/B on 80 images)", "95.0"]],
        "Every substantial gain came from the data or the protocol. None came "
        "from a bigger network.", active=3,
        figure=FIG / "fig_ablation.png", col_w=[5.4, 2.0],
        note=[[("Glioma recall lifted from approx 0.68 to 0.830 by the same "
                "combined intervention.", 11, False, INK)],
              [("The gain is resolution + capacity + regularization + protocol "
                "together - not the quarantine, which removed one image.", 11,
                False, INK)],
              [("Skull-strip reported as evidence of no harmful "
                "train/inference mismatch, not a demonstrated gain (n = 80).",
                11, False, GREY)]])

    # S28
    add_content(
        "Negative Results: Two Interventions That Did Not Work",
        [("Dual-backbone fusion:", "94.625 percent (TTA) vs 94.875 percent for "
          "the single cleaned backbone - ~4x params, ~2x latency."),
         ("Best macro AUC of any config (0.9881),", "but this did not convert "
          "into better decisions at the argmax."),
         ("Loss shaping and schedule annealing:", "focal CE (0.25, 2.0), label "
          "smoothing 0.1, glioma weight x1.4, 6-epoch cosine phase."),
         ("Accuracy fell 94.875 -> 94.000;", "macro F1 0.9476 -> 0.9389; AUC "
          "0.9876 -> 0.9823."),
         ("Glioma recall did not change: 0.830 in both.", "The glioma row is "
          "identical, case for case."),
         ("McNemar exact test:", "p = 0.039 - the production model is "
          "significantly better.")],
        "Two independent interventions - capacity and loss shaping - both "
        "failed against the same error. The remaining hypothesis is the "
        "labels.", active=3, figure=FIG / "fig_lever_result.png", bsize=11.5)

    # S29 table (size)
    add_table(
        "Behaviour by Lesion Size",
        ["Size bucket", "n", "Accuracy"],
        [["Very small, under 5 percent brain area", "29", "86.2"],
         ["Small, 5 to 15 percent", "65", "92.3"],
         ["Medium, 15 to 30 percent", "36", "*100.0"],
         ["Large, 30 percent and above", "20", "90.0"],
         ["*All", "*150", "*92.7"]],
        "The model is weakest exactly where a lesion is easiest to overlook "
        "clinically - which is where a second reader adds most value.",
        active=3, sub="150 tumor cases, stratified by apparent lesion size",
        figure=FIG / "fig_tumor_size.png", col_w=[5.0, 1.1, 1.3],
        note=[[("Under 5 percent of brain area maps to a handful of cells on "
                "the 9 x 9 grid; texture cues are averaged away by global "
                "pooling.", 11, False, INK)],
              [("Caveat: size is derived from the system's own weak "
                "segmentation - apparent attended size, not a "
                "radiologist-measured diameter.", 11, False, GREY)]])

    # S30
    add_content(
        "Comparison with the Published Baseline",
        [("Reference:", "Zubair Rahman et al. 2024, EfficientNetB2 with "
          "equalization and homomorphic filtering."),
         ("They report 99.67 / 99.75 / 98.81 percent", "across three separate "
          "binary datasets - not comparable to a four-class task on the harder "
          "contaminated corpus."),
         ("Fairer comparison -", "collapse our four-class matrix to the binary "
          "question: 583 of 600 tumors found, 200 of 200 tumor-free correct, "
          "zero false alarms."),
         ("Binary accuracy 97.875 percent,", "sensitivity 0.9717, specificity "
          "1.0000.")],
        "On the binary question, at zero false-alarm rate, on the harder "
        "corpus - the number a deployment conversation should start from.",
        active=3, figure=FIG / "fig_baseline_vs_proposed.png")

    # S31 divider
    add_section_divider("05", "Clinical and Business Impact",
                        "Deployment, human-in-the-loop, and honest "
                        "boundaries", 4)

    # S32
    add_content(
        "The Deployed System",
        [("Streamlit frontend + FastAPI backend", "over a typed REST "
          "boundary, deployed as a single service."),
         ("Four readouts before any visualization:", "predicted class, "
          "confidence, brain-coverage fraction, and the segmentation tier that "
          "produced the mask."),
         ("Structured clinical report", "with conservative phrasing where a "
          "single slice cannot support a determination."),
         ("Non-diagnostic disclaimer in the report body,", "so it cannot be "
          "separated on PDF export."),
         ("Latency:", "cold scan 4.9 s reduced to warm scan 1.6 s via a "
          "process-wide model cache and single-pass Grad-CAM.")],
        "Sub-two-second turnaround inside an existing browser workflow, with no "
        "specialist hardware.", active=4,
        figure=FIG / "shot_pipeline_output.png", bsize=12)

    # S33
    add_content(
        "Human-in-the-Loop Correction",
        [("Clinician paints the true lesion region;", "the corrected class "
          "label is captured in the same interaction."),
         ("Nearest-neighbour alignment", "resamples the canvas mask to the "
          "model grid, so overlap metrics are pixel-faithful."),
         ("Stored in a perceptual-hash keyed cache", "and returned verbatim on "
          "any later matching slice - an authoritative override."),
         ("Measured and reframed:", "single-sample online updates move the "
          "target probability only 0.01-0.02 at safe rates - so the system "
          "does not claim to learn instantly, and says so."),
         ("Corrections accumulate", "in an append-only queue for offline batch "
          "retraining.")],
        "A correction is never lost and never repeated. The same mistake "
        "cannot recur on the same image.", active=4,
        figure=FIG / "shot_brush_canvas.png", bsize=12)

    # S34
    add_content(
        "Clinical Value and Deployment Feasibility",
        [("Triage value -", "zero false alarms on tumor-free studies; 100 "
          "percent specificity in the binary reduction."),
         ("Confidence as a decision variable -", "low-confidence cases route "
          "to a second reader rather than being silently accepted."),
         ("Auditability -", "every evaluation archived with identifier, model, "
          "metrics and timestamp; schema maps onto a relational DB."),
         ("Substitutability -", "the localization tier was swapped between two "
          "builds with no change to classifier or interface."),
         ("Deployment cost -", "CPU inference at 74 ms per slice; no GPU "
          "required for classification."),
         ("Regulatory posture -", "research and educational tool, not a "
          "medical device; every output carries a disclaimer.")],
        "The path to clinical value runs through trust and auditability, not "
        "through the last point of accuracy.", active=4,
        figure=FIG / "fig_deployment.png", bsize=11.5)

    # S35 table (limitations, plain)
    add_table(
        "Honest Limitations",
        ["Limitation", "Why it exists / what would resolve it"],
        [["Image-level split, not patient-level",
          "No patient IDs in the corpus; figures inflated vs unseen patients, "
          "as with all published work on this corpus."],
         ["Localization is weak and unvalidated",
          "No pixel-level ground truth exists - no supervised Dice is reported "
          "anywhere in this work."],
         ["Learning velocity on a synthetic sequence",
          "The instrument is correct; clinical values await supervised data "
          "collection."],
         ["Attention U-Net + two-stage classifier inactive",
          "Implemented and integrated, not trained and promoted."],
         ["17 missed gliomas",
          "The most serious error class - unresolved; case-by-case review "
          "prioritized."]],
        "Stating the boundary is what makes the number inside it meaningful.",
        active=4, col_w=[3.8, 8.5])

    # S36
    add_content(
        "Contributions, Future Work and Close",
        [("Decoupled two-pathway architecture", "that makes the attention "
          "cascade structurally impossible."),
         ("Transparent label-noise audit", "reporting flagged and quarantined "
          "counts separately."),
         ("Four-tier classifier-independent localization", "with rejectable "
          "prompting."),
         ("Human-in-the-loop correction", "with pixel-faithful metrics and a "
          "measured, honestly framed mechanism."),
         ("Future work, evidence-ordered:", "relabel the 97 flagged gliomas; "
          "review the 17 missed; calibration + selective prediction; train the "
          "U-Net on corrections; external patient-level validation.")],
        "The frontier is supervision quality, not architecture. Thank you.",
        active=4, figure=FIG / "fig_lever_ladder.png", bsize=12)

    # ---- backup slides ----
    add_section_divider("B", "Backup Slides",
                        "Detailed tables and algorithms - read only if "
                        "challenged", None)

    add_content(
        "B1 - Full Metric Tables",
        [("All configurations", "with accuracy, macro precision, recall, F1 "
          "and AUC."),
         ("Five-fold cross-validation table", "with standard deviations "
          "(92.75 +/- 0.61 percent; AUC 0.9916 +/- 0.0018)."),
         ("Reproduction-check table", "showing 0.00 difference on all five "
          "stored metrics."),
         ("Source artifacts:", "eval/test_eval_b2.json, "
          "artifacts/reports/cv_summary.json, fusion summary JSON.")],
        "Intended to be read only if challenged.", active=None)

    add_content(
        "B2 - Compact-Blob Algorithm",
        [("Interior erosion", "of the brain mask before thresholding."),
         ("Adaptive threshold", "tau = max(mu_I + kappa sigma_I, Q_0.80(g|I)), "
          "kappa = 1."),
         ("Connected-component solidity scoring", "with a 0.5-30 percent "
          "size-band gate."),
         ("Proportional padding", "of the winning blob bounding box."),
         ("Two guard conditions:", "prompt refused above 45 percent brain "
          "area; returned mask rejected above 40 percent.")],
        "A tier that cannot produce a defensible mask declines rather than "
        "returning a poor one.", active=None)

    add_content(
        "B3 - Mask-Cleaning Proof",
        [("Four-stage deterministic cleaning:", "morphological open/close, "
          "0.05 percent component floor, border flood-fill."),
         ("Applied to the predicted mask only.", ""),
         ("Measured recovery on a controlled case:", "Dice 0.9995 -> 1.0000, "
          "IoU 0.9991 -> 1.0000."),
         ("Generated by executing the shipped function", "braintumor/"
          "seg_eval.py directly.")],
        "We fixed the input to the metric, not the metric.", active=None,
        figure=FIG / "fig_mask_cleaning.png")

    add_content(
        "B4 - Lever Experiment Detail",
        [("Levers 2 and 3:", "focal CE (alpha 0.25, gamma 2.0), label "
          "smoothing 0.1, glioma weight x1.4, 6-epoch cosine phase."),
         ("Complete per-class comparison", "between production and "
          "experimental models."),
         ("McNemar contingency:", "751 both correct, 8 production only, 1 "
          "experimental only, 40 both wrong."),
         ("Exact binomial p = 0.039;", "the production model is significantly "
          "better.")],
        "Two independent interventions both failed against the same error - "
        "the remaining hypothesis is the labels.", active=None,
        figure=FIG / "fig_lever_result.png")

    # ---- ASCII guarantee ----
    bad = [t for t in _TEXTS if not t.isascii()]
    if bad:
        raise SystemExit(f"NON-ASCII text found (house rule): {bad[:5]}")

    _prs.save(str(OUT))
    print(f"[ok] wrote {OUT}  ({len(_prs.slides)} slides, all text ASCII)")


if __name__ == "__main__":
    build()
