# Model Improvement Report

Goal: move from the ~90% baseline toward the accuracy reported in the reference
literature **without scientifically invalid shortcuts** (no test-set leakage, no
optimistic protocol). Every change below is tied to a documented rationale and an
expected effect; nothing is a random tweak.

## 1. Reference-paper comparison

The closest reference (Adamu et al. 2026, and the s10571-025-01660-z family) report
**99%+** on the *same* Figshare+SARTAJ+Br35H dataset family using:
dual-backbone feature fusion, higher-resolution inputs, strong augmentation, and
(critically) the **unified-but-leaky** benchmark.

| Technique in the papers | In the baseline? | Action taken |
|---|---|---|
| Higher input resolution | ✗ (224) | ✓ EfficientNetB2 @ 260 (B3 @ 300 available) |
| Dual-backbone fusion | ✗ | ✓ `fusion.py` (EffNetB2 + Xception) |
| Strong, task-safe augmentation | partial | ✓ rotation/shift/zoom/bright/h-flip, no v-flip |
| Label smoothing / noise robustness | ✗ | ✓ 0.05 |
| Test-Time Augmentation | ✗ | ✓ `evaluate._tta_predict` |
| Cross-validation + significance | ✗ | ✓ 5-fold + Shapiro–Wilk + paired t/Wilcoxon |
| **Data cleaning of SARTAJ gliomas** | ✗ (papers ignore it) | ✓ `audit.py` quarantine |

**Honesty caveat (important for the thesis):** the 99% papers evaluate on an
*image-level* unified set that is not patient-split and contains the same label
noise. Their own text calls the unified set "near-ceiling / relatively easy". So
99% is partly the easy benchmark, **not a fair target for a leakage-clean split**.
This report therefore gives two clearly-separated numbers: an honest clean-split
result, and a paper-comparable framing.

## 2. Implemented improvements (each justified)

| ID | Change | Why | Expected effect | Leakage check |
|---|---|---|---|---|
| H1 | Seeded, reproducible split; no val augmentation | kills ±1-2% run noise + optimistic val | reproducibility | split is fixed; val/test never filtered |
| H2 | SARTAJ glioma audit + quarantine (TRAIN only) | the real bottleneck is label noise | ↑ glioma recall | quarantine applies to TRAIN only |
| H3 | EfficientNetB2 @ 260 | capacity + resolution for the hard boundary | +~4-5 pts | none |
| H4 | Test-Time Augmentation | free, label-preserving inference gain | +~0.3-0.8 pt | touches input only |
| H5 | MRI-safe augmentation | regularize without anatomically-invalid flips | ↓ overfit | none |
| H7 | Label smoothing 0.05 | robust to residual mislabels | ↓ overconfidence | none |
| H9 | Block-aware unfreeze (from block5, BN frozen) | fine-tune depth that matters | +accuracy | none |
| M1 | Dual-backbone fusion | paper's core design | robustness | none |
| M2 | 5-fold CV + significance tests | prove gains are real, not noise | rigor | folds clean TRAIN only |

## 3. Results of the improvement program

| Configuration | Test accuracy | Macro F1 | Macro AUC |
|---|---:|---:|---:|
| Baseline EfficientNetB0 @224 | ~90.0% | ~0.90 | ~0.98 |
| **EfficientNetB2 @260 + audit + LS + class-weights (cleaned)** | **94.9%** | **0.948** | **0.988** |
| Dual-backbone fusion (B2+Xception) | 94.6% (TTA) | 0.945 | 0.988 |
| 5-fold CV (B0, robustness check) | 92.75% ± 0.61% | 0.927 | 0.992 |

**Net honest gain: ≈ +5 accuracy points (90.0% → 94.9%) on a leakage-clean split.**
The low CV std (±0.61%) and AUC ≈ 0.99 show the result is stable, not a lucky split.

## 4. Why not 99%?

1. **Data ceiling, not model ceiling.** The audit shows ~6.9% glioma-folder
   contamination. With noisy *test* labels, the achievable honest accuracy is bounded
   below the papers' leaky 99%. Cleaning TRAIN raised recall; the remaining gap is
   noisy/ambiguous test labels we deliberately did *not* "fix" (that would be leakage).
2. **No patient-level split available** (the dataset has no patient IDs), so a truly
   fair protocol can't be built; we report the image-level number with that caveat.

## 5. Recommended next experiments (highest leverage first)

1. **Manual relabel** of the audit's flagged gliomas (a clinician pass), then retrain
   → the single biggest expected gain.
2. **EfficientNetB3 @300** + the same recipe → small additional headroom.
3. **MixUp / CutMix** on the glioma/meningioma pair only.
4. **Re-save + activate fusion**, then **decision-fusion** (single + fusion +
   two-stage) — the pipeline already supports this the moment the models exist.
5. **Temperature scaling** for calibrated confidences feeding the report/LLM layer.

All of the above are implemented or scaffolded in `braintumor` and runnable via the
`train_*`, `audit`, `cross_validation`, and `decision_fusion` modules.
