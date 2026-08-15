"""Publication-quality figures for the AdaptiveScan thesis.

Every results figure is generated from a real project artifact:
  * /tmp/evalout/test_eval_b2.json  (this session's verified 800-image run)
  * artifacts/audit/glioma_scores_full.csv
  * artifacts/reports/*.json
  * reports/*.md tables
Conceptual figures (architecture, pipeline) are drawn, not measured.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path("/sessions/loving-fervent-bohr/mnt/Gradeproject")
EV = Path("/tmp/evalout")
FIG = Path("/tmp/figs")
FIG.mkdir(parents=True, exist_ok=True)

# --- house style ----------------------------------------------------------
NAVY, TEAL, AMBER, RED, GREY = "#1f3b6e", "#2a9d8f", "#e9a13b", "#c1443c", "#8d99ae"
LIGHT = "#dfe7f2"
PALETTE = [NAVY, TEAL, AMBER, RED]
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9,
    "axes.titlesize": 10, "axes.titleweight": "bold", "axes.labelsize": 9,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.25, "grid.linewidth": 0.6,
    "legend.frameon": False, "figure.dpi": 300, "savefig.dpi": 300,
    "savefig.bbox": "tight", "savefig.facecolor": "white",
})
PRETTY = ["Glioma", "Meningioma", "No tumor", "Pituitary"]


def save(fig, name):
    fig.savefig(FIG / f"{name}.png")
    plt.close(fig)
    print("  wrote", name)


ev = json.loads((EV / "test_eval_b2.json").read_text())
cm = np.array(ev["confusion_matrix"])

# =========================================================== Fig 4.1  CM
fig, axes = plt.subplots(1, 2, figsize=(10.0, 4.2))
fig.subplots_adjust(wspace=0.45)
for k, (ax, norm) in enumerate(zip(axes, [False, True])):
    M = cm / cm.sum(1, keepdims=True) if norm else cm
    im = ax.imshow(M, cmap="Blues", vmin=0, vmax=M.max())
    ax.set_xticks(range(4)); ax.set_yticks(range(4))
    ax.set_xticklabels(PRETTY, rotation=30, ha="right")
    ax.set_yticklabels(PRETTY)
    ax.set_xlabel("Predicted class")
    if k == 0:
        ax.set_ylabel("True class")
    ax.set_title("(b) Row-normalised (recall)" if norm else "(a) Counts")
    ax.grid(False)
    for i in range(4):
        for j in range(4):
            v = M[i, j]
            txt = f"{v:.3f}" if norm else f"{int(v)}"
            ax.text(j, i, txt, ha="center", va="center", fontsize=8.5,
                    fontweight="bold",
                    color="white" if v > M.max() * 0.55 else "#22314f")
fig.suptitle("EfficientNet-B2 (cleaned) — held-out test split, n = 800",
             fontsize=10.5, fontweight="bold", y=1.02)
save(fig, "fig_confusion_matrix")

# =========================================================== Fig 4.2  ROC
fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.0))
ax = axes[0]
for i, c in enumerate(["glioma", "meningioma", "notumor", "pituitary"]):
    r = ev["roc_curves"][c]
    ax.plot(r["fpr"], r["tpr"], color=PALETTE[i], lw=1.8,
            label=f"{PRETTY[i]} (AUC = {r['auc']:.4f})")
ax.plot([0, 1], [0, 1], ls="--", lw=1, color=GREY)
ax.set_xlabel("False positive rate"); ax.set_ylabel("True positive rate")
ax.set_title("(a) One-vs-rest ROC"); ax.legend(loc="lower right", fontsize=7.8)
ax.set_xlim(-0.01, 1); ax.set_ylim(0, 1.01)

ax = axes[1]
for i, c in enumerate(["glioma", "meningioma", "notumor", "pituitary"]):
    r = ev["roc_curves"][c]
    ax.plot(r["fpr"], r["tpr"], color=PALETTE[i], lw=1.8)
ax.plot([0, 1], [0, 1], ls="--", lw=1, color=GREY)
ax.set_xlim(0, 0.25); ax.set_ylim(0.72, 1.005)
ax.set_xlabel("False positive rate"); ax.set_ylabel("True positive rate")
ax.set_title("(b) Detail of the high-sensitivity corner")
fig.suptitle(f"Macro one-vs-rest AUC = {ev['overall']['macro_roc_auc']:.4f}",
             fontsize=10.5, fontweight="bold", y=1.02)
save(fig, "fig_roc_curves")

# =========================================================== Fig 4.3 per-class
pc = ev["per_class"]
keys = ["precision", "recall", "f1"]
labels = ["Precision", "Recall", "F1-score"]
x = np.arange(4); w = 0.26
fig, ax = plt.subplots(figsize=(7.2, 3.6))
for k, (key, lab) in enumerate(zip(keys, labels)):
    vals = [pc[c][key] for c in ["glioma", "meningioma", "notumor", "pituitary"]]
    b = ax.bar(x + (k - 1) * w, vals, w, label=lab,
               color=[NAVY, TEAL, AMBER][k], edgecolor="white", linewidth=0.6)
    ax.bar_label(b, fmt="%.3f", fontsize=6.8, padding=1.5)
ax.set_xticks(x); ax.set_xticklabels(PRETTY)
ax.set_ylim(0.75, 1.03); ax.set_ylabel("Score")
ax.set_title("Per-class performance, EfficientNet-B2 (cleaned), n = 800")
ax.legend(ncol=3, loc="lower center", bbox_to_anchor=(0.5, -0.28))
save(fig, "fig_per_class_metrics")

# =========================================================== Fig 4.4 benchmark
models = ["EfficientNet-B2\n(cleaned)", "Fusion B2+Xcep\n(TTA)",
          "Fusion B2+Xcep\n(plain)", "5-fold CV\n(B0)"]
accs = [94.875, 94.625, 94.25, 92.75]
f1s = [94.760, 94.492, 94.125, 92.703]
errs = [0, 0, 0, 0.609]
fig, ax = plt.subplots(figsize=(7.6, 3.8))
x = np.arange(len(models)); w = 0.36
b1 = ax.bar(x - w/2, accs, w, yerr=errs, capsize=3.5, label="Accuracy (%)",
            color=NAVY, edgecolor="white", linewidth=0.6)
b2 = ax.bar(x + w/2, f1s, w, label="Macro F1 (%)", color=TEAL,
            edgecolor="white", linewidth=0.6)
ax.bar_label(b1, fmt="%.2f", fontsize=7.2, padding=2)
ax.bar_label(b2, fmt="%.2f", fontsize=7.2, padding=2)
ax.set_xticks(x); ax.set_xticklabels(models, fontsize=8)
ax.set_ylim(88, 97); ax.set_ylabel("Percent")
ax.set_title("Classifier benchmark (image-level held-out split)")
ax.legend(ncol=2, loc="upper right")
save(fig, "fig_model_benchmark")

# =========================================================== Fig 4.5 risk-cov
rc = ev["risk_coverage"]
cov = [r["coverage"] * 100 for r in rc][::-1]
acc = [r["accuracy"] * 100 for r in rc][::-1]
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.plot(cov, acc, "-o", color=NAVY, lw=2, ms=5, zorder=3)
for c, a in zip(cov, acc):
    ax.annotate(f"{a:.2f}", (c, a), textcoords="offset points",
                xytext=(0, 7), ha="center", fontsize=7.2)
ax.axhline(94.875, ls="--", lw=1, color=RED)
ax.text(71, 95.05, "full-coverage accuracy 94.88%", color=RED, fontsize=7.5)
ax.set_xlabel("Coverage (% of cases the model answers)")
ax.set_ylabel("Accuracy on accepted cases (%)")
ax.set_title("Risk–coverage: deferring low-confidence cases")
ax.set_xlim(68, 102); ax.set_ylim(94.2, 100.2)
ax.invert_xaxis()
save(fig, "fig_risk_coverage")

# =========================================================== Fig 3.x audit
d = pd.read_csv(ROOT / "artifacts/audit/glioma_scores_full.csv")
fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.6))
ax = axes[0]
ax.hist(d.meningioma_conf, bins=60, color=NAVY, alpha=0.85)
ax.axvline(0.5, ls="--", lw=1.2, color=AMBER)
ax.axvline(0.9, ls="--", lw=1.2, color=RED)
ax.set_yscale("log")
ax.set_xlabel("P(meningioma) assigned to a glioma-folder training image")
ax.set_ylabel("Count (log scale)")
ax.set_title("(a) Audit score distribution, n = 1400")
ax.set_ylim(0.6, 4000)
ax.annotate("suspect: argmax = meningioma\n97 images = 6.93%",
            xy=(0.5, 300), xytext=(0.30, 1100), fontsize=7.2, color=AMBER,
            arrowprops=dict(arrowstyle="->", color=AMBER, lw=1))
ax.annotate("quarantine threshold 0.90\n1 image", xy=(0.9, 8),
            xytext=(0.50, 60), fontsize=7.2, color=RED,
            arrowprops=dict(arrowstyle="->", color=RED, lw=1))

ax = axes[1]
cats = ["Retained\nas glioma", "Flagged suspect\n(6.93%)", "Quarantined\n(≥0.90)"]
vals = [1300, 97, 1]
b = ax.bar(cats, vals, color=[TEAL, AMBER, RED], edgecolor="white", linewidth=0.6)
ax.bar_label(b, fmt="%d", fontsize=8.5, padding=2)
ax.set_yscale("log"); ax.set_ylabel("Training images (log scale)")
ax.set_title("(b) Outcome of the non-destructive audit")
ax.set_ylim(0.5, 3000)
save(fig, "fig_audit")

# =========================================================== Fig 4.6 size
buckets = ["very small\n(<5%)", "small\n(5–15%)", "medium\n(15–30%)", "large\n(≥30%)"]
sacc = [86.2, 92.3, 100.0, 90.0]
ns = [29, 65, 36, 20]
fig, ax = plt.subplots(figsize=(6.4, 3.6))
b = ax.bar(buckets, sacc, color=[RED, AMBER, TEAL, NAVY],
           edgecolor="white", linewidth=0.6)
ax.bar_label(b, labels=[f"{a:.1f}%\n(n={n})" for a, n in zip(sacc, ns)],
             fontsize=7.5, padding=2)
ax.axhline(92.7, ls="--", lw=1.2, color=GREY)
ax.text(3.35, 93.1, "overall 92.7%", fontsize=7.2, color=GREY, ha="right")
ax.set_ylim(80, 105); ax.set_ylabel("Classification accuracy (%)")
ax.set_xlabel("Estimated lesion size (% of brain area)")
ax.set_title("Accuracy versus apparent lesion size (n = 150)")
save(fig, "fig_tumor_size")

# =========================================================== Fig 4.7 ablation
steps = ["Baseline\n(no audit)", "+ B2 @260, audit,\nlabel smoothing,\nclass weights",
         "Raw input", "+ Otsu\nskull-strip"]
vals = [90.1, 94.875, 93.8, 95.0]
cols = [GREY, NAVY, GREY, TEAL]
fig, ax = plt.subplots(figsize=(7.0, 3.6))
b = ax.bar(steps, vals, color=cols, edgecolor="white", linewidth=0.6)
ax.bar_label(b, fmt="%.2f%%", fontsize=8, padding=2)
ax.set_ylim(86, 97); ax.set_ylabel("Test accuracy (%)")
ax.set_title("Ablations: audit-and-clean protocol, and skull-stripping A/B")
ax.annotate("", xy=(1, 94.4), xytext=(0, 90.6),
            arrowprops=dict(arrowstyle="->", color=RED, lw=1.4))
ax.text(0.5, 92.9, "+4.8 pts", color=RED, fontsize=8, fontweight="bold",
        ha="center")
ax.text(2.5, 96.1, "A/B on 80 images", fontsize=7.2, color=GREY, ha="center")
save(fig, "fig_ablation")

# =========================================================== Fig 4.8 velocity
ev_n = ["Eval-01", "Eval-02", "Eval-03", "Eval-04", "Eval-05"]
dice = [0.525, 0.775, 0.875, 0.925, 0.975]
iou = [0.356, 0.633, 0.778, 0.860, 0.951]
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.plot(ev_n, dice, "-o", color=NAVY, lw=2, ms=5, label="Dice")
ax.plot(ev_n, iou, "-s", color=TEAL, lw=2, ms=5, label="IoU")
ax.axhline(0.70, ls="--", lw=1.2, color=RED)
ax.text(0.05, 0.715, "success threshold  Dice ≥ 0.70", fontsize=7.2, color=RED)
for i, (a, b_) in enumerate(zip(dice[1:], dice[:-1]), start=1):
    ax.annotate(f"+{a-b_:.3f}", (i, a), textcoords="offset points",
                xytext=(0, 9), ha="center", fontsize=7, color=NAVY)
ax.set_ylim(0.30, 1.06); ax.set_ylabel("Overlap with reference mask")
ax.set_title("Learning-velocity instrument check ($\\nu$ = +0.1125)\n"
             "SYNTHETIC fixture — not clinical data", fontsize=9.5)
ax.legend(ncol=2, loc="lower right")
save(fig, "fig_learning_velocity")

# =========================================================== Fig 3.x EDA intensity
means = {"glioma": 35.0, "meningioma": 40.6, "notumor": 60.8, "pituitary": 49.2}
fig, ax = plt.subplots(figsize=(5.6, 3.3))
b = ax.bar(PRETTY, list(means.values()), color=PALETTE,
           edgecolor="white", linewidth=0.6)
ax.bar_label(b, fmt="%.1f", fontsize=8, padding=2)
ax.set_ylabel("Mean pixel intensity (0–255)")
ax.set_title("Per-class mean intensity (150 images/class)")
ax.set_ylim(0, 72)
save(fig, "fig_intensity")

print("\nAll figures written to", FIG)
