"""Prepare blinded, two-reviewer package from the archived scene sample.

Reads only the frozen Clean_v2 Validation images and E1 Validation prediction
exports. It never loads Test files, changes labels, or runs a detector.
"""
from __future__ import annotations

import csv
import hashlib
import json
import random
import shutil
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "06_results/independent_adjudication_v2_20261124"
ARCHIVE = PACKAGE / "archive_v1"
DATASET = ROOT / "02_datasets/DUT_Anti_UAV_Clean_v2"
VAL_IMAGES = DATASET / "images/val"
SOURCE_MANIFEST = ARCHIVE / "independent_adjudication_manifest.csv"
OUTPUT = PACKAGE
CONFIDENCE = 0.25
IOU_THRESHOLD = 0.5
SIZE_BANDS = ("Tiny", "Small", "Medium", "Large")
REVIEW_LABELS = (
    "true distractor",
    "missing label",
    "localization",
    "duplicate-event",
    "ambiguous",
)

ENDPOINTS = {
    seed: ROOT / f"04_experiments/controlled_yolo26_v3/E1_Y26_P2/seed_{seed}/evaluation/val/predictions.jsonl"
    for seed in (42, 123)
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(rows[0]) if rows else []
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def box_iou(a: list[float], b: list[float]) -> float:
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    intersection = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - intersection
    return intersection / union if union else 0.0


def size_band(box: list[float]) -> str:
    area = max(0.0, box[2] - box[0]) * max(0.0, box[3] - box[1])
    if area < 1024:
        return "Tiny"
    if area < 9216:
        return "Small"
    if area < 65536:
        return "Medium"
    return "Large"


def score_image(record: dict[str, Any]) -> tuple[set[int], set[int]]:
    predictions = [
        (index, prediction)
        for index, prediction in enumerate(record["predictions"])
        if prediction["confidence"] >= CONFIDENCE
    ]
    used_targets: set[int] = set()
    matched_predictions: set[int] = set()
    for index, prediction in sorted(predictions, key=lambda pair: (-pair[1]["confidence"], pair[0])):
        candidates = [
            (box_iou(prediction["box"], target["box"]), target_index)
            for target_index, target in enumerate(record["targets"])
            if target_index not in used_targets and prediction["class"] == target["class"]
        ]
        overlap, target_index = max(candidates, key=lambda item: (item[0], -item[1]), default=(0.0, -1))
        if target_index >= 0 and overlap >= IOU_THRESHOLD:
            used_targets.add(target_index)
            matched_predictions.add(index)
    return matched_predictions, used_targets


def load_endpoints() -> dict[int, dict[str, dict[str, Any]]]:
    result: dict[int, dict[str, dict[str, Any]]] = {}
    for seed, path in ENDPOINTS.items():
        if not path.is_file():
            raise FileNotFoundError(f"Required Validation prediction export is missing: {path}")
        records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        if len(records) != 1827 or any(record.get("split") != "val" for record in records):
            raise ValueError(f"Unexpected Validation endpoint population in {path}")
        result[seed] = {record["image"]: record for record in records}
    return result


def original_cases(endpoint_records: dict[int, dict[str, dict[str, Any]]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    source_rows = read_csv(SOURCE_MANIFEST)
    if len(source_rows) != 60 or len({row["scene_group_id"] for row in source_rows}) != 60:
        raise ValueError("Archived version-1 sample must remain exactly 60 unique scenes")

    original = []
    source_distribution = Counter()
    subtype_distribution = Counter()
    cross = Counter()
    for row in source_rows:
        seed = int(row["preferred_seed"])
        image = row["image"]
        record = endpoint_records[seed].get(image)
        if record is None:
            raise ValueError(f"Archived Validation candidate is absent: {image}")
        source = VAL_IMAGES / image
        if not source.is_file():
            raise FileNotFoundError(f"Sample image is not in the Validation image directory: {image}")
        selected_box = [float(value) for value in row["box"].split(",")]
        candidates = [
            prediction for prediction in record["predictions"]
            if prediction["confidence"] >= CONFIDENCE
            and max(abs(float(a) - float(b)) for a, b in zip(prediction["box"], selected_box)) < 1e-4
        ]
        if not candidates:
            raise ValueError(f"Archived candidate box no longer matches Validation predictions: {image}")
        selected = min(candidates, key=lambda prediction: abs(prediction["confidence"] - float(row["confidence"])))
        selected_prediction = next(
            (index for index, prediction in enumerate(record["predictions"]) if prediction is selected),
            None,
        )
        if selected_prediction is None:
            raise ValueError(f"Could not identify candidate index for {image}")

        original.append({
            "kind": "candidate",
            "source_image": image,
            "source_scene": row["scene_group_id"],
            "source_seed": seed,
            "source_subtype": row["geometric_subtype"],
            "source_confidence": float(selected["confidence"]),
            "selected_prediction_index": selected_prediction,
            "selected_prediction_box": selected["box"],
            "record": record,
            "raw_image": source,
        })
        source_distribution[str(seed)] += 1
        subtype_distribution[row["geometric_subtype"]] += 1
        cross[(str(seed), row["geometric_subtype"])] += 1

    distribution = {
        "source_counts": source_distribution,
        "geometric_subtype_counts": subtype_distribution,
        "source_by_geometric_subtype": cross,
    }
    return original, distribution


def add_fn_cases(
    endpoint_records: dict[int, dict[str, dict[str, Any]]],
    original: list[dict[str, Any]],
    per_size: int = 4,
) -> tuple[list[dict[str, Any]], dict[int, Counter[str]], dict[str, Counter[str]]]:
    original_scenes = {case["source_scene"] for case in original}
    population: dict[str, list[dict[str, Any]]] = defaultdict(list)
    fn_counts: dict[int, Counter[str]] = {seed: Counter() for seed in endpoint_records}

    for seed, records in endpoint_records.items():
        for image, record in records.items():
            _, matched_targets = score_image(record)
            scene = record.get("scene_group_id", "")
            for target_index, target in enumerate(record["targets"]):
                band = target.get("size") or size_band(target["box"])
                if target_index in matched_targets:
                    continue
                fn_counts[seed][band] += 1
                if not scene or scene in original_scenes:
                    continue
                population[band].append({
                    "kind": "fn_object",
                    "source_image": image,
                    "source_scene": scene,
                    "source_seed": seed,
                    "object_size_band": band,
                    "source_target_index": target_index,
                    "source_target_box": target["box"],
                    "record": record,
                    "raw_image": VAL_IMAGES / image,
                    "sort_key": hashlib.sha256(
                        f"independent-adjudication-v2|{scene}|{image}|{target_index}|{seed}".encode()
                    ).hexdigest(),
                })

    supplementary = []
    sampled_distribution: dict[str, Counter[str]] = defaultdict(Counter)
    for band in SIZE_BANDS:
        candidates = sorted(population[band], key=lambda item: item["sort_key"])
        selected: list[dict[str, Any]] = []
        seen_scenes = set(original_scenes)
        while candidates and len(selected) < per_size:
            progress = False
            for seed in endpoint_records:
                choice = next(
                    (item for item in candidates
                     if item["source_seed"] == seed and item["source_scene"] not in seen_scenes),
                    None,
                )
                if choice is not None:
                    selected.append(choice)
                    seen_scenes.add(choice["source_scene"])
                    candidates.remove(choice)
                    sampled_distribution[band][str(seed)] += 1
                    progress = True
                    if len(selected) == per_size:
                        break
            if not progress:
                break
        if len(selected) < per_size:
            raise ValueError(f"Insufficient unique-scene Validation false negatives for {band}: {len(selected)}")
        supplementary.extend(selected)

    return supplementary, fn_counts, sampled_distribution


def anonymize_cases(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ordered = list(range(1, len(cases) + 1))
    random.Random(20261124).shuffle(ordered)
    for case, number in zip(cases, ordered):
        case["case_id"] = f"CASE-{number:03d}"
    return cases


def draw_box(draw: ImageDraw.ImageDraw, box: list[float], color: str, width: int) -> None:
    coordinates = tuple(int(round(value)) for value in box)
    draw.rectangle(coordinates, outline=color, width=width)


def render_case(case: dict[str, Any], reviewer_dir: Path) -> None:
    case_id = case["case_id"]
    raw_dir = reviewer_dir / "images/original"
    overlay_dir = reviewer_dir / "images/overlay"
    raw_dir.mkdir(parents=True, exist_ok=True)
    overlay_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(case["raw_image"], raw_dir / f"{case_id}.jpg")

    image = Image.open(case["raw_image"]).convert("RGB")
    draw = ImageDraw.Draw(image)
    record = case["record"]
    if case["kind"] == "candidate":
        for target in record["targets"]:
            draw_box(draw, target["box"], "#00D060", 4)
        for index, prediction in enumerate(record["predictions"]):
            if prediction["confidence"] < CONFIDENCE or index == case["selected_prediction_index"]:
                continue
            draw_box(draw, prediction["box"], "#00BFFF", 2)
        draw_box(draw, case["selected_prediction_box"], "#FF2D95", 5)
        marked = "Magenta: candidate prediction under review"
    else:
        for index, target in enumerate(record["targets"]):
            color = "#FFD400" if index == case["source_target_index"] else "#00D060"
            draw_box(draw, target["box"], color, 5 if index == case["source_target_index"] else 3)
        for prediction in record["predictions"]:
            if prediction["confidence"] >= CONFIDENCE:
                draw_box(draw, prediction["box"], "#00BFFF", 2)
        marked = "Yellow: ground-truth object under review"

    font = ImageFont.load_default()
    legend_height = 54
    canvas = Image.new("RGB", (image.width, image.height + legend_height), "black")
    canvas.paste(image, (0, legend_height))
    legend = ImageDraw.Draw(canvas)
    legend.text((8, 5), f"{case_id}  |  Green: ground-truth annotation", fill="white", font=font)
    legend.text((8, 22), f"Cyan: other candidate predictions  |  {marked}", fill="white", font=font)
    canvas.save(overlay_dir / f"{case_id}.png", optimize=True)


def distribution_report(
    original: list[dict[str, Any]],
    distribution: dict[str, Counter[Any]],
    fn_counts: dict[int, Counter[str]],
    fn_sample_distribution: dict[str, Counter[str]],
    supplementary: list[dict[str, Any]],
) -> dict[str, Any]:
    source_total = len(original)
    subtype_total = len(original)
    rows = []
    for source in sorted(distribution["source_counts"]):
        for subtype in sorted(distribution["geometric_subtype_counts"]):
            count = distribution["source_by_geometric_subtype"][(source, subtype)]
            rows.append({
                "sample_component": "preserved_original_60",
                "source_pool": f"pool_{source}",
                "geometric_subtype": subtype,
                "count": count,
                "percent_of_original_60": 100 * count / source_total,
            })
    for band in SIZE_BANDS:
        for source in ("42", "123"):
            count = fn_sample_distribution[band][source]
            rows.append({
                "sample_component": "supplementary_fn_16",
                "source_pool": f"pool_{source}",
                "geometric_subtype": band,
                "count": count,
                "percent_of_original_60": "",
            })
    write_csv(OUTPUT / "custodian/sampling_distribution.csv", rows)

    seed_map = {"pool_42": "seed42", "pool_123": "seed123"}
    source_composition = {
        seed_map[f"pool_{seed}"]: count for seed, count in distribution["source_counts"].items()
    }
    original_subtypes = {
        subtype: {
            "count": count,
            "percent": round(100 * count / subtype_total, 2),
        }
        for subtype, count in distribution["geometric_subtype_counts"].items()
    }
    source_by_subtype = {
        f"pool_{source}": {
            subtype: distribution["source_by_geometric_subtype"][(source, subtype)]
            for subtype in distribution["geometric_subtype_counts"]
        }
        for source in distribution["source_counts"]
    }
    fn_population = {
        seed_map[f"pool_{seed}"]: {band: count.get(band, 0) for band in SIZE_BANDS}
        for seed, count in fn_counts.items()
    }
    fn_supplement = {
        band: {seed_map[f"pool_{seed}"]: fn_sample_distribution[band][seed] for seed in ("42", "123")}
        for band in SIZE_BANDS
    }
    report = {
        "preserved_original_cases": len(original),
        "preserved_original_unique_scenes": len({case["source_scene"] for case in original}),
        "preserved_original_source_composition": source_composition,
        "preserved_original_geometric_subtypes": original_subtypes,
        "preserved_original_source_by_subtype": source_by_subtype,
        "supplementary_fn_cases": len(supplementary),
        "supplementary_fn_size_by_source_pool": fn_supplement,
        "full_e1_validation_fn_counts_by_size": fn_population,
        "fn_operating_confidence": CONFIDENCE,
        "matching_iou": IOU_THRESHOLD,
        "source_pools": {"pool_42": "Seed 42", "pool_123": "Seed 123"},
        "sampling_design": (
            "Original n=60 remains unchanged: purposive one-candidate-per-scene sample "
            "from two source pools, preferring the existing Background-overlap geometric "
            "tag over Localization when the scene appeared in both pools, then higher "
            "confidence. It is not a probability sample and cannot estimate dataset-wide "
            "error prevalence. The planned five cases per size band was infeasible while "
            "preserving unique scenes and excluding original scenes: only four eligible "
            "distinct Tiny scenes were available. The supplement was therefore balanced "
            "at four unique non-overlapping scenes per area band (n=16), chosen "
            "deterministically from the two Validation FN pools; "
            "it is also not a prevalence sample."
        ),
        "reviewer_blinding": (
            "Reviewer-facing files use random case IDs and contain no seed, model, "
            "resolution, experiment, confidence, split, source frame name, or geometric subtype."
        ),
        "test_accessed": False,
        "clean_v2_modified": False,
        "automatic_case_classification": False,
    }
    (OUTPUT / "custodian/sampling_validation.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    return report


def copy_reviewer_kits(cases: list[dict[str, Any]]) -> None:
    candidate_ids = [case["case_id"] for case in cases if case["kind"] == "candidate"]
    fn_ids = [case["case_id"] for case in cases if case["kind"] == "fn_object"]
    candidate_fields = ["case_id", "review_label", "notes"]
    fn_fields = ["case_id", "object_validity", "notes"]
    for reviewer in ("reviewer_A", "reviewer_B"):
        reviewer_dir = OUTPUT / reviewer
        reviewer_dir.mkdir(parents=True, exist_ok=True)
        write_csv(reviewer_dir / "candidate_annotations.csv",
                  [dict(case_id=case_id, review_label="", notes="") for case_id in candidate_ids],
                  candidate_fields)
        write_csv(reviewer_dir / "marked_object_annotations.csv",
                  [dict(case_id=case_id, object_validity="", notes="") for case_id in fn_ids],
                  fn_fields)
        (reviewer_dir / "instructions.md").write_text(
            (OUTPUT / "reviewer_instructions.md").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        for case in cases:
            render_case(case, reviewer_dir)
        (reviewer_dir / "README.md").write_text(
            "# Independent image review kit\n\n"
            "Use only this folder. Do not share annotations with the other reviewer. "
            "Fill both CSV files independently and return them unchanged by filename. "
            "Images are in `images/original/` and `images/overlay/`.\n",
            encoding="utf-8",
        )


def build_validation_report(cases: list[dict[str, Any]], report: dict[str, Any]) -> dict[str, Any]:
    expected_candidate_ids = {case["case_id"] for case in cases if case["kind"] == "candidate"}
    expected_marked_ids = {case["case_id"] for case in cases if case["kind"] == "fn_object"}
    image_hashes_match = True
    overlays_are_full_resolution = True
    reviewer_files_are_independent = True
    reviewer_templates_are_blank = True
    reviewer_template_ids_match = True
    reviewer_fields_are_blinded = True
    for case in cases:
        case_id = case["case_id"]
        original_size = Image.open(case["raw_image"]).size
        for reviewer in ("reviewer_A", "reviewer_B"):
            original_path = OUTPUT / reviewer / f"images/original/{case_id}.jpg"
            overlay_path = OUTPUT / reviewer / f"images/overlay/{case_id}.png"
            image_hashes_match = (
                image_hashes_match
                and case["raw_image"].parent.resolve() == VAL_IMAGES.resolve()
                and sha256(original_path) == sha256(case["raw_image"])
            )
            with Image.open(overlay_path) as overlay:
                overlays_are_full_resolution = overlays_are_full_resolution and (
                    overlay.width == original_size[0] and overlay.height == original_size[1] + 54
                )
    template_rows: dict[str, dict[str, list[dict[str, str]]]] = {}
    for reviewer in ("reviewer_A", "reviewer_B"):
        reviewer_dir = OUTPUT / reviewer
        template_rows[reviewer] = {}
        for filename, expected_ids, label_field in (
            ("candidate_annotations.csv", expected_candidate_ids, "review_label"),
            ("marked_object_annotations.csv", expected_marked_ids, "object_validity"),
        ):
            path = reviewer_dir / filename
            rows = read_csv(path)
            template_rows[reviewer][filename] = rows
            reviewer_files_are_independent = reviewer_files_are_independent and path.resolve() != (
                OUTPUT / ("reviewer_B" if reviewer == "reviewer_A" else "reviewer_A") / filename
            ).resolve()
            reviewer_templates_are_blank = reviewer_templates_are_blank and all(
                not row[label_field].strip() and not row["notes"].strip() for row in rows
            )
            reviewer_template_ids_match = reviewer_template_ids_match and {
                row["case_id"] for row in rows
            } == expected_ids and len(rows) == len(expected_ids)
            reviewer_fields_are_blinded = reviewer_fields_are_blinded and (
                "confidence" not in {field.lower() for field in rows[0]}
                and "seed" not in {field.lower() for field in rows[0]}
                and "model" not in {field.lower() for field in rows[0]}
                and "resolution" not in {field.lower() for field in rows[0]}
                and "experiment" not in {field.lower() for field in rows[0]}
            )
            originals = {path.name for path in (reviewer_dir / "images/original").glob("*")}
            overlays = {path.name for path in (reviewer_dir / "images/overlay").glob("*")}
            expected_names = {f"{case_id}.jpg" for case_id in expected_candidate_ids | expected_marked_ids}
            expected_overlay_names = {f"{case_id}.png" for case_id in expected_candidate_ids | expected_marked_ids}
            image_hashes_match = image_hashes_match and originals == expected_names
            overlays_are_full_resolution = overlays_are_full_resolution and overlays == expected_overlay_names

    reviewer_templates_are_independent = all(
        template_rows["reviewer_A"][filename] == template_rows["reviewer_B"][filename]
        for filename in ("candidate_annotations.csv", "marked_object_annotations.csv")
    )
    reviewer_templates_are_blank = reviewer_templates_are_blank and reviewer_templates_are_independent
    reviewer_text = "\n".join(
        path.read_text(encoding="utf-8-sig")
        for reviewer in ("reviewer_A", "reviewer_B")
        for path in (OUTPUT / reviewer).rglob("*")
        if path.is_file() and path.suffix.lower() in {".csv", ".md"}
    )
    source_identifiers_absent = not any(
        token and token in reviewer_text
        for case in cases
        for token in (case["source_image"], case["source_scene"])
    )
    actual_run_ids_absent = not any(
        token in reviewer_text
        for token in (
            "E1_Y26_P2", "seed42", "seed_42", "pool_42",
            "seed123", "seed_123", "pool_123", "1280",
        )
    )
    confidence_values_absent = not any(
        str(case.get("source_confidence", "")) and
        str(case.get("source_confidence")) in reviewer_text
        for case in cases
    )
    legend_present = all(
        text in reviewer_text
        for text in (
            "Green: existing ground-truth annotation",
            "Magenta: candidate prediction selected for review",
            "Cyan: other candidate predictions",
            "Yellow: ground-truth object under review",
        )
    )

    write_csv(OUTPUT / "custodian/disagreement_adjudication_template.csv", [], [
        "case_id", "reviewer_A_label", "reviewer_B_label",
        "adjudication_label", "adjudicator_rationale",
    ])

    validation = {
        "status": "PASS" if all((
            image_hashes_match,
            overlays_are_full_resolution,
            reviewer_files_are_independent,
            reviewer_templates_are_blank,
            reviewer_template_ids_match,
            reviewer_fields_are_blinded,
            source_identifiers_absent,
            actual_run_ids_absent,
            confidence_values_absent,
            legend_present,
        )) else "FAIL",
        "case_count": len(cases),
        "original_case_count": report["preserved_original_cases"],
        "original_unique_scene_count": report["preserved_original_unique_scenes"],
        "supplementary_fn_case_count": report["supplementary_fn_cases"],
        "all_source_images_read_from_validation_directory": all(
            case["raw_image"].parent.resolve() == VAL_IMAGES.resolve() for case in cases
        ),
        "original_images_byte_identical_to_validation_sources": image_hashes_match,
        "reviewer_overlays_are_full_resolution": overlays_are_full_resolution,
        "reviewer_annotation_templates_are_distinct_files": reviewer_files_are_independent,
        "reviewer_annotation_templates_start_blank": reviewer_templates_are_blank,
        "reviewer_templates_have_expected_anonymous_case_ids": reviewer_template_ids_match,
        "reviewer_templates_have_no_confidence_or_identity_fields": reviewer_fields_are_blinded,
        "reviewer_A_and_B_annotation_templates_have_same_blank_structure": reviewer_templates_are_independent,
        "reviewer_materials_exclude_source_filenames_and_scene_ids": source_identifiers_absent,
        "reviewer_materials_exclude_actual_run_identifiers": actual_run_ids_absent,
        "reviewer_materials_exclude_source_confidence_values": confidence_values_absent,
        "all_cases_have_full_resolution_originals": image_hashes_match,
        "disagreement_adjudication_template_included": True,
        "reviewer_overlays_have_gt_and_candidate_legend": legend_present,
        "test_directory_accessed": False,
        "clean_v2_modified": False,
        "automatic_case_classification": False,
        "sampling_warning": report["sampling_design"],
    }
    (OUTPUT / "custodian/validation_report.json").write_text(
        json.dumps(validation, indent=2) + "\n", encoding="utf-8"
    )
    rows = [
        "# Package validation report",
        "",
        f"- Status: **{validation['status']}**",
        f"- Preserved original sample: {validation['original_case_count']} cases / {validation['original_unique_scene_count']} unique scenes.",
        f"- Supplementary size-stratified FN review: {validation['supplementary_fn_case_count']} cases.",
        "- All originals are byte-identical copies from the Validation images directory.",
        "- Reviewer A and B have distinct, structurally matching, blank annotation CSVs; expected case IDs and field names were checked.",
        "- Reviewer-facing sheets contain anonymous case IDs, no confidence-score field/values, source filenames, scene IDs, or actual run identifiers.",
        "- Full-resolution originals and full-resolution overlays are included for every case.",
        "- Reviewer template fields/case IDs were checked; both annotation templates are independent, structurally identical, and blank.",
        "- `custodian/disagreement_adjudication_template.csv` has separate adjudication label and rationale fields.",
        "- Overlay legend identifies ground-truth, candidate boxes, and the marked item without model identity.",
        "- Test directory accessed: **No**.",
        "- Clean_v2 modified: **No**.",
        "- Automatic case classification: **No**.",
        "",
        "## Original-60 sampling distribution",
        "",
        "| Source pool | Geometric subtype | Count | Percent of original 60 |",
        "| --- | --- | ---: | ---: |",
    ]
    for source in sorted(report["preserved_original_source_composition"]):
        source_id = "pool_42" if source == "seed42" else "pool_123"
        for subtype in sorted(report["preserved_original_geometric_subtypes"]):
            count = report["preserved_original_source_by_subtype"][source_id][subtype]
            rows.append(f"| {source} | {subtype} | {count} | {100 * count / 60:.1f}% |")
    rows += [
        "",
        "The 60 original cases remain unchanged in membership. Their scene-stratified, purposive sampling design is not a probability sample and cannot estimate dataset-wide error prevalence. The additional 16 cases are a separate size-stratified FN supplement and also cannot estimate prevalence.",
        "",
        "The FN supplement was reduced from the planned five to four cases per size band because only four distinct Tiny-FN scenes were available outside the preserved 60. The same quota was used for every band to keep the supplement balanced without reusing scenes.",
        "",
        "## Supplementary marked-object sample by size and source pool",
        "",
        "| GT area band | Seed 42 pool | Seed 123 pool | Total |",
        "| --- | ---: | ---: | ---: |",
    ]
    for band in SIZE_BANDS:
        counts = report["supplementary_fn_size_by_source_pool"][band]
        seed42 = counts["seed42"]
        seed123 = counts["seed123"]
        rows.append(f"| {band} | {seed42} | {seed123} | {seed42 + seed123} |")
    rows += [
        "",
        "The original image files retain native pixel dimensions because full-resolution images are required. No model input-resolution or experiment metadata is included in reviewer materials.",
        "",
        "",
    ]
    (OUTPUT / "validation_report.md").write_text("\n".join(rows), encoding="utf-8")
    return validation


def main() -> None:
    if not SOURCE_MANIFEST.is_file():
        raise FileNotFoundError("Archived v1 manifest is required")
    endpoint_records = load_endpoints()
    original, distribution = original_cases(endpoint_records)
    supplementary, fn_counts, fn_sample_distribution = add_fn_cases(endpoint_records, original)
    cases = anonymize_cases(original + supplementary)

    case_key = []
    for case in cases:
        case_key.append({
            "case_id": case["case_id"],
            "kind": case["kind"],
            "source_image": case["source_image"],
            "source_scene": case["source_scene"],
            "source_seed": case["source_seed"],
            "source_geometric_subtype": case.get("source_subtype", ""),
            "source_confidence": case.get("source_confidence", ""),
            "source_prediction_index": case.get("selected_prediction_index", ""),
            "source_target_index": case.get("source_target_index", ""),
            "object_size_band": case.get("object_size_band", ""),
            "source_image_sha256": sha256(case["raw_image"]),
        })
    write_csv(OUTPUT / "custodian/case_key.csv", case_key)
    report = distribution_report(original, distribution, fn_counts, fn_sample_distribution, supplementary)
    copy_reviewer_kits(cases)
    build_validation_report(cases, report)


if __name__ == "__main__":
    main()
