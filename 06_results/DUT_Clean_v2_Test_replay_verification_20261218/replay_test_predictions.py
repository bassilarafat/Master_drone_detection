"""Numeric reproducibility check of the locked Clean_v2 Test evaluation (2026-11-28) by replay.

No model is loaded, no inference is run and no Test image or dataset label file is opened.
The script reads the nine saved, hash-recorded predictions.jsonl files (which embed the
ground-truth boxes written at evaluation time), re-scores them with the pinned evaluator
drone_detection.paper_metrics.evaluate_records at the declared settings, and compares every
numeric field with the saved summary.json, with test_per_seed.csv and with the mean +/- SD
table of test_validation_report.md.

Inputs are verified against execution_state.json before use; the evaluator is verified
against test_manifest.json. Nothing in 06_results/DUT_Clean_v2_Test_20261128 is written.

Run from the repository root:  python 06_results/DUT_Clean_v2_Test_replay_verification_20261218/replay_test_predictions.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from drone_detection.paper_metrics import evaluate_records  # noqa: E402

SOURCE = ROOT / "06_results/DUT_Clean_v2_Test_20261128"
OUT = Path(__file__).resolve().parent
EVALUATOR = ROOT / "src/drone_detection/paper_metrics.py"
ARMS = ("E0_960", "E1_P2_960", "E0_1280")
SEEDS = (17, 42, 123)
TOL = 1e-9


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def numeric_leaves(obj, prefix=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from numeric_leaves(v, f"{prefix}.{k}" if prefix else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from numeric_leaves(v, f"{prefix}[{i}]")
    elif isinstance(obj, (int, float)) and not isinstance(obj, bool):
        yield prefix, obj


def main() -> int:
    state = json.loads((SOURCE / "execution_state.json").read_text(encoding="utf-8"))
    recorded = state["artifacts_sha256"]
    manifest_text = (SOURCE / "test_manifest.json").read_text(encoding="utf-8")
    evaluator_sha = sha(EVALUATOR)
    if evaluator_sha not in manifest_text:
        raise SystemExit(f"Evaluator hash {evaluator_sha} is not the one pinned in test_manifest.json")

    inputs, rows, per_run = {}, [], {}
    for arm in ARMS:
        for seed in SEEDS:
            folder = f"test_predictions/{arm}_seed_{seed}"
            for name in ("predictions.jsonl", "summary.json"):
                rel = f"{folder}/{name}"
                actual = sha(SOURCE / rel)
                if actual != recorded[rel]:
                    raise SystemExit(f"Hash mismatch for {rel}")
                inputs[rel] = actual
            records = [json.loads(line) for line in
                       (SOURCE / folder / "predictions.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
            if {r.get("split") for r in records} != {"test"}:
                raise SystemExit(f"{folder}: non-Test records present")
            replay = evaluate_records(records, confidence=0.25, matching_iou=0.5)[0]
            saved = json.loads((SOURCE / folder / "summary.json").read_text(encoding="utf-8"))
            saved = saved.get("summary", saved)
            replay_leaves = dict(numeric_leaves(replay))
            n = worst = 0
            for key, value in numeric_leaves(saved):
                if key not in replay_leaves:
                    continue  # identity fields such as seed are not evaluator outputs
                diff = abs(replay_leaves[key] - value)
                worst = max(worst, diff)
                n += 1
                if diff > TOL:
                    rows.append(dict(arm=arm, seed=seed, field=key, saved=value, replay=replay_leaves[key], abs_diff=diff))
            per_run[(arm, seed)] = replay
            print(f"{arm} seed {seed}: {len(records)} images, {n} numeric fields compared, max |diff| = {worst:.3g}")
            rows.append(dict(arm=arm, seed=seed, field="__checked__", saved=n, replay=n, abs_diff=worst))

    # test_per_seed.csv and the report table
    per_seed = {(r["arm"], int(r["seed"])): r for r in csv.DictReader((SOURCE / "test_per_seed.csv").open(encoding="utf-8"))}
    col = {"precision_pct": ("precision", 100), "recall_pct": ("recall", 100), "mAP50_pct": ("mAP50", 100),
           "mAP50_95_pct": ("mAP50_95", 100), "FP": ("FP", 1), "FN": ("FN", 1), "TP": ("TP", 1)}
    size_cols = {f"{s}_recall_pct": s for s in ("Tiny", "Small", "Medium", "Large")}
    csv_bad = 0
    for (arm, seed), rep in per_run.items():
        row = per_seed[(arm, seed)]
        values = {c: rep[k] * f for c, (k, f) in col.items()}
        values.update({c: rep["recall_by_size"][s]["recall"] * 100 for c, s in size_cols.items()})
        for c, v in values.items():
            if abs(float(row[c]) - v) > 1e-6:
                csv_bad += 1
                rows.append(dict(arm=arm, seed=seed, field=f"test_per_seed.csv:{c}", saved=row[c], replay=v,
                                 abs_diff=abs(float(row[c]) - v)))
    report = (SOURCE / "test_validation_report.md").read_text(encoding="utf-8")
    order = ["precision_pct", "recall_pct", "mAP50_pct", "mAP50_95_pct", "Tiny_recall_pct", "Small_recall_pct",
             "Medium_recall_pct", "Large_recall_pct", "FP", "FN"]
    table_bad = 0
    table_lines = []
    for arm in ARMS:
        line = next(l for l in report.splitlines() if l.startswith(f"| {arm} "))
        cells = [c.strip() for c in line.split("|")[2:-1]]
        rebuilt = []
        for c, cell in zip(order, cells):
            vals = []
            for seed in SEEDS:
                rep = per_run[(arm, seed)]
                vals.append(rep["recall_by_size"][size_cols[c]]["recall"] * 100 if c in size_cols
                            else rep[col[c][0]] * col[c][1])
            m, s = statistics.mean(vals), statistics.stdev(vals)
            text = f"{m:.1f} ± {s:.1f}" if c in ("FP", "FN") else f"{m:.2f} ± {s:.2f}"
            rebuilt.append(text)
            if text != cell:
                table_bad += 1
                rows.append(dict(arm=arm, seed="mean±SD", field=f"report:{c}", saved=cell, replay=text, abs_diff=""))
        table_lines.append(f"| {arm} | " + " | ".join(rebuilt) + " |")

    mismatches = [r for r in rows if r["field"] != "__checked__"]
    checked = sum(r["saved"] for r in rows if r["field"] == "__checked__")
    max_diff = max(r["abs_diff"] for r in rows if r["field"] == "__checked__")
    with (OUT / "comparison.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["arm", "seed", "field", "saved", "replay", "abs_diff"])
        w.writeheader()
        w.writerows(rows)

    created = datetime.now(timezone.utc).isoformat()
    status = "MATCH" if not mismatches else "MISMATCH"
    md = [
        "# Clean_v2 Test: replay of the saved predictions (numeric reproducibility check)", "",
        f"Generated {created}. Status: **{status}**.", "",
        "No model was loaded, no inference was run and no Test image or label file was opened. The nine "
        "hash-verified `predictions.jsonl` files of the 2026-11-28 one-shot evaluation (ground truth embedded) "
        "were re-scored with the pinned evaluator `paper_metrics.evaluate_records` (conf 0.25, matching IoU 0.5). "
        "This is a re-scoring of saved outputs, not a new Test access with a model.", "",
        f"- Inputs: 18 files (predictions + summaries), all equal to `execution_state.json` hashes.",
        f"- Evaluator SHA-256 `{evaluator_sha}`, equal to the one pinned in `test_manifest.json`.",
        f"- summary.json: {checked} numeric fields compared across nine runs; max |difference| = {max_diff:.3g} "
        f"(tolerance {TOL}).",
        f"- test_per_seed.csv: {csv_bad} mismatches (tolerance 1e-6).",
        f"- test_validation_report.md table (mean ± sample SD, rounded as printed): {table_bad} mismatches of 30 cells.", "",
        "Rebuilt table (same columns as the report):", "",
        "| Arm | Precision % | Recall % | mAP50 % | mAP50–95 % | Tiny % | Small % | Medium % | Large % | FP | FN |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        *table_lines, "",
        "Scope: this shows the reported numbers follow exactly from the saved predictions under the pinned "
        "evaluator. It does not re-test inference determinism (that would require running the checkpoints on "
        "Test again, which the Test protocol forbids).",
    ]
    (OUT / "report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    outputs = {p: sha(OUT / p) for p in ("comparison.csv", "report.md", "replay_test_predictions.py")}
    (OUT / "manifest.json").write_text(json.dumps(dict(
        status=status, created_at_utc=created,
        classification="REPLAY_OF_SAVED_TEST_PREDICTIONS_NO_INFERENCE_NO_IMAGES",
        source=SOURCE.relative_to(ROOT).as_posix(), first_access_lock_sha256=state["lock_sha256"],
        evaluator=EVALUATOR.relative_to(ROOT).as_posix(), evaluator_sha256=evaluator_sha,
        inputs_sha256=inputs, settings=dict(operating_confidence=0.25, matching_iou=0.5, tolerance=TOL),
        fields_compared=checked, max_abs_diff=max_diff, per_seed_csv_mismatches=csv_bad,
        report_table_mismatches=table_bad, total_mismatches=len(mismatches),
        inference_performed=False, images_opened=False, label_files_opened=False, outputs_sha256=outputs,
    ), indent=2) + "\n", encoding="utf-8")
    print(f"STATUS {status}: {len(mismatches)} mismatches; fields {checked}; max diff {max_diff:.3g}")
    return 0 if status == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
