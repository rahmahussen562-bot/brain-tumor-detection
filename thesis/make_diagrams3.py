"""Diagrams for the baseline review and the mask-artefact challenge.

fig_mask_cleaning.png is generated from a real execution of
braintumor.seg_eval.clean_binary_mask, so the Dice/IoU values printed in the
panel titles are measured, not asserted.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle

sys.path.insert(0, "/sessions/loving-fervent-bohr/mnt/Gradeproject")
FIG = Path("/tmp/figs"); FIG.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, AMBER, RED, GREY = "#1f3b6e", "#2a9d8f", "#e9a13b", "#c1443c", "#8d99ae"
LIGHT, PAPER = "#dfe7f2", "#f5f7fa"
plt.rcParams.update({"font.family": "DejaVu Sans", "figure.dpi": 300,
                     "savefig.dpi": 300, "savefig.bbox": "tight",
                     "savefig.facecolor": "white", "font.size": 9,
                     "axes.titlesize": 10, "axes.titleweight": "bold",
                     "axes.spines.top": False, "axes.spines.right": False,
                     "legend.frameon": False})


def box(ax, x, y, w, h, text, fc=LIGHT, ec=NAVY, fs=7.4, bold=False, tc="#12203a"):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle="round,pad=0.012,rounding_size=0.02",
                                fc=fc, ec=ec, lw=1.1, zorder=2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            zorder=3, color=tc, fontweight="bold" if bold else "normal",
            linespacing=1.35)


def arrow(ax, p0, p1, color=NAVY, lw=1.3, ls="-", rad=0.0):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=10,
                                 lw=lw, color=color, linestyle=ls, zorder=1,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=2, shrinkB=2))


# ═════════════════════════════════ Fig: mask artefacts and metric recovery
from braintumor.seg_eval import clean_binary_mask, compute_segmentation_metrics

H = W = 256
gt = np.zeros((H, W), np.uint8); gt[90:170, 90:170] = 1
pred = gt.copy()
pred[10:12, 10] = 1; pred[200:202, 220] = 1          # two isolated speckles
pred[128, 128:130] = 0                                # one interior pinhole
cleaned = clean_binary_mask(pred)
m_raw = compute_segmentation_metrics(pred, gt)
m_cln = compute_segmentation_metrics(cleaned, gt)
print(f"  raw   Dice {m_raw['dice']:.4f}  IoU {m_raw['iou']:.4f}")
print(f"  clean Dice {m_cln['dice']:.4f}  IoU {m_cln['iou']:.4f}")

fig, axes = plt.subplots(1, 3, figsize=(9.6, 3.5))
panels = [
    (gt, "(a) Clinician reference mask", None),
    (pred, "(b) Raw predicted mask\n"
           f"Dice {m_raw['dice']:.4f} · IoU {m_raw['iou']:.4f}", RED),
    (cleaned, "(c) After clean_binary_mask\n"
              f"Dice {m_cln['dice']:.4f} · IoU {m_cln['iou']:.4f}", TEAL),
]
for ax, (m, t, col) in zip(axes, panels):
    ax.imshow(m, cmap="gray_r", vmin=0, vmax=1)
    ax.set_title(t, fontsize=9, color=col or "#12203a")
    ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(True); s.set_color("#9aa5b5"); s.set_linewidth(0.8)
# annotate the artefacts on panel (b)
axes[1].annotate("speckle", xy=(10, 11), xytext=(52, 40), fontsize=7.2, color=RED,
                 arrowprops=dict(arrowstyle="->", color=RED, lw=0.9))
axes[1].annotate("speckle", xy=(220, 201), xytext=(178, 236), fontsize=7.2, color=RED,
                 arrowprops=dict(arrowstyle="->", color=RED, lw=0.9))
axes[1].annotate("pinhole", xy=(129, 128), xytext=(176, 96), fontsize=7.2, color=RED,
                 arrowprops=dict(arrowstyle="->", color=RED, lw=0.9))
fig.suptitle("Spatial artefacts distort overlap metrics; deterministic cleaning restores them",
             fontsize=10.5, fontweight="bold", y=1.03)
fig.savefig(FIG / "fig_mask_cleaning.png"); plt.close(fig)
print("wrote fig_mask_cleaning")

# ═════════════════════════════════ Fig: baseline vs proposed architecture
fig, ax = plt.subplots(figsize=(8.4, 4.6))
ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")

ax.add_patch(Rectangle((0.02, 0.55), 0.96, 0.40, fc="#fbf3ea", ec=AMBER, lw=1.3, ls="--"))
ax.text(0.035, 0.915, "BASELINE — Zubair Rahman et al. (2024): binary detection",
        fontsize=9, fontweight="bold", color="#8a6410")
b = [("MRI slice", PAPER, GREY), ("8-step preprocessing\ncrop · equalise ·\nhomomorphic filter", "#fdf2e0", AMBER),
     ("EfficientNet-B2\n224×224", "#fdf2e0", AMBER), ("Global max-pool\n7×7×1408 → 1408", "#fdf2e0", AMBER),
     ("Dense sigmoid\n1 unit", "#fdf2e0", AMBER), ("tumour /\nno tumour", "#f7e2d8", RED)]
xs = np.linspace(0.035, 0.83, len(b))
for (t, fc, ec), x in zip(b, xs):
    box(ax, x, 0.635, 0.135, 0.20, t, fc=fc, ec=ec, fs=6.6)
for i in range(len(b) - 1):
    arrow(ax, (xs[i] + 0.135, 0.735), (xs[i + 1], 0.735), color=AMBER)

ax.add_patch(Rectangle((0.02, 0.05), 0.96, 0.44, fc="#f0f6fc", ec=NAVY, lw=1.3, ls="--"))
ax.text(0.035, 0.455, "PROPOSED — AdaptiveScan: four-class subtype + independent localisation",
        fontsize=9, fontweight="bold", color=NAVY)
box(ax, 0.035, 0.20, 0.115, 0.19, "MRI slice", fc=PAPER, ec=GREY, fs=6.8)
box(ax, 0.185, 0.29, 0.145, 0.14, "label-noise\naudit (train only)", fc="#fdf2e0", ec=AMBER, fs=6.4)
box(ax, 0.185, 0.10, 0.145, 0.14, "native per-backbone\npreprocessing", fc=LIGHT, ec=NAVY, fs=6.4)
box(ax, 0.365, 0.29, 0.155, 0.15, "Pathway A\nB2 @260 ⊕ Xception\ndecision fusion", fc=LIGHT, ec=NAVY, fs=6.4, bold=True)
box(ax, 0.365, 0.09, 0.155, 0.15, "Pathway B\n4-tier localisation\n(no classifier input)", fc="#e9f5f3", ec=TEAL, fs=6.4, bold=True)
box(ax, 0.555, 0.29, 0.125, 0.15, "4-class label\n+ confidence", fc="#cfe0f5", ec=NAVY, fs=6.6)
box(ax, 0.555, 0.09, 0.125, 0.15, "mask +\nmorphometry", fc="#bfe6df", ec=TEAL, fs=6.6)
box(ax, 0.715, 0.19, 0.11, 0.15, "payload Φ", fc=LIGHT, ec=NAVY, fs=6.8, bold=True)
box(ax, 0.855, 0.19, 0.115, 0.15, "report +\nclinician loop", fc="#fdf2e0", ec=AMBER, fs=6.6)
arrow(ax, (0.15, 0.32), (0.185, 0.36), rad=0.1)
arrow(ax, (0.15, 0.27), (0.185, 0.17), rad=-0.1)
arrow(ax, (0.33, 0.36), (0.365, 0.36))
arrow(ax, (0.33, 0.17), (0.365, 0.165), color=TEAL)
arrow(ax, (0.52, 0.365), (0.555, 0.365))
arrow(ax, (0.52, 0.165), (0.555, 0.165), color=TEAL)
arrow(ax, (0.68, 0.34), (0.715, 0.30), rad=0.1)
arrow(ax, (0.68, 0.17), (0.715, 0.24), rad=-0.1)
arrow(ax, (0.825, 0.265), (0.855, 0.265))
ax.plot([0.62, 0.62], [0.28, 0.25], color=RED, lw=1.5, ls=":")
ax.text(0.632, 0.253, "no edge", fontsize=6.2, color=RED)
fig.savefig(FIG / "fig_baseline_vs_proposed.png"); plt.close(fig)
print("wrote fig_baseline_vs_proposed")
print("done.")
