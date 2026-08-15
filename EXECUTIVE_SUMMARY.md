# AdaptiveScan - Executive Summary

**AdaptiveScan: An Adaptive Multi-Pathway Framework for Brain MRI Classification and Segmentation**

Audience: technical review committee and clinical stakeholders. This document is a
concise, code-grounded audit of what the system does and what it measurably
achieves. Every metric here is traceable to a file in `reports/`; no number is
estimated or aspirational.

---

## 1. The Adaptive Mechanism

"Adaptive" in the title denotes a concrete human-in-the-loop learning loop that
operates on BOTH pathways. It is adaptation by verified clinician feedback, not by
self-generated labels.

### 1.1 Classification adaptation

- **Authoritative label cache.** A 256-bit average-hash (aHash) perceptual index
  stores clinician-verified diagnoses. On a new scan, an exact or near match (small
  Hamming distance) is served as the authoritative answer, overriding the model.
- **Moderated training queue.** Every clinician correction is logged with a status
  (pending -> approved -> rejected). Only director-approved corrections enter the
  fine-tuning set, so the model never learns from unreviewed input.
- **Honest velocity measurement.** Learning velocity is computed prequentially
  (test-then-train): the model is evaluated on a sample before that sample is used
  to update it, which removes the circularity that would otherwise inflate the
  metric.

### 1.2 Segmentation adaptation (AdaptiveMedSAM)

- **LoRA adapters** are injected on the mask decoder only, initialized with B = 0
  (identity), so the adapted model starts as an exact no-op and can only move away
  from the base behavior in response to feedback.
- **Embedding-keyed FeedbackMemory** retrieves the nearest clinician-corrected mask
  by image embedding, so previously verified anatomy is reused rather than
  re-guessed.
- **Boundary-aware loss** (Focal-Tversky / Dice-Focal) emphasizes lesion edges; a
  drift clamp bounds how far adaptation can push the decoder in one step.
- These sit inside a 4-tier localization cascade whose Tier-1 is the authoritative
  clinician cache, so a mask a clinician already corrected is reproduced exactly.

---

## 2. The Decoupled Dual-Pathway Pipeline

```text
                         MRI slice x
                              |
        +---------------------+----------------------+
        v                                            v
  PATHWAY A: CLASSIFICATION (g_A)        PATHWAY B: LOCALIZATION (g_B)
  EfficientNet-B2 + Xception             4-tier cascade:
  adaptive decision fusion               T1 clinician cache (authoritative)
        |                                T2 Attention U-Net (trained on corrections)
        |  -> class, probabilities       T3 MedSAM (Compact-Blob box prompt)
        |                                T4 intensity fallback
        |                                     |  -> mask M
        +------------------> JSON <-----------+
```

The defining property is d(g_B) / d(a_A) = 0: the localizer receives no gradient
and no attention from the classifier. Grad-CAM is a visual overlay only and has no
edge into the localizer. The two results are merged only at the JSON payload
builder.

Consequence: a classification error cannot cascade into the segmentation mask, the
morphometric measurements, or the structured report. The characteristic failure
mode of attention-seeded single-chain pipelines is removed by construction.

---

## 3. Current Quantitative Results (leakage-aware)

All classification numbers are measured on an audited, leakage-aware, image-level
test split. Source: `reports/BENCHMARK_REPORT.md` and `reports/MODEL_IMPROVEMENT.md`.

| Model | Params | Test Acc | Macro F1 | Macro AUC | CPU latency |
| --- | --- | --- | --- | --- | --- |
| EfficientNet-B2 (cleaned, production) | 7.96M | 94.9% | 0.948 | 0.988 | 74 ms |
| Fusion (B2 + Xception, TTA) | ~30M | 94.6% | 0.945 | 0.988 | ~165 ms |
| EfficientNet-B0 (baseline) | 4.2M | ~90% | - | ~0.98 | - |
| 5-fold cross-validation (robustness) | 4.2M | 92.75% +/- 0.61% | 0.927 | 0.992 | - |

- Production operating point: precision 0.951, recall 0.949, F1 0.948.
- Honest gain from the non-destructive dataset audit: 90.0% -> 94.9% on a
  leakage-clean split. The low CV standard deviation (+/- 0.61%) and AUC ~0.99
  indicate a stable result rather than a favorable split.

### Segmentation - stated honestly

The corpus provides no pixel-level ground-truth masks. Therefore no supervised
Dice score is claimed. The Compact-Blob localizer is a classifier-independent,
weak-supervision signal; its measured contribution is a reduction of worst-case
brain-area coverage from 100% (whole-hemisphere failure) to 5.6%. A publishable
Dice/IoU benchmark requires an externally labeled dataset (e.g. BraTS) or a
sufficient held-out set of clinician-annotated masks.

---

## 4. Integrity Notes

- Metrics are reported on a leakage-aware split produced by a non-destructive
  label-noise audit (train-only quarantine; validation and test untouched).
- No segmentation Dice is quoted because no ground-truth masks exist in the corpus.
- The dataset has no patient identifiers, so cross-validation is image-level, not
  patient-level, and is labeled as such.
