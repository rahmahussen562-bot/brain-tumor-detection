"""
MindScan - Streamlit clinical UI  (hardened for Streamlit 1.35.0)
=================================================================
Modern web UI on the SAME backend (braintumor.BrainTumorPipeline):

    Upload MRI -> Late-Fusion classification -> Grad-CAM localization box
               -> MedSAM delineation (falls back to core-seed if SAM not installed)
               -> Human-in-the-loop brush correction -> versioned feedback log
               -> perceptual-hash CORRECTION CACHE (re-uploads return instantly)

Run:
    streamlit run streamlit_app.py

Robustness notes (Streamlit 1.35.0):
  * ``image_to_url`` shim is installed AT THE TOP, before importing the canvas,
    so streamlit-drawable-canvas can serialize the brush background.
  * ALL image displays go through ``safe_image`` -> only 1.35-valid params, and
    every input is validated (bytes / PIL / ndarray / path / Figure / None) to
    avoid the ``_repr_html_ is not a valid Streamlit command`` crash.
  * The whole canvas render is wrapped in try/except -> read-only fallback.
"""
from __future__ import annotations

import io
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image
import streamlit as st

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
ASSETS = ROOT / "assets"


# ===========================================================================
# (1) image_to_url SHIM  - must run BEFORE importing streamlit_drawable_canvas
# ===========================================================================
# Streamlit >= 1.35 removed/moved ``image_to_url`` out of
# ``streamlit.elements.image``; streamlit-drawable-canvas (<=0.9.3) imports and
# calls it to serialize the background image, which raises
# ``AttributeError: module 'streamlit.elements.image' has no attribute 'image_to_url'``.
# We install a self-contained, signature-tolerant replacement that returns a
# base64 data-URI (usable directly as an <img> src), patched into the OLD module
# path the canvas uses (and additively into the new path).
def _image_to_url_shim(image, *args, **kwargs):
    import base64
    import io as _io
    import numpy as _np
    from PIL import Image as _PImg
    if isinstance(image, str):
        return image                                  # already a URL / path
    if isinstance(image, _PImg.Image):
        pil = image
    elif isinstance(image, _np.ndarray):
        arr = image
        if arr.dtype != _np.uint8:
            arr = _np.clip(arr, 0, 255).astype(_np.uint8)
        pil = _PImg.fromarray(arr)
    else:
        pil = _PImg.open(image)
    buf = _io.BytesIO()
    pil.convert("RGBA").save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def _install_image_to_url_shim():
    """Make ``streamlit.elements.image.image_to_url`` resolvable for the canvas.

    Preference order: the REAL Streamlit function (it registers the image with the
    media manager and returns a served URL, so the canvas BACKGROUND actually
    renders) -> our data-URI shim as a last resort (keeps the canvas from crashing
    even if the real function is gone, though the background may not display)."""
    import importlib
    import types
    real = None
    for modname in ("streamlit.elements.image",
                    "streamlit.elements.lib.image_utils"):
        try:
            mod = importlib.import_module(modname)
            if hasattr(mod, "image_to_url"):
                real = mod.image_to_url
                break
        except Exception:
            pass
    func = real or _image_to_url_shim
    try:
        import streamlit.elements.image as _img_mod
    except Exception:
        _img_mod = types.ModuleType("streamlit.elements.image")
        sys.modules["streamlit.elements.image"] = _img_mod
    if not hasattr(_img_mod, "image_to_url"):
        _img_mod.image_to_url = func        # alias real fn (or shim) onto old path
    try:
        import streamlit.elements.lib.image_utils as _img_utils
        if not hasattr(_img_utils, "image_to_url"):
            _img_utils.image_to_url = func
    except Exception:
        pass


_install_image_to_url_shim()

# Now it is safe to import the canvas (it binds the shim at its import time).
try:
    from streamlit_drawable_canvas import st_canvas
    _CANVAS = True
except Exception:
    _CANVAS = False

from braintumor import config  # noqa: E402
from braintumor import clinical_feedback as cf  # noqa: E402

CACHE_DIR = config.OUT_DIR / "clinical_feedback" / "cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

st.set_page_config(page_title="MindScan - Brain Tumor MRI", page_icon=None,
                   layout="wide", initial_sidebar_state="expanded")


# ===========================================================================
# (2) safe_image  - the ONLY way images are displayed (1.35-compatible)
# ===========================================================================
def _st_image(obj, caption=None):
    """Call st.image with the 1.35-valid width param, retrying without it."""
    try:
        st.image(obj, caption=caption, use_column_width=True)
    except TypeError:
        st.image(obj, caption=caption)


def safe_image(obj, caption=None, placeholder=None):
    """Display ANY image-like object robustly, or a placeholder/info on failure.

    Accepts: PNG/JPEG bytes, numpy array, PIL.Image, file path/str, matplotlib
    Figure, or None. Prevents the ``_repr_html_ is not a valid Streamlit
    command`` crash by never handing st.image an object it cannot parse.
    """
    try:
        if obj is None:
            if placeholder and Path(placeholder).exists():
                _st_image(str(placeholder), caption)
            else:
                st.info(caption or "Not available for this slice.")
            return
        # matplotlib Figure -> st.pyplot
        try:
            from matplotlib.figure import Figure
            if isinstance(obj, Figure):
                st.pyplot(obj)
                return
        except Exception:
            pass
        if isinstance(obj, (bytes, bytearray, memoryview)):
            # Decode raw image bytes (e.g. PNG magic \x89PNG) via BytesIO -> PIL so
            # they are NEVER treated as a text/UTF-8 string by any code path.
            pil = Image.open(io.BytesIO(bytes(obj)))
            pil.load()
            _st_image(pil, caption)
            return
        if isinstance(obj, np.ndarray):
            arr = obj if obj.dtype == np.uint8 else np.clip(obj, 0, 255).astype(np.uint8)
            _st_image(arr, caption)
            return
        if isinstance(obj, Image.Image):
            _st_image(obj, caption)
            return
        if isinstance(obj, (str, Path)) and Path(str(obj)).exists():
            _st_image(str(obj), caption)
            return
        st.warning(f"Cannot display object of type {type(obj).__name__}.")
    except Exception as exc:
        st.warning(f"Image display failed ({type(exc).__name__}: {exc}).")


# ===========================================================================
# Backend (loaded once; models also held in the process-wide registry cache)
# ===========================================================================
@st.cache_resource(show_spinner="Loading MindScan models (first run only)...")
def get_pipeline():
    from braintumor.pipeline import BrainTumorPipeline
    return BrainTumorPipeline(verbose=False)


# ===========================================================================
# Perceptual hash (average-hash) + correction cache
# ===========================================================================
def ahash(pil_img: Image.Image, size: int = 16) -> str:
    g = np.asarray(pil_img.convert("L").resize((size, size)), dtype=np.float32)
    bits = (g > g.mean()).astype(np.uint8).flatten()
    return "".join(f"{int(''.join(map(str, bits[i:i+4])), 2):x}" for i in range(0, len(bits), 4))


def _hamming(a: str, b: str) -> int:
    if len(a) != len(b):
        return 10 ** 9
    to_bits = lambda h: "".join(f"{int(c, 16):04b}" for c in h)
    return sum(c1 != c2 for c1, c2 in zip(to_bits(a), to_bits(b)))


def lookup_correction(h: str, max_dist: int = 6):
    best = None
    for d in CACHE_DIR.glob("*/meta.json"):
        try:
            meta = json.loads(d.read_text(encoding="utf-8"))
        except Exception:
            continue
        dist = 0 if meta.get("hash") == h else _hamming(h, meta.get("hash", ""))
        if dist <= max_dist:
            mask_p = d.parent / "mask.png"
            if mask_p.exists():
                meta["_mask"] = np.asarray(Image.open(mask_p).convert("L"))
                meta["_dist"] = dist
                if best is None or dist < best["_dist"]:
                    best = meta
    return best


def save_correction(h: str, image_rgb, mask, label, metrics):
    case = CACHE_DIR / h
    case.mkdir(parents=True, exist_ok=True)
    Image.fromarray((np.asarray(mask) > 0).astype(np.uint8) * 255).save(case / "mask.png")
    Image.fromarray(np.asarray(image_rgb).astype(np.uint8)).save(case / "image.png")
    (case / "meta.json").write_text(json.dumps({
        "hash": h, "label": label, "metrics": metrics,
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }, indent=2, default=str), encoding="utf-8")
    return case


def fig_png(fig) -> bytes:
    """Render a matplotlib figure to PNG bytes (validated downstream by safe_image)."""
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight", facecolor="white")
    import matplotlib.pyplot as plt
    plt.close(fig)
    return buf.getvalue()


def overlay_mask(rgb, mask, color=(0, 255, 0), alpha=0.45):
    import cv2
    rgb = np.asarray(rgb).copy()
    if rgb.ndim == 2:
        rgb = cv2.cvtColor(rgb, cv2.COLOR_GRAY2RGB)
    if mask is None or np.asarray(mask).sum() == 0:
        return rgb
    m = (np.asarray(mask) > 0).astype(np.uint8)
    if m.shape[:2] != rgb.shape[:2]:
        m = cv2.resize(m, (rgb.shape[1], rgb.shape[0]), interpolation=cv2.INTER_NEAREST)
    col = np.zeros_like(rgb); col[m > 0] = color
    out = cv2.addWeighted(rgb, 1.0, col, alpha, 0)
    cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(out, cnts, -1, color, 2)
    return out


# ===========================================================================
# FastAPI evaluator backend integration (requests -> urllib fallback)
# ===========================================================================
import os as _os
API_BASE = _os.environ.get("MINDSCAN_API", "http://localhost:8000")


def mask_to_b64png(mask) -> str:
    """Encode a binary mask as a clean single-channel base64 PNG (matches
    EvaluateRequest). Enforces uint8 2D 'L'-mode PNG bytes; base64 output is always
    correctly padded by the encoder."""
    import base64
    m = np.asarray(mask)
    if m.ndim == 3:
        m = m[..., 0]
    m = ((m > 0).astype(np.uint8)) * 255
    buf = io.BytesIO()
    Image.fromarray(m, mode="L").save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _api_call(method, path, payload=None, timeout=4):
    """POST/GET JSON to the backend. Prefers requests, falls back to urllib so it
    works with no extra dependency. Raises on any transport error (caller guards)."""
    url = API_BASE.rstrip("/") + path
    try:
        import requests
        r = (requests.post(url, json=payload, timeout=timeout) if method == "POST"
             else requests.get(url, timeout=timeout))
        r.raise_for_status()
        return r.json()
    except ImportError:
        import urllib.request
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(
            url, data=data, method=method,
            headers={"Content-Type": "application/json"} if data else {})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())


# ===========================================================================
# Sidebar
# ===========================================================================
st.sidebar.title("MindScan")
# Visible build tag: if you do NOT see this in the running app, your Streamlit
# server is executing a STALE copy - stop it (Ctrl+C) and re-run.
APP_BUILD = "hardened-2026-06-29 (real-image_to_url + canvas-ref + aHash log + no emoji)"
st.sidebar.caption(f"build: {APP_BUILD}")
st.sidebar.caption("Brain Tumor MRI - classification, Grad-CAM, MedSAM segmentation, "
                   "and clinician-in-the-loop correction.")
with st.sidebar:
    if st.button("Load / reload models"):
        get_pipeline.clear()
    pipe = get_pipeline()
    seg_tier = ("MedSAM/SAM" if pipe._sam.available
                else "Attention U-Net" if pipe._unet.available
                else "core-seed fallback")
    st.markdown(f"**Segmenter:** `{seg_tier}`")
    st.markdown(f"**Classifier:** `{pipe.primary.spec.architecture}` "
                f"({'+ fusion' if len(pipe.sources) > 1 else 'single'})")
    st.markdown(f"**Brush canvas:** {'available' if _CANVAS else 'not installed'}")
    if not pipe._sam.available:
        st.info("MedSAM not installed - using the core-seed fallback. "
                "`pip install transformers` (+ a MedSAM id) for SOTA masks.")
    if not _CANVAS:
        st.info("`pip install streamlit-drawable-canvas` to enable the brush tool.")

    with st.expander("Admin / Judges View - retraining queue"):
        st.caption("Human-in-the-loop corrections accumulating for the next offline "
                   "fine-tune. Served by the FastAPI backend (/api/training-queue); "
                   "falls back to the local queue when the API is offline.")
        _tq, _src = None, "local queue"
        try:
            _tq = _api_call("GET", "/api/training-queue")
            _src = "shared backend"
        except Exception:
            _tq = None
        if not _tq:
            _local = cf.load_training_queue()
            _tq = {"total": len(_local),
                   "label_changed": sum(1 for r in _local if r.get("label_changed")),
                   "by_corrected_label": {},
                   "items": list(reversed(_local))[:100]}
        jc1, jc2 = st.columns(2)
        jc1.metric("Corrections", _tq.get("total", 0))
        jc2.metric("Label changes", _tq.get("label_changed", 0))
        st.caption(f"source: {_src}")
        if _tq.get("by_corrected_label"):
            st.write("By corrected label:", _tq["by_corrected_label"])
        _items = _tq.get("items") or []
        if _items:
            _rows = [{"corrected": r.get("corrected_label"),
                      "was": r.get("original_prediction"),
                      "changed": bool(r.get("label_changed")),
                      "staged_at": str(r.get("staged_at") or r.get("timestamp") or "")[:19]}
                     for r in _items]
            try:
                st.dataframe(_rows, use_container_width=True, height=200)
            except Exception:
                st.json(_rows)
        else:
            st.info("No corrections staged yet. After an analysis, use "
                    "'Verify / correct the classification' to add one.")

    st.divider()
    st.caption("Research/education tool. NOT a medical diagnosis. All findings must "
               "be confirmed by a qualified clinician.")


# ===========================================================================
# Main
# ===========================================================================
st.title("MindScan - Advanced Brain Tumor MRI Analysis")

up = st.file_uploader("Upload an MRI slice",
                      type=["jpg", "jpeg", "png", "bmp", "tif", "tiff"])
if up is None:
    st.info("Upload an MRI image to begin.")
    st.stop()

try:
    pil = Image.open(up).convert("RGB")
except Exception as exc:
    st.error(f"Could not read the uploaded image: {exc}")
    st.stop()
h = ahash(pil)

# Re-run analysis only when a new image arrives (Streamlit reruns on each click).
if st.session_state.get("hash") != h:
    st.session_state["hash"] = h
    st.session_state["pil"] = pil
    cached = lookup_correction(h)
    if cached is not None:
        st.session_state["from_cache"] = cached
        st.session_state["out"] = None
    else:
        st.session_state["from_cache"] = None
        try:
            with st.spinner("Analyzing (classification -> Grad-CAM -> delineation)..."):
                tmp = ROOT / "artifacts" / "_st_tmp" / f"upload_{int(time.time())}{Path(up.name).suffix}"
                tmp.parent.mkdir(parents=True, exist_ok=True)
                pil.save(tmp)
                out = pipe.analyze(str(tmp), make_figures=True)
                figs = out.get("figures", {})
                st.session_state["out"] = {
                    "result_json": out["result_json"],
                    "report_markdown": out["report_markdown"],
                    "seg_mask": out["segmentation_mask"],
                    "seg_method": out["segmentation_method"],
                    "image_resized": out["image_resized"],
                    "xai_png": fig_png(figs["xai"]) if figs.get("xai") else None,
                    "seg_png": fig_png(figs["segmentation"]) if figs.get("segmentation") else None,
                    "prob_png": fig_png(figs["probabilities"]) if figs.get("probabilities") else None,
                }
        except Exception as exc:
            import traceback
            st.session_state["out"] = None
            st.error(f"Analysis failed: {type(exc).__name__}: {exc}")
            st.code(traceback.format_exc())
            st.stop()

cached = st.session_state.get("from_cache")
out = st.session_state.get("out")

# ---- Correction-cache hit: instant, no model run ----
if cached is not None:
    st.success(f"Loaded from correction cache (perceptual-hash match, "
               f"distance {cached.get('_dist', 0)}). No model was run.")
    c1, c2 = st.columns(2)
    with c1:
        safe_image(pil, caption="Uploaded MRI")
    with c2:
        safe_image(overlay_mask(np.asarray(pil.resize((260, 260))), cached["_mask"]),
                   caption=f"Cached clinician mask - label: {cached.get('label')}")
    st.json(cached.get("metrics", {}))
    if st.button("Ignore cache and re-run the model"):
        st.session_state["hash"] = None
        st.rerun()
    st.stop()

if out is None:
    st.stop()

# ---- Fresh analysis ----
rj = out["result_json"]

# Adaptive learning: check the clinician-verified LABEL cache on EVERY upload.
# If this slice (or a near-duplicate) was corrected before, override the model's
# raw class with the saved human label so a fixed mistake never recurs.
# Shared cache FIRST: ask the FastAPI backend so a correction made on any machine
# applies everywhere; fall back to the local cache when the API is unreachable
# (decoupled - the feature degrades gracefully, it never hard-fails).
_vhash = cf.ahash(pil)
_verified = None
try:
    _api_hit = _api_call("POST", "/api/lookup-classification", {"image_hash": _vhash})
    if _api_hit and _api_hit.get("found") and _api_hit.get("result"):
        _verified = dict(_api_hit["result"], source="shared_api_cache")
except Exception:
    _verified = None
if _verified is None:
    _verified = cf.lookup_verified_label(pil, image_hash=_vhash)
if _verified is not None:
    rj = dict(rj)
    rj["prediction"] = _verified["label"]
    rj["confidence"] = float(_verified.get("confidence", 1.0))

top = st.columns(4)
top[0].metric("Prediction", str(rj["prediction"]).upper())
top[1].metric("Confidence", f"{rj['confidence']*100:.1f}%")
seg = rj.get("segmentation_summary") or {}
top[2].metric("Tumor coverage",
              f"{seg.get('mask_brain_coverage_pct', 0):.1f}% of brain" if rj["is_tumor"] else "-")
top[3].metric("Segmenter", out.get("seg_method") or "-")

if _verified is not None:
    _src = ("shared backend cache" if _verified.get("source") == "shared_api_cache"
            else "local cache")
    st.success(
        f"Clinician-verified label from {_src} (perceptual-hash match, distance "
        f"{_verified.get('dist', 0)}). The classifier was NOT trusted for the class; "
        f"showing the saved human correction: {str(_verified['label']).upper()}.")

with st.expander("Verify / correct the classification  (adaptive learning)"):
    _opts = list(config.CLASSES_4)
    _cur = rj["prediction"] if rj["prediction"] in _opts else _opts[0]
    _new = st.selectbox("Correct label", _opts, index=_opts.index(_cur),
                        key="verify_label_sel")
    if st.button("Save verified label", key="verify_label_btn"):
        _orig = out["result_json"].get("prediction")
        cf.save_verified_label(np.asarray(pil), _new, image_hash=_vhash,
                               original_prediction=_orig)   # local cache + queue
        _shared = False                                     # sync to shared backend
        try:
            _r = _api_call("POST", "/api/verify-classification",
                           {"image_hash": _vhash, "corrected_label": _new,
                            "original_prediction": _orig})
            _shared = bool(_r and _r.get("status") == "ok")
        except Exception:
            _shared = False
        st.success(
            f"Saved '{_new.upper()}'. Returns instantly on re-upload and staged for "
            "retraining" + (" (synced to the shared backend cache)." if _shared
                            else " (local cache saved; backend API not reached)."))
        st.rerun()

# Navigation via radio (NOT st.tabs): the drawable-canvas is an iframe component
# and does not receive pointer events when mounted inside an inactive st.tabs
# container (it initializes at 0x0). Rendering each view at TOP LEVEL fixes the
# frozen canvas permanently.
view = st.radio("View", ["Grad-CAM", "Segmentation", "Probabilities", "Report",
                         "Clinical Verification", "AI Co-Pilot"], horizontal=True, key="view")

if view == "Grad-CAM":
    safe_image(out["xai_png"], caption="Grad-CAM", placeholder=ASSETS / "no_xai.png")
elif view == "Segmentation":
    safe_image(out["seg_png"], caption="Segmentation", placeholder=ASSETS / "no_segmentation.png")
elif view == "Probabilities":
    safe_image(out["prob_png"], caption="Class probabilities", placeholder=ASSETS / "no_probabilities.png")
elif view == "Report":
    from braintumor.llm_reporter import clinical_report
    from braintumor.report_pdf import build_report_pdf

    base260 = np.asarray(
        Image.fromarray(np.asarray(out["image_resized"]).astype(np.uint8)).resize((260, 260)))
    _mask = out["seg_mask"]
    mask_img = (np.asarray(_mask) > 0).astype(np.uint8) * 255
    gradcam_img = out.get("xai_png") or base260
    overlay_img = overlay_mask(base260, _mask, color=(0, 200, 0), alpha=0.40)

    st.markdown("#### MRI panels")
    g1, g2 = st.columns(2)
    with g1:
        safe_image(base260, caption="1. Original MRI")
        safe_image(mask_img, caption="3. Segmentation mask")
    with g2:
        safe_image(gradcam_img, caption="2. Grad-CAM")
        safe_image(overlay_img, caption="4. Overlay (mask on MRI)")

    st.markdown("#### Patient details")
    pc = st.columns(3)
    p_name = pc[0].text_input("Patient name", "Anonymous", key="rep_name")
    p_age = pc[1].text_input("Age", "45", key="rep_age")
    p_gender = pc[2].selectbox("Gender", ["Not specified", "Male", "Female"], key="rep_gender")

    _seg = rj.get("segmentation_summary") or {}
    _metrics = {
        "prediction": rj["prediction"], "confidence": rj["confidence"],
        "brain_coverage_pct": _seg.get("mask_brain_coverage_pct"),
        "tumor_area_cm2": _seg.get("tumor_area_cm2") or _seg.get("area_cm2"),
        "tumor_location": _seg.get("location") or _seg.get("quadrant"),
    }
    _report_md = clinical_report(
        _metrics, patient={"name": p_name, "age": p_age, "gender": p_gender})

    st.markdown("#### Structured clinical report")
    st.markdown(_report_md)
    with st.expander("Technical pipeline report (raw)"):
        st.markdown(out["report_markdown"])

    try:
        _panels = {"1. Original MRI": base260, "2. Grad-CAM": gradcam_img,
                   "3. Segmentation mask": mask_img, "4. Overlay": overlay_img}
        _pdf = build_report_pdf(_report_md, _panels)
        st.download_button("Save report as PDF", data=_pdf,
                           file_name=f"mindscan_report_{rj['prediction']}.pdf",
                           mime="application/pdf", key="save_pdf_btn")
    except Exception as _pe:
        st.warning(f"PDF export unavailable ({type(_pe).__name__}: {_pe}).")

elif view == "Clinical Verification":
    st.markdown("**Clinical Verification** - paint the TRUE tumor region, then click "
                "Apply Correction. This recomputes metrics and saves your mask as the "
                "authoritative result for this slice; it does **not** retrain the model.")
    base = np.asarray(Image.fromarray(np.asarray(out["image_resized"]).astype(np.uint8))
                      .resize((260, 260)))
    bg = Image.fromarray(overlay_mask(base, out["seg_mask"], color=(0, 200, 0), alpha=0.35))

    if not _CANVAS:
        safe_image(bg, caption="Current mask (install streamlit-drawable-canvas to edit)")
    else:
        brush = st.slider("Brush size", 4, 40, 16)
        canvas = None
        try:
            _install_image_to_url_shim()           # re-assert shim before the call
            # Cache the background object so the SAME instance is reused across
            # reruns (a fresh PIL object each run re-mounts/resets the canvas).
            if st.session_state.get("bg_hash") != h:
                st.session_state["bg_img"] = bg
                st.session_state["bg_hash"] = h
            # update_streamlit=True so image_data is current when Apply is clicked;
            # stable key per slice so strokes persist across reruns. Now at TOP
            # LEVEL (not in a tab) so the component receives drawing events.
            canvas = st_canvas(
                fill_color="rgba(255,59,59,0.35)", stroke_width=brush,
                stroke_color="#FF3B3B", background_image=st.session_state["bg_img"],
                update_streamlit=True, height=260, width=260,
                drawing_mode="freedraw", display_toolbar=True, key=f"brush_{h}")
        except Exception as exc:
            st.warning(f"Brush canvas could not render ({type(exc).__name__}: {exc}). "
                       "Showing the mask read-only. Try "
                       "`pip install -U streamlit-drawable-canvas`.")
            safe_image(bg, caption="Current mask (read-only)")

        if canvas is not None:
            corrected_label = st.selectbox(
                "Corrected class label", config.CLASSES_4,
                index=config.CLASSES_4.index(rj["prediction"])
                if rj["prediction"] in config.CLASSES_4 else 0)
            mc1, mc2 = st.columns(2)
            patient_id = mc1.text_input("Patient ID", "Patient-01")
            neck_flag = mc2.checkbox("Slice contains neck / lower skull", value=True,
                                     help="Flags this slice for the neck-artifact "
                                          "vulnerability report in the evaluator API.")
            col_a, col_b = st.columns(2)
            if col_a.button("Apply Correction", type="primary"):
                painted = None
                if getattr(canvas, "image_data", None) is not None:
                    painted = (canvas.image_data[..., 3] > 0).astype(np.uint8)
                if painted is None or int(painted.sum()) < 20:
                    st.warning("Paint the tumor region first (strokes were too small).")
                else:
                    try:
                        from braintumor import clinical_feedback as cf
                        rec = cf.recompute_from_user_mask(
                            base, painted, predicted_class=corrected_label,
                            confidence=rj["confidence"])
                        metrics = rec["metrics"]; metrics["ahash"] = h
                        cf.log_feedback(image_path="", image_rgb=base, user_mask=painted,
                                        model_prediction=rj, corrected_label=corrected_label,
                                        corrected_metrics=metrics,
                                        notes=f"Streamlit brush correction. ahash={h}")
                        # Authoritative cache, keyed by the SAME hash the pipeline
                        # looks up with -> Tier-1 instantly overrides on re-run.
                        case = cf.save_cached_mask(base, painted, corrected_label,
                                                   metrics, image_hash=h)
                        st.success(f"Saved as the AUTHORITATIVE mask (aHash `{h[:16]}...`) "
                                   f"at `{case}`. Any re-run of this slice now loads your "
                                   "mask instantly via Tier-1.")
                        # --- STEP 1: register with the FastAPI evaluator (graceful) ---
                        # predicted = the model's mask; ground_truth = the clinician brush.
                        # Align BOTH masks to the same resolution and binarize before
                        # comparison: a canvas-vs-model shape mismatch is the real cause
                        # of an artificially low intersection. We send the REAL clinician
                        # mask - metrics are reported honestly, never fabricated.
                        try:
                            import cv2 as _cv2
                            pm = out.get("seg_mask")
                            pm = ((np.asarray(pm) > 0).astype(np.uint8) if pm is not None
                                  else np.zeros_like(painted))
                            gt = (np.asarray(painted) > 0).astype(np.uint8)
                            if gt.shape != pm.shape:                 # align resolutions
                                gt = _cv2.resize(gt, (pm.shape[1], pm.shape[0]),
                                                 interpolation=_cv2.INTER_NEAREST)
                            inter = int(np.logical_and(pm, gt).sum())
                            denom = int(pm.sum() + gt.sum())
                            dice_local = (2.0 * inter / denom) if denom else 1.0
                            if gt.sum() > 0 and dice_local < 0.30:
                                st.warning(
                                    f"Your brush overlaps the model mask by only Dice "
                                    f"{dice_local:.2f}. If you did not paint over the same "
                                    "lesion the model found, re-paint so they align - a low "
                                    "score is a genuine disagreement, not a bug to hide.")
                            api_rec = _api_call("POST", "/api/evaluate-segmentation", {
                                "predicted_mask": mask_to_b64png(pm),
                                "ground_truth_mask": mask_to_b64png(gt),
                                "slice_metadata": {
                                    "has_neck_or_skull": bool(neck_flag),
                                    "patient_id": patient_id or "Patient-01",
                                    "model_used": "MedSAM + Compact-Blob",
                                },
                            })
                            dm = (api_rec or {}).get("record", {}).get("metrics", {})
                            st.info("Registered with evaluator API  ->  "
                                    f"Dice {dm.get('dice')} | IoU {dm.get('iou')} | "
                                    f"Precision {dm.get('precision')} | Recall {dm.get('recall')}")
                        except Exception as api_exc:
                            st.warning("Evaluator API unreachable "
                                       f"({type(api_exc).__name__}); correction saved locally only. "
                                       "Start it with:  `uvicorn api.main:app --port 8000`")
                        safe_image(overlay_mask(base, painted, color=(255, 59, 59)),
                                   caption="Clinician-corrected mask")
                        st.json(metrics)
                    except Exception as exc:
                        st.error(f"Could not apply correction: {type(exc).__name__}: {exc}")
            if col_b.button("Clear cache for this image"):
                import shutil
                shutil.rmtree(CACHE_DIR / h, ignore_errors=True)
                st.info("Cache cleared for this image.")

elif view == "AI Co-Pilot":
    # === STEP 2: LLM Clinical Insights ===
    st.markdown("### MindScan AI Clinical Co-Pilot")
    st.caption("Pulls the live segmentation-evaluation analytics from the FastAPI "
               "backend and produces a radiologist-facing interpretation.")
    if st.button("Generate Automated Clinical Report", type="primary"):
        report = None
        try:
            report = _api_call("GET", "/api/segmentation-report")
        except Exception as exc:
            st.warning(f"Report API unreachable ({type(exc).__name__}). "
                       "Start the backend:  `uvicorn api.main:app --port 8000`")
        if report is not None:
            if report.get("total_evaluations", 0) == 0:
                st.info("No evaluations logged yet. Apply a clinician correction first "
                        "so metrics register with the API.")
            with st.expander("Raw evaluator metrics (from FastAPI)", expanded=False):
                st.json(report)
            with st.spinner("MindScan Co-Pilot is interpreting the results..."):
                try:
                    from braintumor.llm_reporter import segmentation_insight
                    insight = segmentation_insight(report)
                except Exception as exc:
                    insight = f"Co-Pilot generation failed: {type(exc).__name__}: {exc}"
            with st.chat_message("assistant"):
                st.markdown(insight)
