"""
AdaptiveScan - Brain Tumor MRI Analysis (Desktop GUI)
==================================================
A single Tkinter desktop application that drives the full ``braintumor``
pipeline: browse an MRI -> classify -> Grad-CAM -> segmentation -> tumor
analysis -> auto-generated medical report.

It loads the LATEST/BEST trained model automatically via
``braintumor.registry.ModelRegistry`` - no path editing required. The heavy
TensorFlow pipeline is loaded lazily in a background thread on first use, so the
window opens instantly.

Run:
    python -m app.gui
    # or:  python app/gui.py
"""

from __future__ import annotations  

import matplotlib
matplotlib.use('Agg')  
import matplotlib.pyplot as plt
import os
import sys
import threading
import traceback
import tkinter as tk
from pathlib import Path
from tkinter import ttk, filedialog, messagebox

from PIL import Image, ImageTk, ImageDraw

# Make the project root importable whether run as module or script.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# ---- theme ----------------------------------------------------------------
APP_TITLE = "AdaptiveScan - Brain Tumor MRI Analysis"
BG, PANEL, PANEL_L = "#0F172A", "#1E293B", "#334155"
ACCENT, ACCENT_D = "#38BDF8", "#0EA5E9"
TEXT, TEXT_DIM = "#F8FAFC", "#94A3B8"
SUCCESS, WARNING, DANGER = "#34D399", "#FBBF24", "#F87171"
VALID_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}


class AdaptiveScan(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1180x760")
        self.minsize(1040, 680)
        self.configure(bg=BG)

        self.pipeline = None            # lazily constructed BrainTumorPipeline
        self.current_image = None
        self._imgrefs = {}              # keep PhotoImage refs alive
        self._last_out = None

        # --- clinical verification (brush) state ---
        self.CANVAS_SZ = 320
        self._v_photo = None            # PhotoImage of the MRI on the canvas
        self._v_mask = None             # PIL 'L' mask painted by the clinician
        self._v_draw = None             # ImageDraw on _v_mask
        self._brush = 16
        self._corrected = False

        self._styles()
        self._build()

    # ---------------- styling ----------------
    def _styles(self):
        st = ttk.Style(self)
        try:
            st.theme_use("clam")
        except tk.TclError:
            pass
        st.configure("App.TFrame", background=BG)
        st.configure("Panel.TFrame", background=PANEL)
        st.configure("Title.TLabel", background=BG, foreground=TEXT, font=("Segoe UI", 20, "bold"))
        st.configure("Sub.TLabel", background=BG, foreground=TEXT_DIM, font=("Segoe UI", 10))
        st.configure("Sec.TLabel", background=PANEL, foreground=TEXT, font=("Segoe UI", 12, "bold"))
        st.configure("Dim.TLabel", background=PANEL, foreground=TEXT_DIM, font=("Segoe UI", 10))
        st.configure("Body.TLabel", background=PANEL, foreground=TEXT, font=("Segoe UI", 10))
        st.configure("Res.TLabel", background=PANEL, foreground=ACCENT, font=("Segoe UI", 20, "bold"))
        st.configure("Conf.TLabel", background=PANEL, foreground=SUCCESS, font=("Segoe UI", 16, "bold"))
        st.configure("Accent.TButton", background=ACCENT, foreground="#0B1220",
                     font=("Segoe UI", 11, "bold"), padding=(16, 9), borderwidth=0)
        st.map("Accent.TButton", background=[("active", ACCENT_D), ("disabled", PANEL_L)],
               foreground=[("disabled", TEXT_DIM)])
        st.configure("Ghost.TButton", background=PANEL_L, foreground=TEXT,
                     font=("Segoe UI", 10), padding=(12, 7), borderwidth=0)
        st.map("Ghost.TButton", background=[("active", "#475569")])
        st.configure("Bar.Horizontal.TProgressbar", background=ACCENT, troughcolor=PANEL_L)
        st.configure("TNotebook", background=BG, borderwidth=0)
        st.configure("TNotebook.Tab", background=PANEL, foreground=TEXT, padding=(14, 8))
        st.map("TNotebook.Tab", background=[("selected", PANEL_L)])

    # ---------------- layout ----------------
    def _build(self):
        head = ttk.Frame(self, style="App.TFrame")
        head.pack(fill="x", padx=20, pady=(16, 6))
        ttk.Label(head, text="AdaptiveScan", style="Title.TLabel").pack(anchor="w")
        ttk.Label(head, text="Browse an MRI -> classification, Grad-CAM, segmentation, "
                  "tumor analysis & auto report", style="Sub.TLabel").pack(anchor="w")

        body = ttk.Frame(self, style="App.TFrame")
        body.pack(fill="both", expand=True, padx=20, pady=10)
        body.columnconfigure(0, weight=0)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        # left: preview + result summary
        left = tk.Frame(body, bg=PANEL, highlightbackground=PANEL_L, highlightthickness=1)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        inner = ttk.Frame(left, style="Panel.TFrame")
        inner.pack(fill="both", expand=True, padx=16, pady=16)

        ttk.Label(inner, text="MRI Preview", style="Sec.TLabel").pack(anchor="w")
        self.preview = tk.Label(inner, bg=PANEL_L, width=46, height=18,
                                text="No image selected", fg=TEXT_DIM)
        self.preview.pack(pady=12)

        btns = ttk.Frame(inner, style="Panel.TFrame")
        btns.pack(fill="x")
        ttk.Button(btns, text="Browse MRI", style="Accent.TButton",
                   command=self.on_browse).pack(side="left")
        ttk.Button(btns, text="Save report", style="Ghost.TButton",
                   command=self.on_save).pack(side="left", padx=(10, 0))

        ttk.Label(inner, text="Prediction", style="Dim.TLabel").pack(anchor="w", pady=(18, 2))
        self.v_pred = tk.StringVar(value="-")
        ttk.Label(inner, textvariable=self.v_pred, style="Res.TLabel").pack(anchor="w")
        ttk.Label(inner, text="Confidence", style="Dim.TLabel").pack(anchor="w", pady=(12, 2))
        self.v_conf = tk.StringVar(value="-")
        ttk.Label(inner, textvariable=self.v_conf, style="Conf.TLabel").pack(anchor="w")
        self.conf_bar = ttk.Progressbar(inner, mode="determinate", maximum=100,
                                        length=300, style="Bar.Horizontal.TProgressbar")
        self.conf_bar.pack(anchor="w", pady=(6, 0))

        ttk.Label(inner, text="Segmentation", style="Dim.TLabel").pack(anchor="w", pady=(14, 2))
        self.v_seg = tk.StringVar(value="-")
        ttk.Label(inner, textvariable=self.v_seg, style="Body.TLabel",
                  wraplength=300, justify="left").pack(anchor="w")
        ttk.Label(inner, text="XAI", style="Dim.TLabel").pack(anchor="w", pady=(10, 2))
        self.v_xai = tk.StringVar(value="-")
        ttk.Label(inner, textvariable=self.v_xai, style="Body.TLabel").pack(anchor="w")

        # right: tabs
        right = ttk.Frame(body, style="App.TFrame")
        right.grid(row=0, column=1, sticky="nsew")
        self.tabs = ttk.Notebook(right)
        self.tabs.pack(fill="both", expand=True)
        self.tab_xai = self._image_tab("Grad-CAM")
        self.tab_seg = self._image_tab("Segmentation")
        self.tab_prob = self._image_tab("Probabilities")
        self.tab_report = self._text_tab("Report")
        self._build_verify_tab()

        foot = ttk.Frame(self, style="App.TFrame")
        foot.pack(fill="x", padx=20, pady=(2, 12))
        self.v_status = tk.StringVar(value="Ready. Model loads on first prediction.")
        ttk.Label(foot, textvariable=self.v_status, style="Sub.TLabel").pack(side="left")
        self.busy = ttk.Progressbar(foot, mode="indeterminate", length=160,
                                    style="Bar.Horizontal.TProgressbar")
        self.busy.pack(side="right")

    def _image_tab(self, name):
        f = tk.Frame(self.tabs, bg=PANEL)
        self.tabs.add(f, text=name)
        lbl = tk.Label(f, bg=PANEL, fg=TEXT_DIM, text="(run a prediction)")
        lbl.pack(fill="both", expand=True, padx=10, pady=10)
        return lbl

    def _text_tab(self, name):
        f = tk.Frame(self.tabs, bg=PANEL)
        self.tabs.add(f, text=name)
        txt = tk.Text(f, wrap="word", bg=PANEL, fg=TEXT, bd=0, padx=14, pady=12,
                      font=("Consolas", 10), insertbackground=TEXT)
        txt.pack(fill="both", expand=True)
        txt.insert("1.0", "The generated medical report will appear here.")
        txt.configure(state="disabled")
        return txt

    # ---------------- events ----------------
    def on_browse(self):
        path = filedialog.askopenfilename(
            title="Select an MRI image",
            filetypes=[("Images", "*.jpg *.jpeg *.png *.bmp *.tif *.tiff"), ("All", "*.*")])
        if not path:
            return
        if Path(path).suffix.lower() not in VALID_EXT:
            messagebox.showerror("Invalid image", "Unsupported file type.")
            return
        self.current_image = path
        self._show_preview(path)
        self._set_busy(True, "Analyzing... (loading model on first run)")
        threading.Thread(target=self._analyze_thread, args=(path,), daemon=True).start()

    def _analyze_thread(self, path):
        try:
            if self.pipeline is None:
                from braintumor.pipeline import BrainTumorPipeline
                self.pipeline = BrainTumorPipeline(verbose=False)
            out = self.pipeline.analyze(path, save_dir=None, make_figures=True)
            self.after(0, lambda: self._render(out))
        except Exception as exc:
            tb = traceback.format_exc(limit=5)
            self.after(0, lambda: self._error(exc, tb))

    def _render(self, out):
        self._last_out = out
        r = out["result"]
        self.v_pred.set(r.prediction.upper())
        self.v_conf.set(f"{r.confidence*100:.2f}%")
        self.conf_bar["value"] = r.confidence * 100

        # surface the NEW segmentation method + coverage and the (locked) XAI method
        seg = r.segmentation_summary
        if seg is not None:
            self.v_seg.set(f"{seg.method}\n{seg.mask_brain_coverage_pct:.1f}% of brain, "
                           f"{seg.mask_area_px} px")
        else:
            self.v_seg.set("none (no tumor / not run)")
        self.v_xai.set(r.xai_summary.method if r.xai_summary else "none")

        figs = out.get("figures", {})
        self._fig_to_tab(figs.get("xai"), self.tab_xai, "No Grad-CAM (healthy / unavailable).")
        self._fig_to_tab(figs.get("segmentation"), self.tab_seg, "No segmentation (healthy).")
        self._fig_to_tab(figs.get("probabilities"), self.tab_prob, "-")

        self.tab_report.configure(state="normal")
        self.tab_report.delete("1.0", "end")
        self.tab_report.insert("1.0", out["report_markdown"])
        self.tab_report.configure(state="disabled")

        # load the MRI into the Clinical Verification canvas for painting
        if self.current_image:
            self._load_verify_canvas(self.current_image)
        self._last_correction = None

        self._set_busy(False, f"Done: {r.prediction.upper()} ({r.confidence*100:.1f}%).")

    def _fig_to_tab(self, fig, label, empty_msg):
        if fig is None:
            label.configure(image="", text=empty_msg)
            return
        import tempfile
        tmp = Path(tempfile.gettempdir()) / f"mindscan_{id(label)}.png"
        try:
            fig.savefig(tmp, dpi=110, bbox_inches="tight", facecolor="white")
            import matplotlib.pyplot as plt
            plt.close(fig)
            im = Image.open(tmp)
            im.thumbnail((820, 560), Image.LANCZOS)
            ph = ImageTk.PhotoImage(im)
            self._imgrefs[id(label)] = ph
            label.configure(image=ph, text="")
        except Exception as e:
            label.configure(image="", text=f"figure render error: {e}")

    def on_save(self):
        if not self._last_out:
            messagebox.showinfo("Nothing to save", "Run a prediction first.")
            return
        d = filedialog.askdirectory(title="Choose a folder to save the case")
        if not d:
            return
        try:
            saved = self.pipeline._save(self._last_out, d)
            messagebox.showinfo("Saved", "Wrote:\n" + "\n".join(Path(p).name for p in saved))
        except Exception as e:
            messagebox.showerror("Save failed", str(e))

    def _show_preview(self, path):
        try:
            im = Image.open(path)
            im.thumbnail((360, 360), Image.LANCZOS)
            ph = ImageTk.PhotoImage(im)
            self._imgrefs["preview"] = ph
            self.preview.configure(image=ph, text="")
        except Exception as e:
            self.preview.configure(image="", text=f"preview error: {e}")

    # ================= Clinical Verification Panel =================
    def _build_verify_tab(self):
        f = tk.Frame(self.tabs, bg=PANEL)
        self.tabs.add(f, text="Clinical Verification")

        top = tk.Frame(f, bg=PANEL); top.pack(fill="x", padx=10, pady=(10, 0))
        tk.Label(top, text="Clinical Verification Panel", bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 12, "bold")).pack(side="left")
        tk.Label(top, text="  Paint the true tumor region, then Apply Correction.",
                 bg=PANEL, fg=TEXT_DIM, font=("Segoe UI", 9)).pack(side="left")
        # Make the (non-)learning behavior unambiguous for clinicians.
        tk.Label(f, text="Manual override only: recomputes tumor metrics (area, bbox, "
                 "axes) from your mask and runs an operator-guided re-classification. "
                 "It does NOT retrain the model or change any weights.",
                 bg=PANEL, fg=WARNING, font=("Segoe UI", 9), wraplength=760,
                 justify="left").pack(fill="x", padx=10, pady=(2, 6))

        mid = tk.Frame(f, bg=PANEL); mid.pack(fill="both", expand=True, padx=10, pady=6)

        # canvas (left)
        self.v_canvas = tk.Canvas(mid, width=self.CANVAS_SZ, height=self.CANVAS_SZ,
                                  bg=PANEL_L, highlightthickness=0, cursor="dot")
        self.v_canvas.grid(row=0, column=0, rowspan=6, sticky="nw")
        self.v_canvas.bind("<B1-Motion>", self._on_paint)
        self.v_canvas.bind("<Button-1>", self._on_paint)

        # controls (right)
        ctl = tk.Frame(mid, bg=PANEL); ctl.grid(row=0, column=1, sticky="nw", padx=14)
        tk.Label(ctl, text="Brush size", bg=PANEL, fg=TEXT_DIM,
                 font=("Segoe UI", 9)).pack(anchor="w")
        self.v_brush = tk.Scale(ctl, from_=4, to=40, orient="horizontal", length=180,
                                bg=PANEL, fg=TEXT, troughcolor=PANEL_L,
                                highlightthickness=0, command=self._set_brush)
        self.v_brush.set(self._brush); self.v_brush.pack(anchor="w")
        ttk.Button(ctl, text="Clear paint", style="Ghost.TButton",
                   command=self._clear_paint).pack(anchor="w", pady=(6, 2))
        ttk.Button(ctl, text="Apply Correction", style="Accent.TButton",
                   command=self._apply_correction).pack(anchor="w", pady=4)
        ttk.Button(ctl, text="Save Verified Report", style="Ghost.TButton",
                   command=self._save_verified).pack(anchor="w", pady=2)

        self.v_metrics = tk.Text(f, height=12, wrap="word", bg=PANEL_L, fg=TEXT,
                                 bd=0, padx=12, pady=10, font=("Consolas", 9))
        self.v_metrics.pack(fill="both", expand=True, padx=10, pady=(4, 10))
        self.v_metrics.insert("1.0", "Run a prediction, then paint the tumor here to "
                              "recompute metrics and (operator-guided) re-classify.")
        self.v_metrics.configure(state="disabled")

    def _set_brush(self, val):
        self._brush = int(float(val))

    def _load_verify_canvas(self, path):
        try:
            im = Image.open(path).convert("RGB").resize((self.CANVAS_SZ, self.CANVAS_SZ))
            self._v_photo = ImageTk.PhotoImage(im)
            self.v_canvas.delete("all")
            self.v_canvas.create_image(0, 0, anchor="nw", image=self._v_photo)
            self._v_mask = Image.new("L", (self.CANVAS_SZ, self.CANVAS_SZ), 0)
            self._v_draw = ImageDraw.Draw(self._v_mask)
            self._corrected = False
        except Exception as e:
            self.v_canvas.delete("all")
            self.v_canvas.create_text(10, 10, anchor="nw", fill=DANGER,
                                      text=f"canvas error: {e}")

    def _on_paint(self, event):
        if self._v_draw is None:
            return
        r = self._brush
        x, y = event.x, event.y
        self.v_canvas.create_oval(x - r, y - r, x + r, y + r, fill="#22D3EE",
                                  outline="", stipple="gray50")
        self._v_draw.ellipse([x - r, y - r, x + r, y + r], fill=255)

    def _clear_paint(self):
        if self.current_image:
            self._load_verify_canvas(self.current_image)

    def _apply_correction(self):
        if self._last_out is None or self._v_mask is None:
            messagebox.showinfo("No data", "Run a prediction and paint a region first.")
            return
        import numpy as np
        if np.asarray(self._v_mask).sum() == 0:
            messagebox.showinfo("Empty mask", "Paint the tumor region first.")
            return
        self._set_busy(True, "Applying clinician correction...")
        threading.Thread(target=self._apply_thread, daemon=True).start()

    def _apply_thread(self):
        try:
            import numpy as np, cv2
            from braintumor import clinical_feedback as cf
            from braintumor.preprocessing import load_rgb
            pipe = self.pipeline
            sz = pipe.primary.img_size
            rgb = cv2.resize(load_rgb(self.current_image), (sz, sz))
            umask = cv2.resize(np.asarray(self._v_mask), (sz, sz),
                               interpolation=cv2.INTER_NEAREST)
            d = cf.recompute_from_user_mask(rgb, umask,
                    predicted_class=self._last_out["result"].prediction,
                    confidence=self._last_out["result"].confidence)
            override = cf.region_constrained_reclassify(
                pipe.primary_model, rgb, umask, img_size=sz,
                class_names=pipe.class_names,
                rescale_to_unit=pipe.primary.rescale_to_unit)
            self._last_correction = {"metrics": d["metrics"], "override": override}
            self.after(0, lambda: self._show_correction(d["metrics"], override))
        except Exception as exc:
            tb = traceback.format_exc(limit=4)
            self.after(0, lambda: self._error(exc, tb))

    def _show_correction(self, metrics, override):
        self._corrected = True
        lines = [
            "PHYSICIAN-CORRECTED METRICS (from painted mask)",
            "-" * 48,
            f"  area            : {metrics.get('area_px')} px "
            f"({metrics.get('area_pct_brain')}% of brain)",
            f"  major / minor   : {metrics.get('major_axis_px')} / "
            f"{metrics.get('minor_axis_px')} px",
            f"  ellipsoid vol*  : {metrics.get('ellipsoidal_volume_px3_est')} px^3 "
            f"(*single-slice estimate)",
            f"  bbox            : {metrics.get('bbox')}",
            f"  quadrant        : {metrics.get('quadrant')}",
            "",
            "OPERATOR-GUIDED RE-CLASSIFICATION",
            "-" * 48,
            f"  region-masked   : {override['prediction'].upper()} "
            f"({override['confidence']*100:.1f}%)  [{override['method']}]",
            f"  NOTE: {override['caveat']}",
            "",
            ">> No model weights were changed (this is a manual override, not "
            "active learning). 'Save Verified Report' logs the correction for "
            "later offline fine-tuning.",
        ]
        self.v_metrics.configure(state="normal")
        self.v_metrics.delete("1.0", "end")
        self.v_metrics.insert("1.0", "\n".join(lines))
        self.v_metrics.configure(state="disabled")
        self._set_busy(False, "Correction applied. Save a Verified Report to log it.")

    def _save_verified(self):
        if self._last_out is None or not getattr(self, "_last_correction", None):
            messagebox.showinfo("Nothing to save", "Apply a correction first.")
            return
        try:
            import numpy as np
            from braintumor import clinical_feedback as cf
            from braintumor.generate_report import generate_markdown_report
            override = self._last_correction["override"]
            metrics = self._last_correction["metrics"]
            case = cf.log_feedback(
                image_path=self.current_image, image_rgb=None,
                user_mask=np.asarray(self._v_mask),
                model_prediction=self._last_out["result_json"],
                corrected_label=override["prediction"],
                corrected_metrics=metrics,
                notes="Clinician verification via GUI brush tool.")
            md = generate_markdown_report(
                self._last_out["result"], verified=True, corrected=True)
            (Path(case) / "verified_report.md").write_text(md, encoding="utf-8")
            self.tab_report.configure(state="normal")
            self.tab_report.delete("1.0", "end")
            self.tab_report.insert("1.0", md)
            self.tab_report.configure(state="disabled")
            messagebox.showinfo("Verified report saved",
                                f"Logged correction + verified report to:\n{case}")
        except Exception as e:
            messagebox.showerror("Save failed", str(e))

    def _error(self, exc, tb):
        self._set_busy(False, "Prediction failed.")
        messagebox.showerror("Error", f"{type(exc).__name__}: {exc}\n\n{tb}")

    def _set_busy(self, busy, status=None):
        if busy:
            self.busy.start(12)
        else:
            self.busy.stop()
        if status:
            self.v_status.set(status)
        self.update_idletasks()


def main():
    AdaptiveScan().mainloop()


if __name__ == "__main__":
    main()
