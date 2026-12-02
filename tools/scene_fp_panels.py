"""Visual review panels for the Val scenes that carry P2's extra geometric-background FPs.

Read-only, Validation only (Phase 0 diagnostic). For each scene, rows are the Val images
with the most E1-P2 Background FPs pooled over seeds 17/42/123. Each row shows:
  full image (GT green, E0 Background FP yellow, E1-P2 Background FP red) |
  two enlarged crops around the highest-confidence P2 FPs |
  the three most similar Train images (DINOv2 CLS cosine), GT green.
A CSV lists every P2 Background FP in these scenes and whether E0 (same seed) fired
at the same place (IoU >= 0.3).
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import cv2
import numpy as np

from drone_detection.metrics import calculate_iou
from drone_detection.paper_common import PROJECT_ROOT, read_csv

DATASET = PROJECT_ROOT / "02_datasets" / "DUT_Anti_UAV_Clean_v2"
PHASE0 = PROJECT_ROOT / "06_results" / "scene_redundancy_phase0_20261203"
RUNS = {"E0": "04_experiments/controlled_yolo26_v3/E0_Y26", "E1": "04_experiments/controlled_yolo26_v3/E1_Y26_P2"}
SEEDS = (17, 42, 123)
TILE_W, TILE_H = 560, 315
GREEN, YELLOW, RED, WHITE = (60, 200, 60), (0, 215, 255), (40, 40, 230), (255, 255, 255)


def background_fps(arm: str):
    """(seed, image) -> list of (box, confidence) for operating-point Background FPs."""
    out: dict[tuple[int, str], list] = {}
    for seed in SEEDS:
        for r in read_csv(PROJECT_ROOT / RUNS[arm] / f"seed_{seed}" / "evaluation" / "val" / "predictions.csv"):
            if r["status"] == "FP" and r["fp_subtype"] == "Background":
                box = [float(r[k]) for k in ("x1", "y1", "x2", "y2")]
                out.setdefault((seed, r["image"]), []).append((box, float(r["confidence"])))
    return out


def val_targets():
    path = PROJECT_ROOT / RUNS["E0"] / "seed_17" / "evaluation" / "val" / "predictions.jsonl"
    return {r["image"]: [t["box"] for t in r["targets"]] for r in map(json.loads, path.read_text(encoding="utf-8").splitlines())}


def yolo_boxes(label: Path, w: int, h: int):
    boxes = []
    if label.exists():
        for line in label.read_text().splitlines():
            parts = line.split()
            if len(parts) == 5:
                _, x, y, bw, bh = map(float, parts)
                boxes.append([(x - bw / 2) * w, (y - bh / 2) * h, (x + bw / 2) * w, (y + bh / 2) * h])
    return boxes


def fit(img: np.ndarray) -> np.ndarray:
    h, w = img.shape[:2]
    s = min(TILE_W / w, TILE_H / h)
    resized = cv2.resize(img, (max(1, int(w * s)), max(1, int(h * s))), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_NEAREST)
    tile = np.full((TILE_H, TILE_W, 3), 30, np.uint8)
    y, x = (TILE_H - resized.shape[0]) // 2, (TILE_W - resized.shape[1]) // 2
    tile[y:y + resized.shape[0], x:x + resized.shape[1]] = resized
    return tile


def draw(img, boxes, color, thickness):
    for b in boxes:
        cv2.rectangle(img, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), color, thickness)


def caption(tile, text):
    cv2.rectangle(tile, (0, 0), (TILE_W, 24), (0, 0, 0), -1)
    cv2.putText(tile, text[:70], (6, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.5, WHITE, 1, cv2.LINE_AA)
    return tile


def crop(img, box, scale=4.0, minimum=96):
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    side = max(minimum, scale * max(box[2] - box[0], box[3] - box[1]))
    h, w = img.shape[:2]
    x1, y1 = int(max(0, cx - side / 2)), int(max(0, cy - side / 2))
    x2, y2 = int(min(w, cx + side / 2)), int(min(h, cy + side / 2))
    return img[y1:y2, x1:x2].copy()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--scenes", nargs="+", default=["SCENE_00370", "SCENE_00412", "SCENE_00413"])
    parser.add_argument("--rows", type=int, default=4)
    parser.add_argument("--output", type=Path, default=PHASE0 / "visual_review")
    args = parser.parse_args(argv)
    args.output.mkdir(parents=True, exist_ok=True)

    assignment = read_csv(DATASET / "split_assignment.csv")
    val = {r["new_filename"]: r for r in assignment if r["new_split"] == "val"}
    train = [r for r in assignment if r["new_split"] == "train"]
    index = {r["image"]: int(r["feature_row"]) for r in read_csv(DATASET / "embedding_image_index.csv")}
    vectors = np.load(DATASET / "embedding_vectors_cls.npy")
    train_vectors = vectors[[index[r["image"]] for r in train]]

    e0, e1 = background_fps("E0"), background_fps("E1")
    targets = val_targets()
    listing = []
    for scene in args.scenes:
        images = sorted(n for n, r in val.items() if r["scene_group_id"] == scene)
        count = {n: sum(len(e1.get((s, n), [])) for s in SEEDS) for n in images}
        chosen = [n for n in sorted(images, key=lambda n: (-count[n], n)) if count[n]][: args.rows]
        rows = []
        for name in chosen:
            img = cv2.imread(str(DATASET / "images" / "val" / name))
            full = img.copy()
            draw(full, targets[name], GREEN, 3)
            draw(full, [b for s in SEEDS for b, _ in e0.get((s, name), [])], YELLOW, 3)
            p2 = sorted(((b, c, s) for s in SEEDS for b, c in e1.get((s, name), [])), key=lambda t: -t[1])
            draw(full, [b for b, _, _ in p2], RED, 3)
            tiles = [caption(fit(full), f"{name}  GT={len(targets[name])}  P2 bgFP={len(p2)} (3 seeds)")]
            for b, c, s in p2[:2]:
                region = img.copy()
                draw(region, [b], RED, 1)
                draw(region, targets[name], GREEN, 1)
                tiles.append(caption(fit(crop(region, b)), f"P2 FP seed {s} conf {c:.2f} {b[2]-b[0]:.0f}x{b[3]-b[1]:.0f}px"))
            while len(tiles) < 3:
                tiles.append(caption(fit(np.full((10, 10, 3), 30, np.uint8)), "-"))
            sims = train_vectors @ vectors[index[val[name]["image"]]]
            for j in np.argsort(-sims)[:3]:
                r = train[j]
                timg = cv2.imread(str(DATASET / "images" / "train" / r["new_filename"]))
                h, w = timg.shape[:2]
                draw(timg, yolo_boxes(DATASET / "labels" / "train" / (Path(r["new_filename"]).stem + ".txt"), w, h), GREEN, 3)
                tiles.append(caption(fit(timg), f"Train {r['new_filename']} {r['scene_group_id']} cos {sims[j]:.3f}"))
            rows.append(np.hstack(tiles))
            for b, c, s in p2:
                same = any(calculate_iou(b, q) >= 0.3 for q, _ in e0.get((s, name), []))
                listing.append(dict(scene_group_id=scene, image=name, seed=s, confidence=round(c, 4),
                                    x1=round(b[0], 1), y1=round(b[1], 1), x2=round(b[2], 1), y2=round(b[3], 1),
                                    width=round(b[2] - b[0], 1), height=round(b[3] - b[1], 1), e0_same_seed_fp_iou_ge_0_3=same))
        # every remaining P2 FP of the scene (not only displayed rows) for the CSV
        for name in images:
            if name in chosen:
                continue
            for s in SEEDS:
                for b, c in e1.get((s, name), []):
                    same = any(calculate_iou(b, q) >= 0.3 for q, _ in e0.get((s, name), []))
                    listing.append(dict(scene_group_id=scene, image=name, seed=s, confidence=round(c, 4),
                                        x1=round(b[0], 1), y1=round(b[1], 1), x2=round(b[2], 1), y2=round(b[3], 1),
                                        width=round(b[2] - b[0], 1), height=round(b[3] - b[1], 1), e0_same_seed_fp_iou_ge_0_3=same))
        header = np.full((36, rows[0].shape[1], 3), 0, np.uint8)
        cv2.putText(header, f"{scene}: {len(images)} Val images | green GT, yellow E0 bg-FP, red P2 bg-FP (all seeds) | "
                    "cols 2-3: P2 FP crops | cols 4-6: nearest Train images (DINOv2)",
                    (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, WHITE, 1, cv2.LINE_AA)
        cv2.imwrite(str(args.output / f"{scene}_panel.jpg"), np.vstack([header, *rows]), [cv2.IMWRITE_JPEG_QUALITY, 90])

    with (args.output / "p2_background_fps.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(listing[0]))
        writer.writeheader()
        writer.writerows(listing)
    print(json.dumps(dict(output=str(args.output), fps=len(listing)), indent=2))


if __name__ == "__main__":
    main()
