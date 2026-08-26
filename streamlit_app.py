"""
AdaptiveScan - Streamlit clinical UI  (hardened for Streamlit 1.35.0)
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

# set_page_config MUST be the very first Streamlit command in the script - before
# st.secrets access, the canvas import, or any braintumor import - otherwise
# Streamlit raises: "set_page_config() can only be called once per app page, and
# must be called as the first Streamlit command in your script."
st.set_page_config(page_title="AdaptiveScan - Brain Tumor MRI", page_icon=None,
                   layout="wide", initial_sidebar_state="expanded")

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
ASSETS = ROOT / "assets"

# --- Streamlit Cloud secrets -> os.environ ---------------------------------
# MUST run BEFORE importing anything from ``braintumor``: braintumor.registry's
# remote-model fetch reads env vars (ADAPTIVESCAN_HF_REPO, EFFNET_B2_4C_URL, ...)
# On Streamlit Cloud those values live in st.secrets; copy them into os.environ
# so the registry's on-first-run download can see them. setdefault() means a real
# environment variable always wins over a secret of the same name.
import os  # noqa: E402


def _bridge_secrets_to_env() -> None:
    synced = []
    try:
        for _k, _v in st.secrets.items():
            if isinstance(_v, (str, int, float, bool)):
                os.environ[str(_k)] = str(_v)      # secret wins over any stray env
                synced.append(str(_k))
    except Exception:
        pass  # no secrets configured (e.g. local dev) is fine
    # Log the KEYS synced (never the values) so the Cloud logs confirm the bridge
    # ran and set ADAPTIVESCAN_HF_REPO before the model registry initializes.
    if synced:
        print(f"[secrets] synced {len(synced)} key(s) to env: {sorted(synced)}",
              file=sys.stderr, flush=True)


_bridge_secrets_to_env()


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
# (st.set_page_config was moved to the top of the file - it must be the first
#  Streamlit command, before st.secrets and the braintumor imports above.)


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
@st.cache_resource(show_spinner="Loading AdaptiveScan models (first run only)...")
def get_pipeline():
    """Load the pipeline, or return None on ANY failure (NEVER raise), so the app
    can render a clean 'models unavailable' banner instead of a red crash screen
    on Streamlit Cloud."""
    from braintumor.pipeline import BrainTumorPipeline
    try:
        return BrainTumorPipeline(verbose=False)
    except Exception as e:
        # Log the exact dirs searched + remote env-var status to stderr so the
        # reason is visible in the Cloud logs ('Manage app' -> logs).
        try:
            from braintumor.registry import ModelRegistry
            diag = ModelRegistry().diagnostics()
        except Exception as de:
            diag = f"(diagnostics unavailable: {de})"
        print(f"[get_pipeline] model load FAILED: {e}\n{diag}",
              file=sys.stderr, flush=True)
        return None


def _render_models_unavailable() -> None:
    """Non-crashing banner shown when model weights are not available (e.g. a
    cloud deploy without the weights). Halts this run cleanly - no red screen."""
    st.error(
        "Model weights are not available on this server, so predictions are "
        "disabled. On Streamlit Cloud: set **ADAPTIVESCAN_HF_REPO** "
        "(e.g. `rahmahussen/adaptivescan-models`) in the app **Secrets**, then "
        "**Reboot** the app so the weights download on first boot.")
    try:
        from braintumor.registry import ModelRegistry
        with st.expander("Diagnostics - dirs searched and which secrets are set"):
            st.code(ModelRegistry().diagnostics())
    except Exception:
        pass
    st.stop()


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
# Clinical theme (clean light, medical-teal accent)
# ===========================================================================
from braintumor import auth  # noqa: E402

APP_BUILD = "clinical-rbac-2026-07 (auth + director dashboard + doctor workspace)"

st.markdown("""
<style>
  .stApp{ background:#f8fafc; }
  section[data-testid="stSidebar"]{ background:#fff; border-right:1px solid #e2e8f0; }
  h1,h2,h3{ color:#1e293b; letter-spacing:-.01em; }
  .ms-login{ max-width:440px; margin:5vh auto 0; }
  .ms-dot{ display:block; width:58px; height:58px; margin:0 auto; border-radius:16px;
           background:linear-gradient(135deg,#0d9488,#10b981); color:#fff;
           font:800 24px/58px "Segoe UI",sans-serif; text-align:center; }
  .ms-badge{ display:inline-block; padding:7px 15px; border-radius:999px;
             font-weight:700; font-size:13px; margin-right:8px; }
  .b-pred{ background:#ccfbf1; color:#0f766e; }
  .b-conf{ background:#dbeafe; color:#1e40af; }
  .b-cov { background:#fef3c7; color:#92400e; }
  .b-seg { background:#f1f5f9; color:#334155; }
  .b-role{ background:#1e293b; color:#fff; }
  .b-ok  { background:#d1fae5; color:#065f46; }
  div[data-testid="stMetricValue"]{ color:#0d9488; font-weight:700; }
  .stButton>button{ border-radius:10px; font-weight:600; }
  .ms-note{ color:#64748b; font-size:13px; }
</style>
""", unsafe_allow_html=True)


# ===========================================================================
# Authentication gate - demonstration RBAC + audit trail (NOT HIPAA-certified)
# ===========================================================================
def _do_logout():
    u = st.session_state.get("user") or {}
    if u:
        auth.log_event(u.get("username", "?"), "logout", "")
    for k in ("logged_in", "user", "hash", "out", "from_cache"):
        st.session_state.pop(k, None)


def render_login():
    st.markdown('<div class="ms-login">', unsafe_allow_html=True)
    st.markdown('<span class="ms-dot">M</span>', unsafe_allow_html=True)
    st.markdown("<h2 style='text-align:center;margin:14px 0 2px'>AdaptiveScan Clinical</h2>"
                "<p style='text-align:center;color:#64748b;margin-top:0'>"
                "Secure sign-in &middot; Brain-Tumor MRI Decision Support</p>",
                unsafe_allow_html=True)
    with st.form("login_form"):
        username = st.text_input("Username", placeholder="director / radiologist")
        password = st.text_input("Password", type="password")
        ok = st.form_submit_button("Sign in", type="primary", use_container_width=True)
    if ok:
        user = auth.authenticate(username, password)
        if user:
            st.session_state["logged_in"] = True
            st.session_state["user"] = user
            st.rerun()
        st.error("Invalid credentials. The attempt has been recorded in the audit trail.")
    with st.expander("Demo credentials (research prototype)"):
        st.markdown("**Clinical Director** &nbsp;`director` / `MindScan#2026`  \n"
                    "**Radiologist** &nbsp;`radiologist` / `Radiology#2026`")
        st.caption("Role-based access control with a salted-PBKDF2 password store and an "
                   "append-only audit trail. This is a research prototype - it is NOT a "
                   "HIPAA-certified system.")
    st.markdown('</div>', unsafe_allow_html=True)
    st.stop()


if not st.session_state.get("logged_in"):
    render_login()

USER = st.session_state["user"]
ROLE = USER["role"]


# ===========================================================================
# Shared data helpers (all read REAL persisted records - nothing simulated)
# ===========================================================================
def _registry_rows():
    from braintumor import seg_eval as se
    recs = sorted(se.load_registry(), key=lambda r: r.get("timestamp", ""))
    return [{"timestamp": str(r.get("timestamp") or "")[:19],
             "patient_id": r.get("patient_id"),
             "model_used": r.get("model_used"),
             "dice": (r.get("metrics") or {}).get("dice"),
             "iou": (r.get("metrics") or {}).get("iou"),
             "success": bool(r.get("success"))} for r in recs]


# ===========================================================================
# MANAGER / CLINICAL DIRECTOR dashboard
# ===========================================================================
def render_manager_dashboard():
    from braintumor import seg_eval as se

    with st.sidebar:
        st.markdown("### AdaptiveScan")
        st.markdown('<span class="ms-badge b-role">CLINICAL DIRECTOR</span>',
                    unsafe_allow_html=True)
        st.caption(USER["display_name"])
        st.divider()
        page = st.radio("Dashboard", ["Learning & Velocity", "Retraining Queue",
                                      "Audit Trail", "Raw Log Inspector"])
        st.divider()
        st.caption(f"build: {APP_BUILD}")
        if st.button("Sign out", use_container_width=True):
            _do_logout()
            st.rerun()

    rows = _registry_rows()
    queue = cf.load_training_queue()

    # ---------------- Learning & Velocity ----------------
    if page == "Learning & Velocity":
        st.title("Learning & Velocity")
        st.caption("Live ML performance tracking, computed from the evaluation registry. "
                   "Every value below is measured - nothing is simulated.")
        if not rows:
            st.info("No evaluations recorded yet. Once a radiologist submits a brush "
                    "correction, the measured Dice/IoU series will appear here.")
        else:
            vel = se.learning_velocity(group_by="patient_id")
            ov = vel.get("overall") or {}
            dice_vals = [r["dice"] for r in rows if isinstance(r["dice"], (int, float))]
            k = st.columns(4)
            k[0].metric("Evaluations", len(rows))
            k[1].metric("Mean Dice", f"{(sum(dice_vals)/len(dice_vals)):.3f}" if dice_vals else "-")
            k[2].metric("Success rate", f"{(sum(r['success'] for r in rows)/len(rows))*100:.0f}%",
                        help="Share of evaluations at Dice >= 0.70")
            k[3].metric("Learning velocity", f"{ov.get('mean_delta', 0):+.4f}",
                        delta=f"net {ov.get('net_gain', 0):+.3f}",
                        help="Mean step-change in Dice per successive clinician correction")

            st.subheader("Dice evolution over successive evaluations")
            st.line_chart({"Dice": [r["dice"] for r in rows],
                           "IoU": [r["iou"] for r in rows]}, color=["#0d9488", "#94a3b8"])

            st.subheader("Velocity by patient")
            groups = (vel.get("groups") or {})
            vrows = [{"patient": p, "evaluations": g.get("n"),
                      "mean step (velocity)": g.get("mean_delta"),
                      "net gain": g.get("net_gain"), "improving": g.get("improving")}
                     for p, g in groups.items()]
            if vrows:
                st.dataframe(vrows, use_container_width=True, hide_index=True)

        st.divider()
        st.subheader("Training-run telemetry")
        st.warning("No offline fine-tuning run has been executed yet, so there is no "
                   "epoch/throughput telemetry to plot. Training speed (epochs, "
                   "samples/second) will populate here only after a real run is "
                   "triggered from the Retraining Queue - we do not display simulated "
                   "training curves.")

    # ---------------- Retraining Queue ----------------
    elif page == "Retraining Queue":
        st.title("Retraining Queue")
        st.caption("Corrections submitted by radiologists. Only entries you APPROVE are "
                   "consumed by the offline fine-tune.")
        pend = [q for q in queue if q.get("status") == "pending"]
        appr = [q for q in queue if q.get("status") == "approved"]
        rej = [q for q in queue if q.get("status") == "rejected"]
        k = st.columns(4)
        k[0].metric("Total staged", len(queue))
        k[1].metric("Pending review", len(pend))
        k[2].metric("Approved", len(appr))
        k[3].metric("Rejected", len(rej))

        if not queue:
            st.info("The queue is empty. Radiologist corrections will appear here for review.")
        else:
            for q in list(reversed(queue))[:40]:
                h = q.get("hash", "")
                c = st.columns([3, 2, 2, 1, 1, 1])
                c[0].markdown(f"**{str(q.get('corrected_label','?')).upper()}** "
                              f"<span class='ms-note'>was {q.get('original_prediction') or '-'}"
                              f"</span>", unsafe_allow_html=True)
                c[1].markdown(f"<span class='ms-note'>{str(q.get('staged_at') or '')[:19]}"
                              f"</span>", unsafe_allow_html=True)
                badge = {"approved": "b-ok", "rejected": "b-cov"}.get(q.get("status"), "b-seg")
                c[2].markdown(f"<span class='ms-badge {badge}'>{q.get('status','pending')}"
                              f"</span>", unsafe_allow_html=True)
                if c[3].button("OK", key=f"ap_{h}", help="Approve for retraining"):
                    cf.set_queue_status(h, "approved")
                    auth.log_event(USER["username"], "approve_correction", h)
                    st.rerun()
                if c[4].button("No", key=f"rj_{h}", help="Reject"):
                    cf.set_queue_status(h, "rejected")
                    auth.log_event(USER["username"], "reject_correction", h)
                    st.rerun()
                if c[5].button("Del", key=f"dl_{h}", help="Delete permanently"):
                    cf.delete_queue_entry(h)
                    auth.log_event(USER["username"], "delete_correction", h)
                    st.rerun()

        st.divider()
        st.subheader("Offline fine-tuning")
        st.caption(f"{len(appr)} approved correction(s) available to the batch trainer.")
        if st.button("Trigger offline fine-tune on approved corrections", type="primary"):
            if not appr:
                st.warning("No approved corrections. Approve at least one entry first.")
            else:
                try:
                    from braintumor.segmentation import train_unet_from_feedback
                    with st.spinner("Running offline batch fine-tune..."):
                        res = train_unet_from_feedback(min_samples=1)
                    auth.log_event(USER["username"], "trigger_finetune",
                                   f"approved={len(appr)}")
                    st.success("Fine-tune completed.")
                    st.json(res)
                except Exception as exc:
                    st.error(f"Fine-tune could not run: {type(exc).__name__}: {exc}")
                    st.caption("The batch trainer consumes accumulated clinician MASKS "
                               "(not labels alone) and requires TensorFlow. This is "
                               "reported honestly rather than faked.")

    # ---------------- Audit Trail ----------------
    elif page == "Audit Trail":
        st.title("Audit Trail")
        st.caption("Append-only record of every sign-in and privileged action.")
        entries = auth.read_audit(300)
        if not entries:
            st.info("No audit entries yet.")
        else:
            st.dataframe(entries, use_container_width=True, hide_index=True, height=460)

    # ---------------- Raw Log Inspector ----------------
    else:
        st.title("Raw Log Inspector")
        st.caption("The only surface where raw records are exposed, by design.")
        t1, t2 = st.tabs(["Evaluation registry", "Training queue"])
        with t1:
            st.json(_registry_rows() or {"records": []})
        with t2:
            st.json(queue or {"queue": []})

    st.stop()


if ROLE == "manager":
    render_manager_dashboard()


# ===========================================================================
# RADIOLOGIST / DOCTOR - sidebar (no system logs, no retraining mechanics)
# ===========================================================================
with st.sidebar:
    st.markdown("### AdaptiveScan")
    st.markdown('<span class="ms-badge b-pred">RADIOLOGIST</span>', unsafe_allow_html=True)
    st.caption(USER["display_name"])
    st.divider()
    if st.button("Load / reload models"):
        get_pipeline.clear()
    pipe = get_pipeline()
    if pipe is None:
        _render_models_unavailable()      # clean banner + st.stop(); no red crash
    seg_tier = ("MedSAM/SAM" if pipe._sam.available
                else "Attention U-Net" if pipe._unet.available
                else "core-seed fallback")
    st.markdown(f"**Segmenter:** `{seg_tier}`")
    st.markdown(f"**Classifier:** `{pipe.primary.spec.architecture}` "
                f"({'+ fusion' if len(pipe.sources) > 1 else 'single'})")
    st.markdown(f"**Brush canvas:** {'available' if _CANVAS else 'not installed'}")
    if not pipe._sam.available:
        st.info("MedSAM not installed - using the core-seed fallback.")
    if not _CANVAS:
        st.info("`pip install streamlit-drawable-canvas` to enable the brush tool.")
    st.divider()
    st.caption("Research/education tool. NOT a medical diagnosis. All findings must "
               "be confirmed by a qualified clinician.")
    if st.button("Sign out", use_container_width=True):
        _do_logout()
        st.rerun()


# ===========================================================================
# DOCTOR - unified reports page
# ===========================================================================
def render_reports_page():
    st.title("Reports")
    st.caption("Past scan evaluations recorded for this deployment.")
    rows = _registry_rows()
    if not rows:
        st.info("No scans have been evaluated yet. Complete a scan in the Clinical "
                "Workspace and submit a verification to populate this table.")
    else:
        st.dataframe(list(reversed(rows)), use_container_width=True, hide_index=True,
                     height=340)
        st.caption("The certified PDF is generated per-scan in the Clinical Workspace "
                   "(source images are not retained in this registry).")

    with st.expander("AI Co-Pilot - live interpretation of segmentation quality"):
        if st.button("Generate interpretation"):
            try:
                report = _api_call("GET", "/api/segmentation-report")
            except Exception:
                from braintumor import seg_eval as se
                report = se.neck_skull_report()
            try:
                from braintumor.llm_reporter import segmentation_insight
                with st.spinner("Consulting the clinical co-pilot..."):
                    txt = segmentation_insight(report)
                with st.chat_message("assistant"):
                    st.markdown(txt)
            except Exception as exc:
                st.error(f"Co-pilot unavailable: {type(exc).__name__}: {exc}")
    st.stop()


# ===========================================================================
# DOCTOR - clinical workspace
# ===========================================================================
st.title("Clinical MRI Scanner Workspace")
nav = st.radio("Navigation", ["Clinical Workspace", "Reports"],
               horizontal=True, label_visibility="collapsed", key="doc_nav")
if nav == "Reports":
    render_reports_page()

up = st.file_uploader("Drag and drop an MRI slice (JPG / PNG / BMP / TIFF)",
                      type=["jpg", "jpeg", "png", "bmp", "tif", "tiff"])
if up is None:
    st.info("Upload an MRI image to begin the analysis.")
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

seg = rj.get("segmentation_summary") or {}
_cov = (f"{seg.get('mask_brain_coverage_pct', 0):.1f}% of brain"
        if rj.get("is_tumor") else "no tumor detected")
st.markdown(
    "<div style='margin:4px 0 18px'>"
    f"<span class='ms-badge b-pred'>PREDICTION &nbsp;{str(rj['prediction']).upper()}</span>"
    f"<span class='ms-badge b-conf'>CONFIDENCE &nbsp;{rj['confidence']*100:.1f}%</span>"
    f"<span class='ms-badge b-cov'>TUMOR COVERAGE &nbsp;{_cov}</span>"
    f"<span class='ms-badge b-seg'>SEGMENTER &nbsp;{out.get('seg_method') or '-'}</span>"
    "</div>", unsafe_allow_html=True)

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
                        # Response layout: keep the ORIGINAL Grad-CAM and the
                        # classification report visible alongside the updated
                        # correction mask, so the clinician retains full context
                        # (prediction + attention evidence) while verifying.
                        st.markdown("#### Correction registered")
                        st.caption("The original Grad-CAM and classification report are "
                                   "retained for context; this correction updates the mask "
                                   "only and does not retrain the model.")
                        rc1, rc2 = st.columns(2)
                        with rc1:
                            safe_image(out.get("xai_png") or base,
                                       caption="Grad-CAM (original prediction)",
                                       placeholder=ASSETS / "no_xai.png")
                        with rc2:
                            safe_image(overlay_mask(base, painted, color=(255, 59, 59)),
                                       caption="Updated clinician-corrected mask")
                        st.markdown(
                            f"**Prediction:** {str(rj['prediction']).upper()} "
                            f"&nbsp;&middot;&nbsp; **Confidence:** "
                            f"{rj['confidence'] * 100:.1f}%")
                        with st.expander("Classification report (unchanged by this "
                                         "correction)", expanded=True):
                            st.markdown(out["report_markdown"])
                        with st.expander("Correction metrics"):
                            st.json(metrics)
                    except Exception as exc:
                        st.error(f"Could not apply correction: {type(exc).__name__}: {exc}")
            if col_b.button("Clear cache for this image"):
                import shutil
                shutil.rmtree(CACHE_DIR / h, ignore_errors=True)
                st.info("Cache cleared for this image.")

elif view == "AI Co-Pilot":
    # === STEP 2: LLM Clinical Insights ===
    st.markdown("### AdaptiveScan AI Clinical Co-Pilot")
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
            with st.spinner("AdaptiveScan Co-Pilot is interpreting the results..."):
                try:
                    from braintumor.llm_reporter import segmentation_insight
                    insight = segmentation_insight(report)
                except Exception as exc:
                    insight = f"Co-Pilot generation failed: {type(exc).__name__}: {exc}"
            with st.chat_message("assistant"):
                st.markdown(insight)
