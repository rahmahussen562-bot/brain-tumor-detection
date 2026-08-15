"""
api/main.py - AdaptiveScan FastAPI backend (Automated Segmentation Evaluator).

Thin HTTP layer over ``braintumor.seg_eval`` (all logic lives there and is
unit-testable without a server). NEW backend: AdaptiveScan previously had no FastAPI
app; this file introduces one.

Run:
    pip install fastapi "uvicorn[standard]"      # fastapi is not yet installed
    uvicorn api.main:app --reload --port 8000
Docs at http://localhost:8000/docs
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Optional, Union, List

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

# make the project importable when uvicorn runs from the repo root
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from braintumor import seg_eval, clinical_feedback  # noqa: E402

app = FastAPI(
    title="AdaptiveScan Segmentation Evaluator",
    version="1.0.0",
    description="Scores predicted masks against clinician-verified ground truth, "
                "isolates neck/skull-artifact performance, and tracks learning velocity.",
)


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------
class SliceMetadata(BaseModel):
    has_neck_or_skull: bool = Field(False, description="Slice contains neck/lower-skull tissue.")
    patient_id: str = Field(..., description="Patient / study identifier.")
    model_used: str = Field(..., description="Segmenter that produced the mask, e.g. 'medsam(compact-blob)'.")


# A mask may be a base64-encoded PNG (recommended) or a 2D array of 0/1.
MaskField = Union[str, List[List[int]]]


class EvaluateRequest(BaseModel):
    predicted_mask: MaskField = Field(..., description="MedSAM/U-Net binary mask (base64 PNG or 2D array).")
    ground_truth_mask: MaskField = Field(..., description="Clinician brush-corrected mask (base64 PNG or 2D array).")
    slice_metadata: SliceMetadata


class EvaluateResponse(BaseModel):
    status: str
    record: dict


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.post("/api/evaluate-segmentation", response_model=EvaluateResponse,
          tags=["evaluation"])
def evaluate_segmentation(req: EvaluateRequest):
    """Score the predicted mask against the clinician ground truth and log it."""
    try:
        record = seg_eval.evaluate_and_log(
            req.predicted_mask, req.ground_truth_mask,
            {
                "has_neck_or_skull": req.slice_metadata.has_neck_or_skull,
                "patient_id": req.slice_metadata.patient_id,
                "model_used": req.slice_metadata.model_used,
            },
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Evaluation failed: {exc}")
    return {"status": "ok", "record": record}


@app.get("/api/segmentation-report", tags=["analytics"])
def segmentation_report():
    """Neck/skull vulnerability isolation: mean Dice/IoU and success rate for
    neck-bearing slices vs. the rest (Compact-Blob robustness)."""
    return seg_eval.neck_skull_report()


@app.get("/api/learning-velocity", tags=["analytics"])
def learning_velocity(group_by: Optional[str] = "patient_id"):
    """Step-by-step Dice improvement over time. group_by in
    {patient_id, model_used, none}."""
    gb = None if (group_by or "").lower() == "none" else group_by
    return seg_eval.learning_velocity(gb)


# ---------------------------------------------------------------------------
# Adaptive learning: clinician-verified classification-label cache + queue
# ---------------------------------------------------------------------------
class VerifyLabelRequest(BaseModel):
    corrected_label: str = Field(..., description="Clinician-verified class label.")
    image_b64: Optional[str] = Field(None, description="Base64 PNG of the slice (or pass image_hash).")
    image_hash: Optional[str] = Field(None, description="Precomputed aHash of the slice.")
    original_prediction: Optional[str] = Field(None, description="What the model predicted.")


class LookupLabelRequest(BaseModel):
    image_b64: Optional[str] = None
    image_hash: Optional[str] = None
    max_dist: int = Field(6, description="Max perceptual-hash Hamming distance for a match.")


def _hash_from(req) -> str:
    """Resolve an aHash from an explicit hash or a base64 slice."""
    if getattr(req, "image_hash", None):
        return req.image_hash
    if getattr(req, "image_b64", None):
        import base64
        import io
        import numpy as np
        from PIL import Image
        s = req.image_b64.split(",", 1)[-1]
        arr = np.asarray(Image.open(io.BytesIO(base64.b64decode(s))).convert("L"))
        return clinical_feedback.ahash(arr)
    raise HTTPException(status_code=400, detail="Provide image_b64 or image_hash.")


@app.post("/api/lookup-classification", tags=["adaptive-learning"])
def lookup_classification(req: LookupLabelRequest):
    """Check the clinician-verified label cache BEFORE running inference. Returns
    the corrected label instantly if this (or a near-duplicate) slice was
    previously corrected, so a fixed mistake never recurs."""
    h = _hash_from(req)
    hit = clinical_feedback.lookup_verified_label(None, image_hash=h, max_dist=req.max_dist)
    return {"found": hit is not None, "result": hit, "hash": h}


@app.post("/api/verify-classification", tags=["adaptive-learning"])
def verify_classification(req: VerifyLabelRequest):
    """Persist a clinician-verified class label (aHash-keyed) and stage it in the
    training queue for the next offline fine-tune."""
    h = _hash_from(req)
    record = clinical_feedback.save_verified_label(
        None, req.corrected_label, image_hash=h,
        original_prediction=req.original_prediction)
    return {"status": "ok", "record": record,
            "training_queue_size": len(clinical_feedback.load_training_queue())}


@app.get("/api/training-queue", tags=["adaptive-learning"])
def training_queue(limit: int = 100):
    """The accumulated human-in-the-loop corrections waiting for the next offline
    fine-tune (most recent first), with a summary by corrected label. This is the
    'Admin / Judges View' feed - it makes the active-learning flywheel visible."""
    from collections import Counter
    q = clinical_feedback.load_training_queue()
    changed = sum(1 for r in q if r.get("label_changed"))
    by_label = dict(Counter(str(r.get("corrected_label")) for r in q))
    items = list(reversed(q))[:max(0, int(limit))]
    return {"total": len(q), "label_changed": changed,
            "by_corrected_label": by_label, "items": items}


class ModerateRequest(BaseModel):
    image_hash: str = Field(..., description="aHash key of the staged correction.")
    action: str = Field(..., description="approve | reject | delete")


@app.post("/api/moderate-correction", tags=["adaptive-learning"])
def moderate_correction(req: ModerateRequest):
    """Clinical-Director moderation of a staged correction. Only 'approved'
    entries are consumed by the offline fine-tune."""
    act = (req.action or "").lower()
    try:
        if act == "delete":
            n = clinical_feedback.delete_queue_entry(req.image_hash)
        elif act in ("approve", "reject"):
            n = clinical_feedback.set_queue_status(
                req.image_hash, "approved" if act == "approve" else "rejected")
        else:
            raise HTTPException(status_code=400, detail="action must be approve|reject|delete")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Moderation failed: {exc}")
    return {"status": "ok", "action": act, "affected": n,
            "queue_size": len(clinical_feedback.load_training_queue()),
            "approved": len(clinical_feedback.approved_training_set())}


@app.get("/health", tags=["ops"])
def health():
    return {"status": "healthy", "registry": str(seg_eval.REGISTRY_PATH)}
