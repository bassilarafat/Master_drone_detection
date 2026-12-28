"""Render Fig. 1 (study pipeline) for the Word manuscript.

Same boxes, numbers and arrows as paper/latex/fig_pipeline.tex (long lines are
wrapped for the single-column page). Writes fig_pipeline.png (600 dpi) next to
this script. Reads no data.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

plt.rcParams["font.family"] = "Times New Roman"
OUT = Path(__file__).with_name("fig_pipeline.png")

W, H = 4.6, 3.0  # box size (layout units)
DX = 6.2  # column pitch
DY = 4.3  # row pitch
LS = 0.44  # line step inside a box
COL = {"data": "#efefef", "proc": "#e6eefb", "audit": "#fdeedb", "eval": "#e3f3e3", "diag": "#f1eaf8"}

boxes = {
    "dut": (0.0, 0.0, "data", ["Original DUT-Anti-UAV"],
            ["9,999 images", "Train 5,199 / Val 2,600 /", "Test 2,200"]),
    "v1": (DX, 0.0, "proc", ["Clean_v1"],
           ["remove 539 duplicates,", "8 conflicting, 1 invalid", "→ 9,451 images,", "9,561 UAVs"]),
    "scene": (2 * DX, 0.0, "audit", ["Scene audit of", "original splits"],
              ["322 cross-split groups", "8,177 images", "158,285 confirmed pairs"]),
    "build": (3 * DX, 0.0, "proc", ["Clean_v2 construction"],
              ["DINOv2 retrieval", "(1,106,071 pairs)", "masked RootSIFT", "+ RANSAC",
               "1,571 groups → 313 blocks"]),
    "split": (3 * DX, -DY, "data", ["Clean_v2 splits"],
              ["Train 6,299 / Val 1,827 /", "Test 1,325", "gate PASS on 282,293", "boundary pairs"]),
    "train": (2 * DX, -DY, "proc", ["Controlled training"],
              ["E0@960, E1-P2@960,", "E0@1280", "× seeds 17, 42, 123", "selection on",
               "Validation only"]),
    "test": (DX, -DY, "eval", ["Sealed Test"],
             ["one hash-verified", "campaign", "9 epoch-100 checkpoints", "scene-bootstrap intervals"]),
    "human": (0.0, -DY, "audit", ["Blinded human audit"],
              ["334 pairs, 2 reviewers", "3 confirmed,", "30 unresolved", "rate 0.02%",
               "(95% UB 11.3%)"]),
    "diag": (3 * DX, -2 * DY, "diag", ["Historical diagnostic"],
             ["original-split model, seed 0", "1,398 original-Test images", "in Clean_v2 Train/Val",
              "no Test access"]),
}

fig, ax = plt.subplots(figsize=(6.3, 4.3))
ax.set_xlim(-W / 2 - 0.1, 3 * DX + W / 2 + 0.1)
ax.set_ylim(-2 * DY - H / 2 - 0.1, H / 2 + 0.1)
ax.set_aspect("equal")
ax.axis("off")

for x, y, kind, title, lines in boxes.values():
    ax.add_patch(FancyBboxPatch((x - W / 2, y - H / 2), W, H,
                                boxstyle="round,pad=0,rounding_size=0.12",
                                fc=COL[kind], ec="black", lw=0.7, ls="--" if kind == "diag" else "-"))
    rows = [(t, True) for t in title] + [(t, False) for t in lines]
    yy = y + (LS * (len(rows) - 1) + 0.1) / 2
    for i, (t, bold) in enumerate(rows):
        if i == len(title):
            yy -= 0.1
        ax.text(x, yy, t, ha="center", va="center", fontsize=5.9,
                fontweight="bold" if bold else "normal")
        yy -= LS


def arrow(p, q, dashed=False):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=7, lw=0.8,
                                 color="black", linestyle="--" if dashed else "-",
                                 shrinkA=0, shrinkB=0))


def right(k):
    return boxes[k][0] + W / 2, boxes[k][1]


def left(k):
    return boxes[k][0] - W / 2, boxes[k][1]


arrow(right("dut"), left("v1"))
arrow(right("v1"), left("scene"))
arrow(right("scene"), left("build"))
ax.text(2.5 * DX, 0.1, "motivates", ha="center", va="bottom", fontsize=5.2, style="italic")
arrow((3 * DX, -H / 2), (3 * DX, -DY + H / 2))
arrow(left("split"), right("train"))
arrow(left("train"), right("test"))
# dashed path: below Clean_v2 splits, along the bottom, up into the human-audit box
yb = -DY - H / 2 - 0.55
ax.plot([3 * DX, 3 * DX, 0.0], [-DY - H / 2, yb, yb], ls="--", lw=0.8, color="black")
arrow((0.0, yb), (0.0, -DY - H / 2), dashed=True)
ax.text(1.5 * DX, yb - 0.1, "audits boundaries", ha="center", va="top", fontsize=5.2, style="italic")

# separate diagnostic branch: right of the dashed audit path, so the two never cross
arrow((3 * DX + 1.2, -DY - H / 2), (3 * DX + 1.2, -2 * DY + H / 2), dashed=True)
ax.text(3 * DX + 1.35, -1.5 * DY, "selects pool", ha="left", va="center", fontsize=5.2, style="italic")

fig.savefig(OUT, dpi=600, bbox_inches="tight", pad_inches=0.03)
print(OUT)
