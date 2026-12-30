"""Paper figure: DINOv2 + pHash candidate retrieval used to build Clean_v2 (Section: Dataset Reconstruction).

Schematic only. Every number is read from the frozen Clean_v2 release reports
(construction_retrieval_report.json, fresh_retrieval_report.json, targeted_visual_extension.json);
no image is opened, no model is run, and the locked Clean_v2 Test split is not accessed.
Outputs: scene_retrieval.png (300 dpi), scene_retrieval.pdf and manifest.json with input/output SHA-256.

Run: .venv\\Scripts\\python.exe 06_results/paper_figure_scene_retrieval_20261227/make_figure.py
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
REL = ROOT / "02_datasets/DUT_Anti_UAV_Clean_v2"
INPUTS = {
    "construction": REL / "construction_retrieval_report.json",
    "fresh": REL / "fresh_retrieval_report.json",
    "targeted": REL / "targeted_visual_extension.json",
}

EDGE = "#2f5f8f"      # box outline
FILL = "#eaf0f8"      # light fill for processing steps
PLAIN = "#ffffff"
NUM = "#1f4e8c"       # highlighted numbers
GREY = "#555555"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fmt(n: int) -> str:
    return f"{n:,}"


def box(ax, x, y, w, h, lines, fill=FILL, bold_first=True, size=7.2, dashed=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.8",
                                fc=fill, ec=EDGE, lw=0.9, ls="--" if dashed else "-"))
    n = len(lines)
    step = h / (n + 1)
    for i, (text, colour) in enumerate(lines):
        weight = "bold" if (i == 0 and bold_first) or colour == NUM else "normal"
        fs = size if (i == 0 or colour == NUM) else size * 0.92
        ax.text(x + w / 2, y + h - step * (i + 1), text, ha="center", va="center",
                fontsize=fs, color=colour, fontweight=weight)
    return (x, y, w, h)


def arrow(ax, p, q, rad=0.0):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=7, lw=0.8,
                                 color="#333333", shrinkA=0, shrinkB=0,
                                 connectionstyle=f"arc3,rad={rad}"))


def main():
    c = json.loads(INPUTS["construction"].read_text(encoding="utf-8"))
    f = json.loads(INPUTS["fresh"].read_text(encoding="utf-8"))
    t = json.loads(INPUTS["targeted"].read_text(encoding="utf-8"))
    assert c["images"] == f["images"]
    assert c["phash_max"] == f["phash_max"]
    assert t["global_candidates"] == f["candidates"]
    assert t["pairs"] == f["candidates"] + t["targeted_additional_pairs"]
    assert c["no_single_similarity_threshold_confirms_a_scene"] and f["no_single_similarity_threshold_confirms_a_scene"]

    plt.rcParams.update({"font.family": "DejaVu Serif"})
    fig = plt.figure(figsize=(7.2, 3.7))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 100); ax.set_ylim(0, 51.4); ax.axis("off")
    d = 4.9  # vertical offset of panels (a) and (b) above panel (c)

    # ---- (a) descriptor extraction -------------------------------------------------------
    ax.text(0.8, 45.3 + d, "(a) Descriptors per image", fontsize=8, fontweight="bold", va="center")
    ax.text(62.3, 45.3 + d, "(b) Neighbour sources", fontsize=8, fontweight="bold", va="center")

    img = box(ax, 0.8, 27 + d, 11.5, 12, [("Clean_v1 pool", "black"), (f"{fmt(f['images'])}", NUM),
                                          ("images", GREY)], fill=PLAIN)
    lb = box(ax, 15.2, 27 + d, 13.5, 12, [("Letterbox", "black"), ("518 × 518 px", "black"),
                                           ("mean-colour pad", GREY)])
    dn = box(ax, 31.6, 27 + d, 13.5, 12, [("DINOv2", "black"), ("ViT-B/14", "black"), ("frozen", GREY)])
    cls = box(ax, 48.3, 34.2 + d, 11.6, 8.3, [("CLS token", "black"), ("768-d, L2", GREY)])
    pm = box(ax, 48.3, 23.6 + d, 11.6, 8.3, [("Patch mean", "black"), ("valid region", GREY),
                                             ("768-d, L2", GREY)])
    ph = box(ax, 31.6, 13.2 + d, 28.3, 7.4, [("Perceptual hash (pHash)", "black"), ("one hash per image", GREY)])

    yc = 33 + d
    arrow(ax, (img[0] + img[2], yc), (lb[0], yc))
    arrow(ax, (lb[0] + lb[2], yc), (dn[0], yc))
    arrow(ax, (dn[0] + dn[2], yc + 2.5), (cls[0], cls[1] + cls[3] / 2))
    arrow(ax, (dn[0] + dn[2], yc - 2.5), (pm[0], pm[1] + pm[3] / 2))
    arrow(ax, (img[0] + img[2] / 2, img[1]), (ph[0], ph[1] + ph[3] / 2), rad=0.25)

    # ---- (b) neighbour sources -> union -----------------------------------------------------
    k1 = box(ax, 62.3, 34.2 + d, 15.0, 8.3, [("Cosine kNN", "black"), ("exact, on CLS", GREY)])
    k2 = box(ax, 62.3, 23.6 + d, 15.0, 8.3, [("Cosine kNN", "black"), ("exact, on patch mean", GREY)],
             size=6.9)
    k3 = box(ax, 62.3, 13.2 + d, 15.0, 7.4, [("pHash neighbours", "black"),
                                              (f"Hamming ≤ {f['phash_max']}", GREY)], size=6.9)
    pr = box(ax, 62.3, 12.1, 15.0, 5.3, [("Documented", "black"), ("earlier links", "black")], dashed=True,
             bold_first=False, size=6.9)
    un = box(ax, 81.0, 13.2 + d, 18.2, 29.3, [("Union", "black"), ("undirected,", GREY), ("de-duplicated", GREY),
                                              ("image pairs", GREY), ("", GREY),
                                              ("candidates only;", GREY), ("no similarity", GREY),
                                              ("threshold alone", GREY), ("confirms a scene", GREY)], size=6.9)
    ver = box(ax, 81.0, 0.6, 18.2, 10.6, [("Next step", "black"), ("background-masked", GREY),
                                          ("RootSIFT + RANSAC", GREY), ("verification", GREY)], fill=PLAIN, size=6.7)

    arrow(ax, (cls[0] + cls[2], cls[1] + cls[3] / 2), (k1[0], k1[1] + k1[3] / 2))
    arrow(ax, (pm[0] + pm[2], pm[1] + pm[3] / 2), (k2[0], k2[1] + k2[3] / 2))
    arrow(ax, (ph[0] + ph[2], ph[1] + ph[3] / 2), (k3[0], k3[1] + k3[3] / 2))
    for b in (k1, k2, k3):
        arrow(ax, (b[0] + b[2], b[1] + b[3] / 2), (un[0], b[1] + b[3] / 2))
    arrow(ax, (pr[0] + pr[2], pr[1] + pr[3] / 2), (un[0], un[1] + 1.6), rad=0.35)
    arrow(ax, (un[0] + un[2] / 2, un[1]), (un[0] + un[2] / 2, ver[1] + ver[3]))

    # ---- (c) two retrieval passes -------------------------------------------------------------
    ax.text(0.8, 13.6, "(c) Retrieval passes over the same pool", fontsize=8, fontweight="bold", va="center")
    p1 = box(ax, 0.8, 0.6, 21.5, 10.6, [("Construction", "black"),
                                        (f"kNN k = {c['k_per_descriptor']} per descriptor", GREY),
                                        (f"pHash k = {c['phash_k']}, earlier links", GREY),
                                        (f"{fmt(c['candidates'])} pairs", NUM)], fill=PLAIN, size=6.7)
    p2 = box(ax, 26.0, 0.6, 21.5, 10.6, [("Fresh audit", "black"),
                                         (f"kNN k = {f['k_per_descriptor']} per descriptor", GREY),
                                         (f"pHash k = {f['phash_k']}, all {fmt(f['images'])} images", GREY),
                                         (f"{fmt(f['candidates'])} pairs", NUM)], fill=PLAIN, size=6.7)
    p3 = box(ax, 51.2, 0.6, 26.1, 10.6, [("Final ledger", "black"),
                                         (f"+{t['targeted_additional_pairs']} pair from targeted", GREY),
                                         ("filename-neighbourhood check", GREY),
                                         (f"{fmt(t['pairs'])} pairs", NUM)], fill=PLAIN, size=6.7)
    arrow(ax, (p1[0] + p1[2], 5.9), (p2[0], 5.9))
    arrow(ax, (p2[0] + p2[2], 5.9), (p3[0], 5.9))
    arrow(ax, (p3[0] + p3[2], 5.9), (ver[0], 5.9))

    outs = [OUT / "scene_retrieval.png", OUT / "scene_retrieval.pdf"]
    fig.savefig(outs[0], dpi=300)
    fig.savefig(outs[1])
    manifest = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "purpose": "Schematic paper figure: Clean_v2 candidate retrieval (DINOv2 CLS + patch-mean kNN, pHash, prior links)",
        "numbers_from_reports": {
            "images": f["images"],
            "construction": {"k_per_descriptor": c["k_per_descriptor"], "phash_k": c["phash_k"],
                             "phash_max": c["phash_max"], "candidates": c["candidates"]},
            "fresh_audit": {"k_per_descriptor": f["k_per_descriptor"], "phash_k": f["phash_k"],
                            "phash_max": f["phash_max"], "candidates": f["candidates"]},
            "final_ledger_pairs": t["pairs"],
            "targeted_additional_pairs": t["targeted_additional_pairs"],
        },
        "locked_test_accessed": False,
        "images_opened": False,
        "inputs": {str(p.relative_to(ROOT)).replace("\\", "/"): sha256(p) for p in INPUTS.values()},
        "outputs": {o.name: sha256(o) for o in outs},
        "script_sha256": sha256(Path(__file__)),
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest["outputs"], indent=2))


if __name__ == "__main__":
    main()
