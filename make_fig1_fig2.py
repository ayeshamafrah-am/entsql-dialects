"""Regenerate Figure 1 (framework) and Figure 2 (portability) for the IJCDS revision.
Fig 1: database counts corrected (Spider 20 dev + 140 train = 160; BIRD 11 + 56 = 67; EntSQL 5) and
       evaluation box reads '3 dev sets x 3 engines = 9'.
Fig 2: all shares over the official n of each set (same denominator as Table I Match %), with the
       gold queries that fail on SQLite itself shown as a grey segment.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

BLUE, ORANGE, AQUA, YELLOW, VIOLET, RED, GRAY = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#6250d6", "#e34948", "#8a8984"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8})
OUT = "/home/claude/p2rev/figs/"

# ---------------- Figure 1 ----------------
def box(ax, x, y, w, h, color, title, lines, title_color=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.03",
                                fc="white", ec=color, lw=1.6))
    ax.text(x + 0.03, y + h - 0.06, title, color=title_color or color, fontsize=7.2, fontweight="bold", va="top")
    for i, ln in enumerate(lines):
        ax.text(x + w / 2, y + h - 0.17 - i * 0.085, ln, ha="center", va="top", fontsize=6.2, color="#222")

fig, ax = plt.subplots(figsize=(7.6, 2.9))
ax.set_xlim(0, 4.55); ax.set_ylim(0, 1.3); ax.axis("off")
box(ax, 0.05, 0.72, 1.00, 0.5, BLUE, "A  Benchmarks",
    ["Spider 7,000 / 1,034 (SQLite)", "BIRD 4,000 / 1,534 (SQLite)", "160 + 67 databases"])
box(ax, 0.05, 0.08, 1.00, 0.5, ORANGE, "B  EntSQL generator",
    ["5 business domains", "79 tables · 810k rows", "400 reviewed questions"])
box(ax, 1.25, 0.30, 1.10, 0.68, AQUA, "C  Port & verify",
    ["data-driven typing", "sqlglot transpile + rewrites", "execute on 3 engines,", "keep gold if results match"])
for y, col, name in [(0.95, GRAY, "SQLite"), (0.56, VIOLET, "MySQL 8.4"), (0.17, YELLOW, "PostgreSQL 18")]:
    box(ax, 2.55, y, 0.74, 0.3, col, name, ["36 databases"])
box(ax, 3.50, 0.72, 1.00, 0.5, RED, "D  Train / adapt",
    ["1.5B + LoRA", "multi-dialect SFT", "30 q/db adapt, LODO"])
box(ax, 3.50, 0.04, 1.00, 0.56, "#333333", "E  Evaluate",
    ["execution accuracy on", "3 dev sets × 3 engines", "= 9 evaluation sets"])

def arrow(a, b, color="#444"):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=9, color=color, lw=1.0))
arrow((1.06, 0.95), (1.25, 0.70)); arrow((1.06, 0.33), (1.25, 0.58))
for y in (1.10, 0.71, 0.32):
    arrow((2.36, 0.64), (2.55, y))
arrow((3.30, 1.10), (3.50, 1.00)); arrow((3.30, 0.71), (3.50, 0.92)); arrow((3.30, 0.32), (3.50, 0.84))
arrow((4.00, 0.72), (4.00, 0.60))
for y in (1.10, 0.71, 0.32):
    arrow((3.30, y), (3.50, 0.30))
fig.savefig(OUT + "fig1_framework.pdf", bbox_inches="tight"); fig.savefig(OUT + "fig1_framework.png", dpi=300, bbox_inches="tight")
plt.close(fig)

# ---------------- Figure 2 ----------------
# (set, n, engine): match, tie, bare, mismatch, exec_err, sqlite_fail  -- Table I
rows = {
    "Spider dev\n(1,034)":  {"MySQL": (981, 26, 13, 12, 2, 0),   "PostgreSQL": (979, 29, 12, 10, 4, 0)},
    "BIRD dev\n(1,534)":    {"MySQL": (1456, 34, 3, 23, 15, 3),  "PostgreSQL": (1423, 20, 5, 13, 70, 3)},
    "Spider train\n(7,000)":{"MySQL": (6714, 88, 87, 76, 32, 3), "PostgreSQL": (6654, 66, 74, 52, 151, 3)},
    "BIRD train\n(4,000)":  {"MySQL": (3611, 76, 17, 66, 38, 192), "PostgreSQL": (3542, 45, 21, 28, 172, 192)},
    "EntSQL\n(400)":        {"MySQL": (392, 5, 2, 0, 1, 0),      "PostgreSQL": (380, 2, 0, 0, 18, 0)},
}
labels = ["match", "tie (ORDER BY/LIMIT)", "bare-column", "other mismatch", "execution error", "fails on SQLite"]
colors = [BLUE, "#8fb8ea", "#b9a9f2", YELLOW, RED, GRAY]
fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.6), sharey=True)
for ax, eng in zip(axes, ["MySQL", "PostgreSQL"]):
    for i, (name, d) in enumerate(rows.items()):
        vals = d[eng]; n = sum(vals)
        left = 0
        for v, c, lab in zip(vals, colors, labels):
            share = 100 * v / n
            ax.barh(i, share, left=left, color=c, edgecolor="white", lw=0.4, label=lab if i == 0 else None)
            left += share
        ax.text(100 * vals[0] / n - 1, i, f"{100*vals[0]/n:.1f}%", ha="right", va="center", color="white", fontsize=7.5, fontweight="bold")
    ax.set_yticks(range(len(rows))); ax.set_yticklabels(list(rows.keys()))
    ax.set_xlim(0, 100); ax.set_xlabel("share of gold queries (%)")
    ax.set_title(f"SQLite → {eng}", loc="left", fontsize=8.5)
    ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="x", lw=0.3, alpha=0.5)
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=6, frameon=False, fontsize=6.8, bbox_to_anchor=(0.5, -0.06))
fig.tight_layout()
fig.savefig(OUT + "fig2_portability.pdf", bbox_inches="tight"); fig.savefig(OUT + "fig2_portability.png", dpi=300, bbox_inches="tight")
print("done")
