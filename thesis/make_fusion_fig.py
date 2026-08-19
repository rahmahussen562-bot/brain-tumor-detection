"""Fig: dual-backbone late fusion schematic (deck slide 18)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from pathlib import Path

FIG = Path("/tmp/figs"); FIG.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "savefig.dpi": 300,
                     "savefig.bbox": "tight", "figure.facecolor": "white"})
NAVY, TEAL, AMBER, GREY = "#1f3b6e", "#2a9d8f", "#e9a13b", "#8d99ae"
LIGHT = "#dfe7f2"


def box(ax, x, y, w, h, t, fc="#eef3fb", ec=NAVY, fs=7.4, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.006,rounding_size=0.012",
                                fc=fc, ec=ec, lw=1.1, zorder=3))
    ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=fs,
            color="#12203a", fontweight="bold" if bold else "normal", zorder=4)


def arr(ax, p, q, color=NAVY, rad=0.0):
    ax.add_patch(FancyArrowPatch(p, q, connectionstyle=f"arc3,rad={rad}",
                                 arrowstyle="-|>", mutation_scale=9,
                                 color=color, lw=1.0, zorder=2))


fig, ax = plt.subplots(figsize=(7.6, 4.3))
ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")

ax.text(0.5, 0.965, "Dual-backbone late fusion and adaptive decision fusion",
        ha="center", fontsize=9.6, fontweight="bold", color="#12203a")

box(ax, 0.02, 0.46, 0.14, 0.14, "MRI\nslice x", fc=LIGHT, ec=NAVY, fs=7.6, bold=True)

# two preprocessing paths
box(ax, 0.21, 0.66, 0.17, 0.13, "pi_E\n260 x 260", fc="#eef3fb", ec=NAVY, fs=7.0)
box(ax, 0.21, 0.28, 0.17, 0.13, "pi_X\n299 x 299", fc="#fdf0e6", ec=AMBER, fs=7.0)
arr(ax, (0.16, 0.55), (0.21, 0.72), rad=0.14)
arr(ax, (0.16, 0.51), (0.21, 0.35), rad=-0.14)

box(ax, 0.42, 0.66, 0.19, 0.13, "EfficientNet-B2\nphi_E", fc="#eef3fb", ec=NAVY, fs=7.0)
box(ax, 0.42, 0.28, 0.19, 0.13, "Xception\nphi_X", fc="#fdf0e6", ec=AMBER, fs=7.0)
arr(ax, (0.38, 0.725), (0.42, 0.725))
arr(ax, (0.38, 0.345), (0.42, 0.345))

box(ax, 0.65, 0.66, 0.13, 0.13, "GAP\nu_E", fc="white", ec=GREY, fs=7.0)
box(ax, 0.65, 0.28, 0.13, 0.13, "GAP\nu_X", fc="white", ec=GREY, fs=7.0)
arr(ax, (0.61, 0.725), (0.65, 0.725))
arr(ax, (0.61, 0.345), (0.65, 0.345))

box(ax, 0.82, 0.44, 0.16, 0.19,
    "concat\nu = [u_E ; u_X]\nBN + 256 head", fc=LIGHT, ec=NAVY, fs=6.8, bold=True)
arr(ax, (0.78, 0.70), (0.82, 0.585), rad=-0.12)
arr(ax, (0.78, 0.37), (0.82, 0.485), rad=0.12)

# decision fusion strip
ax.add_patch(FancyBboxPatch((0.02, 0.03), 0.96, 0.20,
                            boxstyle="round,pad=0.006,rounding_size=0.012",
                            fc="#e9f5f3", ec=TEAL, lw=1.1, zorder=1))
ax.text(0.045, 0.192, "Decision fusion over independent sources", fontsize=7.6,
        fontweight="bold", color="#1c6f66", va="center")
ax.text(0.985, 0.192, "the more decisive source dominates, per case",
        fontsize=6.6, style="italic", color=GREY, ha="right", va="center")
ax.text(0.045, 0.128, "p* = (1/Z) sum_k w_k p_k", fontsize=7.4,
        color="#12203a", va="center")
ax.text(0.045, 0.068,
        "w_k = (w_k_hat * max_c p_k,c) / sum_j (w_j_hat * max_c p_j,c)",
        fontsize=7.4, color="#12203a", va="center")
ax.text(0.985, 0.068, "two-stage source registered, untrained",
        fontsize=6.6, style="italic", color=GREY, ha="right", va="center")

fig.savefig(FIG / "fig_fusion.png"); plt.close(fig)
print("wrote fig_fusion")
