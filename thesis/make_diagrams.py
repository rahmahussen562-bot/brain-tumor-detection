"""Conceptual (drawn, not measured) diagrams for the AdaptiveScan thesis."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle

FIG = Path("/tmp/figs")
FIG.mkdir(parents=True, exist_ok=True)

NAVY, TEAL, AMBER, RED, GREY = "#1f3b6e", "#2a9d8f", "#e9a13b", "#c1443c", "#8d99ae"
LIGHT, PAPER = "#dfe7f2", "#f5f7fa"
plt.rcParams.update({"font.family": "DejaVu Sans", "figure.dpi": 300,
                     "savefig.dpi": 300, "savefig.bbox": "tight",
                     "savefig.facecolor": "white"})


def box(ax, x, y, w, h, text, fc=LIGHT, ec=NAVY, fs=7.4, bold=False, tc="#12203a"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.02",
                                fc=fc, ec=ec, lw=1.1, zorder=2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            zorder=3, color=tc, fontweight="bold" if bold else "normal",
            linespacing=1.35)


def arrow(ax, p0, p1, color=NAVY, style="-|>", lw=1.3, ls="-", rad=0.0):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle=style, mutation_scale=10,
                                 lw=lw, color=color, linestyle=ls, zorder=1,
                                 connectionstyle=f"arc3,rad={rad}",
                                 shrinkA=2, shrinkB=2))


def canvas(w, h):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    return fig, ax


# ============================================================ Fig 1.2 overview
fig, ax = canvas(7.4, 2.2)
xs = [0.02, 0.215, 0.41, 0.605, 0.80]
labels = ["MRI slice\n(single 2-D)", "Pathway A\nclassification", "Pathway B\nlocalization",
          "Payload builder\n$\\Phi$", "Report +\nclinical registry"]
cols = [PAPER, LIGHT, LIGHT, "#e8f5f2", "#fdf2e0"]
ecs = [GREY, NAVY, TEAL, NAVY, AMBER]
for x, l, c, e in zip(xs, labels, cols, ecs):
    box(ax, x, 0.32, 0.18, 0.38, l, fc=c, ec=e, fs=8, bold=True)
for i in range(len(xs) - 1):
    arrow(ax, (xs[i] + 0.18, 0.51), (xs[i + 1], 0.51))
arrow(ax, (0.11, 0.32), (0.50, 0.18), color=TEAL, rad=-0.15)
arrow(ax, (0.50, 0.18), (0.695, 0.32), color=TEAL, rad=-0.15)
ax.text(0.30, 0.11, "the two pathways never exchange intermediate state",
        fontsize=7.2, color=TEAL, style="italic")
fig.savefig(FIG / "fig_overview.png"); plt.close(fig)
print("wrote fig_overview")

# ============================================================ Fig 3.1 architecture
fig, ax = canvas(7.6, 4.6)
# input
box(ax, 0.02, 0.46, 0.11, 0.13, "MRI\nslice $x$", fc=PAPER, ec=GREY, fs=8, bold=True)

# --- Pathway A band
ax.add_patch(Rectangle((0.17, 0.60), 0.79, 0.36, fc="#f2f6fc", ec=NAVY,
                       lw=1.0, ls="--", zorder=0))
ax.text(0.185, 0.925, "PATHWAY A — classification", fontsize=8,
        fontweight="bold", color=NAVY)
box(ax, 0.20, 0.79, 0.15, 0.10, "EfficientNet-B2\n$\\phi_E$", fs=7.2)
box(ax, 0.20, 0.655, 0.15, 0.10, "Xception\n$\\phi_X$", fs=7.2)
box(ax, 0.39, 0.72, 0.13, 0.11, "GAP +\nconcat", fs=7.2)
box(ax, 0.555, 0.72, 0.12, 0.11, "head\n$p_F$", fs=7.2)
box(ax, 0.71, 0.72, 0.14, 0.11, "decision\nfusion  $p^\\star$", fs=7.2, fc="#cfe0f5")
box(ax, 0.875, 0.72, 0.08, 0.11, "$\\hat{y}$", fs=8.5, bold=True, fc="#cfe0f5")
arrow(ax, (0.35, 0.84), (0.39, 0.80))
arrow(ax, (0.35, 0.705), (0.39, 0.755))
arrow(ax, (0.52, 0.775), (0.555, 0.775))
arrow(ax, (0.675, 0.775), (0.71, 0.775))
arrow(ax, (0.85, 0.775), (0.875, 0.775))

# --- Pathway B band
ax.add_patch(Rectangle((0.17, 0.08), 0.79, 0.33, fc="#f0faf8", ec=TEAL,
                       lw=1.0, ls="--", zorder=0))
ax.text(0.185, 0.375, "PATHWAY B — 4-tier localization  (first valid tier wins)",
        fontsize=8, fontweight="bold", color=TEAL)
tiers = [("T1  aHash\nclinician cache", "#d9f0ec", "authoritative"),
         ("T2  Attention\nU-Net", "#e9e9e9", "inactive"),
         ("T3  MedSAM\n+ Compact-Blob", "#d9f0ec", "active"),
         ("T4  intensity\nfallback", "#d9f0ec", "active")]
tx = [0.19, 0.365, 0.54, 0.715]
TW = 0.135
for x, (t, c, tag) in zip(tx, tiers):
    box(ax, x, 0.16, TW, 0.13, t, fc=c, ec=TEAL, fs=7)
    ax.text(x + TW / 2, 0.125, tag, fontsize=6.2, ha="center",
            color=GREY if tag == "inactive" else TEAL, style="italic")
for i in range(3):
    arrow(ax, (tx[i] + TW, 0.225), (tx[i + 1], 0.225), color=TEAL)
box(ax, 0.885, 0.16, 0.07, 0.13, "mask\n$M$", fs=7.4, bold=True, fc="#bfe6df", ec=TEAL)
arrow(ax, (tx[3] + TW, 0.225), (0.885, 0.225), color=TEAL)

# input fan-out
arrow(ax, (0.13, 0.545), (0.20, 0.775), rad=0.15)
arrow(ax, (0.13, 0.505), (0.20, 0.225), rad=-0.15)
arrow(ax, (0.13, 0.52), (0.20, 0.71), rad=0.10)

# Grad-CAM (visual only)
box(ax, 0.555, 0.485, 0.16, 0.075, "Grad-CAM overlay\n(visual only)", fs=6.8,
    fc="#fdf2e0", ec=AMBER)
arrow(ax, (0.615, 0.72), (0.615, 0.56), color=AMBER, ls="--", lw=1.0)
ax.text(0.735, 0.505, "no edge into Pathway B", fontsize=6.6, color=RED,
        style="italic")
fig.savefig(FIG / "fig_architecture.png"); plt.close(fig)
print("wrote fig_architecture")

# ============================================================ Fig 3.2 workflow
fig, ax = canvas(7.0, 3.4)
box(ax, 0.02, 0.74, 0.19, 0.16, "Ground-truth\n+ log files", fc=PAPER, ec=GREY, fs=7.4)
box(ax, 0.27, 0.74, 0.19, 0.16, "Scan class folders\n(sorted, seeded)", fs=7.4)
box(ax, 0.52, 0.74, 0.19, 0.16, "Stratified split\n5600 / 800 / 800", fs=7.4)
box(ax, 0.77, 0.74, 0.21, 0.16, "MRI-safe\naugmentation", fs=7.4)
for a, b in [(0.21, 0.27), (0.46, 0.52), (0.71, 0.77)]:
    arrow(ax, (a, 0.82), (b, 0.82))

box(ax, 0.02, 0.42, 0.19, 0.16, "Label-noise audit\n(train only)", fc="#fdf2e0",
    ec=AMBER, fs=7.4)
box(ax, 0.27, 0.42, 0.19, 0.16, "Two-phase\ntransfer learning", fs=7.4)
box(ax, 0.52, 0.42, 0.19, 0.16, "Label smoothing\n$\\alpha$ = 0.05", fs=7.4)
box(ax, 0.77, 0.42, 0.21, 0.16, "Block-aware\nfine-tune (block5+)", fs=7.4)
arrow(ax, (0.88, 0.74), (0.88, 0.58), rad=0)
for a, b in [(0.21, 0.27), (0.46, 0.52), (0.71, 0.77)]:
    arrow(ax, (a, 0.50), (b, 0.50))

box(ax, 0.02, 0.10, 0.19, 0.16, "Held-out test\nn = 800", fc="#e8f5f2", ec=TEAL, fs=7.4)
box(ax, 0.27, 0.10, 0.19, 0.16, "Plain + TTA\ninference", fc="#e8f5f2", ec=TEAL, fs=7.4)
box(ax, 0.52, 0.10, 0.19, 0.16, "Confusion matrix,\nROC, macro F1", fc="#e8f5f2",
    ec=TEAL, fs=7.4)
box(ax, 0.77, 0.10, 0.21, 0.16, "5-fold CV\nrobustness", fc="#e8f5f2", ec=TEAL, fs=7.4)
arrow(ax, (0.115, 0.42), (0.115, 0.26), color=TEAL)
for a, b in [(0.21, 0.27), (0.46, 0.52), (0.71, 0.77)]:
    arrow(ax, (a, 0.18), (b, 0.18), color=TEAL)
fig.savefig(FIG / "fig_workflow.png"); plt.close(fig)
print("wrote fig_workflow")

# ============================================================ Fig 3.3 HITL loop
fig, ax = canvas(6.6, 3.2)
box(ax, 0.05, 0.72, 0.24, 0.16, "Predicted mask $M$\n(Pathway B)", fc="#e8f5f2",
    ec=TEAL, fs=7.6)
box(ax, 0.38, 0.72, 0.26, 0.16, "Streamlit brush canvas\nclinician paints $G$",
    fc="#fdf2e0", ec=AMBER, fs=7.6)
box(ax, 0.72, 0.72, 0.23, 0.16, "Nearest-neighbour\nalignment $G \\to M$", fs=7.6)
box(ax, 0.72, 0.42, 0.23, 0.16, "Dice / IoU /\nprecision / recall", fs=7.6)
box(ax, 0.38, 0.42, 0.26, 0.16, "success if\nDice $\\geq$ 0.70", fc="#e8f5f2",
    ec=TEAL, fs=7.6)
box(ax, 0.05, 0.42, 0.24, 0.16, "Clinical registry\n(patient-keyed)", fc=LIGHT,
    ec=NAVY, fs=7.6)
box(ax, 0.05, 0.10, 0.40, 0.16, "aHash mask cache  →  Tier 1 next time\n"
    "(authoritative override)", fc="#cfe0f5", ec=NAVY, fs=7.4, bold=True)
box(ax, 0.55, 0.10, 0.40, 0.16, "accumulated masks  →  batch-train\nAttention U-Net "
    "(future work)", fc="#eeeeee", ec=GREY, fs=7.4)
arrow(ax, (0.29, 0.80), (0.38, 0.80))
arrow(ax, (0.64, 0.80), (0.72, 0.80))
arrow(ax, (0.835, 0.72), (0.835, 0.58))
arrow(ax, (0.72, 0.50), (0.64, 0.50))
arrow(ax, (0.38, 0.50), (0.29, 0.50))
arrow(ax, (0.17, 0.42), (0.17, 0.26))
arrow(ax, (0.25, 0.42), (0.70, 0.26), color=GREY, ls="--", rad=-0.1)
fig.savefig(FIG / "fig_hitl_loop.png"); plt.close(fig)
print("wrote fig_hitl_loop")

# ============================================================ Fig 3.4 deployment
fig, ax = canvas(6.4, 3.4)
ax.add_patch(Rectangle((0.04, 0.70), 0.92, 0.26, fc="#fdf2e0", ec=AMBER, lw=1.2))
ax.text(0.50, 0.915, "CLINICIAN'S BROWSER — Streamlit UI (public port)",
        ha="center", fontsize=8, fontweight="bold", color="#8a6410")
for x, t in zip([0.07, 0.31, 0.55, 0.755],
                ["MRI upload", "brush canvas", "Grad-CAM overlay", "report / co-pilot"]):
    box(ax, x, 0.745, 0.20, 0.11, t, fc="white", ec=AMBER, fs=7)

arrow(ax, (0.50, 0.70), (0.50, 0.60), lw=1.6)
ax.text(0.52, 0.645, "HTTP  (JSON + base64 PNG masks)", fontsize=6.8, color=NAVY)

ax.add_patch(Rectangle((0.04, 0.36), 0.92, 0.23, fc="#f2f6fc", ec=NAVY, lw=1.2))
ax.text(0.50, 0.555, "FASTAPI BACKEND  —  decode → NN-align → metrics",
        ha="center", fontsize=8, fontweight="bold", color=NAVY)
for x, t in zip([0.06, 0.31, 0.56, 0.79],
                ["POST /api/\nevaluate-segmentation", "GET /api/\nsegmentation-report",
                 "GET /api/\nlearning-velocity", "GET /health"]):
    box(ax, x, 0.385, 0.21, 0.12, t, fc="white", ec=NAVY, fs=6.4)

arrow(ax, (0.28, 0.36), (0.28, 0.28))
arrow(ax, (0.72, 0.36), (0.72, 0.28))
box(ax, 0.06, 0.05, 0.40, 0.22,
    "AI MODELS  (Pathway A / B)\nEfficientNet-B2 + Xception\nCompact-Blob • MedSAM\n"
    "process-wide model cache", fc=LIGHT, ec=NAVY, fs=7)
box(ax, 0.54, 0.05, 0.40, 0.22,
    "CLINICAL REGISTRY\nregistry.json: patient_id, model,\nmetrics, success, timestamp\n"
    "aHash mask cache • reports", fc="#e8f5f2", ec=TEAL, fs=7)
fig.savefig(FIG / "fig_deployment.png"); plt.close(fig)
print("wrote fig_deployment")

# ============================================================ Fig 2.x transfer learning
fig, ax = canvas(7.0, 2.0)
box(ax, 0.02, 0.30, 0.16, 0.42, "ImageNet\n1.28M images\n1000 classes", fc=PAPER,
    ec=GREY, fs=7.2)
box(ax, 0.24, 0.30, 0.20, 0.42, "Pre-trained\nEfficientNet-B2\nbackbone", fc=LIGHT,
    ec=NAVY, fs=7.2, bold=True)
box(ax, 0.50, 0.52, 0.22, 0.22, "Phase 1: freeze backbone\nwarm up head, LR 1e-3, 12 ep",
    fc="#fdf2e0", ec=AMBER, fs=6.8)
box(ax, 0.50, 0.22, 0.22, 0.22, "Phase 2: unfreeze block5+\nBN frozen, LR 1e-5, 25 ep",
    fc="#fdf2e0", ec=AMBER, fs=6.8)
box(ax, 0.78, 0.30, 0.20, 0.42, "4-class head\nGAP-BN-Drop-\nDense128-Drop-\nSoftmax",
    fc="#e8f5f2", ec=TEAL, fs=7)
arrow(ax, (0.18, 0.51), (0.24, 0.51))
arrow(ax, (0.44, 0.56), (0.50, 0.62))
arrow(ax, (0.44, 0.46), (0.50, 0.34))
arrow(ax, (0.72, 0.63), (0.78, 0.55))
arrow(ax, (0.72, 0.33), (0.78, 0.44))
fig.savefig(FIG / "fig_transfer_learning.png"); plt.close(fig)
print("wrote fig_transfer_learning")
print("\nDone.")
