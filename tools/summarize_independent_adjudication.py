"""Summarize independent human labels without assigning labels automatically."""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from typing import Any


LABELS = (
    "true distractor",
    "missing label",
    "localization",
    "duplicate-event",
    "ambiguous",
)
OBJECT_LABELS = ("valid UAV", "invalid annotation", "ambiguous")
SIZES = ("Tiny", "Small", "Medium", "Large")
ROOT = Path(__file__).resolve().parents[1]
ENDPOINTS = {
    seed: ROOT / f"04_experiments/controlled_yolo26_v3/E1_Y26_P2/seed_{seed}/evaluation/val/predictions.jsonl"
    for seed in (42, 123)
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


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


def validate_annotations(
    reviewer_a: list[dict[str, str]],
    reviewer_b: list[dict[str, str]],
    expected_ids: set[str],
) -> tuple[dict[str, str], dict[str, str], list[str]]:
    labels: list[dict[str, str]] = []
    for reviewer, rows in (("A", reviewer_a), ("B", reviewer_b)):
        by_id: dict[str, str] = {}
        for row in rows:
            case_id = row["case_id"]
            if case_id in by_id:
                raise ValueError(f"Duplicate candidate annotation for reviewer {reviewer}: {case_id}")
            label = row["review_label"].strip()
            if label and label not in LABELS:
                raise ValueError(f"Unsupported label from reviewer {reviewer}: {label}")
            by_id[case_id] = label
        if set(by_id) != expected_ids:
            raise ValueError(f"Reviewer {reviewer} case IDs differ from the expected set")
        labels.append(by_id)
    paired_ids = [
        case_id for case_id in sorted(expected_ids)
        if labels[0][case_id] and labels[1][case_id]
    ]
    return labels[0], labels[1], paired_ids


def category_table(labels: dict[str, str], reviewer: str) -> list[dict[str, Any]]:
    completed = [label for label in labels.values() if label]
    counts = Counter(completed)
    total = len(completed)
    return [
        {
            "reviewer": reviewer,
            "label": label,
            "count": counts[label],
            "percent_of_labeled_cases": (100 * counts[label] / total) if total else "",
            "labeled_denominator": total,
        }
        for label in LABELS
    ]


def agreement_statistics(
    labels_a: dict[str, str],
    labels_b: dict[str, str],
    paired_ids: list[str],
) -> tuple[float | None, float | None, list[dict[str, Any]], list[dict[str, str]]]:
    confusion = Counter((labels_a[case_id], labels_b[case_id]) for case_id in paired_ids)
    n = len(paired_ids)
    observed = sum(confusion[(label, label)] for label in LABELS) / n if n else None
    if not n:
        kappa = None
    else:
        marginal_a = Counter(labels_a[case_id] for case_id in paired_ids)
        marginal_b = Counter(labels_b[case_id] for case_id in paired_ids)
        expected = sum(marginal_a[label] * marginal_b[label] for label in LABELS) / (n * n)
        kappa = (observed - expected) / (1 - expected) if expected != 1 else None

    confusion_rows = [
        {"reviewer_A": a, "reviewer_B": b, "count": confusion[(a, b)]}
        for a in LABELS for b in LABELS
    ]
    disagreements = [
        {
            "case_id": case_id,
            "reviewer_A_label": labels_a[case_id],
            "reviewer_B_label": labels_b[case_id],
            "adjudication_label": "",
            "adjudicator_rationale": "",
        }
        for case_id in paired_ids if labels_a[case_id] != labels_b[case_id]
    ]
    return observed, kappa, confusion_rows, disagreements


def official_fn_distribution() -> list[dict[str, Any]]:
    rows = []
    for seed, path in ENDPOINTS.items():
        if not path.is_file():
            raise FileNotFoundError(f"Missing Validation-only prediction export: {path}")
        records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        if len(records) != 1827 or any(record.get("split") != "val" for record in records):
            raise ValueError(f"Unexpected endpoint scope: {path}")
        counts = Counter()
        total_fn = 0
        for record in records:
            predictions = [
                (index, prediction)
                for index, prediction in enumerate(record["predictions"])
                if prediction["confidence"] >= 0.25
            ]
            used_targets = set()
            for _, prediction in sorted(predictions, key=lambda pair: (-pair[1]["confidence"], pair[0])):
                overlaps = [
                    (box_iou(prediction["box"], target["box"]), target_index)
                    for target_index, target in enumerate(record["targets"])
                    if target_index not in used_targets and prediction["class"] == target["class"]
                ]
                overlap, target_index = max(overlaps, key=lambda item: (item[0], -item[1]), default=(0.0, -1))
                if target_index >= 0 and overlap >= 0.5:
                    used_targets.add(target_index)
            for target_index, target in enumerate(record["targets"]):
                if target_index not in used_targets:
                    counts[target.get("size") or size_band(target["box"])] += 1
                    total_fn += 1
        for size in SIZES:
            count = counts[size]
            rows.append({
                "source_pool": f"pool_{seed}",
                "object_size_band": size,
                "FN_count": count,
                "percent_of_FN_for_source_pool": 100 * count / total_fn if total_fn else 0,
                "FN_total_for_source_pool": total_fn,
                "confidence_threshold": 0.25,
                "matching_iou": 0.5,
                "split": "val",
            })
    return rows


def summarize_fn_review(
    reviewer_a: list[dict[str, str]],
    reviewer_b: list[dict[str, str]],
    fn_key: dict[str, dict[str, str]],
) -> list[dict[str, Any]]:
    labels_by_reviewer = {}
    for reviewer, rows in (("A", reviewer_a), ("B", reviewer_b)):
        by_id: dict[str, str] = {}
        for row in rows:
            case_id = row["case_id"]
            if case_id in by_id:
                raise ValueError(f"Duplicate FN object review from reviewer {reviewer}: {case_id}")
            label = row["object_validity"].strip()
            if label and label not in OBJECT_LABELS:
                raise ValueError(f"Unsupported FN object label from reviewer {reviewer}: {label}")
            by_id[case_id] = label
        if set(by_id) != set(fn_key):
            raise ValueError(f"Reviewer {reviewer} FN object IDs differ from the expected set")
        labels_by_reviewer[reviewer] = by_id

    rows_out = []
    for reviewer, labels in labels_by_reviewer.items():
        counts = Counter()
        totals = Counter()
        for case_id, label in labels.items():
            if not label:
                continue
            band = fn_key[case_id]["object_size_band"]
            counts[(band, label)] += 1
            totals[band] += 1
        for band in SIZES:
            for label in OBJECT_LABELS:
                count = counts[(band, label)]
                rows_out.append({
                    "reviewer": reviewer,
                    "object_size_band": band,
                    "object_validity": label,
                    "count": count,
                    "percent_of_labeled_cases_in_size_band": (
                        100 * count / totals[band] if totals[band] else ""
                    ),
                    "labeled_denominator_in_size_band": totals[band],
                })
    return rows_out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True)
    args = parser.parse_args()
    package = args.package.resolve()
    reviewer_a_dir = package / "reviewer_A"
    reviewer_b_dir = package / "reviewer_B"
    candidate_a = read_csv(reviewer_a_dir / "candidate_annotations.csv")
    candidate_b = read_csv(reviewer_b_dir / "candidate_annotations.csv")
    fn_a = read_csv(reviewer_a_dir / "marked_object_annotations.csv")
    fn_b = read_csv(reviewer_b_dir / "marked_object_annotations.csv")
    key_rows = read_csv(package / "custodian/case_key.csv")
    candidate_ids = {row["case_id"] for row in key_rows if row["kind"] == "candidate"}
    fn_key_rows = [row for row in key_rows if row["kind"] == "fn_object"]
    fn_key = {row["case_id"]: row for row in fn_key_rows}
    if len(candidate_ids) != 60 or len(fn_key) != 16:
        raise ValueError("Expected 60 original candidate cases and 16 supplementary FN cases")

    labels_a, labels_b, paired_ids = validate_annotations(candidate_a, candidate_b, candidate_ids)
    category_rows = category_table(labels_a, "A") + category_table(labels_b, "B")
    agreement, kappa, matrix, disagreements = agreement_statistics(labels_a, labels_b, paired_ids)
    fn_distribution = official_fn_distribution()
    fn_review_rows = summarize_fn_review(fn_a, fn_b, fn_key)

    results = package / "summary_results"
    results.mkdir(parents=True, exist_ok=True)
    write_csv(results / "candidate_category_counts.csv", category_rows, [
        "reviewer", "label", "count", "percent_of_labeled_cases", "labeled_denominator"
    ])
    write_csv(results / "confusion_matrix.csv", matrix, ["reviewer_A", "reviewer_B", "count"])
    write_csv(results / "disagreement_adjudication.csv", disagreements, [
        "case_id", "reviewer_A_label", "reviewer_B_label",
        "adjudication_label", "adjudicator_rationale"
    ])
    write_csv(results / "official_validation_fn_by_size.csv", fn_distribution, [
        "source_pool", "object_size_band", "FN_count", "percent_of_FN_for_source_pool",
        "FN_total_for_source_pool", "confidence_threshold", "matching_iou", "split"
    ])
    write_csv(results / "supplementary_fn_review_by_size.csv", fn_review_rows, [
        "reviewer", "object_size_band", "object_validity", "count",
        "percent_of_labeled_cases_in_size_band", "labeled_denominator_in_size_band"
    ])

    summary = {
        "candidate_case_count": len(candidate_ids),
        "reviewer_A_labeled_count": sum(bool(value) for value in labels_a.values()),
        "reviewer_B_labeled_count": sum(bool(value) for value in labels_b.values()),
        "paired_labeled_count": len(paired_ids),
        "raw_inter_rater_agreement": agreement,
        "cohen_kappa": kappa,
        "disagreement_count": len(disagreements),
        "supplementary_fn_cases": len(fn_key),
        "test_accessed": False,
        "labels_automatically_assigned": False,
        "limitations": [
            "The original 60 are a purposive scene-stratified sample, not a probability sample.",
            "The supplementary 16 FN object cases are selected by size and are not a prevalence sample.",
            "Official FN counts are from Validation predictions only at confidence 0.25 and matching IoU 0.5.",
        ],
    }
    (results / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
