"""Production model vs the Lever-2/3 experimental model.

Both confusion matrices are loaded from measured evaluation runs; nothing here
is asserted. The striking observation the figure is built to show is that the
glioma row is identical between the two models.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

FIG = Path("/tmp/figs"); FIG.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, AMBER, RED, GREY = "#1f3b6e", "#2a9d8f", "#e9a13b", "#c1443c", "#8d99ae"
plt.rcParams.update({"font.family": "DejaVu Sans", "figure.dpi": 300,
                     "savefig.dpi": 300, "savefig.bbox": "tight",
                     "savefig.facecolor": "white", "font.size": 9,
                     "axes.titlesize": 10, "axes.titleweight": "bold",
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.25, "legend.frameon": False})

prod = json.loads(Path("/tmp/evalout/test_eval_b2.json").read_text())
exp = json.loads(Path("/tmp/evalexp/test_eval_b2_exp.json").read_text())
CL = ["glioma", "meningioma", "notumor", "pituitary"]
PRETTY = ["Glioma", "Meningioma", "No tumour", "Pituitary"]

fig = plt.figure(figsize=(10.2, 6.6))
gs = fig.add_gridspec(2, 3, height_ratios=[1.15, 1], hspace=0.45, wspace=0.42)

# --- confusion matrices side by side -------------------------------------
for k, (res, name) in enumerate([(prod, "Production (Lever 1)"),
                                 (exp, "Experimental (Levers 2+3)")]):
    ax = fig.add_subplot(gs[0, k])
    cm = np.array(res["confusion_matrix"])
    ax.imshow(cm, cmap="Blues", vmin=0, vmax=cm.max())
    ax.set_xticks(range(4)); ax.set_yticks(range(4))
    ax.set_xticklabels(PRETTY, rotation=32, ha="right", fontsize=7.6)
    ax.set_yticklabels(PRETTY, fontsize=7.6)
    ax.set_title(f"{name}\nacc {res['overall']['accuracy']*100:.3f}%", fontsize=9)
    ax.grid(False)
    for i in range(4):
        for j in range(4):
            ax.text(j, i, int(cm[i, j]), ha="center", va="center", fontsize=8,
                    fontweight="bold",
                    color="white" if cm[i, j] > cm.max() * 0.55 else "#22314f")
    # highlight the glioma row
    ax.add_patch(plt.Rectangle((-0.5, -0.5), 4, 1, fill=False, ec=RED, lw=2.2, zorder=5))

# --- delta table ----------------------------------------------------------
ax = fig.add_subplot(gs[0, 2]); ax.axis("off")
ax.set_title("Change, Lever 2+3 − production", fontsize=9)
rows = [("Accuracy", prod["overall"]["accuracy"], exp["overall"]["accuracy"]),
        ("Macro F1", prod["overall"]["macro_f1"], exp["overall"]["macro_f1"]),
        ("Macro AUC", prod["overall"]["macro_roc_auc"], exp["overall"]["macro_roc_auc"])]
y = 0.88
for lab, a, b in rows:
    d = b - a
    ax.text(0.02, y, lab, fontsize=8.2, fontweight="bold", color="#33415c")
    ax.text(0.98, y, f"{d:+.4f}", fontsize=8.2, ha="right",
            color=RED if d < 0 else TEAL, fontweight="bold")
    y -= 0.115
y -= 0.06
ax.text(0.02, y, "Glioma recall", fontsize=8.2, fontweight="bold", color="#33415c")
dr = exp["per_class"]["glioma"]["recall"] - prod["per_class"]["glioma"]["recall"]
ax.text(0.98, y, f"{dr:+.4f}", fontsize=8.2, ha="right", color=NAVY, fontweight="bold")
y -= 0.14
ax.text(0.02, y, "The levers targeted glioma\nrecall. It did not move by a\nsingle case: the glioma row\nis identical in both matrices.",
        fontsize=7.6, color=RED, style="italic", linespacing=1.5, va="top")

# --- per-class recall and precision --------------------------------------
x = np.arange(4); w = 0.36
for k, metric in enumerate(["recall", "precision"]):
    ax = fig.add_subplot(gs[1, k])
    a = [prod["per_class"][c][metric] for c in CL]
    b = [exp["per_class"][c][metric] for c in CL]
    b1 = ax.bar(x - w/2, a, w, label="Production", color=NAVY, edgecolor="white", lw=0.6)
    b2 = ax.bar(x + w/2, b, w, label="Levers 2+3", color=AMBER, edgecolor="white", lw=0.6)
    ax.bar_label(b1, fmt="%.3f", fontsize=6.2, padding=1.5)
    ax.bar_label(b2, fmt="%.3f", fontsize=6.2, padding=1.5)
    ax.set_xticks(x); ax.set_xticklabels(PRETTY, fontsize=7.4, rotation=18, ha="right")
    ax.set_ylim(0.78, 1.06); ax.set_ylabel(metric.capitalize(), fontsize=8.4)
    ax.set_title(f"Per-class {metric}", fontsize=9)
    if k == 0:
        ax.legend(fontsize=7, ncol=2, loc="lower center", bbox_to_anchor=(0.5, -0.42))

# --- macro summary --------------------------------------------------------
ax = fig.add_subplot(gs[1, 2])
labs = ["Accuracy", "Macro F1", "Macro AUC"]
a = [prod["overall"]["accuracy"], prod["overall"]["macro_f1"], prod["overall"]["macro_roc_auc"]]
b = [exp["overall"]["accuracy"], exp["overall"]["macro_f1"], exp["overall"]["macro_roc_auc"]]
xx = np.arange(3)
b1 = ax.bar(xx - w/2, a, w, color=NAVY, edgecolor="white", lw=0.6)
b2 = ax.bar(xx + w/2, b, w, color=AMBER, edgecolor="white", lw=0.6)
ax.bar_label(b1, fmt="%.4f", fontsize=6.2, padding=1.5)
ax.bar_label(b2, fmt="%.4f", fontsize=6.2, padding=1.5)
ax.set_xticks(xx); ax.set_xticklabels(labs, fontsize=7.6)
ax.set_ylim(0.92, 1.005); ax.set_title("Macro summary", fontsize=9)

fig.suptitle("Loss shaping and schedule annealing did not improve the model",
             fontsize=11.5, fontweight="bold", y=0.985)
fig.savefig(FIG / "fig_lever_result.png"); plt.close(fig)
print("wrote fig_lever_result")
print(f"  production acc {prod['overall']['accuracy']:.5f}  exp acc {exp['overall']['accuracy']:.5f}")
print(f"  glioma recall  {prod['per_class']['glioma']['recall']:.4f} -> {exp['per_class']['glioma']['recall']:.4f}")
