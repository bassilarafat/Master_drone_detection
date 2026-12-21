"""Paper figure: same scene, different images, across the ORIGINAL DUT Anti-UAV train/test split.

Illustration only. Pairs come from the reviewed Gate2 audit
(06_results/Gate2_scene_sequence_audit_v1_20261109/confirmed_cross_split_scene_images.csv,
confirmed_same_scene = true). Images and labels are read from the original DUT release
(02_datasets/DUT_Anti_UAV); nothing from the locked Clean_v2 Test split is opened, no model
is run, and no metric is computed. Outputs: figure PNG/PDF and manifest.json with input and
output SHA-256.

Run: .venv\\Scripts\\python.exe 06_results/paper_figure_scene_leakage_example_20261221/make_figure.py
"""
from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
DUT = ROOT / "02_datasets/DUT_Anti_UAV"
AUDIT = ROOT / "06_results/Gate2_scene_sequence_audit_v1_20261109/confirmed_cross_split_scene_images.csv"

# (review_scene_id, train image, test image): two clearly different scenes, train vs test.
PAIRS = [("review_scene_002", "01025.jpg", "01502.jpg"),
         ("review_scene_004", "01230.jpg", "00440.jpg")]
ZOOM = 6.0   # inset side = ZOOM x box size (min 90 px)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_ssim() -> dict:
    with AUDIT.open(encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r["confirmed_same_scene"] == "true"]
    return {(r["review_scene_id"], r["split"], r["image"]): float(r["ssim"]) for r in rows}


def boxes(split: str, name: str, w: int, h: int):
    lab = DUT / "labels" / split / name.replace(".jpg", ".txt")
    out = []
    for line in lab.read_text().split("\n"):
        if line.strip():
            _, cx, cy, bw, bh = map(float, line.split())
            out.append(((cx - bw / 2) * w, (cy - bh / 2) * h, bw * w, bh * h))
    return out, lab


def panel(ax, split, name, tag):
    path = DUT / "images" / split / name
    img = Image.open(path).convert("RGB")
    w, h = img.size
    bxs, lab = boxes(split, name, w, h)
    ax.imshow(img)
    ax.set_xticks([]); ax.set_yticks([])
    for x, y, bw, bh in bxs:
        ax.add_patch(Rectangle((x, y), bw, bh, fill=False, ec="#d62728", lw=1.4))
        side = max(90, ZOOM * max(bw, bh))
        cx, cy = x + bw / 2, y + bh / 2
        x0 = min(max(cx - side / 2, 0), w - side); y0 = min(max(cy - side / 2, 0), h - side)
        ins = ax.inset_axes([0.70, 0.04, 0.27, 0.27 * w / h * (1.0)])
        ins.imshow(img.crop((int(x0), int(y0), int(x0 + side), int(y0 + side))))
        ins.add_patch(Rectangle((x - x0, y - y0), bw, bh, fill=False, ec="#d62728", lw=1.0))
        ins.set_xticks([]); ins.set_yticks([])
        for s in ins.spines.values():
            s.set_edgecolor("white"); s.set_linewidth(1.5)
    ax.set_title(tag, fontsize=9, loc="left")
    return [path, lab]


def main():
    ssim = load_ssim()
    plt.rcParams.update({"font.family": "DejaVu Serif"})
    fig, axes = plt.subplots(len(PAIRS), 2, figsize=(7.2, 2.55 * len(PAIRS)))
    inputs = [AUDIT]
    for row, (sid, tr, te) in enumerate(PAIRS):
        s = ssim[(sid, "train", tr)]
        inputs += panel(axes[row, 0], "train", tr, f"({chr(97 + 2 * row)}) Training split: train/{tr}")
        inputs += panel(axes[row, 1], "test", te, f"({chr(98 + 2 * row)}) Test split: test/{te}  (SSIM = {s:.3f})")
    fig.tight_layout(pad=0.4, h_pad=0.6, w_pad=0.4)
    outs = [OUT / "scene_leakage_example.png", OUT / "scene_leakage_example.pdf"]
    fig.savefig(outs[0], dpi=300)
    fig.savefig(outs[1])
    manifest = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "purpose": "Illustrative paper figure: same scene across the original DUT Anti-UAV train/test split",
        "source_split": "original DUT Anti-UAV release (not Clean_v2; locked Clean_v2 Test not accessed)",
        "pairs": [{"review_scene_id": p[0], "train": p[1], "test": p[2],
                   "ssim": ssim[(p[0], "train", p[1])]} for p in PAIRS],
        "inputs": {str(p.relative_to(ROOT)).replace("\\", "/"): sha256(p) for p in inputs},
        "outputs": {o.name: sha256(o) for o in outs},
        "script_sha256": sha256(Path(__file__)),
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest["outputs"], indent=2))


if __name__ == "__main__":
    main()
