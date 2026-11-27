import csv
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"D:\master\Master_Drone_Detection")
OUT = Path(r"c:\Users\basel\.copilot\session-state\72baa4b9-9523-4150-927b-9c026b831555\files")
DATA = ROOT / "02_datasets/DUT_Anti_UAV_Clean_v2"
SOURCE = OUT / "scene_stratified_manual_review_100.csv"
MANIFEST = OUT / "independent_adjudication_manifest.csv"
SHEET_PREFIX = "independent_adjudication"

with SOURCE.open(encoding="utf-8-sig", newline="") as handle:
    source_rows = list(csv.DictReader(handle))

by_scene = {}
for row in source_rows:
    scene = row["scene_group_id"]
    if not scene:
        continue
    priority = (row["geometric_subtype"] == "Background", float(row["confidence"]))
    if scene not in by_scene or priority > by_scene[scene][0]:
        by_scene[scene] = (priority, row)

selected = []
for rank, (scene, (_, row)) in enumerate(sorted(by_scene.items(), key=lambda x: (-x[1][0][1], x[0])), 1):
    selected.append({
        "case_id": f"ADJ-{rank:03d}",
        "scene_group_id": scene,
        "preferred_seed": row["seed"],
        "image": row["image"],
        "confidence": row["confidence"],
        "geometric_subtype": row["geometric_subtype"],
        "nearest_gt_iou": row["nearest_gt_iou"],
        "box": row["box"],
        "adjudicator_A": "",
        "adjudicator_B": "",
        "agreement": "",
        "final_label": "",
        "review_notes": "",
    })

fieldnames = list(selected[0])
with MANIFEST.open("w", encoding="utf-8-sig", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(selected)

endpoints = {}
for seed in (42, 123):
    base = ROOT / f"04_experiments/controlled_yolo26_v3/E1_Y26_P2/seed_{seed}/evaluation/val/predictions.jsonl"
    endpoints[seed] = {
        json.loads(line)["image"]: json.loads(line)
        for line in base.read_text(encoding="utf-8").splitlines()
    }

font = ImageFont.load_default()
for batch_index, start in enumerate(range(0, len(selected), 10), 1):
    batch = selected[start:start+10]
    sheet = Image.new("RGB", (1000, 960), "white")
    draw = ImageDraw.Draw(sheet)
    for slot, row in enumerate(batch):
        col, group = slot % 2, slot // 2
        tile_x, tile_y = col * 500, group * 240

        image_path = None
        for split in ("train", "val", "test"):
            candidate = DATA / "images" / split / row["image"]
            if candidate.is_file():
                image_path = candidate
                break
        if image_path is None:
            continue

        image = Image.open(image_path).convert("RGB")
        scale = 500 / image.width
        image = image.resize((500, int(image.height * scale)))
        overlay = ImageDraw.Draw(image)

        box = [int(float(v) * scale) for v in row["box"].split(",")]
        overlay.rectangle(box, outline=(255, 0, 0), width=4)

        seed = int(row["preferred_seed"])
        record = endpoints[seed].get(row["image"])
        if record:
            for target in record["targets"]:
                gt = [int(v * scale) for v in target["box"]]
                overlay.rectangle(gt, outline=(0, 255, 0), width=2)

        sheet.paste(image, (tile_x, tile_y))
        draw.text(
            (tile_x + 8, tile_y + 8),
            f"{row['case_id']} | scene={row['scene_group_id']} | c={float(row['confidence']):.3f}",
            fill=(255, 255, 0),
            stroke_fill=(0, 0, 0),
            stroke_width=2,
        )

    sheet.save(OUT / f"{SHEET_PREFIX}_{batch_index}.jpg", quality=90)

print(json.dumps({
    "manifest": str(MANIFEST),
    "unique_scenes": len(selected),
    "sheets": (len(selected) + 9) // 10,
}, indent=2))
