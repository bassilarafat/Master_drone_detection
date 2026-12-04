"""Build a blinded 50-pair manual review of scene links (link precision for the paper).

Population: confirmed cross-split scene pairs of the Gate-2 audit
(06_results/Gate2_scene_sequence_audit_v1_20261109/.../complete_confirmed_scene_pairs.csv)
whose two images are both retained in Clean_v2 Train or Validation. Clean_v2 Test images
are excluded so that no Test image is opened.
Design: simple random sample without replacement, 25 pairs per stratum, RNG seed 20261204:
  * direct      confirmation_method == direct_geometry_and_review
  * transitive  confirmation_method == confirmed_transitive_scene_path
Cases are shuffled and renamed PAIR-01..PAIR-50 so the reviewer cannot see the stratum.
Writes 06_results/scene_link_review_20261204/.
"""
import csv
import json
import random
from datetime import datetime, timezone

from PIL import Image, ImageDraw, ImageFont

from drone_detection.data_audit import digest
from drone_detection.paper_common import PROJECT_ROOT

PAIRS = (PROJECT_ROOT / "06_results" / "Gate2_scene_sequence_audit_v1_20261109" / "complete_cross_split_scene_leakage"
         / "complete_confirmed_scene_pairs.csv")
DATASET = PROJECT_ROOT / "02_datasets" / "DUT_Anti_UAV_Clean_v2"
OUT = PROJECT_ROOT / "06_results" / "scene_link_review_20261204"
STRATA = {"direct": "direct_geometry_and_review", "transitive": "confirmed_transitive_scene_path"}
PER_STRATUM = 25
SEED = 20261204
PANEL_HEIGHT = 600

INSTRUCTIONS = """# Scene-link review (50 pairs)

Open each image in `pairs/`. Left (A) and right (B) are two images that the audit linked as the
**same physical scene**. Decide, for each `PAIR-NN`, whether A and B show the same place.

Fill `review_sheet.csv`, column `decision`, with exactly one of:

- `SAME`: same physical scene (same background structures: buildings, trees, horizon, poles...).
  Camera pan, zoom, small viewpoint change, lighting or the drone's position may differ.
- `DIFFERENT`: different places, or only a generic resemblance (e.g. two different plain skies,
  two different tree lines).
- `UNSURE`: you cannot decide from the images (e.g. featureless sky in both).

Judge the background only, not the drone. Do not open `custodian/` until you have finished.
Optional: write a short reason in `note`. Expected time: 1-2 minutes per pair.

---

## بالعربي

في كل صورة داخل `pairs/` صورتان: A يساراً وB يميناً. نظام التدقيق اعتبرهما **نفس المشهد الحقيقي**.
اكتب في عمود `decision` في `review_sheet.csv` واحدة فقط:

- `SAME`: نفس المكان (نفس المباني/الأشجار/الأفق/الأعمدة)، حتى لو تحركت الكاميرا أو تغيّر التكبير أو الإضاءة أو مكان الطائرة.
- `DIFFERENT`: مكانان مختلفان، أو مجرد تشابه عام (سماء صافية في الحالتين مثلاً).
- `UNSURE`: لا يمكن الحكم من الصورتين (سماء بلا معالم مثلاً).

احكم على الخلفية فقط لا على الطائرة. لا تفتح مجلد `custodian/` قبل أن تنتهي.
"""


def label(draw, xy, text, size=28):
    try:
        font = ImageFont.truetype("arial.ttf", size)
    except OSError:
        font = ImageFont.load_default()
    x, y = xy
    box = draw.textbbox((x, y), text, font=font)
    draw.rectangle((box[0] - 6, box[1] - 4, box[2] + 6, box[3] + 4), fill="black")
    draw.text((x, y), text, fill="white", font=font)


def panel(path_a, path_b, case_id, out_path):
    images = []
    for p in (path_a, path_b):
        im = Image.open(p).convert("RGB")
        images.append(im.resize((round(im.width * PANEL_HEIGHT / im.height), PANEL_HEIGHT), Image.LANCZOS))
    gap = 16
    canvas = Image.new("RGB", (images[0].width + gap + images[1].width, PANEL_HEIGHT), "white")
    canvas.paste(images[0], (0, 0))
    canvas.paste(images[1], (images[0].width + gap, 0))
    draw = ImageDraw.Draw(canvas)
    label(draw, (12, 10), f"{case_id}  A")
    label(draw, (images[0].width + gap + 12, 10), "B")
    canvas.save(out_path, quality=92)


def main():
    if OUT.exists():
        raise SystemExit(f"{OUT} exists; refusing to redraw the sample")
    assignment = {r["image"]: r for r in csv.DictReader((DATASET / "split_assignment.csv").open(encoding="utf-8"))}
    keep = lambda img: img in assignment and assignment[img]["new_split"] in ("train", "val")
    pools = {s: [] for s in STRATA}
    method_to_stratum = {v: k for k, v in STRATA.items()}
    for row in csv.DictReader(PAIRS.open(encoding="utf-8")):
        stratum = method_to_stratum.get(row["confirmation_method"])
        if stratum and keep(row["image_a"]) and keep(row["image_b"]):
            pools[stratum].append(row)
    rng = random.Random(SEED)
    sample = []
    for stratum in STRATA:  # fixed order for reproducibility
        pool = sorted(pools[stratum], key=lambda r: r["pair_id"])
        sample += [(stratum, r) for r in rng.sample(pool, PER_STRATUM)]
    rng.shuffle(sample)

    (OUT / "pairs").mkdir(parents=True)
    (OUT / "custodian").mkdir()
    key, sheet = [], []
    for n, (stratum, r) in enumerate(sample, 1):
        case = f"PAIR-{n:02d}"
        a, b = (DATASET / assignment[r[k]]["new_relative_image"] for k in ("image_a", "image_b"))
        panel(a, b, case, OUT / "pairs" / f"{case}.jpg")
        sheet.append(dict(case_id=case, decision="", note=""))
        key.append(dict(case_id=case, stratum=stratum, pair_id=r["pair_id"], image_a=r["image_a"], image_b=r["image_b"],
                        clean_v2_a=assignment[r["image_a"]]["new_relative_image"],
                        clean_v2_b=assignment[r["image_b"]]["new_relative_image"],
                        scene_group_id=r["scene_group_id_a"], confirmation_method=r["confirmation_method"],
                        geometry_decision=r["geometry_decision"], ransac_inliers=r["ransac_inliers"],
                        inlier_ratio=r["inlier_ratio"]))
    for name, rows in (("review_sheet.csv", sheet), ("custodian/case_key.csv", key)):
        with (OUT / name).open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    (OUT / "INSTRUCTIONS.md").write_text(INSTRUCTIONS, encoding="utf-8")
    (OUT / "custodian" / "sampling.json").write_text(json.dumps(dict(
        created_at_utc=datetime.now(timezone.utc).isoformat(), design=__doc__.strip(), seed=SEED, per_stratum=PER_STRATUM,
        population_sizes={s: len(p) for s, p in pools.items()},
        source_sha256={PAIRS.relative_to(PROJECT_ROOT).as_posix(): digest(PAIRS),
                       "02_datasets/DUT_Anti_UAV_Clean_v2/split_assignment.csv": digest(DATASET / "split_assignment.csv")},
        generator_sha256=digest(__file__)), indent=2), encoding="utf-8")
    print({s: len(p) for s, p in pools.items()}, "->", len(sample), "pairs written to", OUT)


if __name__ == "__main__":
    main()
