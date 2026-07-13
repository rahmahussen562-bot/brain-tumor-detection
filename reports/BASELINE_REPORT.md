# Baseline Model Report

## 1. Baseline architecture

The project baseline is a **transfer-learning EfficientNetB0** classifier:

```
Input(224×224×3, raw [0,255] — EfficientNet normalizes internally)
  → EfficientNetB0 (ImageNet weights, include_top=False)
  → GlobalAveragePooling2D
  → BatchNormalization
  → Dropout(0.3)
  → Dense(128, ReLU)
  → Dropout(0.25)
  → Dense(4, softmax)      # glioma / meningioma / notumor / pituitary
```

- **Parameters:** 4,219,175 (≈4.0M backbone + a small head).
- **Training:** two-phase transfer learning — (1) freeze the backbone and warm up
  the head (Adam 1e-3), (2) unfreeze the top layers and fine-tune (Adam 1e-5),
  with EarlyStopping + ReduceLROnPlateau. BatchNorm kept frozen during fine-tuning.
- **Data:** `Datasets/archive (2)` — 5600 train, 800 val, 800 test (balanced).

## 2. Baseline performance

| Metric | Value |
|---|---|
| Test accuracy | ≈ 90% |
| Macro AUC | ≈ 0.98 |
| 5-fold CV accuracy | 92.75% ± 0.61% (image-level folds) |
| **glioma recall** | **≈ 0.68** ← the limiting factor |
| meningioma precision | ≈ 0.77 |

Pituitary and notumor are classified almost perfectly; the entire error budget is
concentrated in **gliomas being predicted as meningioma**.

## 3. Limitations

1. **Glioma/meningioma confusion (dominant).** On a *perfectly balanced* dataset, a
   recall hole this large in exactly one class is the signature of **label noise**,
   not class imbalance. This is the known SARTAJ glioma contamination in the
   Figshare+SARTAJ+Br35H union (the project's audit measured **6.9%** of
   glioma-folder training images being confidently predicted as meningioma).
2. **Low input resolution (224px).** Smaller lesions and fine glioma/meningioma
   texture cues are under-resolved relative to B2's 260px / B3's 300px.
3. **Limited capacity.** B0 is the smallest EfficientNet; it has the least headroom
   to separate the hardest boundary.
4. **No data-cleaning, no TTA, no calibration** in the original recipe → run-to-run
   variance and no free inference-time accuracy.
5. **Evaluation protocol gaps.** The original notebook used an unseeded split and
   (in one section) augmented the validation generator, making numbers slightly
   optimistic and non-reproducible. Fixed in `braintumor.data` / `evaluate`.

## 4. Why improvements were needed

The baseline is a solid ~90% transfer-learning model, but it is **capped by data
quality and protocol**, not by being "almost good enough". Pushing accuracy
honestly therefore required, in priority order:

1. **Data integrity** — flag/quarantine the noisy SARTAJ gliomas (TRAIN only, so the
   test set stays an honest generalization test). → `braintumor.audit`.
2. **More capacity at higher resolution** — EfficientNetB2 @ 260px. → +~5 points
   (90% → 94.9%).
3. **Regularization for residual noise** — label smoothing 0.05, MRI-safe
   augmentation, class weighting.
4. **Honest, reproducible evaluation** — seeded split, no val augmentation, TTA,
   5-fold CV with significance testing.

These are documented and implemented in `MODEL_IMPROVEMENT.md` and the
`braintumor.train_*` modules. The cleaned EfficientNetB2 is the result and the
shipped production model.
