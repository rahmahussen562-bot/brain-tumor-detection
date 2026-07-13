# Model Benchmarking Report

All numbers below are from the **held-out test split** (an untouched 50% of the
`Testing/` folder, stratified, seed-fixed) using the honest evaluation harness in
`braintumor.evaluate` (plain + Test-Time Augmentation). The dataset is perfectly
class-balanced, so accuracy is a faithful summary statistic.

## 1. Model inventory

| Model | Arch | Params | Input | Classes | Test acc | Macro F1 | Macro AUC | CPU latency¹ |
|---|---|---:|---:|---|---:|---:|---:|---:|
| `effnet_b2_4c_clean` | EfficientNetB2 | 7,955,069 | 260 | 4 | **94.9%** | 0.948 | 0.988 | 74 ms |
| `fusion_eff_xcep_4c_clean` | EffNetB2 + Xception (late fusion) | ~30M | 260 | 4 | 94.6% (TTA) | 0.945 | 0.988 | ~165 ms (sum) |
| `brain_tumor_efficientnet` (baseline) | EfficientNetB0 | 4,219,175 | 224 | 4 | ~90% | ~0.90 | ~0.98 | 59 ms |
| `brain_tumor_model` | Xception (/255) | 21,124,268 | 299 | 4 | ~90% | ~0.90 | ~0.98 | 89 ms |
| `brain_tumor_efficientnet_3class` | EfficientNetB0 | 4,219,046 | 224 | 3 | ~93% | — | — | 59 ms |
| 5-fold CV (EfficientNetB0) | — | 4.2M | 224 | 4 | 92.75% ± 0.61% | 0.927 | 0.992 | — |

¹ Mean single-image `model.predict` wall-time on CPU (Python 3.11 / TF 2.18, this
machine), measured over 8 images after a warm-up call. Includes per-call Python
overhead, so batched throughput is higher; the *relative* ordering (B0 < B2 <
Xception, scaling with params × input area) is the takeaway. The fusion figure is
the sum of its two backbones run sequentially.

> The fusion model is loaded via `braintumor.fusion.load_fusion_model` (rebuild
> architecture + load weights), which works around the bare-`Lambda` preprocess
> layers Keras 3 cannot deserialize directly. It is verified to predict correctly
> and now participates in the live decision-fusion ensemble.

## 2. Per-model analysis

### EfficientNetB2 — `effnet_b2_4c_clean` ★ best single model
- **Architecture:** EfficientNetB2 backbone (compound-scaled MBConv), GAP → BN →
  Dropout(0.3) → Dense(128, relu) → Dropout(0.25) → Dense(4, softmax). Two-phase
  training (frozen head warmup, then block-aware unfreeze from block5, BN frozen),
  class weights, label smoothing 0.05, 1 audit-flagged glioma quarantined.
- **Metrics:** acc 94.875%, precision 0.951, recall 0.949, F1 0.948, AUC 0.988
  (plain and TTA nearly identical → already well-calibrated, low variance).
- **Strengths:** best accuracy/parameter trade-off; 260px native resolution helps
  the hard glioma/meningioma boundary and smaller lesions; faithful Grad-CAM tap
  (`top_activation`).
- **Weaknesses:** residual glioma↔meningioma confusion driven by dataset label
  noise, not architecture; 260px increases inference cost vs B0.

### Dual-backbone fusion — `fusion_eff_xcep_4c_clean`
- **Architecture:** EfficientNetB2 + Xception, each GAP-pooled, concatenated →
  BN → Dropout(0.5) → Dense(256) → Dropout(0.3) → softmax. Mirrors the reference
  paper's late-fusion design with a trainable head instead of KNN.
- **Metrics:** acc 94.625% (TTA), F1 0.945, AUC 0.988.
- **Strengths:** complementary backbones add robustness; competitive with B2.
- **Weaknesses:** ~4× the parameters of B2 for no accuracy gain here; serialization
  issue blocks reload; heavier inference.

### EfficientNetB0 — `brain_tumor_efficientnet` (baseline)
- **Architecture:** same head on a B0 backbone at 224px.
- **Metrics:** ~90% test accuracy; the documented bottleneck is **glioma recall
  ≈ 0.68** (gliomas predicted as meningioma).
- **Strengths:** smallest/fastest (4.2M params); strong accuracy-per-FLOP.
- **Weaknesses:** lowest resolution and capacity → most exposed to the label-noise
  boundary; see `BASELINE_REPORT.md`.

### Xception — `brain_tumor_model`
- **Architecture:** Xception backbone (depthwise-separable convs), trained with a
  /255 rescale (note: different preprocessing from the EfficientNet family — the
  registry tracks this so inference scales correctly).
- **Metrics:** ~90%, same glioma-recall signature.
- **Strengths:** strong texture features; good Grad-CAM localization
  (`block14_sepconv2_act`).
- **Weaknesses:** 21M params (5× B2) for no accuracy advantage; most expensive.

### EfficientNetB0 3-class — `brain_tumor_efficientnet_3class`
- Tumor-subtype classifier (glioma/meningioma/pituitary), used as the stage-2 head
  of a hierarchical pipeline. Pituitary is near-perfectly separable; the
  glioma/meningioma pair carries essentially all of the error.

## 3. Ranking & recommendation

1. **EfficientNetB2 (cleaned)** — best accuracy, best size/accuracy trade-off → **primary production model**.
2. **Fusion** — equal accuracy, more cost → keep as a robustness ensemble member once re-saved.
3. **EfficientNetB0** — best baseline / fastest → good for edge/CPU demos.
4. **Xception** — strong but over-parameterized → keep for Grad-CAM diversity only.

**Cross-model conclusion:** every architecture plateaus at the *same* glioma↔meningioma
error. That uniformity across very different backbones is the fingerprint of **data
label noise**, not model capacity — so the highest-leverage next step is data
integrity (see `MODEL_IMPROVEMENT.md`), not a bigger network.
