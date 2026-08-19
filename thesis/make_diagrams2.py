"""Additional original diagrams for the expanded thesis.

All figures are drawn from scratch (matplotlib) — no third-party medical imagery
is copied, so there is no licensing question. Anatomical schematics are
stylised teaching diagrams, not tracings of copyrighted atlas plates.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import (FancyBboxPatch, FancyArrowPatch, Ellipse,
                                Rectangle, Circle, Polygon, Wedge)

FIG = Path("/tmp/figs"); FIG.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, AMBER, RED, GREY = "#1f3b6e", "#2a9d8f", "#e9a13b", "#c1443c", "#8d99ae"
LIGHT, PAPER, PURPLE = "#dfe7f2", "#f5f7fa", "#7b6d8d"
plt.rcParams.update({"font.family": "DejaVu Sans", "figure.dpi": 300,
                     "savefig.dpi": 300, "savefig.bbox": "tight",
                     "savefig.facecolor": "white", "font.size": 9,
                     "axes.titlesize": 10, "axes.titleweight": "bold",
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.25,
                     "legend.frameon": False})


def box(ax, x, y, w, h, text, fc=LIGHT, ec=NAVY, fs=7.4, bold=False, tc="#12203a"):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle="round,pad=0.012,rounding_size=0.02",
                                fc=fc, ec=ec, lw=1.1, zorder=2))
    ax.text(x + w/2, y + h/2, text, ha="center", va="center", fontsize=fs,
            zorder=3, color=tc, fontweight="bold" if bold else "normal",
            linespacing=1.35)


def arrow(ax, p0, p1, color=NAVY, lw=1.3, ls="-", rad=0.0, style="-|>"):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle=style, mutation_scale=10,
                                 lw=lw, color=color, linestyle=ls, zorder=1,
                                 connectionstyle=f"arc3,rad={rad}",
                                 shrinkA=2, shrinkB=2))


def canvas(w, h):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    return fig, ax


def brain_outline(ax, cx, cy, rx, ry, fc="#e9edf3", ec="#5b6b85", lw=1.2):
    """Stylised axial brain: skull ring, parenchyma, ventricles, midline."""
    ax.add_patch(Ellipse((cx, cy), rx*2.14, ry*2.14, fc="#cfd6e0", ec=ec, lw=lw, zorder=1))
    ax.add_patch(Ellipse((cx, cy), rx*2, ry*2, fc=fc, ec=ec, lw=0.8, zorder=2))
    ax.plot([cx, cx], [cy-ry*0.92, cy+ry*0.92], color=ec, lw=0.7, ls="--", zorder=3)
    for s in (-1, 1):
        ax.add_patch(Ellipse((cx + s*rx*0.24, cy + ry*0.05), rx*0.20, ry*0.42,
                             angle=s*12, fc="#b9c4d4", ec=ec, lw=0.5, zorder=3))


# ══════════════════════════════════════════════ Fig: tumour classes anatomy
fig, axes = plt.subplots(2, 2, figsize=(7.6, 6.6))
axes = axes.ravel()
titles = ["(a) Glioma", "(b) Meningioma", "(c) Pituitary adenoma", "(d) No tumour"]
for ax, t in zip(axes, titles):
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off"); ax.set_title(t, fontsize=11.5)
    brain_outline(ax, 0.5, 0.56, 0.31, 0.355)

# glioma: irregular infiltrative intra-axial mass with oedema halo
ax = axes[0]
ax.add_patch(Ellipse((0.38, 0.65), 0.27, 0.24, angle=18, fc="#f3d3cf",
                     ec=RED, lw=0.8, ls=":", zorder=4, alpha=0.85))
blob = np.array([[0.32,0.65],[0.36,0.73],[0.44,0.75],[0.48,0.69],[0.46,0.61],
                 [0.40,0.56],[0.34,0.59]])
ax.add_patch(Polygon(blob, closed=True, fc=RED, ec="#8f2f28", lw=1.0, zorder=5, alpha=0.9))
ax.annotate("irregular,\ninfiltrative margin", xy=(0.45, 0.72), xytext=(0.76, 0.845),
            fontsize=9.2, color=RED, ha="center",
            arrowprops=dict(arrowstyle="->", color=RED, lw=0.9))
ax.annotate("peritumoural\noedema", xy=(0.30, 0.60), xytext=(0.13, 0.24),
            fontsize=9.2, color="#a8564e", ha="center",
            arrowprops=dict(arrowstyle="->", color="#a8564e", lw=0.9))

# meningioma: extra-axial, dural-based, round, sharply circumscribed
ax = axes[1]
ax.add_patch(Wedge((0.5, 0.56), 0.333, 108, 150, width=0.055, fc=TEAL,
                   ec="#1c6f66", lw=0.8, zorder=5))
ax.add_patch(Ellipse((0.345, 0.775), 0.185, 0.15, angle=-28, fc=TEAL,
                     ec="#1c6f66", lw=1.0, zorder=6))
ax.annotate("broad dural\nattachment", xy=(0.30, 0.755), xytext=(0.12, 0.875),
            fontsize=9.2, color="#1c6f66", ha="center",
            arrowprops=dict(arrowstyle="->", color="#1c6f66", lw=0.9))
ax.annotate("extra-axial:\ndisplaces, not\ninfiltrates", xy=(0.42, 0.66),
            xytext=(0.72, 0.24), fontsize=9.2, color="#1c6f66", ha="center",
            arrowprops=dict(arrowstyle="->", color="#1c6f66", lw=0.9))

# pituitary: small sellar/suprasellar midline lesion
ax = axes[2]
ax.add_patch(Ellipse((0.5, 0.325), 0.105, 0.088, fc=AMBER, ec="#9a6a17",
                     lw=1.0, zorder=6))
ax.add_patch(Rectangle((0.425, 0.262), 0.15, 0.05, fc="#d9d2c2", ec="#8b8474",
                       lw=0.6, zorder=5))
ax.annotate("sella turcica — stereotyped\nmidline location; ≈2–3% of brain area", xy=(0.5, 0.30),
            xytext=(0.5, 0.045), fontsize=9.2, color="#8a5f14", ha="center",
            arrowprops=dict(arrowstyle="->", color="#8a5f14", lw=0.9))

# no tumour
ax = axes[3]
ax.text(0.5, 0.06, "symmetric parenchyma,\nno focal mass lesion",
        fontsize=9.2, color="#4b5a72", ha="center")
fig.suptitle("Schematic axial appearance of the four diagnostic categories",
             fontsize=13, fontweight="bold", y=0.985)
fig.subplots_adjust(hspace=0.22, wspace=0.06)
fig.savefig(FIG / "fig_tumour_classes.png"); plt.close(fig)
print("wrote fig_tumour_classes")

# ══════════════════════════════════════ Fig: glioma vs meningioma discriminators
fig, ax = plt.subplots(figsize=(8.2, 4.3))
ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
ax.add_patch(Rectangle((0.02, 0.06), 0.46, 0.80, fc="#fbecea", ec=RED, lw=1.2))
ax.add_patch(Rectangle((0.52, 0.06), 0.46, 0.80, fc="#e9f5f3", ec=TEAL, lw=1.2))
ax.text(0.25, 0.90, "GLIOMA  (intra-axial)", ha="center", fontsize=9.5,
        fontweight="bold", color=RED)
ax.text(0.75, 0.90, "MENINGIOMA  (extra-axial)", ha="center", fontsize=9.5,
        fontweight="bold", color="#1c6f66")
rows = [
    ("Origin", "Glial cells, within brain parenchyma", "Arachnoid cap cells, on the meninges"),
    ("Margin", "Ill-defined, infiltrative", "Sharply circumscribed"),
    ("Signal", "Heterogeneous; necrosis in high grade", "Homogeneous"),
    ("Oedema", "Prominent, finger-like (vasogenic)", "Variable, often absent"),
    ("Contrast", "Irregular / ring enhancement", "Avid, uniform; dural tail"),
    ("Grey-white\njunction", "Crossed / effaced", "Preserved; CSF cleft sign"),
]
y = 0.815
for k, g, m in rows:
    y -= 0.115
    ax.text(0.045, y, k, fontsize=8.4, fontweight="bold", color="#33415c", va="center")
    ax.text(0.185, y, g, fontsize=8.2, color="#5a2b26", va="center")
    ax.text(0.685, y, m, fontsize=8.2, color="#1c4c46", va="center", ha="center")
ax.text(0.5, 0.015,
        "At 224–300 px these cues are compressed to a handful of feature-grid cells — "
        "the origin of the residual confusion",
        ha="center", fontsize=8.0, style="italic", color=GREY)
fig.savefig(FIG / "fig_glioma_vs_meningioma.png"); plt.close(fig)
print("wrote fig_glioma_vs_meningioma")

# ═══════════════════════════════════════════════ Fig: MRI sequence contrast
fig, ax = plt.subplots(figsize=(8.6, 3.2))
seqs = ["T1-weighted", "T1 + contrast", "T2-weighted", "FLAIR"]
tissues = ["CSF", "White matter", "Grey matter", "Oedema", "Enhancing tumour"]
# qualitative brightness 0 (dark) .. 3 (very bright)
M = np.array([
    [0, 0, 3, 1],   # CSF
    [2, 2, 1, 1],   # WM
    [1, 1, 2, 2],   # GM
    [0, 0, 3, 3],   # oedema
    [1, 3, 2, 2],   # enhancing tumour
])
im = ax.imshow(M, cmap="bone", vmin=0, vmax=3, aspect="auto")
ax.set_xticks(range(4)); ax.set_xticklabels(seqs)
ax.set_yticks(range(5)); ax.set_yticklabels(tissues)
ax.grid(False)
labels = {0: "dark", 1: "inter.", 2: "bright", 3: "v. bright"}
for i in range(5):
    for j in range(4):
        ax.text(j, i, labels[M[i, j]], ha="center", va="center", fontsize=7.2,
                fontweight="bold", color="white" if M[i, j] < 2 else "#101820")
ax.set_title("Qualitative tissue contrast by MRI sequence\n"
             "(public four-class corpora mix these without labelling them)",
             fontsize=9.5)
fig.savefig(FIG / "fig_mri_sequences.png"); plt.close(fig)
print("wrote fig_mri_sequences")

# ═══════════════════════════════════════════════ Fig: dataset provenance
fig, ax = canvas(8.0, 3.3)
box(ax, 0.03, 0.62, 0.24, 0.20, "Figshare (Cheng et al.)\n3 064 slices\nglioma · meningioma · pituitary",
    fc="#eef3fb", ec=NAVY, fs=6.8)
box(ax, 0.03, 0.36, 0.24, 0.20, "SARTAJ\nfour-class set\n(known glioma contamination)",
    fc="#fdf0e6", ec=AMBER, fs=6.8)
box(ax, 0.03, 0.10, 0.24, 0.20, "Br35H\ntumour / no-tumour\ndetection set",
    fc="#eaf6f4", ec=TEAL, fs=6.8)
box(ax, 0.36, 0.36, 0.22, 0.22, "Unified corpus\n7 023 images\nfour classes",
    fc=LIGHT, ec=NAVY, fs=7.6, bold=True)
for y in (0.72, 0.46, 0.20):
    arrow(ax, (0.27, y), (0.36, 0.47), rad=0.08 if y > 0.5 else -0.08)
box(ax, 0.66, 0.60, 0.30, 0.20, "Training  5 600\n1 400 per class", fc="#eef3fb", ec=NAVY, fs=7.4)
box(ax, 0.66, 0.32, 0.30, 0.20, "Testing  1 600\n400 per class", fc="#eef3fb", ec=NAVY, fs=7.4)
arrow(ax, (0.58, 0.50), (0.66, 0.70), rad=0.1)
arrow(ax, (0.58, 0.44), (0.66, 0.42), rad=-0.05)
box(ax, 0.66, 0.05, 0.14, 0.18, "val 800\n(200/class)", fc="#e9f5f3", ec=TEAL, fs=7.0)
box(ax, 0.82, 0.05, 0.14, 0.18, "test 800\n(200/class)", fc="#e9f5f3", ec=TEAL, fs=7.0)
arrow(ax, (0.76, 0.32), (0.73, 0.23), color=TEAL)
arrow(ax, (0.86, 0.32), (0.89, 0.23), color=TEAL)
ax.text(0.81, 0.268, "seeded stratified 50/50  (seed 42)", ha="center",
        va="center", fontsize=6.2, color=TEAL, style="italic", zorder=12,
        bbox=dict(fc="white", ec="none", pad=1.2))
ax.text(0.5, 0.945, "Provenance of the unified four-class corpus and the evaluation partition",
        ha="center", fontsize=10, fontweight="bold")
ax.text(0.295, 0.325, "no patient identifiers in any\nconstituent source \u2192 an image-level\nsplit is the only partition available",
        fontsize=6.5, color=RED, ha="left", va="top", style="italic",
        linespacing=1.5)
fig.savefig(FIG / "fig_dataset_provenance.png"); plt.close(fig)
print("wrote fig_dataset_provenance")

# ═══════════════════════════════════════════════ Fig: attention cascade
fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.5))
for ax in axes:
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")

ax = axes[0]
ax.set_title("(a) Coupled pipeline — the attention cascade", fontsize=9.5, color=RED)
box(ax, 0.03, 0.55, 0.17, 0.16, "MRI slice", fc=PAPER, ec=GREY, fs=7)
box(ax, 0.25, 0.55, 0.20, 0.16, "Classifier", fc=LIGHT, ec=NAVY, fs=7)
box(ax, 0.50, 0.55, 0.20, 0.16, "Grad-CAM\nheatmap", fc="#fdf2e0", ec=AMBER, fs=7)
box(ax, 0.75, 0.55, 0.20, 0.16, "Segmentation", fc="#fbecea", ec=RED, fs=7)
box(ax, 0.50, 0.20, 0.20, 0.16, "Morphometry", fc="#fbecea", ec=RED, fs=7)
box(ax, 0.75, 0.20, 0.20, 0.16, "Report", fc="#fbecea", ec=RED, fs=7)
for a, b in [((0.20,0.63),(0.25,0.63)), ((0.45,0.63),(0.50,0.63)),
             ((0.70,0.63),(0.75,0.63))]:
    arrow(ax, a, b, color=RED)
arrow(ax, (0.85, 0.55), (0.70, 0.36), color=RED, rad=0.2)
arrow(ax, (0.60, 0.20), (0.75, 0.24), color=RED, rad=-0.15)
ax.text(0.5, 0.045, "one attention error → every downstream panel is wrong",
        ha="center", fontsize=7.4, color=RED, fontweight="bold")

ax = axes[1]
ax.set_title("(b) Decoupled pipeline — the cascade is impossible", fontsize=9.5, color=TEAL)
box(ax, 0.03, 0.42, 0.15, 0.16, "MRI slice", fc=PAPER, ec=GREY, fs=7)
box(ax, 0.24, 0.66, 0.24, 0.16, "Pathway A\nclassification", fc=LIGHT, ec=NAVY, fs=7, bold=True)
box(ax, 0.24, 0.18, 0.24, 0.16, "Pathway B\nlocalisation", fc="#e9f5f3", ec=TEAL, fs=7, bold=True)
box(ax, 0.55, 0.66, 0.18, 0.16, "Grad-CAM\n(view only)", fc="#fdf2e0", ec=AMBER, fs=6.8)
box(ax, 0.55, 0.18, 0.18, 0.16, "mask M", fc="#e9f5f3", ec=TEAL, fs=7)
box(ax, 0.79, 0.42, 0.18, 0.16, "payload Φ", fc=LIGHT, ec=NAVY, fs=7, bold=True)
arrow(ax, (0.18, 0.53), (0.24, 0.72), rad=0.15)
arrow(ax, (0.18, 0.47), (0.24, 0.28), rad=-0.15)
arrow(ax, (0.48, 0.74), (0.55, 0.74), color=AMBER)
arrow(ax, (0.48, 0.26), (0.55, 0.26), color=TEAL)
arrow(ax, (0.73, 0.72), (0.79, 0.56), rad=0.12)
arrow(ax, (0.73, 0.26), (0.79, 0.44), rad=-0.12)
ax.plot([0.64, 0.64], [0.64, 0.36], color=RED, lw=1.6, ls=":")
ax.text(0.665, 0.50, "no edge\n(Eq. 3.4)", fontsize=6.6, color=RED, va="center")
ax.text(0.5, 0.045, "a classifier error stays inside Pathway A",
        ha="center", fontsize=7.4, color=TEAL, fontweight="bold")
fig.savefig(FIG / "fig_attention_cascade.png"); plt.close(fig)
print("wrote fig_attention_cascade")

# ═══════════════════════════════════════════════ Fig: lever ladder / roadmap
fig, ax = plt.subplots(figsize=(8.6, 4.2))
ax.set_xlim(0, 10); ax.set_ylim(0, 6.4); ax.axis("off")
stages = [
    (0.3, 1.0, "Baseline\nEfficientNet-B2, un-audited\nlabel-smoothed CE (α=0.05)", "90.1%", GREY, True),
    (2.6, 2.1, "Lever 0 — protocol\nseeded split · no val augmentation\ndeterministic evaluation", "reproducible", NAVY, True),
    (4.9, 3.2, "Lever 1 — capacity & data\nB2 @260 px · audit quarantine\nclass weights · MRI-safe aug", "94.875%", TEAL, True),
    (7.2, 4.3, "Lever 2 — loss shaping\nfocal (α=0.25, γ=2.0) · LS 0.1\nglioma weight boost ×1.4", "implemented", AMBER, False),
    (7.2, 5.4, "Lever 3 — schedule\nPhase-3 cosine-annealed\nrefinement (6 ep, 1e-5→0)", "implemented", AMBER, False),
]
for x, y, label, tag, col, done in stages:
    fc = "#eef3fb" if done else "#fdf6ea"
    ax.add_patch(FancyBboxPatch((x, y), 2.5, 0.92,
                                boxstyle="round,pad=0.06,rounding_size=0.1",
                                fc=fc, ec=col, lw=1.4,
                                ls="-" if done else "--", zorder=3))
    ax.text(x + 1.25, y + 0.46, label, ha="center", va="center", fontsize=6.9,
            color="#12203a", linespacing=1.35, zorder=4)
    ax.text(x + 1.25, y + 1.06, tag, ha="center", fontsize=7.4,
            fontweight="bold", color=col, zorder=4)
for i in range(3):
    x0 = stages[i][0] + 2.5; y0 = stages[i][1] + 0.46
    x1 = stages[i+1][0];     y1 = stages[i+1][1] + 0.46
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>",
                                 mutation_scale=12, lw=1.5, color=NAVY, zorder=2))
ax.add_patch(FancyArrowPatch((stages[2][0]+2.5, stages[2][1]+0.46),
                             (stages[3][0], stages[3][1]+0.46),
                             arrowstyle="-|>", mutation_scale=12, lw=1.5,
                             color=AMBER, ls="--", zorder=2))
ax.add_patch(FancyArrowPatch((stages[3][0]+1.25, stages[3][1]+0.92),
                             (stages[4][0]+1.25, stages[4][1]),
                             arrowstyle="-|>", mutation_scale=12, lw=1.5,
                             color=AMBER, ls="--", zorder=2))
ax.text(0.3, 0.25, "solid = trained and measured on the 800-image held-out split      "
                   "dashed = implemented and configured, not yet trained",
        fontsize=7.0, color="#44506a", style="italic")
ax.set_title("Optimisation ladder: the levers introduced, and their verification status",
             fontsize=10.5, pad=14)
fig.savefig(FIG / "fig_lever_ladder.png"); plt.close(fig)
print("wrote fig_lever_ladder")

# ═══════════════════════════════════════════════ Fig: CLAHE mismatch
fig, ax = canvas(8.0, 2.9)
ax.text(0.5, 0.95, "Train / inference preprocessing contract",
        ha="center", fontsize=10, fontweight="bold")
box(ax, 0.03, 0.56, 0.20, 0.22, "TRAIN\nraw [0,255]\nno CLAHE, no denoise",
    fc="#eef3fb", ec=NAVY, fs=7)
box(ax, 0.03, 0.16, 0.20, 0.22, "INFERENCE\nraw [0,255]\nno CLAHE, no denoise",
    fc="#eef3fb", ec=NAVY, fs=7)
box(ax, 0.32, 0.36, 0.18, 0.22, "distributions\nMATCH", fc="#e9f5f3", ec=TEAL,
    fs=8, bold=True)
arrow(ax, (0.23, 0.67), (0.32, 0.52), color=TEAL, rad=0.1)
arrow(ax, (0.23, 0.27), (0.32, 0.42), color=TEAL, rad=-0.1)
box(ax, 0.56, 0.56, 0.20, 0.22, "TRAIN\nraw [0,255]", fc="#eef3fb", ec=NAVY, fs=7)
box(ax, 0.56, 0.16, 0.20, 0.22, "INFERENCE\nCLAHE + denoise\napplied", fc="#fbecea",
    ec=RED, fs=7)
box(ax, 0.83, 0.36, 0.15, 0.22, "SILENT\nDEGRADATION", fc="#fbecea", ec=RED,
    fs=7.6, bold=True, tc="#8f2f28")
arrow(ax, (0.76, 0.67), (0.83, 0.52), color=RED, rad=0.1)
arrow(ax, (0.76, 0.27), (0.83, 0.42), color=RED, rad=-0.1)
ax.text(0.5, 0.045,
        "CLAHE is implemented in preprocessing.enhance() but is OFF by default: "
        "an enhancement applied at only one end of the contract is a covariate shift, not an improvement",
        ha="center", fontsize=6.8, style="italic", color="#44506a")
fig.savefig(FIG / "fig_clahe_contract.png"); plt.close(fig)
print("wrote fig_clahe_contract")

# ═══════════════════════════════════════ Fig: glioma threshold / separability
import json
ev = json.loads(Path("/tmp/evalout/test_eval_b2.json").read_text())
probs = np.load("/tmp/evalout/probs.npy"); y = np.load("/tmp/evalout/y_true.npy")
fig, axes = plt.subplots(1, 2, figsize=(9.4, 3.6))
ax = axes[0]
g = probs[:, 0]
ax.hist(g[y == 0], bins=40, alpha=0.75, color=RED, label="true glioma (n=200)")
ax.hist(g[y != 0], bins=40, alpha=0.6, color=NAVY, label="all other classes (n=600)")
ax.axvline(0.5, ls="--", lw=1.2, color="black")
ax.text(0.52, ax.get_ylim()[1]*0.6, "argmax\nboundary", fontsize=6.8)
ax.set_yscale("log"); ax.set_xlabel("P(glioma) assigned by the model")
ax.set_ylabel("count (log)"); ax.set_title("(a) Glioma score distribution")
ax.legend(fontsize=7)
ax = axes[1]
conf = probs.max(1); correct = probs.argmax(1) == y
bins = np.linspace(0.25, 1.0, 16)
idx = np.digitize(conf, bins) - 1
xs, accs, ns = [], [], []
for b in range(len(bins)-1):
    m = idx == b
    if m.sum() >= 5:
        xs.append((bins[b]+bins[b+1])/2); accs.append(correct[m].mean()); ns.append(m.sum())
ax.plot([0.25, 1], [0.25, 1], ls="--", lw=1, color=GREY, label="perfect calibration")
ax.plot(xs, accs, "-o", color=NAVY, lw=1.8, ms=4.5, label="observed")
for x_, a_, n_ in zip(xs, accs, ns):
    ax.annotate(str(n_), (x_, a_), textcoords="offset points", xytext=(0, 7),
                ha="center", fontsize=6)
ax.set_xlabel("model confidence (max softmax)")
ax.set_ylabel("empirical accuracy")
ax.set_title("(b) Reliability of the confidence estimate")
ax.legend(fontsize=7, loc="upper left"); ax.set_xlim(0.25, 1.02); ax.set_ylim(0.2, 1.05)
fig.savefig(FIG / "fig_glioma_threshold.png"); plt.close(fig)
print("wrote fig_glioma_threshold")

# ═══════════════════════════════════════ Fig: error taxonomy of the 41 errors
cm = np.array(ev["confusion_matrix"])
errs = [("Glioma → No tumour", cm[0][2], RED, "missed tumour — most serious"),
        ("Glioma → Meningioma", cm[0][1], AMBER, "mis-typed tumour"),
        ("Meningioma → Pituitary", cm[1][3], AMBER, "mis-typed tumour"),
        ("Meningioma → Glioma", cm[1][0], AMBER, "mis-typed tumour"),
        ("Glioma → Pituitary", cm[0][3], AMBER, "mis-typed tumour")]
errs = [e for e in errs if e[1] > 0]
fig, ax = plt.subplots(figsize=(7.6, 3.2))
names = [e[0] for e in errs][::-1]; vals = [e[1] for e in errs][::-1]
cols = [e[2] for e in errs][::-1]
b = ax.barh(names, vals, color=cols, edgecolor="white", linewidth=0.6)
ax.bar_label(b, fmt="%d", fontsize=8.5, padding=3)
tot = int(cm.sum() - np.trace(cm))
ax.set_xlabel("number of test cases")
ax.set_title(f"Taxonomy of the {tot} residual errors (of 800 test images)")
ax.set_xlim(0, max(vals)*1.25)
ax.text(max(vals)*1.24, -0.42,
        "no tumour-free or pituitary case was misclassified",
        ha="right", fontsize=7, style="italic", color=GREY)
fig.savefig(FIG / "fig_error_taxonomy.png"); plt.close(fig)
print("wrote fig_error_taxonomy")

print("\nAll additional figures written.")
