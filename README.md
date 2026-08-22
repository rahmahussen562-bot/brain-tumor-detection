
# AdaptiveScan: An Adaptive Multi-Pathway Framework for Brain MRI Classification and Segmentation

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-2.x-EE4C2C?logo=pytorch&logoColor=white)
![TensorFlow](https://img.shields.io/badge/TensorFlow-2.18-FF6F00?logo=tensorflow&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-frontend-FF4B4B?logo=streamlit&logoColor=white)
![License](https://img.shields.io/github/license/kahledawad2019-netizen/Mindscan-brain-Tumor)
![Repo size](https://img.shields.io/github/repo-size/kahledawad2019-netizen/Mindscan-brain-Tumor)
![Build](https://img.shields.io/github/actions/workflow/status/kahledawad2019-netizen/Mindscan-brain-Tumor/ci.yml?label=build)

A decoupled, explainable clinical-decision-support framework that turns a single brain-MRI slice into an auditable record: a tumor-type classification, an explainability overlay, a lesion-localization mask, quantitative morphometry, and a structured clinical report. Classification and localization run as two independent pathways and are merged only at the output, so an error in one never cascades into the other.


https://github.com/user-attachments/assets/6b449515-0d78-424a-81df-f81ad2641e00

> **Research and educational framework. It is NOT a medical device.**
> Every output carries a non-diagnostic disclaimer; all predictions and masks must be confirmed by a qualified clinician.

---

## Executive Summary

AdaptiveScan is engineered for a dual audience.

- **Technical Committee Rigor:** a transparent, decoupled architecture; Grad-CAM and Grad-CAM++ explainability; Attention-U-Net attention gates; and an honest, leakage-aware evaluation protocol built on a non-destructive dataset audit.
- **Clinical ROI:** fast diagnostic assistance across four tumor categories, a human-in-the-loop correction workflow that accelerates review and preserves expert corrections, and structured reporting with one-click PDF export.

The defining design choice is **architectural decoupling**. Conventional pipelines reuse the classifier's attention to seed segmentation, so a classifier error contaminates the mask, the measurements, and the report at once. AdaptiveScan removes that "attention cascade" by construction.

---

## Key Features

| Feature | Technical Implementation | Clinical Value |
| --- | --- | --- |
| Tumor-type classification | EfficientNet-B2 + Xception late fusion with adaptive decision fusion | Rapid triage across glioma, meningioma, pituitary, and no-tumor |
| Explainable AI (XAI) | Grad-CAM and Grad-CAM++ class-activation overlays | Transparent, inspectable evidence for every prediction |
| Attention mechanisms | Attention U-Net with spatial attention gates on skip connections | Boundary-focused masks that suppress healthy tissue |
| Decoupled localization | 4-tier cascade: clinician cache, Attention U-Net, MedSAM (Compact-Blob prompt), intensity fallback | Robust lesion masks that never inherit a classifier error |
| Human-in-the-loop | Streamlit brush canvas, real-time Dice/IoU, auditable registry | Clinician oversight, correction persistence, workflow acceleration |
| Data-integrity audit | Non-destructive SARTAJ label-noise audit (train-only quarantine) | Honest, leakage-aware metrics a committee can trust |
| Structured reporting | Rule-based clinical report + multi-LLM synthesis + certified PDF export | Faster documentation and shareable records |
| Role-based access | Director / radiologist auth (salted PBKDF2) with an audit trail | Accountable oversight and governance |

---

## System Architecture & Pipeline

**High-level flow:**

```text
[ Data Pipeline ]  ->  [ Feature Extraction ]  ->  [ XAI Interpretability ]  ->  [ Clinical Decision Support ]
   ingest,               EfficientNet-B2 +           Grad-CAM / Grad-CAM++          report, PDF export,
   preprocess,           Xception fusion;            overlays; Attention           human-in-the-loop
   skull-strip           decision fusion             U-Net attention gates         correction + registry
```

**Two decoupled pathways, merged only at the output:**

```text
                                MRI slice x
                                     |
             +-----------------------+------------------------+
             v                                                v
   PATHWAY A: CLASSIFICATION                     PATHWAY B: 4-TIER LOCALIZATION
   EfficientNet-B2 + Xception                    T1  clinician aHash cache (authoritative)
        late fusion (GAP + concat)               T2  Attention U-Net (trained on corrections)
              |                                  T3  MedSAM  <-  Compact-Blob box
     adaptive decision fusion                    T4  intensity fallback
              |  -> class, probabilities                |  first valid tier wins -> mask M
              |                                          |
              +----------------> JSON payload <----------+
                                     |
                        +------------+------------+
                        v                         v
                 clinical report           clinical registry (audit)
```

Grad-CAM is a visual overlay only; it has no edge into the localizer, which is the property that eliminates the attention cascade.

---

## Performance

All numbers below are measured on an audited, leakage-aware, image-level test split.

| Model | Input | Params | Test Acc | Macro F1 | Macro AUC |
| --- | --- | --- | --- | --- | --- |
| EfficientNet-B2 (cleaned, production) | 260 | 7.96M | 94.9% | 0.948 | 0.988 |
| Fusion (B2 + Xception, TTA) | 260 | ~32M | 94.6% | 0.945 | 0.988 |
| EfficientNet-B0 (baseline) | 224 | 4.2M | ~90% | - | ~0.98 |
| 5-fold cross-validation (robustness) | 224 | 4.2M | 92.75% +/- 0.61% | 0.927 | 0.992 |

- **Honest gain from the data audit:** 90.0% to 94.9% on a leakage-clean split.
- **Production operating point:** precision 0.951, recall 0.949, F1 0.948.
- **Localization** is a classifier-independent, weak signal. The corpus has no pixel-level ground-truth masks, so no supervised Dice is claimed. The Compact-Blob localizer reduced worst-case brain-area coverage from 100% (whole-hemisphere failure) to 5.6%.

---

## Quick Start & Installation (PowerShell, Windows)

```powershell
# 1. Clone the repository
git clone https://github.com/kahledawad2019-netizen/Mindscan-brain-Tumor.git
cd Mindscan-brain-Tumor

# 2. Create and activate a virtual environment (Python 3.11 recommended)
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
# If activation is blocked, run this once, then re-activate:
# Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned

# 3. Upgrade pip and install base dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt

# 4. Install heavy runtime deps for live inference (not in requirements.txt)
pip install "tensorflow==2.18.*" torch transformers monai

# 5. Launch the Streamlit application
streamlit run streamlit_app.py
```

Then open <http://localhost:8501> and sign in with a demo account:

| Role | Username | Password |
| --- | --- | --- |
| Clinical Director (dashboard) | `director` | `MindScan#2026` |
| Radiologist (scanner workspace) | `radiologist` | `Radiology#2026` |

**Notes:**

- Trained model weights (`models/*.keras`, `*.pth`) are large and are not tracked in git. Copy the `models/` folder onto the machine before running live inference.
- Optional unified backend (shared cache, evaluator, learning velocity): run `uvicorn api.main:app --host 0.0.0.0 --port 8000`, or run `start_demo.bat` to launch the backend and UI together.

---

## Repository Structure

```text
Mindscan-brain-Tumor/
|-- streamlit_app.py         Streamlit clinical web app (login, role workspaces)
|-- api/                     FastAPI backend (evaluator, shared cache, velocity)
|   `-- main.py
|-- braintumor/              Core Python package
|   |-- pipeline.py          Decoupled two-pathway orchestrator
|   |-- registry.py          Model auto-discovery and loading
|   |-- fusion.py            Late-fusion and decision-fusion classifiers
|   |-- xai.py               Grad-CAM / Grad-CAM++ explainability
|   |-- segmentation.py      Attention U-Net (attention gates) + training
|   |-- segmentation_sam.py  MedSAM / Compact-Blob localization
|   |-- adaptive_sam.py      Adaptive MedSAM (LoRA + feedback memory)
|   |-- seg_eval.py          Dice / IoU engine + evaluation registry
|   |-- clinical_feedback.py aHash cache + human-in-the-loop corrections
|   |-- auth.py              Role-based access control + audit trail
|   |-- llm_reporter.py      Structured clinical report + multi-LLM synthesis
|   |-- report_pdf.py        Certified PDF export
|   `-- config.py            Paths, classes, hyperparameters
|-- app/                     Tkinter desktop GUI (app/gui.py)
|-- models/                  Trained weights (not tracked in git)
|-- artifacts/               Generated outputs: registry, feedback cache, EDA
|-- reports/                 Benchmark, baseline, and EDA reports
|-- notebooks/               EDA and training / dataset-audit notebooks
|-- paper/                   IEEE manuscript (LaTeX) and figures
|-- thesis/                  Thesis documents
|-- requirements.txt         Base dependencies
|-- start_demo.bat           One-command launcher (backend + UI)
`-- README.md
```

---

## Citation & Academic Credits

If you reference this work, please cite:

```bibtex
@mastersthesis{mindscan2026,
  title   = {AdaptiveScan: An Adaptive Multi-Pathway Framework for Brain MRI
             Classification and Segmentation},
  author  = {Your Name},
  school  = {Your University},
  year    = {2026},
  type    = {Master's Thesis},
  note    = {https://github.com/kahledawad2019-netizen/Mindscan-brain-Tumor}
}
```

Replace `author` and `school` with your official details before submission.

---

## License & Disclaimer

Released for academic and research use. AdaptiveScan is a research and educational framework and is **NOT** a certified medical device. It must not be used for clinical diagnosis. All predictions, masks, and reports require confirmation by a qualified clinician.
