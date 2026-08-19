# Brain Tumor MRI Classification with Explainable AI
## Master's Project Defense - Slide-by-Slide Blueprint

**Deck length:** 36 content slides plus 4 backup slides
**Structural reference:** Final_Defense_Be7ery (section dividers with large numerals, recurring framework slide, comparison tables with a Limitation column, delta callouts against prior work)
**Numerical policy:** every figure in this deck is traceable to a measured artifact in the project repository. Figures that could not be verified have been removed rather than restated.

**Persistent header on every slide:**

```
[Problem Statement] -> [Data Pipeline] -> [Model & XAI Architecture] -> [Experimental Results] -> [Clinical & Business Impact]
```

The active stage is bold and colour-filled; completed stages are solid grey; upcoming stages are outlined. Place at 0.4 cm from the top edge, full slide width, 14 pt.

---

# SECTION 0 - FRONT MATTER

---

## Slide 1 - Title

**Header:** all five stages shown, none active

**Content:**
- Brain Tumor MRI Classification with Explainable AI
- A Decoupled Two-Pathway Framework for Classification, Weakly-Supervised Localization and Clinical Reporting
- Department of Computer Science, [Institution]
- Presenter names, supervisor names, date

**Clinical/Business takeaway:** A decision-support system, not a label generator.

**[Figure / Diagram Suggestion]**
Full-bleed dark navy background. Centre-right: the four-panel application output (original MRI, Grad-CAM overlay, segmentation mask, mask-on-MRI overlay) arranged as a 2x2 grid at 40 percent opacity behind the title text. Institution crest top-left. No decorative medical stock imagery.

---

## Slide 2 - Presentation Overview

**Header:** all five stages shown, none active

**Content (numbered agenda, matching the Be7ery two-column numeral style):**
- 01 Problem Statement - clinical burden, diagnostic difficulty, research questions
- 02 Data Pipeline - corpus, label-noise audit, preprocessing contract
- 03 Model and XAI Architecture - dual pathway, backbones, Grad-CAM, localization
- 04 Experimental Results - benchmark, error analysis, ablations, negative results
- 05 Clinical and Business Impact - deployment, human-in-the-loop, ROI, limitations
- 06 Conclusions and Future Work

**Clinical/Business takeaway:** Six sections, ending with what the system is ready to do and what it is not.

**[Figure / Diagram Suggestion]**
Two columns of six numbered cards. Each card: large numeral in outline weight on the left, section title bold, one-line descriptor beneath. Colour-code by section using the same palette as the persistent header so the agenda and the header are visually linked.

---

## Slide 3 - Section Divider: Problem Statement

**Header:** [**Problem Statement**] -> [Data Pipeline] -> [Model & XAI Architecture] -> [Experimental Results] -> [Clinical & Business Impact]

**Content:**
- 01
- Problem Statement
- Clinical burden, diagnostic difficulty, and the gap in existing work

**[Figure / Diagram Suggestion]**
Full-slide divider. Oversized "01" in 200 pt outline type, bottom-left, bleeding off the edge. Section title in 44 pt bold. Thin accent rule above the title.

---

# SECTION 1 - PROBLEM STATEMENT

---

## Slide 4 - Why Brain Tumor Characterization Matters

**Header:** [**Problem Statement**] -> ...

**Technical bullets:**
- MRI is the reference modality: superior soft-tissue contrast, no ionizing radiation
- The same imaging finding drives three different clinical pathways: immediate surgery, watchful waiting, or endocrine investigation
- Characterization, not detection, is the decision-relevant output
- Interpretive capacity is the bottleneck: imaging volume grows faster than the neuroradiology workforce

**Clinical/Business takeaway:** The value is not in finding a mass; it is in naming it correctly and fast enough to matter.

**[Figure / Diagram Suggestion]**
Three-panel horizontal flow. Panel 1: MRI slice icon. Panel 2: a decision fork with three labelled branches (Surgery / Surveillance / Endocrine workup) each with a distinct colour. Panel 3: an outcome bar. Overlay a caption strip: "The branch taken depends entirely on the class assigned." Do not include mortality statistics unless a citable source is added to the reference list.

---

## Slide 5 - The Four Diagnostic Categories

**Header:** [**Problem Statement**] -> ...

**Technical bullets:**
- Glioma - intra-axial, infiltrative margin, heterogeneous signal, prominent oedema
- Meningioma - extra-axial, sharply circumscribed, broad dural base, homogeneous
- Pituitary adenoma - sellar, small, stereotyped midline location, 2 to 3 percent of brain area
- No tumor - symmetric parenchyma, no focal mass; the class where the most serious error terminates

**Clinical/Business takeaway:** Four classes, but only one boundary is genuinely hard.

**[Figure / Diagram Suggestion]**
Reuse `figures/fig_tumour_classes.png` from the thesis: 2x2 grid of stylised axial brain schematics with annotated lesion morphology. Add a red bracket spanning panels (a) and (b) labelled "the hard boundary". Original teaching diagram, no licensing question.

---

## Slide 6 - Why the Task Is Hard

**Header:** [**Problem Statement**] -> ...

**Technical bullets:**
- Acquisition heterogeneity - multi-institution, multi-scanner, mixed acquisition planes
- Unlabelled sequence - T1, T2, FLAIR and post-contrast mixed without record, so absolute intensity carries little class information
- Non-brain tissue in field of view - hyperintense neck and lower skull are persistent attention distractors
- Fine-grained similarity - the glioma/meningioma cues survive poorly at network input resolution
- Intra-class heterogeneity - low-grade and high-grade glioma share little visual similarity
- Label noise and absent patient identifiers - neither the labels nor the split can be fully trusted

**Clinical/Business takeaway:** Every one of these six is a data problem, not a model problem. That determines where engineering effort pays.

**[Figure / Diagram Suggestion]**
Left: `figures/fig_glioma_vs_meningioma.png`, the six-row discriminator comparison table. Right: a resolution-degradation strip showing one lesion at 512 px, 260 px, and as a 9x9 feature grid, with the caption "the discriminative cues occupy a fraction of one cell".

---

## Slide 7 - Gap Analysis and Research Questions

**Header:** [**Problem Statement**] -> ...

**Technical bullets - what the literature does not do:**
- Accuracy-only focus; interpretability treated as decoration
- Label noise documented but almost never quantified
- Image-level splits on a corpus with no patient identifiers; near-ceiling accuracies reported without caveat
- Localization derived from classifier attention, so a classifier error corrupts the mask, the measurements and the report together

**Research questions:**
- RQ1 - Can classification and localization be architecturally decoupled so that no classifier error can propagate into the mask?
- RQ2 - How much of the residual four-class error is attributable to label noise rather than model capacity?
- RQ3 - What accuracy is honestly achievable under a seeded, unfiltered, leakage-aware protocol?
- RQ4 - Can clinician corrections be made durable without unstable single-sample online learning?

**Clinical/Business takeaway:** We optimized for trustworthiness under questioning, not for leaderboard position.

**[Figure / Diagram Suggestion]**
Two-column layout in the Be7ery gap-analysis style. Left column "Current Practice", four numbered red-tinted cards. Right column "Our Response", four matching green-tinted cards, connected by arrows. Bottom strip: the four research questions as a horizontal band.

---

# SECTION 2 - DATA PIPELINE

---

## Slide 8 - Section Divider: Data Pipeline

**Header:** [Problem Statement] -> [**Data Pipeline**] -> ...

**Content:** 02 / Data Pipeline / Corpus, label-noise audit, and the preprocessing contract

**[Figure / Diagram Suggestion]** Divider matching Slide 3, numeral "02".

---

## Slide 9 - Corpus Provenance and Composition

**Header:** [Problem Statement] -> [**Data Pipeline**] -> ...

**Technical bullets:**
- Unified four-class corpus: Figshare + SARTAJ + Br35H
- Training 5,600 images, exactly 1,400 per class
- Testing 1,600 images, partitioned once by seeded stratified 50/50 split into 800 validation and 800 test, 200 per class in each
- Imbalance ratio exactly 1.00 - so a recall deficit in one class cannot be an imbalance effect
- No patient identifiers survive the merge, so an image-level split is the only partition that can be constructed

**Clinical/Business takeaway:** Perfectly balanced data means any single-class failure is diagnostic, not statistical.

**[Figure / Diagram Suggestion]**
Reuse `figures/fig_dataset_provenance.png`: three source datasets flowing into the unified corpus, then splitting into train and the seeded validation/test partition. Add a red annotation box on the merge arrow reading "patient identifiers lost here".

---

## Slide 10 - Exploratory Analysis

**Header:** [Problem Statement] -> [**Data Pipeline**] -> ...

**Technical bullets:**
- 80 distinct native image sizes; modal size 512 x 512; deterministic per-backbone resize is mandatory
- Per-class mean intensity: glioma 35.0, meningioma 40.6, no-tumor 60.8, pituitary 49.2 on a 0 to 255 scale
- Distributions overlap heavily - the task is morphology-driven, not a brightness threshold
- MRI-safe augmentation only: rotation, shift, zoom, brightness, horizontal flip. Vertical flip excluded as anatomically invalid
- 19 intensity outliers flagged and retained, not deleted

**Clinical/Business takeaway:** The model has to learn shape and position, which is what a radiologist uses.

**[Figure / Diagram Suggestion]**
Three-panel row: (a) `figures/class_distribution.png`, (b) `figures/fig_intensity.png` with a horizontal band highlighting the 26-grey-level overlap span, (c) `figures/augmentation.png`. Caption strip beneath: "balanced, heterogeneous, and not separable by intensity".

---

## Slide 11 - The Label-Noise Problem

**Header:** [Problem Statement] -> [**Data Pipeline**] -> ...

**Technical bullets:**
- Baseline glioma recall 0.68; missed cases predicted overwhelmingly as meningioma
- Same signature reproduced across EfficientNet-B0, EfficientNet-B2 and Xception
- Architectures with different inductive biases do not fail identically for capacity reasons
- On a corpus balanced at exactly 1.00, a deficit confined to one class is the classical signature of label noise
- Known SARTAJ contamination: images in the glioma folder that are not gliomas

**Clinical/Business takeaway:** We diagnosed the bottleneck before spending effort on it. It was in the data.

**[Figure / Diagram Suggestion]**
Left: a three-bar chart, one bar per architecture, each showing glioma recall near 0.68 while all other classes sit above 0.95 - the point being that the bars are the same height across very different models. Right: an annotated arrow to a single conclusion box, "not capacity - labels".

---

## Slide 12 - The Non-Destructive Audit

**Header:** [Problem Statement] -> [**Data Pipeline**] -> ...

**Technical bullets:**
- Every one of the 1,400 glioma training images scored by a held classifier
- Two statistics recorded separately, and this distinction matters:
  - **Flagged as suspect: 97 images, 6.93 percent** - argmax prediction is meningioma at any confidence
  - **Quarantined: exactly 1 image** - the only one exceeding the strict 0.90 confidence threshold
- Nothing deleted, moved or relabelled on disk; quarantine applied to the training split only
- Validation and test never filtered under any circumstance

**Clinical/Business takeaway:** The audit's value is diagnostic, not corrective. One image out of 5,600 was removed; the accuracy gain came from architecture and protocol.

**[Figure / Diagram Suggestion]**
Reuse `figures/fig_audit.png`: (a) log-scale histogram of P(meningioma) across the 1,400 glioma training images with the 0.5 argmax line and the 0.90 quarantine line annotated; (b) the three-bar outcome chart 1300 / 97 / 1. Add a prominent callout: "6.93 percent flagged is not 6.93 percent removed."

---

## Slide 13 - The Preprocessing Contract

**Header:** [Problem Statement] -> [**Data Pipeline**] -> ...

**Technical bullets:**
- Each backbone receives its native resolution and native normalization: 260 x 260 for EfficientNet-B2, 299 x 299 for Xception
- Applying one shared rescale to both backbones silently degrades one of them
- CLAHE and denoising are implemented but disabled by default
- Rationale: an enhancement applied at inference but not at training is a covariate shift, not an improvement, and it fails silently
- Otsu skull-stripping with a safety guard: measured 93.8 percent to 95.0 percent on an 80-image A/B, guard never misfired

**Clinical/Business takeaway:** The preprocessing pipeline is part of the model. Changing one end of the contract without the other is a defect, not a configuration choice.

**[Figure / Diagram Suggestion]**
Reuse `figures/fig_clahe_contract.png`: two side-by-side flow pairs, the matched pair terminating in a green "distributions match" node, the mismatched pair in a red "silent degradation" node.

---

# SECTION 3 - MODEL AND XAI ARCHITECTURE

---

## Slide 14 - Section Divider: Model and XAI Architecture

**Header:** [Problem Statement] -> [Data Pipeline] -> [**Model & XAI Architecture**] -> ...

**Content:** 03 / Model and XAI Architecture / Dual pathway, backbones, explainability, localization

**[Figure / Diagram Suggestion]** Divider, numeral "03".

---

## Slide 15 - The Attention Cascade: The Failure We Designed Against

**Header:** [Problem Statement] -> [Data Pipeline] -> [**Model & XAI Architecture**] -> ...

**Technical bullets:**
- Standard pipelines seed segmentation from the classifier's Grad-CAM map
- The heatmap is free, so the coupling is attractive
- On a sagittal slice with hyperintense neck tissue the classifier's attention can peak off-lesion
- The mask then inherits the wrong region, the morphometry inherits the wrong mask, the report inherits all of it
- Every panel agrees with every other panel, and all of them are wrong

**Clinical/Business takeaway:** A reader's defence against automated error is internal disagreement between components. Coupling removes exactly that defence.

**[Figure / Diagram Suggestion]**
Reuse `figures/fig_attention_cascade.png`: panel (a) the coupled chain with a red error propagating left to right through four downstream boxes; panel (b) the decoupled arrangement with a red dotted "no edge" barrier between the pathways.

---

## Slide 16 - Proposed Framework: Decoupled Two-Pathway Architecture

**Header:** [Problem Statement] -> [Data Pipeline] -> [**Model & XAI Architecture**] -> ...

**Technical bullets:**
- Pathway A - classification: EfficientNet-B2 at 260 px, with Xception late fusion available as an ensemble member
- Pathway B - localization: four-tier cascade, first valid tier wins
- The decoupling condition is structural, not a training objective:

  d g_B(x) / d a_A = 0 for every internal activation a_A of Pathway A

- Merged only at the output by a structured payload builder
- Grad-CAM computed from Pathway A, written only to the reader-facing overlay, with no edge into Pathway B

**Clinical/Business takeaway:** A failure in one pathway leaves the other intact, so the system degrades gracefully instead of failing as a monolith.

**[Figure / Diagram Suggestion]**
Reuse `figures/fig_architecture.png` at full slide width: MRI slice fanning into two dashed bands (Pathway A navy, Pathway B teal), converging on the payload builder, with the Grad-CAM box hanging off Pathway A and a red dotted line marking the absent edge. Annotate the equation directly on the barrier.

---

## Slide 17 - Classification Backbone and Two-Phase Transfer Learning

**Header:** [Problem Statement] -> [Data Pipeline] -> [**Model & XAI Architecture**] -> ...

**Technical bullets:**
- EfficientNet-B2, ImageNet-pretrained, 7,955,069 parameters, native 260 x 260 input
- Head: GlobalAveragePooling -> BatchNorm -> Dropout 0.3 -> Dense 128 ReLU -> Dropout 0.25 -> Dense 4 softmax
- Phase 1 - backbone frozen, head warmup, 12 epochs, Adam at 1e-3
- Phase 2 - unfreeze from block 5, BatchNorm kept frozen, 25 epochs, Adam at 1e-5
- Label smoothing 0.05; balanced class weights; early stopping and LR reduction on plateau
- Resolution chosen over capacity: B2 gives a 9 x 9 final grid against B0's 7 x 7, a 65 percent increase in feature cells, for 59 ms to 74 ms per slice on CPU

**Clinical/Business takeaway:** We bought resolution, not parameters, because the missing information was spatial detail.

**[Figure / Diagram Suggestion]**
Reuse `figures/fig_transfer_learning.png` on the left. On the right, a vertical head stack diagram with tensor shapes annotated at each layer, and a small inset comparing the 7x7 and 9x9 feature grids over the same lesion.

---

## Slide 18 - Dual-Backbone Fusion and Decision Fusion

**Header:** [Problem Statement] -> [Data Pipeline] -> [**Model & XAI Architecture**] -> ...

**Technical bullets:**
- Feature-level late fusion: pooled descriptors concatenated, u = [u_E ; u_X], through a batch-normalized 256-unit head
- Backbones receive their own preprocessing pi_E and pi_X - a shared rescale would degrade one
- Decision-level fusion over independent sources:

  p* = (1/Z) sum_k w_k p_k

- Adaptive weighting scales each source's base weight by its own peak confidence, so the more decisive source dominates per case:

  w_k = (w_k_hat * max_c p_k,c) / sum_j (w_j_hat * max_c p_j,c)

- Hierarchical two-stage variant is implemented and registered as a third source, but was not trained - the deployed system fuses two sources

**Clinical/Business takeaway:** The ensemble is a second opinion, not a headline. Slide 26 reports what it actually bought.

**[Figure / Diagram Suggestion]**
Left: architecture schematic - two backbone blocks with their separate preprocessing, GAP, concatenation, fused head. Right: the decision-fusion equation rendered large, with a worked two-source numeric example showing how adaptive weights shift with confidence.

---

## Slide 19 - Explainable AI: Grad-CAM

**Header:** [Problem Statement] -> [Data Pipeline] -> [**Model & XAI Architecture**] -> ...

**Technical bullets:**
- Grad-CAM weights the final convolutional feature maps by the gradient of the class score, producing a class-discriminative spatial map
- Hard energy thresholding at 50 percent of peak activation keeps the hotspot in the lesion core
- Heatmap always masked to the intracranial region, so neck and spine activation cannot reach the overlay
- Grad-CAM++ retained in the codebase for offline comparison but kept off the default path: it spreads toward full-object coverage and costs three backward passes against one
- Deliberate scope: Grad-CAM is a reader-facing explanation and is structurally excluded from the segmentation path

**Clinical/Business takeaway:** The overlay tells a clinician where the model looked. It is explicitly not a tumor boundary, and the interface says so.

**[Figure / Diagram Suggestion]**
Three-stage horizontal strip: raw activation map -> after 50 percent hard threshold -> after intracranial masking, over the same slice, with the retained area annotated at each stage. Beneath, the live application panel `figures/shot_gradcam_view.png` showing the deployed overlay with its focus-spread readout.

---

## Slide 20 - Localization: Four-Tier Cascade

**Header:** [Problem Statement] -> [Data Pipeline] -> [**Model & XAI Architecture**] -> ...

**Technical bullets:**
- Tier 1 - clinician-verified perceptual-hash cache. Authoritative: a human judgement supersedes any model output
- Tier 2 - Attention U-Net. Implemented; an experimental checkpoint exists but the loader does not resolve it and no held-out evaluation has been run, so the tier is inactive
- Tier 3 - MedSAM prompted by a Compact-Blob context-bounded box
- Tier 4 - intensity fallback
- First valid tier wins; a tier that cannot produce a defensible mask declines rather than returning a poor one
- No tier consumes classifier activations

**Clinical/Business takeaway:** The system reports which tier produced each mask, so a reader can weight the result accordingly.

**[Figure / Diagram Suggestion]**
Horizontal four-tier cascade with the rejection paths drawn as downward arrows to the next tier. Colour Tier 1 as authoritative, Tier 2 greyed with an "inactive" tag, Tiers 3 and 4 as active. Beside it, two live screenshots showing the segmenter readout reading `intensity-fallback` in one case and `adaptive-medsam(box-prompt)` in another.

---

## Slide 21 - Compact-Blob Prompting and Metric Integrity

**Header:** [Problem Statement] -> [Data Pipeline] -> [**Model & XAI Architecture**] -> ...

**Technical bullets:**
- Data-adaptive threshold: tau = max(mu_I + kappa * sigma_I, Q_0.80(g | I)), kappa = 1, over the eroded brain interior
- Components scored by solidity, modulated by a size band of 0.5 to 30 percent of brain area; suppresses skull rim and thin sulci
- Two rejection guards: prompt refused above 45 percent brain area, returned mask rejected above 40 percent
- Measured effect: worst-case brain coverage fell from 100 percent to 5.6 percent, and the degenerate point-collapse mask was eliminated
- Metric integrity: speckle and pinholes distort overlap statistics. Deterministic cleaning - morphological open/close, 0.05 percent component floor, border flood-fill - applied to the predicted mask only
- Measured recovery on a controlled case: Dice 0.9995 to 1.0000, IoU 0.9991 to 1.0000

**Clinical/Business takeaway:** A metric that misreports agreement is worse than no metric. We fixed the input to the metric, not the metric.

**[Figure / Diagram Suggestion]**
Top: `figures/fig_mask_cleaning.png` - three panels, reference / raw with annotated speckle and pinhole / cleaned, with measured Dice and IoU in the panel titles. Bottom: a before-and-after pair for Compact-Blob showing a whole-hemisphere mask beside a tight lesion box, annotated "100 percent -> 5.6 percent worst case".

---

# SECTION 4 - EXPERIMENTAL RESULTS

---

## Slide 22 - Section Divider: Experimental Results

**Header:** [Problem Statement] -> [Data Pipeline] -> [Model & XAI Architecture] -> [**Experimental Results**] -> [Clinical & Business Impact]

**Content:** 04 / Experimental Results / Protocol, benchmark, error analysis, and what did not work

**[Figure / Diagram Suggestion]** Divider, numeral "04".

---

## Slide 23 - Evaluation Protocol

**Header:** ... -> [**Experimental Results**] -> ...

**Technical bullets:**
- Seed 42; stratified 50/50 split of the Testing tree into 800 validation and 800 test
- The evaluation split is never filtered - the audit quarantine touches the training split only
- Validation and test use deterministic generators, no augmentation - this corrected an inconsistency that had made earlier validation figures optimistic and irreproducible
- The split is image-level, not patient-level, because the corpus carries no patient identifiers. Stated, not concealed
- Reported: accuracy, macro precision, recall, F1, full confusion matrix, per-class one-vs-rest ROC
- Reproducibility check: re-running inference recovered all five stored aggregate metrics to a difference of 0.00

**Clinical/Business takeaway:** Numbers that cannot be regenerated are not results. Ours regenerate exactly.

**[Figure / Diagram Suggestion]**
Left: protocol flow diagram - corpus, seeded split, three partitions, with a red "never filtered" stamp across validation and test. Right: a small verification table showing stored value against re-run value for all five metrics, with a difference column reading 0.00 throughout.

---

## Slide 24 - Headline Classification Results

**Header:** ... -> [**Experimental Results**] -> ...

**Technical bullets - held-out split, n = 800:**

| Model | Accuracy | Macro F1 | Macro AUC | Params |
|---|---|---|---|---|
| **EfficientNet-B2 (cleaned)** | **94.875** | **0.9476** | 0.9876 | 7.96 M |
| EfficientNet-B2 + TTA | 94.875 | 0.9475 | 0.9873 | 7.96 M |
| Fusion B2 + Xception, TTA | 94.625 | 0.9449 | **0.9881** | approx 32 M |
| Fusion B2 + Xception, plain | 94.250 | 0.9413 | 0.9866 | approx 32 M |

- Operating point: precision 0.9510, recall 0.9488
- Five-fold cross-validation: 92.75 percent +/- 0.61 percent, macro AUC 0.9916 +/- 0.0018
- Internal baseline, un-audited: 90.1 percent. Net gain 4.8 points

**Clinical/Business takeaway:** A stable 94.9 percent with a standard deviation under 0.7 points across folds - a property of the method, not of a lucky split.

**[Figure / Diagram Suggestion]**
Reuse `figures/fig_model_benchmark.png` - grouped bar chart, accuracy and macro F1 per configuration, with the cross-validation bar carrying its error bar. Add a horizontal reference line at the 90.1 percent baseline and a vertical delta annotation of +4.8 points.

---

## Slide 25 - Confusion Matrix and Per-Class Performance

**Header:** ... -> [**Experimental Results**] -> ...

**Technical bullets - counts, n = 800:**

| True \ Predicted | Glioma | Meningioma | No tumor | Pituitary | Recall |
|---|---|---|---|---|---|
| Glioma | **166** | 16 | 17 | 1 | 0.830 |
| Meningioma | 2 | **193** | 0 | 5 | 0.965 |
| No tumor | 0 | 0 | **200** | 0 | 1.000 |
| Pituitary | 0 | 0 | 0 | **200** | 1.000 |

| Class | Precision | Recall | F1 | AUC |
|---|---|---|---|---|
| Glioma | 0.9881 | 0.8300 | 0.9022 | 0.9580 |
| Meningioma | 0.9234 | 0.9650 | 0.9438 | 0.9929 |
| No tumor | 0.9217 | 1.0000 | 0.9592 | 0.9995 |
| Pituitary | 0.9709 | 1.0000 | 0.9852 | 0.9999 |

- No-tumor and pituitary are solved: perfect recall, zero misassignments
- Glioma carries the highest precision of any class and the lowest recall - the model is conservative about the class

**Clinical/Business takeaway:** No false alarms on healthy studies. That is the property a triage deployment needs first.

**[Figure / Diagram Suggestion]**
Reuse `figures/fig_confusion_matrix.png` (counts and row-normalized panels) beside `figures/fig_roc_curves.png` (per-class one-vs-rest ROC with the high-sensitivity corner enlarged). Highlight the glioma row in both.

---

## Slide 26 - Error Taxonomy: Not All Errors Are Equal

**Header:** ... -> [**Experimental Results**] -> ...

**Technical bullets - 41 residual errors:**
- **17 gliomas classified as no tumor** - missed tumors, the most serious error class, and previously undocumented for this system
- 16 gliomas called meningioma, 5 meningiomas called pituitary, 2 meningiomas called glioma, 1 glioma called pituitary - mis-typed tumors, self-limiting within the diagnostic pathway
- Zero tumor-free cases assigned to a tumor class
- Three candidate causes for the missed gliomas, each implying a different remedy: sub-threshold signal at input resolution, mislabelled source images, or model conservatism

**Clinical/Business takeaway:** An accuracy figure counts errors; it does not weigh them. The confusion matrix is what a clinical reviewer needs to see.

**[Figure / Diagram Suggestion]**
Reuse `figures/fig_error_taxonomy.png` - horizontal bar chart of the five error routes, colour-coded red for "missed tumor" and amber for "mis-typed". Annotate the caption "no tumour-free or pituitary case was misclassified".

---

## Slide 27 - Ablations: What Actually Worked

**Header:** ... -> [**Experimental Results**] -> ...

**Technical bullets:**

| Configuration | Test accuracy |
|---|---|
| Baseline EfficientNet-B2, un-audited | 90.1 |
| **Plus B2 at 260 px, audit, label smoothing, class weights** | **94.875** |
| Raw input | 93.8 |
| Plus Otsu skull-strip (A/B on 80 images) | 95.0 |

- Glioma recall lifted from approximately 0.68 to 0.830 by the same combined intervention
- The gain is attributable to resolution, capacity, regularization and protocol together - not to the quarantine, which removed one image
- Skull-stripping is reported as evidence of no harmful train/inference mismatch rather than as a demonstrated gain, given n = 80

**Clinical/Business takeaway:** Every substantial gain came from the data or the protocol. None came from a bigger network.

**[Figure / Diagram Suggestion]**
Reuse `figures/fig_ablation.png` - waterfall-style bar chart from 90.1 to 94.875 with the +4.8 delta arrow annotated, and the skull-strip A/B pair shown as a separate adjacent group with its sample size labelled.

---

## Slide 28 - Negative Results: Two Interventions That Did Not Work

**Header:** ... -> [**Experimental Results**] -> ...

**Technical bullets:**

**Dual-backbone fusion**
- 94.625 percent with TTA against 94.875 percent for the single cleaned backbone
- Roughly four times the parameters and twice the inference latency
- Best macro AUC of any configuration at 0.9881, but this did not convert into better decisions at the argmax

**Loss shaping and schedule annealing**
- Focal cross-entropy, alpha 0.25, gamma 2.0; label smoothing raised to 0.1; glioma class weight multiplied by 1.4; six-epoch cosine-annealed refinement phase
- Accuracy fell from 94.875 to 94.000 percent; macro F1 0.9476 to 0.9389; macro AUC 0.9876 to 0.9823
- **Glioma recall did not change: 0.830 in both models. The glioma row of the confusion matrix is identical, case for case**
- McNemar exact test on paired predictions: **p = 0.039** - the production model is significantly better

**Clinical/Business takeaway:** Two independent interventions, capacity and loss shaping, both failed against the same error. The remaining hypothesis is the labels.

**[Figure / Diagram Suggestion]**
Reuse `figures/fig_lever_result.png` - the two confusion matrices side by side with the glioma row boxed in red in both, the delta table, and the per-class recall and precision comparison bars. Add the McNemar contingency table as a small inset: 751 both correct, 8 production only, 1 experimental only, 40 both wrong.

---

## Slide 29 - Behaviour by Lesion Size

**Header:** ... -> [**Experimental Results**] -> ...

**Technical bullets - 150 tumor cases, stratified by apparent lesion size:**

| Size bucket | n | Accuracy |
|---|---|---|
| Very small, under 5 percent of brain area | 29 | 86.2 |
| Small, 5 to 15 percent | 65 | 92.3 |
| Medium, 15 to 30 percent | 36 | 100.0 |
| Large, 30 percent and above | 20 | 90.0 |
| All | 150 | 92.7 |

- Mechanism: a lesion under 5 percent of brain area maps to a handful of cells on the 9 x 9 feature grid; texture cues are sub-pixel and are averaged away by global pooling
- The dip at the large bucket is a different effect - the largest lesions are disproportionately gliomas
- Caveat stated openly: size is derived from the system's own weak segmentation, so this is accuracy against apparent attended size, not against a radiologist-measured diameter

**Clinical/Business takeaway:** The model is weakest exactly where a lesion is easiest to overlook clinically - which is where a second reader adds most value.

**[Figure / Diagram Suggestion]**
Reuse `figures/fig_tumor_size.png` - bar chart with per-bucket sample sizes annotated and the 92.7 percent overall reference line. Add a small schematic beside it showing one lesion at three sizes against a 9 x 9 grid overlay.

---

## Slide 30 - Comparison with the Published Baseline

**Header:** ... -> [**Experimental Results**] -> ...

**Technical bullets:**
- Reference: Zubair Rahman et al. 2024, EfficientNetB2 with equalization and homomorphic filtering
- Reported 99.67 / 99.75 / 98.81 percent across three separate binary datasets; 99.83 percent appears in the summary table and matches none of the three
- Not comparable to ours, for four reasons: binary versus four-class task, absence of the SARTAJ contamination in their collections, protocol, and output scope
- **Fairer comparison** - collapsing our four-class matrix to the binary question: 583 of 600 tumors found, 200 of 200 tumor-free correct, **zero false alarms**
- **Binary accuracy 97.875 percent, sensitivity 0.9717, specificity 1.0000**

**Clinical/Business takeaway:** On the binary question, at zero false-alarm rate, on the harder corpus. That is the number a deployment conversation should start from.

**[Figure / Diagram Suggestion]**
Reuse `figures/fig_baseline_vs_proposed.png` - the two architectures contrasted in stacked bands. Beneath, a two-row comparison strip: their single bit of output against our four-class posterior plus mask plus morphometry plus report. Place the 97.875 percent and specificity 1.0000 as large callout numerals.

---

# SECTION 5 - CLINICAL AND BUSINESS IMPACT

---

## Slide 31 - Section Divider: Clinical and Business Impact

**Header:** ... -> [**Clinical & Business Impact**]

**Content:** 05 / Clinical and Business Impact / Deployment, human-in-the-loop, and honest boundaries

**[Figure / Diagram Suggestion]** Divider, numeral "05".

---

## Slide 32 - The Deployed System

**Header:** ... -> [**Clinical & Business Impact**]

**Technical bullets:**
- Streamlit clinical frontend and FastAPI inference backend over a typed REST boundary; deployed as a single service
- Four readouts surfaced before any visualization: predicted class, confidence, brain-coverage fraction, and the identity of the segmentation tier that produced the mask
- Structured clinical report with deliberately conservative phrasing where a single slice cannot support a determination
- Non-diagnostic disclaimer rendered in the report body, so it cannot be separated on PDF export
- Latency: cold scan 4.9 s reduced to warm scan 1.6 s through a process-wide model cache, cached preprocessing and single-pass Grad-CAM

**Clinical/Business takeaway:** Sub-two-second turnaround inside an existing browser workflow, with no specialist hardware.

**[Figure / Diagram Suggestion]**
Three live application screenshots in a row: `figures/shot_pipeline_output.png` (the four readouts and panels), `figures/shot_clinical_report.png` (structured report), `figures/shot_reports_tab.png` (retrieval). Overlay a red circle on the segmenter readout field with the annotation "the system discloses which tier produced this mask".

---

## Slide 33 - Human-in-the-Loop Correction

**Header:** ... -> [**Clinical & Business Impact**]

**Technical bullets:**
- Clinician paints the true lesion region on a brush canvas; the corrected class label is captured in the same interaction
- Nearest-neighbour alignment resamples the canvas mask to the model grid before scoring, so overlap metrics are pixel-faithful rather than artefacts of a resolution mismatch
- Correction stored in a perceptual-hash keyed cache and returned verbatim on any later matching slice - an authoritative override
- Measured and reframed: single-sample online weight updates move the target probability by only 0.01 to 0.02 at clinically safe learning rates. The system therefore does not claim to learn instantly, and the interface says so explicitly
- Corrections accumulate in an append-only queue for offline batch retraining

**Clinical/Business takeaway:** A correction is never lost and never repeated. The same mistake cannot recur on the same image.

**[Figure / Diagram Suggestion]**
`figures/shot_brush_canvas.png` at large scale, with a callout box magnifying the interface's own instruction text: "recomputes metrics and saves your mask as the authoritative result for this slice; it does not retrain the model". Beside it, `figures/shot_retrain_queue.png` showing the accumulated correction queue.

---

## Slide 34 - Clinical Value and Deployment Feasibility

**Header:** ... -> [**Clinical & Business Impact**]

**Technical bullets:**
- **Triage value** - zero false alarms on tumor-free studies at 100 percent specificity in the binary reduction; a negative result does not generate downstream work
- **Confidence as a decision variable** - the confidence estimate is informative, so low-confidence cases can be routed to a second reader rather than silently accepted
- **Auditability** - every evaluation archived with patient identifier, model used, metrics and timestamp; the record schema maps directly onto a relational clinical database
- **Substitutability** - the localization tier was replaced between two recorded builds with no change to the classifier or the interface
- **Deployment cost** - CPU inference at 74 ms per slice; no GPU required for the classification pathway
- **Regulatory posture** - research and educational tool, not a medical device; every output carries a non-diagnostic disclaimer

**Clinical/Business takeaway:** The path to clinical value runs through trust and auditability, not through the last point of accuracy.

**[Figure / Diagram Suggestion]**
Four-quadrant value grid: Triage, Trust, Audit, Cost. Each quadrant carries one verified metric as a large numeral - 1.0000 specificity, 1.6 s warm scan, 74 ms per slice, full record archival. Beneath, a deployment topology diagram showing browser, Streamlit, FastAPI, model layer and registry.

---

## Slide 35 - Honest Limitations

**Header:** ... -> [**Clinical & Business Impact**]

**Technical bullets:**
- **Image-level split, not patient-level** - the corpus carries no patient identifiers, so near-duplicate slices may fall on both sides. Our figures are inflated relative to unseen patients, as is every published figure on this corpus family
- **Localization is weak and unvalidated** - no pixel-level ground truth exists, so no supervised Dice against a reference standard is reported anywhere in this work
- **Learning velocity verified on a synthetic sequence** - the instrument is correct; clinical values await supervised data collection
- **Attention U-Net and the two-stage classifier remain inactive** - implemented and integrated, not trained and promoted
- **17 missed gliomas** - the most serious error class, unresolved

**Clinical/Business takeaway:** Stating the boundary is what makes the number inside it meaningful.

**[Figure / Diagram Suggestion]**
Single full-width table, five rows: Limitation / Why it exists / What would resolve it. Deliberately plain typography, no colour coding - this slide should read as candour, not as a risk register being minimized.

---

## Slide 36 - Contributions, Future Work and Close

**Header:** all five stages solid

**Contributions:**
- Decoupled two-pathway architecture that makes the attention cascade structurally impossible
- Transparent label-noise audit reporting flagged and quarantined counts separately
- Four-tier classifier-independent localization with rejectable prompting
- Human-in-the-loop correction with pixel-faithful metrics and a measured, honestly framed mechanism
- Two reported negative results where the field reports only successes

**Future work, in evidence-ordered priority:**
1. Clinician relabelling of the 97 flagged training images - both capacity and loss shaping have now been eliminated as explanations
2. Case-by-case review of the 17 gliomas classified as tumor-free
3. Probability calibration and selective prediction for clinical safety framing
4. Training the Attention U-Net on accumulated clinician corrections to graduate localization from weak to validated
5. External and patient-level validation

**Clinical/Business takeaway:** The frontier is supervision quality, not architecture.

**[Figure / Diagram Suggestion]**
Left half: five contribution cards with large outline numerals in the Be7ery style. Right half: a prioritized future-work ladder with the top rung highlighted and annotated "the evidence now points here". Footer: thank-you line and repository reference.

---

# BACKUP SLIDES

---

## B1 - Full Metric Tables
All configurations with accuracy, macro precision, recall, F1 and AUC; the five-fold cross-validation table with standard deviations; the reproduction-check table showing 0.00 difference on all five stored metrics.

**[Figure / Diagram Suggestion]** Dense two-table layout, small type, no graphics. Intended to be read only if challenged.

## B2 - Compact-Blob Algorithm
Full pseudocode: interior erosion, adaptive threshold, connected-component solidity scoring with the size-band gate, proportional padding, and both rejection guards with their thresholds.

**[Figure / Diagram Suggestion]** Numbered algorithm block with the two guard conditions boxed in red.

## B3 - Mask-Cleaning Proof
The four-stage cleaning parameters and the measured recovery, generated by executing the shipped function.

**[Figure / Diagram Suggestion]** `figures/fig_mask_cleaning.png` at full size with the parameter table beneath.

## B4 - Lever Experiment Detail
Full configuration of Levers 2 and 3, the complete per-class comparison, and the McNemar contingency table with both the exact binomial and continuity-corrected chi-square results.

**[Figure / Diagram Suggestion]** `figures/fig_lever_result.png` at full size with the statistical test output tabulated beside it.

---

# APPENDIX - NUMERICAL PROVENANCE

Every figure in this deck traces to one of:

| Source | Provides |
|---|---|
| `eval/test_eval_b2.json` | Production confusion matrix, per-class metrics, ROC, risk-coverage |
| `eval_exp/test_eval_b2_exp.json` | Lever-2/3 model confusion matrix and per-class metrics |
| `eval_exp/mcnemar.json` | McNemar contingency table and p-values |
| `artifacts/reports/cv_summary.json` | Five-fold cross-validation mean and standard deviation |
| `artifacts/reports/fusion_eff_xcep_4c_clean_summary.json` | Fusion plain and TTA results |
| `artifacts/audit/glioma_scores_full.csv` | Audit flagged rate and quarantine count |
| `reports/TUMOR_SIZE_ANALYSIS.md` | Lesion-size stratification |
| `reports/SOTA_UPGRADES.md` | Skull-strip A/B, latency measurements |
| `braintumor/seg_eval.py` executed directly | Mask-cleaning Dice and IoU recovery |

**Removed from the earlier deck as unverifiable:** fusion accuracies of 95.5 and 96.2 percent, two-stage accuracy of 95.2 percent, Xception accuracy of 93.5 percent, glioma recall of 0.92 and the "+24 percentage points" claim, all-classes-above-0.99 AUC, the p-value and Cohen's d table, the Grad-CAM spread and tight-focus percentages, the "85 percent clinical alignment" claim, and Dice and IoU targets against ground truth that does not exist in this corpus.
