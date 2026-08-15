# State-of-the-Art Upgrades — Implementation & Integrity Notes

Three research-grade modules were injected into the existing AdaptiveScan pipeline.
This memo records exactly what was built, how to activate each, and — importantly
for a peer-reviewed submission — where scientific honesty bounds the claims.

---

## 1. Multi-Pathway Decision Fusion  (`braintumor/fusion.py::HybridCascadeClassifier`)

- **Pathway A (Direct Fusion):** the late-fusion 4-class models (EfficientNet-B2 +
  Xception, plus the single B2), trained with **label smoothing α = 0.05** to
  regularize the SARTAJ label noise. Probabilities are averaged.
- **Pathway B (Hierarchical Cascade):** binary *tumor vs no-tumor* → if tumor,
  ternary *glioma/meningioma/pituitary*; the joint distribution is mapped back to
  the 4-class space. **Active only once `binary_b2_clean.keras` /
  `subtype_b2_clean.keras` exist** (train them; the registry auto-enables it).
- **Adaptive Consensus Head:** weighted voting between A and B; with `adaptive=True`
  each pathway's base weight is scaled by its own max-softmax confidence.

**Status:** implemented + verified (Pathway A live on all 4 classes; Pathway B
activates on training the two-stage models). Label smoothing is a *training-time*
regularizer already baked into the Pathway-A weights — it cannot be re-applied at
inference, and this class is inference-only.

**Note:** label smoothing reduces over-confidence and improves calibration; it does
not, by itself, raise top-1 accuracy to ≥97% on a leakage-clean split. The honest
path to ≥97% remains data cleaning + the two-stage models + B3 (see
`MODEL_IMPROVEMENT.md`).

---

## 2. Attention-Driven Segmentation & Morphometry  (`braintumor/segmentation.py`)

- **Independent Attention U-Net** (`build_attention_unet`): 4-level encoder/decoder
  with **spatial Attention Gates** on every skip connection (Oktay et al., 2018) +
  **channel (squeeze-excitation) attention** at the bottleneck. Output is a
  single-channel sigmoid mask. ~8M params at base-32.
- **Morphometry is decoupled from the heatmap.** Bounding box, major/minor axes and
  area are read from the **binary mask**, never from the heatmap.
- **XAI is now Standard Grad-CAM + hard energy thresholding** (`xai.hard_energy_threshold`,
  `max·0.5`): activations below 50% of the peak are zeroed, so the hotspot - and the
  segmentation seed derived from it - sit strictly in the tumor core (no bleed into
  eyes/skull, no >37% blow-ups). Grad-CAM++ remains in `xai.py` for an optional
  comparison but is **off the default graph** (it spreads to full-object coverage and
  costs 3 backward passes vs 1).
- **Dispatcher** (`segment`): uses the U-Net mask when a trained segmenter exists,
  else the XAI-guided weak mask (with a connected-component + leak guard).

**Status:** architecture + training entry point (`train_attention_unet`) + segmenter
loader + pipeline integration — all implemented and verified to build/run/fall back.

**Integrity bound (must state in the paper):** this dataset (Figshare+SARTAJ+Br35H)
has **no ground-truth tumor masks**, so the Attention U-Net **cannot be trained
here** and is *inactive* until BraTS-style (image, mask) pairs are supplied. Until
then the pipeline reports `method = "gradcam-grabcut"` (weak, unvalidated). Do **not**
report pixel-level U-Net margins on this dataset without that training data.

---

## 3. Interactive Clinician Feedback Loop  (`braintumor/clinical_feedback.py` + `app/gui.py` + `generate_report.py`)

- **Clinical Verification Panel** (GUI tab): a brush canvas to paint the true tumor
  region → a user-guided binary mask.
- **Instant recalculation** (`recompute_from_user_mask`): bbox, major/minor axes,
  area, quadrant recomputed from the painted mask and shown immediately.
- **Continuous-learning logs** (`log_feedback` → `artifacts/clinical_feedback/`):
  stores the source image, physician mask, the model's initial prediction and the
  corrected label/metrics for future fine-tuning / active learning.
- **Dynamic report** (`generate_markdown_report(..., verified=True, corrected=True)`):
  header switches from *"AdaptiveScan Auto-Generated"* to *"Clinician Verified and
  Corrected Report"* with a verification banner.

**Status:** backend implemented + verified (mask recompute, logging round-trip,
verified-report header). GUI panel wired and import-clean (interactive painting
needs a manual click-test on a display).

**Integrity bound — "Spatial Feature Masking":** the requested technique
(`region_constrained_reclassify`) multiplies the physician mask into the backbone's
final conv feature maps and re-runs the head. It is implemented, but it is an
**OPERATOR-GUIDED OVERRIDE, not an independent prediction or a valid XAI result.**
Suppressing all features outside the painted region *trivially* forces both the
class score and any subsequent Grad-CAM toward that region — the conclusion is
circular. The function tags every output `operator_guided=True` with an explicit
caveat. Use it for interaction / teaching / harvesting correction data — **never**
present it as the model "self-correcting" or as evidence of model attention. For a
genuine accuracy gain, fine-tune on the logged corrections (a real training signal),
which is exactly why the feedback is logged.

---

## Accuracy reality check (≥97% target)

Verified, leakage-clean numbers today: **94.9%** (B2) / **94.6%** (fusion). The
two-source decision fusion may nudge this, but ≥97% is **not** deliverable from these
architectural additions alone on an honest split. The evidence-based route to ≥97%:
1. relabel the audit-flagged SARTAJ gliomas (biggest lever), 2. train + fuse the
two-stage models, 3. EfficientNet-B3 @300, 4. fine-tune on clinician-corrected cases.
Presenting ≥97% without these would require the leaky unified-benchmark protocol the
reference papers use — which we explicitly avoid.

---

## Latency & visual-drift refactor (2026-06-24)

- **Visual drift fixed:** Standard Grad-CAM + `max·0.5` hard energy thresholding
  replaces Grad-CAM++ on the default path (overlay + segmentation seed), so the
  hotspot stays in the tumor core. Segmentation coverage on the meningioma demo
  dropped to a tight ~17% with method `gradcam-hardthresh-grabcut`.
- **Skull-strip / neck-artifact removal** (`preprocessing.skull_strip`): Otsu →
  morphological close+open (11×11 ellipse) → largest filled contour → hard
  element-wise mask, with a safety guard (falls back to raw if the mask covers
  <5% or >98% of the frame). Wired into `pipeline` as `skull_strip=True` (default).
  **Evidence-based default:** an A/B test on 80 held-out images showed stripping is
  neutral-to-positive for classification (raw 93.8% → stripped **95.0%**, guard
  never misfired), so it does not introduce the train/inference mismatch that was
  the risk. Additionally the **Grad-CAM heatmap is always brain-masked** (zeroed
  outside the intracranial region), which removes neck/spine drift on sagittal
  slices regardless of the input-strip flag.
- **Latency:** (1) Grad-CAM++ dropped from the default graph → 1 backward pass
  instead of 3; (2) **process-wide model cache** (`registry._MODEL_CACHE`) holds
  weights statically, so a new pipeline instance does 0 reloads; (3) the image is
  decoded once per scan and preprocessing is cached per (size, rescale), with the
  primary input reused by the XAI stage. Measured: cold scan 4.9 s → warm scan
  1.6 s (~3×) on CPU; model loading eliminated after the first scan.

---

## Peer-reviewer recommendations (to make the paper "unrejectable")

Acting as an aggressive IEEE / Lancet Digital Health reviewer, the three highest-
leverage additions next — each with a concrete injection point:

### R1. Probability calibration + selective prediction (abstention)  *(highest ROI)*
Clinical-AI reviewers reject uncalibrated classifiers. Add **temperature scaling**
fit on the validation split, report **ECE / Brier / reliability diagram**, and a
**risk-coverage curve** with a "defer to radiologist" threshold (selective
prediction). Reframes "94.9% accuracy" as "94.9% @ full coverage, ~99% @ 80%
coverage, ECE 0.03" — a far stronger clinical-safety story.
*Inject:* `braintumor/calibration.py` — `fit_temperature(val_logits, y)`,
`expected_calibration_error(...)`, and an `abstain_if(conf < τ)` hook in
`pipeline.analyze`. No retraining required (only a forward pass over val).

### R2. Uncertainty quantification (MC-Dropout + deep-ensemble disagreement)
Single-point softmax ≠ uncertainty. Run **N MC-Dropout** forward passes (enable
dropout at inference) to get predictive **entropy** and **mutual information**
(epistemic vs aleatoric), and combine with the existing 2-model ensemble
disagreement. Flag high-uncertainty / OOD scans for review.
*Inject:* `pipeline.predict_with_uncertainty(img, n=20)` → mean probs + entropy +
ensemble variance; surface the uncertainty band in the GUI and report.

### R3. External / patient-level validation + conformal prediction
The dataset's biggest weakness (which reviewers WILL attack) is the image-level,
non-patient-split unified benchmark. Two moves: (a) evaluate on an **external**
brain-MRI source (and group-aware splitting if patient IDs become available) to
demonstrate generalization; (b) add **split-conformal prediction** for a
distribution-free **coverage guarantee** (e.g. 95% prediction sets) — a rigorous,
hard-to-reject statistical claim. Pairs naturally with R1/R2.
*Inject:* `braintumor/conformal.py` — nonconformity scores on a calibration split
→ prediction sets at a chosen α; plus an `evaluate_external(dataset_dir)` harness.

(Bonus, for the segmentation claim: report **Dice/IoU** of the Attention U-Net on a
small hand-annotated held-out subset; without it, keep calling the mask "weak".)

---

## Sagittal-stability refactor (2026-06-24)

Three targeted fixes for instability on sagittal slices:

1. **XAI locked to classic Grad-CAM** (`xai.XAI_METHOD = "grad-cam"`). Every model
   and ensemble pathway uses standard Grad-CAM; the UI/report label never toggles to
   "Grad-CAM++". `compute_gradcam_plus_plus` stays in `xai.py` for offline comparison
   only, off the default graph. (Verified: `xai_summary.method == "grad-cam"` for all
   tumor classes.)

2. **Anatomical Core-Seed Locking** (`segmentation.segment_tumor`). Replaces soft
   wide-area heatmap thresholding with: (i) restrict Grad-CAM to inside the brain
   mask so neck/spine pixels cannot win; (ii) find the single **peak activation
   pixel in-brain**; (iii) keep only the **connected high-energy blob containing
   that peak** (distant neck blobs are discarded); (iv) GrabCut hard-initialized
   from that core, with everything outside the seed box forced to background and the
   result clamped to brain ∩ seed-box. The coverage denominator is the **filled-brain
   pixel count**, so coverage is mathematically bounded to ≤100% — the absurd "101.5%
   of brain" is impossible by construction. Method tag: `gradcam-coreseed-grabcut`.

3. **Online clinician correction — implemented SAFELY, with an honest result.**
   `clinical_feedback.online_correction_update` + `pipeline.apply_session_correction`
   / `reset_session`. It clones the model (the process cache stays **pristine** —
   verified weights-identical after a session update), unfreezes only the head,
   and runs a 1e-5 micro-update toward the **corrected class label** (a classifier
   cannot backprop a paint mask), fully logged and reversible.
   **Empirical finding (important):** at clinically-safe settings the per-slice
   update barely moves the prediction (|Δp_target| ≈ 0.01-0.02, even with the last
   block unfrozen). "Instant weight memorization" is therefore not a real capability
   at safe hyperparameters — moving the model meaningfully requires aggressive
   settings that cause catastrophic forgetting. **The correct production path is
   OFFLINE BATCH fine-tuning on the accumulated `clinical_feedback/` corrections**
   (classifier) + **Attention-U-Net training on the accumulated masks** (true spatial
   memorization). The online pass is shipped as an opt-in, session-scoped,
   reversible interactive aid only.
