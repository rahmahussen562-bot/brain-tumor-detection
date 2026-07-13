# Project Cleanup & Refactoring Report

**Date:** 2026-06-22
**Scope:** Full consolidation of the Brain-Tumor MRI graduation project from a
sprawl of parallel/duplicate implementations into one clean, production-ready
package (`braintumor/`) plus a single desktop app (`app/`).

> Nothing was permanently deleted. Every superseded file was **moved** to
> `_legacy/` (this is not a git repository, so a reversible archive is safer than
> deletion). You can restore any file from there if needed.

---

## 1. Before vs After

### Before (what existed)
The project had **four parallel implementations** of overlapping functionality,
plus scattered notebooks, three GUI copies, and two virtual-environments:

| Area | Locations (before) |
|---|---|
| Training infra (Keras) | `improvements/` (config, data, audit, evaluate, train, fusion, cv, xai) |
| Pipeline modules (Keras) | `all/` (predict, two_stage, decision_fusion, localization, schema, report, train_binary/subtype, eda) — **broken imports** |
| XAI utilities | `GUI2/xai_utils.py`, `improvements/xai.py` (two implementations) |
| Tumor analysis | `tumor_size_analysis/tumor_analysis.py` |
| Desktop GUI | `GUI/brain_tumor_app.py`, `GUI2/brain_tumor_app.py`, `GUI2/brain_tumor_app_fixed.py`, `GUI2/main.py` (4 variants) |
| PyTorch scaffold | `brain-tumor-analysis-part1/` + `models/*.pth` (parallel track, never wired) |
| Notebooks | `stadge1..5/`, `pipeline/full-pipeline.ipynb`, `Untitled-1.ipynb` |
| Trained models | spread across `stadge2/`, `improvements/artifacts/models/`, `models/` |

### After (clean architecture)
```
Gradeproject/
├── braintumor/              # THE single production package (one import root)
│   ├── config.py            # paths, classes, hyperparams, model search path
│   ├── registry.py          # NEW: auto-discovers the best trained models
│   ├── preprocessing.py     # NEW: unified resize/scale + CLAHE/denoise utils
│   ├── data.py  audit.py  reproducibility.py
│   ├── train_4class.py  train_binary.py  train_subtype.py  fusion.py
│   ├── evaluate.py  cross_validation.py
│   ├── predict.py  two_stage.py  decision_fusion.py
│   ├── xai.py               # faithful Grad-CAM / Grad-CAM++ (one impl)
│   ├── localization.py  segmentation.py  tumor_analysis.py
│   ├── schema.py  generate_report.py  llm_report.py
│   └── pipeline.py          # NEW: master end-to-end orchestrator
├── app/gui.py               # ONE desktop app, wired to the pipeline
├── models/                  # ALL trained weights in one place (5 .keras + 2 .pth)
├── artifacts/               # generated outputs (models/ reports/ audit/ cases/)
├── notebooks/               # key notebooks + EDA
├── reports/                 # markdown deliverables (this file lives here)
├── Datasets/                # untouched
├── class_indices.json       # canonical class map
└── _legacy/                 # every superseded file, archived (reversible)
```

The full flow is now a single object:
`braintumor.pipeline.BrainTumorPipeline().analyze("mri.jpg")`.

---

## 2. What was MERGED (and why)

Each "strongest version" was chosen on: correctness, completeness, and whether it
was actually wired into a working path.

| New module (`braintumor/…`) | Merged from | Why this source won |
|---|---|---|
| `config.py` | `improvements/config.py` + `GUI2` class dict + new model paths | Most complete; added a model search path + canonical `notumor` label |
| `reproducibility.py` | `improvements/reproducibility.py` | Only implementation; correct seeding |
| `data.py` | `improvements/data.py` | Leakage-aware split + quarantine; the audited one |
| `audit.py` | `improvements/audit.py` | SARTAJ label-noise audit; unique |
| `evaluate.py` | `improvements/evaluate.py` | Honest metrics + TTA; **made self-contained** (dropped its dependency on the PyTorch `brain-tumor-analysis-part1` package for plotting) |
| `cross_validation.py` | `improvements/cross_validation.py` | 5-fold + significance tests; unique |
| `train_4class.py` | `improvements/train_efficientnet.py` | B2 + class-weight + label-smoothing recipe; produced the best model |
| `train_binary.py` / `train_subtype.py` | `all/train_binary.py` / `all/train_subtype.py` | Only hierarchical trainers |
| `fusion.py` | `improvements/fusion.py` | Dual-backbone late fusion |
| `predict.py` | `all/predict.py` | Cleanest single-model inference; **fixed `from xai_utils` → `from .xai`** |
| `two_stage.py` | `all/two_stage.py` | Hierarchical binary→subtype; unique |
| `decision_fusion.py` | `all/decision_fusion.py` | 4 fusion methods + winner selection |
| `localization.py` | `all/localization.py` | Honest XAI attention region; **fixed import** |
| `schema.py` | `all/schema.py` | Typed result + JSON schema; unique |
| `generate_report.py` | `all/generate_report.py` | Full markdown report generator; unique |
| `xai.py` | `GUI2/xai_utils.py` **+** nested-backbone fix from `improvements/xai.py` | Function API everything used, hardened against the nested-backbone crash |
| `tumor_analysis.py` | `tumor_size_analysis/tumor_analysis.py` | Geometry/shape/intensity analyzer; unique |

### Brand-new connective modules (the "missing glue")
| New module | Purpose |
|---|---|
| `registry.py` | Scans `models/` & auto-selects the best 4-class / 3-class / fusion / binary / subtype model. The GUI never hard-codes a path. |
| `preprocessing.py` | One place for resize + per-model scaling; CLAHE/denoise/brain-mask utilities for EDA & enhanced retraining. |
| `segmentation.py` | XAI-guided weak segmentation (Grad-CAM++ seed → GrabCut refinement → mask/bbox/contour), integrated with the prediction. |
| `llm_report.py` | Packages prediction + analysis + segmentation into a structured payload + prompt for a **local** Hugging Face LLM (offline). |
| `pipeline.py` | The master orchestrator wiring every stage into one call. |
| `app/gui.py` | One desktop app replacing 4 GUI copies; loads the latest model automatically. |

---

## 3. What was REMOVED / archived to `_legacy/` (and why)

| Archived | Reason |
|---|---|
| `improvements/` (code) | Superseded — its infra became `braintumor/*`. Its trained models moved to `models/`; its report JSONs copied to `artifacts/reports/`. |
| `all/` (code) | Superseded — its pipeline modules became `braintumor/*` **with the broken imports fixed** (it imported a non-existent top-level `config`/`xai_utils`, so it never ran as a package). |
| `GUI/brain_tumor_app.py` | Older duplicate of the GUI. |
| `GUI2/brain_tumor_app.py`, `…_fixed.py`, `main.py` | Three near-identical GUI variants → collapsed into `app/gui.py`. |
| `GUI2/xai_utils.py`, `GUI2/class_indices.json` | Promoted/duplicated — XAI became `braintumor/xai.py`; class map is canonical at root. |
| `improvements/xai.py` | Second XAI implementation; its only unique value (robust nested-backbone resolution) was folded into `braintumor/xai.py`. |
| `pipeline/full-pipeline.ipynb` | Superseded by `braintumor.pipeline`. |
| `tumor_size_analysis/` (demo png + md) | Code promoted; demo artifacts archived. |
| `brain-tumor-analysis-part1/` | The **PyTorch scaffold** — a parallel track that was never wired into a working end-to-end pipeline and has no advantage over the trained Keras path. Archived as an alternative (its `.pth` checkpoints are preserved in `models/`). |
| `stadge1/`, `stadge3/`, `stadge4/`, `stadge5/` notebooks | Early PyTorch "stage" experiments, superseded by the package. |
| `stadge2/` notebooks (except the training+audit one) | Original experiments; the authoritative **training+dataset-audit notebook is kept** at `notebooks/02_training_and_dataset_audit.ipynb`. |
| `Untitled-1.ipynb` | Scratch notebook. |
| `files.zip` | Stale backup archive. |
| nested venvs (`stadge2/.venv`, `brain-tumor-analysis-part1/venv`) | Duplicate environments; the root `.venv` is canonical. |

> **Not yet removable:** the now-empty `stadge1/` and `stadge3/` folder nodes are
> locked by the IDE's file indexer (their contents are already archived). Delete
> them manually after closing the editor, or they can be removed on next session.

---

## 4. Conflicting implementations — resolved

| Conflict | Resolution |
|---|---|
| Class label `no_tumor` (GUI/`class_indices.json`) vs `notumor` (dataset/schema) | Standardized on **`notumor`**; the registry normalizes the legacy spelling on load. |
| **Keras** (trained, wired, 90–95%) vs **PyTorch** (`part1` scaffold, never wired) | **Keras is the production path.** PyTorch archived as an alternative track; its `.pth` kept in `models/`. |
| Grad-CAM that rebuilt the dense head with **random weights** (original notebook) vs faithful Grad-CAM (`xai_utils`) | Faithful implementation only; **plus** a fix so it works on the nested-backbone saved models (the old `build_grad_model` crashed on the B2 model). |
| `tumor_analysis()` measuring **brain area** via Otsu-on-whole-brain (notebook) vs XAI-guided localization | The misleading version is gone; size/location now come from XAI-guided **segmentation** anchored on the lesion, with a sanity guard against whole-brain "leak". |
| Two XAI implementations (function API vs `explain()` API) | Unified into `braintumor/xai.py`. |
| `all/` modules importing a non-existent top-level `config` / `xai_utils` | Fixed to package-relative imports; the package now imports and runs cleanly. |

---

## 5. Verification performed

* `import braintumor` succeeds **without** eagerly importing TensorFlow (lazy API).
* All 20 submodules import without error.
* `ModelRegistry` correctly auto-discovers: `effnet_b2_4c_clean.keras` (best 4-class,
  ~94.9% test acc) as primary, the 3-class model, the fusion model, and reports the
  PyTorch checkpoints as an alternative track.
* **End-to-end `pipeline.analyze()` ran on real MRIs** for all four classes:
  glioma / meningioma / pituitary / notumor — each predicted correctly, with
  Grad-CAM++ (faithful, `top_activation` tap), XAI-guided segmentation
  (lesion-scale masks after the leak guard), tumor analysis, a structured
  `result.json`, an `llm_payload.json`, and a complete markdown medical report.
* The fusion model now **loads via reconstruction** (`braintumor.fusion.load_fusion_model`
  rebuilds the architecture and loads the weights from the `.keras` archive),
  working around the bare-`Lambda(preprocess_input)` layers that Keras 3 cannot
  deserialize directly. Verified: it predicts correctly on all four classes, and
  the pipeline now decision-fuses **two** sources (single B2 + fusion). Future
  fusion saves use registered serializable preprocess wrappers and load normally.

---

## 6. Known follow-ups (tracked, not blocking)

1. ~~Re-save the fusion model so it can rejoin the decision-fusion ensemble.~~
   **DONE** — `braintumor.fusion.load_fusion_model` reconstructs + loads weights;
   the registry uses it as a fallback and the pipeline now fuses two sources.
2. Train the Keras **binary + subtype** models (`python -m braintumor.train_binary`
   / `python -m braintumor.train_subtype`) to populate the hierarchical two-stage
   path. The code and wiring are complete and verified: the trainers save
   `binary_b2_clean.keras` / `subtype_b2_clean.keras` into `models/`, and the
   registry + pipeline activate the two-stage source automatically. The only
   remaining step is the (multi-hour CPU) training run itself.
3. Remove the empty `stadge1/`, `stadge3/` folders after closing the IDE.
