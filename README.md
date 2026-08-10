# MindScan

### A Decoupled Multi-Pathway Brain-Tumor MRI System — Classification, Weakly-Supervised Localization, and Human-in-the-Loop Clinical Reporting

![Python](https://img.shields.io/badge/Python-3.11-3776AB)
![TensorFlow](https://img.shields.io/badge/TensorFlow-2.18-FF6F00)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688)
![Streamlit](https://img.shields.io/badge/Streamlit-frontend-FF4B4B)
![Status](https://img.shields.io/badge/status-research%20prototype-blue)
![License](https://img.shields.io/badge/license-academic-lightgrey)

MindScan turns a single brain-MRI slice into a full, auditable clinical-support
record: a tumor-type classification, a lesion localization mask, an explainability
overlay, quantitative morphometry, and a structured multi-model report. Its
defining design choice is that **classification and localization run as two
independent pathways** and are merged only at the output — so a mistake in one
never cascades into the other.

> **Clinical value proposition.** Coupled AI pipelines seed segmentation from the
> classifier's attention map, so when the classifier drifts (for example, onto
> hyperintense neck tissue on a sagittal slice) the error contaminates the mask,
> the measurements, and the report at once. MindScan **eliminates this attention
> cascade by construction**, exposes segmentation as a standalone, correctable
> service, and keeps a clinician in the loop with a live brush canvas whose every
> correction is measured, archived, and learned from.

> **Research/educational tool — not a medical device.** Every output carries a
> non-diagnostic disclaimer; all predictions and masks must be confirmed by a
> qualified clinician.

---

## Highlights

| Capability | Result |
|---|---|
| Classification accuracy (EfficientNet-B2, cleaned) | **94.9%** test (macro F1 **0.948**, macro AUC **0.988**) |
| Robustness (5-fold cross-validation) | **92.75% ± 0.61%** (AUC 0.992) |
| Honest gain from data audit | **90.0% → 94.9%** on a leakage-clean split |
| Localization | 4-tier, classifier-independent; worst-case brain coverage **100% → 5.6%** |
| Human-in-the-loop | Streamlit brush canvas → real-time Dice/IoU → clinical registry |
| Deployment | Unified FastAPI backend + Streamlit frontend (one service) |

---

## System Architecture

Two pathways start from the same slice, share **no** intermediate state, and are
merged only inside a JSON payload builder. Grad-CAM is a visual overlay with no
edge into the localizer.

```
                                MRI slice x
                                     |
             +-----------------------+------------------------+
             v                                                v
   PATHWAY A: CLASSIFICATION                     PATHWAY B: 4-TIER LOCALIZATION
   EfficientNet-B2  +  Xception                  T1  clinician aHash cache  (authoritative)
        late fusion (GAP+concat)                 T2  Attention U-Net (trained on corrections)
              |                                  T3  MedSAM  <- Compact-Blob box
     adaptive decision fusion                    T4  intensity fallback
              |   -> y^, p*                              |  first valid tier wins -> mask M
              |                                          |
              +----------------> JSON payload <----------+
                                     |
                        +------------+------------+
                        v                         v
                 multi-LLM report          clinical registry (DB)
```

### Unified web application (production)

```
+------------------------------------------------------------+
|                   CLINICIAN'S BROWSER                       |
|   Streamlit UI  (single public port)                        |
|   - MRI upload         - brush canvas (ground-truth mask)   |
|   - Grad-CAM overlay   - probabilities / report / co-pilot  |
+---------------------------+--------------------------------+
                            |  HTTP  (JSON + base64 PNG masks)
                            v  MINDSCAN_API = localhost:8000
+------------------------------------------------------------+
|                     FASTAPI  BACKEND                        |
|   POST /api/evaluate-segmentation   GET /health             |
|   GET  /api/segmentation-report     GET /api/learning-      |
|                                          velocity           |
|   mask decode -> NN-align -> Dice / IoU / Prec / Recall     |
+-------------+-----------------------------+----------------+
              |                             |
              v                             v
+---------------------------+   +----------------------------+
|  AI MODELS  (Pathway A/B) |   |  CLINICAL REGISTRY  (DB)   |
|  EfficientNet-B2 + Xcep.  |   |  registry.json:            |
|  Attn U-Net / MedSAM      |   |   patient_id, model_used,  |
|  Compact-Blob localizer   |   |   metrics, success, time   |
|  process-wide model cache |   |  aHash mask cache (PNG)    |
|                           |   |  scans + LLM reports       |
+---------------------------+   +----------------------------+
```

**The clinical registry** archives every interaction for audit and longitudinal
tracking: each evaluation appends a record (`patient_id`, `model_used`,
neck/skull flag, the four overlap metrics, success flag, timestamp);
clinician-verified masks are stored in a perceptual-hash-keyed cache; and scans
and final reports are retained alongside. The store is a structured file-based
registry today (JSON + image cache) that maps directly onto a relational schema
(patients, scans, masks, evaluations, reports) for a hospital-grade deployment.

---

## Performance

### Classification benchmark (image-level test split, 800 images)

| Model | Input | Params | Test acc | Macro F1 | Macro AUC | CPU latency |
|---|---|---|---|---|---|---|
| **EfficientNet-B2 (cleaned)** | 260 | 7.96M | **94.9%** | **0.948** | **0.988** | 74 ms |
| Fusion (B2 + Xception, TTA) | 260 | ~32M | 94.6% | 0.945 | 0.988 | — |
| EfficientNet-B0 (baseline) | 224 | 4.2M | ~90% | — | ~0.98 | — |
| Xception (baseline) | 299 | 21M | ~90% | — | — | — |
| **5-fold CV (B0, robustness)** | 224 | 4.2M | **92.75% ± 0.61%** | 0.927 | 0.992 | — |

Detailed operating point of the production model: **precision 0.951, recall
0.949, F1 0.948**.

### Ablations and abstention

| Configuration | Test accuracy |
|---|---|
| Baseline (no audit) | ~90.0% |
| + SARTAJ audit + quarantine (train only) + label smoothing + class weights | **94.9%** |
| Raw input | 93.8% |
| + Otsu skull-strip (A/B on 80 images) | 95.0% |
| Full coverage | 94.9% |
| Abstain below confidence (80% coverage) | ~99% |
| Accuracy vs. tumor size (150 cases, overall) | 92.7% |

### Localization behavior (geometry, no ground-truth masks in corpus)

| Class | Typical brain-coverage of Compact-Blob box |
|---|---|
| Meningioma | ~5–7% |
| Glioma | 3–38% (wider size range) |
| Pituitary | ~2–3% |

The Compact-Blob localizer removed the two catastrophic failure modes of a naive
global threshold: worst-case brain coverage fell from **100%** (whole-hemisphere
mask) to **5.6%**, and the degenerate point-collapse mask was eliminated.

### Learning-velocity telemetry (instrument verification — synthetic, **not** clinical data)

The evaluation engine tracks how fast the system aligns to clinician corrections.
The trace below is the engine's **actual output on a controlled synthetic
correction sequence**, used to verify the instrument before clinical data
collection. It is explicitly not a clinical result.

| Evaluation | Dice | IoU | Step Δ |
|---|---|---|---|
| Eval-01 | 0.525 | 0.356 | — |
| Eval-02 | 0.775 | 0.633 | +0.250 |
| Eval-03 | 0.875 | 0.778 | +0.100 |
| Eval-04 | 0.925 | 0.860 | +0.050 |
| Eval-05 | 0.975 | 0.951 | +0.050 |

Mean velocity **ν = +0.1125**, net gain **+0.450**, improving = **true**. Success
threshold is **Dice ≥ 0.70**. The Dice/IoU engine matches the MONAI reference to
numerical precision.

---

## Scientific Integrity & Clinical Framing

We report what is real and state clearly what is not established:

- **Residual glioma recall ≈ 0.68.** On a *perfectly class-balanced* corpus, a
  recall deficit confined to one class is the signature of **label noise**, not
  model capacity — the well-known SARTAJ glioma contamination (gliomas mislabeled
  as meningioma; meningioma precision ≈ 0.77). Our audit measured **6.9%**
  contamination in the glioma training folder and quarantined it from **train
  only**; val/test are never filtered.
- **Image-level, not patient-level split.** The source data carry no patient
  identifiers, so we report an explicitly image-level protocol and **do not**
  claim the near-ceiling ~99% figures seen elsewhere on this corpus family, which
  are typically obtained without a noise audit and without a patient-level split.
- **Localization is a weak, not clinically validated, signal.** The corpus has no
  pixel-level masks; Compact-Blob is a principled heuristic and the MedSAM prompt
  is an intensity-driven estimate, not a validated segmentation.
- **Single-slice morphometry** (area, ellipsoidal volume estimate) is an
  approximation, not a volumetric measurement.

---

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Start the FastAPI evaluator (internal API, port 8000)
uvicorn api.main:app --host 0.0.0.0 --port 8000

# 3. In a second terminal, start the Streamlit app (talks to the API)
#    MINDSCAN_API defaults to http://localhost:8000
streamlit run streamlit_app.py
```

Or run both as one unified service (used for cloud deployment):

```bash
bash start.sh          # launches uvicorn in the background + Streamlit on $PORT
```

### Cloud deployment (Render)

The repo ships a `render.yaml` blueprint and `start.sh`:

| Field | Value |
|---|---|
| Build Command | `pip install -r requirements.txt` |
| Start Command | `bash start.sh` |
| Env var | `MINDSCAN_API = http://localhost:8000` |

The FastAPI backend runs on an internal port; Streamlit binds Render's public
`$PORT` and reaches the API locally. Live TensorFlow inference and the trained
model files require a heavier instance and the (gitignored) weights.

---

## Repository Layout

| Path | What it is |
|---|---|
| `streamlit_app.py` | Human-in-the-loop web frontend (brush canvas, overlays, co-pilot). |
| `api/` | FastAPI backend: segmentation evaluation, reports, learning velocity. |
| `braintumor/` | Production package (classification, XAI, localization, seg-eval, pipeline). |
| `paper/` | IEEE conference manuscript (`main.tex`) + figures. |
| `reports/` | Benchmark, baseline, model-improvement, EDA, tumor-size logs. |
| `notebooks/` | EDA + the authoritative training & dataset-audit notebook. |
| `start.sh`, `render.yaml` | Unified two-process deployment. |
| `requirements.txt` | Runtime dependencies. |

### Key modules (`braintumor/`)

| Module | Role |
|---|---|
| `pipeline` | Master orchestrator (decoupled two-pathway analysis). |
| `registry` | Auto-discovers and loads the best model per role. |
| `fusion`, `decision_fusion`, `two_stage` | Late fusion + adaptive decision fusion. |
| `audit` | Non-destructive SARTAJ label-noise audit (train-only quarantine). |
| `segmentation`, `segmentation_sam` | Attention U-Net + MedSAM + Compact-Blob localizer. |
| `seg_eval` | Dice/IoU/precision/recall engine, registry, learning velocity. |
| `clinical_feedback` | Perceptual-hash mask cache + human-in-the-loop corrections. |
| `xai`, `tumor_analysis`, `llm_reporter` | Grad-CAM, morphometry, multi-LLM reporting. |

---

## Reproduce the Metrics

```bash
python -m braintumor.audit                       # flag noisy gliomas (writes a quarantine CSV)
python -m braintumor.train_4class --variant b2   # train the primary model
python -m braintumor.cross_validation            # 5-fold CV + significance
python -m braintumor.evaluate                    # test-set metrics + TTA
```

The classification numbers above are recorded in `reports/BENCHMARK_REPORT.md`,
`reports/BASELINE_REPORT.md`, and `reports/MODEL_IMPROVEMENT.md`.

---

## Citation

If you reference this work, please cite the accompanying manuscript
(`paper/main.tex`):

```
MindScan: A Decoupled Parallel Multi-Pathway Architecture for Resilient
Brain-Tumor MRI Classification, Weakly-Supervised Localization, and
Human-in-the-Loop Clinical Reporting. DEPI / EUI, 2026.
```

---

*MindScan is a research and educational prototype. It is not a medical device and
must not be used for diagnosis. All predictions and masks require confirmation by
a qualified clinician.*
#   M i n d s c a n - b r a i n - T u m o r  
 