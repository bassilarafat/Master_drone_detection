"""Replay completed resolution endpoints and report all three paired contrasts."""
import argparse
import csv
from datetime import datetime, timezone
import gc
import importlib.util
import json
import math
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from drone_detection.paper_common import bootstrap
bootstrap()
from drone_detection.paper_metrics import evaluate_records
from drone_detection.yolo26_recovery import checkpoint, digest


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_csv(path, rows):
    with Path(path).open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def values(summary):
    result = {key: summary[key] for key in ("precision", "recall", "F1", "mAP50", "mAP50_95", "TP", "FP", "FN", "FP_per_image")}
    result.update({size+"_recall": summary["recall_by_size"][size]["recall"] for size in ("Tiny", "Small", "Medium", "Large")})
    return result


def stats(pairs):
    return [dict(contrast=contrast, metric=metric, n=3,
                 difference_mean=statistics.mean(deltas), difference_sample_sd=statistics.stdev(deltas),
                 reporting_unit="counts" if metric in ("TP", "FP", "FN") else "FP/image" if metric == "FP_per_image" else "fraction; multiply by100 for percentage points")
            for contrast, metrics in pairs.items() for metric, deltas in metrics.items()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / "04_experiments/controlled_yolo26_resolution_v1") or output.exists():
        raise ValueError("Require a fresh results directory inside this resolution study")
    spec = importlib.util.spec_from_file_location("resolution_queue", ROOT / "tools/queue_resolution_training.py")
    queue = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(queue)
    runner = queue.resolution_module()
    rows, differences, pairs, hashes = [], [], {}, {}
    for seed in (17, 42, 123):
        _, controls, identity = runner.load(seed)
        base = ROOT / controls["output_root"] / f"seed_{seed}"
        if queue.worker_busy(base):
            raise ValueError("An endpoint worker is still active")
        summary = queue.endpoint(base, identity)
        cp = checkpoint(base / "run/weights/last.pt", identity)
        if cp["epoch"] != 99:
            raise ValueError("Fixed epoch100 checkpoint absent")
        steps = cp["controlled_optimizer_steps"]
        del cp
        gc.collect()
        raw = base / "evaluation/val/predictions.jsonl"
        records = [json.loads(line) for line in raw.read_text(encoding="utf-8").splitlines()]
        scored = evaluate_records(records)
        # evaluate_records returns a summary plus detailed ledgers.
        replay = scored[0] if isinstance(scored, tuple) else scored
        if isinstance(replay, dict) and "summary" in replay:
            replay = replay["summary"]
        for metric, value in values(summary).items():
            other = values(replay)[metric]
            if not math.isclose(value, other, rel_tol=0, abs_tol=1e-12):
                raise ValueError(f"Saved endpoint/replay mismatch: seed{seed} {metric}")
        evaluation = read_json(base / "evaluation/val/evaluation.json")
        if evaluation["settings"] != controls["evaluation"]:
            raise ValueError("Endpoint evaluator settings differ from frozen configuration")
        original_records = None
        for arm, folder in (("E0_960", "E0_Y26"), ("E1_P2_960", "E1_Y26_P2")):
            reference = ROOT / f"04_experiments/controlled_yolo26_v3/{folder}/seed_{seed}/evaluation/val"
            expected = read_json(reference / "summary.json")
            prior = [json.loads(line) for line in (reference / "predictions.jsonl").read_text(encoding="utf-8").splitlines()]
            def gt_index(population):
                return {r["image"]: {k: r[k] for k in ("targets", "width", "height", "image_sha256", "label_sha256", "scene_group_id")} for r in population}
            if gt_index(records) != gt_index(prior):
                raise ValueError("Reference/new endpoint targets or source identities differ")
            contrast = "E0_1280_minus_"+arm
            pairs.setdefault(contrast, {})
            for metric, value in values(summary).items():
                delta = value-values(expected)[metric]
                pairs[contrast].setdefault(metric, []).append(delta)
                differences.append(dict(contrast=contrast, seed=seed, metric=metric, difference=delta))
            for path in (reference / "summary.json", reference / "predictions.jsonl"):
                hashes[path.relative_to(ROOT).as_posix()] = digest(path)
        for path in (raw, base / "run/weights/last.pt", base / "evaluation/val/summary.json", base / "evaluation/val/evaluation.json", base / "state.json"):
            hashes[path.relative_to(ROOT).as_posix()] = digest(path)
        events = [read_json(p) for p in (base / "events").glob("*.json")]
        rows.append(dict(seed=seed, arm="E0_1280", epoch=100, optimizer_steps=steps,
                         resumes=sum(e["event"] == "resume" for e in events),
                         checkpoint_sha256=summary["checkpoint_sha256"], **values(summary)))
    aggregate = stats(pairs)
    output.mkdir(parents=True, exist_ok=False)
    write_csv(output / "per_seed.csv", rows)
    write_csv(output / "paired_differences.csv", differences)
    write_csv(output / "paired_statistics.csv", aggregate)
    verification = dict(status="VERIFIED_THREE_SEED_RESOLUTION_ENDPOINTS", verified_at_utc=datetime.now(timezone.utc).isoformat(),
                        evidence_level="OFFICIAL CONTROLLED", seeds=[17,42,123], images_per_endpoint=1827, GT_per_endpoint=1867,
                        all_predictions_replayed=True, same_reference_targets_and_bytes=True, fixed_epoch100=True,
                        test_inference=False, inference_latency_measured=False,
                        limitations=["Development Validation population; external confirmation remains open", "Actual optimizer updates and resume histories are reported; exact parity is not presumed", "Three-seed sample SD describes training variability; no significance claim"], source_sha256=hashes)
    (output / "verification.json").write_text(json.dumps(verification, indent=2)+"\n", encoding="utf-8")
    report = ["# Verified E0@1280 three-seed results", "", "All seeds use epoch100 last.pt and the frozen unified Validation evaluator. No Test inference or latency measurement.", "", "| Seed | AP50 | AP50-95 | Tiny recall | FP | FN | Actual optimizer updates | Resumes |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for row in rows:
        report.append(f"| {row['seed']} | {row['mAP50']*100:.4f}% | {row['mAP50_95']*100:.4f}% | {row['Tiny_recall']*100:.4f}% | {row['FP']} | {row['FN']} | {row['optimizer_steps']} | {row['resumes']} |")
    report += ["", "## Paired changes, mean and sample SD across all three seeds", "", "| Contrast | Metric | Mean difference | Sample SD | Unit |", "| --- | --- | --- | --- | --- |"]
    for item in aggregate:
        if item["metric"] not in ("mAP50", "mAP50_95", "Tiny_recall", "FP", "FN"):
            continue
        count = item["metric"] in ("FP", "FN")
        scale = 1 if count else 100
        report.append(f"| {item['contrast']} | {item['metric']} | {item['difference_mean']*scale:+.4f} | {item['difference_sample_sd']*scale:.4f} | {'counts' if count else 'percentage points'} |")
    report += ["", "Actual optimizer updates and resumes may differ. No significance, external-generalization or operational false-alarm-rate claim is made. Full-precision CSVs retain metric fractions.", ""]
    (output / "results.md").write_text("\n".join(report), encoding="utf-8")
    print(json.dumps(dict(status=verification["status"], output=str(output)), indent=2))


if __name__ == "__main__":
    main()
