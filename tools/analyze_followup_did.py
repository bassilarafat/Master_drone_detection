"""Pre-specified analysis for the 2026-12-15 follow-up study (Validation only).

Usage:
  python tools/analyze_followup_did.py --part verify   # input check only: no metric is printed or written
  python tools/analyze_followup_did.py --part A        # needs all level-0 cells of A_ARMS (3 seeds each)
  python tools/analyze_followup_did.py --part B        # needs every planned cell of part B (3 seeds each)

Options: --draws (default from config: 2000), --ap5095-intervals (slow; default mAP50-95 point only).

Refuses to run on an incomplete part, on any record whose split is not "val", on a changed
lock/plan, or if any re-derived point metric disagrees with the run's stored summary.json.
Writes once to 06_results/followup_p2t_leakage_<UTC date>_part<A|B>/ (never overwrites).
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from drone_detection import followup_did as fd  # noqa: E402
from drone_detection import scene_redundancy_analysis as sra  # noqa: E402
from drone_detection.data_audit import digest  # noqa: E402
from drone_detection.paper_common import read_csv, write_csv, write_json  # noqa: E402

CONFIG = ROOT / "configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215.json"
LOCK = ROOT / "configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215_LOCK.json"
MANIFEST = ROOT / "configs/paper/followup_20261215/injection_manifest.csv"


def check_lock():
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    for name, value in lock["sha256"].items():
        if digest(ROOT / name) != value:
            raise ValueError("Sealed follow-up input changed: " + name)
    return lock


def load_runs(config, cells, frame, *, strict=True):
    runs, inputs, missing = {}, {}, []
    for arm, level in cells:
        for seed in fd.SEEDS:
            base = fd.run_dir(config, arm, level, seed, ROOT)
            try:
                predictions, summary = fd.evaluation_files(base)
            except (FileNotFoundError, ValueError) as exc:
                missing.append(dict(arm=arm, level=level, seed=seed, reason=str(exc)))
                continue
            records = sra.load_val_records(predictions)  # refuses any non-Validation record
            run = sra.build_run(f"{arm}@L{level}", seed, records, frame["index"])
            sra.verify_point_estimates(run, json.loads(summary.read_text(encoding="utf-8")))
            runs[(arm, level, seed)] = run
            inputs[f"{arm}/L{level}/seed_{seed}"] = dict(predictions=str(predictions.relative_to(ROOT)),
                                                         predictions_sha256=digest(predictions),
                                                         summary_sha256=digest(summary))
    if strict and missing:
        raise ValueError(f"Part incomplete; {len(missing)} run(s) missing: " + json.dumps(missing[:5]))
    return runs, inputs, missing


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--part", choices=["verify", "A", "B"], required=True)
    parser.add_argument("--draws", type=int, default=None)
    parser.add_argument("--ap5095-intervals", action="store_true")
    args = parser.parse_args()
    lock = check_lock()
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    manifest = read_csv(MANIFEST)
    frame = fd.image_frame(manifest)
    if len(frame["names"]) != config["validation_images"] or len(frame["group_ids"]) != 321:
        raise ValueError("Validation frame differs from the sealed plan")

    if args.part == "verify":
        cells = sorted(set(fd.cells_for(config, "A")) | set(fd.cells_for(config, "B")))
        runs, _, missing = load_runs(config, cells, frame, strict=False)
        print(json.dumps(dict(status="INPUTS_VERIFIED_NO_METRICS_REPORTED", runs_verified=len(runs),
                              runs_missing=len(missing), cells=len(cells)), indent=2))
        return

    draws = args.draws or config["bootstrap"]["draws"]
    cells = fd.cells_for(config, args.part)
    runs, inputs, _ = load_runs(config, cells, frame)
    masks = fd.masks_for(frame, manifest, config["levels"])
    names = list(fd.PRIMARY_METRICS) + list(fd.SECONDARY_METRICS) + ["mAP50_95"]
    if args.part == "A":
        needed, estimands = fd.a_needed(), fd.a_estimands(names)
    else:
        needed, estimands = fd.b_needed(config), fd.b_estimands(config, names)
    started = time.time()
    rows = fd.bootstrap_rows(runs, needed, masks, estimands, frame, draws=draws,
                             seed=config["bootstrap"]["seed"], ap="all" if args.ap5095_intervals else "50")
    for r in rows:
        r["role"] = "primary" if (r["metric"] in fd.PRIMARY_METRICS and
                                  (r["estimand"].startswith("A.5") or r["estimand"].startswith("B-primary"))) else "secondary"
    out = ROOT / "06_results" / f"followup_p2t_leakage_{datetime.now(timezone.utc):%Y%m%d}_part{args.part}"
    out.mkdir(parents=True, exist_ok=False)
    fields = ["part", "estimand", "role", "quantity", "level", "subset", "metric", "estimate",
              "ci95_low", "ci95_high", "valid_draws", "interval"]
    write_csv(out / "estimates.csv", rows, fields)
    extra = {}
    if args.part == "B":
        reversals, taus = fd.rank_reversals(rows), fd.kendall_rows(rows)
        write_csv(out / "rank_reversals.csv", reversals, list(reversals[0]) if reversals else ["pair"])
        write_csv(out / "kendall_tau.csv", taus, list(taus[0]) if taus else ["level"])
        extra = dict(rank_reversals=len([r for r in reversals if r["rank_reversal"]]))
    write_json(out / "manifest.json", dict(
        created_at_utc=datetime.now(timezone.utc).isoformat(), part=args.part, draws=draws,
        bootstrap_seed=config["bootstrap"]["seed"], bootstrap_unit="Clean_v2 Validation scene_group_id (321); paired; seeds averaged within draw",
        mAP50_95_intervals=bool(args.ap5095_intervals), seconds=round(time.time() - started, 1),
        lock_sha256=digest(LOCK), lock_sealed_at_utc=lock["sealed_at_utc"],
        analysis_sources={p: digest(ROOT / p) for p in ("src/drone_detection/followup_did.py", "tools/analyze_followup_did.py",
                                                         "src/drone_detection/scene_redundancy_analysis.py",
                                                         "src/drone_detection/paper_metrics.py")},
        injection_manifest_sha256=digest(MANIFEST), inputs=inputs, test_read=False, split="val",
        wording="Exploratory, Validation-only. Descriptive 95% percentile intervals; no significance language.",
        **extra))
    print(json.dumps(dict(status="WRITTEN", output=str(out.relative_to(ROOT)), estimates=len(rows), **extra), indent=2))


if __name__ == "__main__":
    main()
