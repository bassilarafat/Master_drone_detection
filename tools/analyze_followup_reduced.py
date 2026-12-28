"""Reduced Part B of the 2026-12-15 follow-up study (Deviation 2, 2026-12-27). Validation only.

Cell E0_960 @ level 40, seeds 17/42/123, against the existing level-0 runs of E0_960.

Modes:
  preflight  Check the sealed locks, verify the three level-0 runs (COMPLETED, epoch 100, last.pt
             evaluated on Validation, Train list identical to level 0, predictions re-derived and
             matched to summary.json), report whether level-40 runs exist, and write the
             pre-training overlap report, the design support of every subset and stratum (GT
             counts only) and a bootstrap pairing self-test (level 0 used as both arms: every
             paired difference must be exactly 0 in every draw). No performance metric is
             printed or written.
  seal       Write configs/paper/FOLLOWUP_REDUCED_PARTB_20261227_LOCK.json once, after author
             review. Refuses if any level-40 run directory exists.
  analyze    After all three level-40 runs are COMPLETED and evaluated: the pre-registered
             reduced analysis. Refuses without the reduced lock or with a changed input.

Writes once (never overwrites):
  06_results/followup_reduced_partB_preflight_<UTC date>/   (preflight)
  06_results/followup_reduced_partB_<UTC date>/             (analyze)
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
from drone_detection import followup_reduced as fr  # noqa: E402
from drone_detection.paper_common import allow_split, read_csv  # noqa: E402

CONFIG = ROOT / "configs/paper/FOLLOWUP_REDUCED_PARTB_20261227.json"
LOCK = ROOT / "configs/paper/FOLLOWUP_REDUCED_PARTB_20261227_LOCK.json"
PARENT_CONFIG = ROOT / "configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215.json"
PARENT_LOCKS = (ROOT / "configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215_LOCK.json",
                ROOT / "configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215_ANALYSIS_LOCK.json")
MANIFEST = ROOT / "configs/paper/followup_20261215/injection_manifest.csv"
DATASET = ROOT / "02_datasets/DUT_Anti_UAV_Clean_v2"
REDUCED_INPUTS = [
    "configs/paper/FOLLOWUP_REDUCED_PARTB_20261227.json",
    "docs/FOLLOWUP_P2T_LEAKAGE_DEVIATION2_20261227.md",
    "docs/FOLLOWUP_P2T_LEAKAGE_REDUCED_ANALYSIS_ADDENDUM_20261227.md",
    "src/drone_detection/followup_reduced.py",
    "tools/analyze_followup_reduced.py",
    "tests/test_followup_reduced.py",
    "tools/verify_sealed_bytes.py",
    "configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215_LOCK.json",
    "configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215_ANALYSIS_LOCK.json",
]


def now():
    return datetime.now(timezone.utc)


def check_parent_locks() -> dict:
    """Every file bound by the two sealed follow-up locks must still have its sealed bytes."""
    out = {}
    for lock_path in PARENT_LOCKS:
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        bad = [n for n, v in lock["sha256"].items() if fr.sha256(ROOT / n) != v]
        if bad:
            raise ValueError(f"Sealed input changed ({lock_path.name}): {bad}")
        out[lock_path.name] = dict(sha256=fr.sha256(lock_path), files_verified=len(lock["sha256"]))
    return out


def check_reduced_lock() -> dict:
    if not LOCK.is_file():
        raise ValueError("Reduced Part B is not sealed; run --mode seal after author review")
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    bad = [n for n, v in lock["sha256"].items() if fr.sha256(ROOT / n) != v]
    if lock.get("status") != "SEALED" or bad:
        raise ValueError(f"Reduced lock invalid or inputs changed: {bad}")
    return lock


def context():
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    parent = json.loads(PARENT_CONFIG.read_text(encoding="utf-8"))
    if fr.sha256(PARENT_CONFIG) != config["parent"]["config_sha256"]:
        raise ValueError("Parent follow-up configuration differs from the reduced configuration's pin")
    if [config["cell"]["arm"], config["cell"]["level"]] not in parent["plan"]:
        raise ValueError("Reduced cell is not a sealed Part B cell")
    if (config["cell"]["arm"], config["cell"]["level"]) != (fr.ARM, fr.LEVEL) or tuple(config["seeds"]) != fr.SEEDS:
        raise ValueError("Reduced configuration differs from the module constants")
    if config["bootstrap"] != {k: parent["bootstrap"][k] for k in ("seed", "draws")}:
        raise ValueError("Bootstrap settings differ from the sealed study")
    manifest = read_csv(MANIFEST)
    frame = fd.image_frame(manifest)
    if len(frame["names"]) != parent["validation_images"] or len(frame["group_ids"]) != 321:
        raise ValueError("Validation frame differs from the sealed plan")
    return config, parent, manifest, frame


def output_dir(stem: str) -> Path:
    """Append-only: a new folder per call; a second call on the same UTC day gets _v2, _v3, ..."""
    base = ROOT / "06_results" / f"{stem}_{now():%Y%m%d}"
    out, k = base, 1
    while out.exists():
        k += 1
        out = base.with_name(f"{base.name}_v{k}")
    out.mkdir(parents=True, exist_ok=False)
    return out


def leaky_dirs(parent) -> dict:
    return {s: fd.run_dir(parent, fr.ARM, fr.LEVEL, s, ROOT) for s in fr.SEEDS}


def preflight():
    locks = check_parent_locks()
    config, parent, manifest, frame = context()
    from drone_detection.leakage_injection import level_lists
    audit, clean, sizes = [], {}, {}
    for seed in fr.SEEDS:  # level-0 compatibility (metrics are re-derived and checked, never reported)
        base = fd.run_dir(parent, fr.ARM, 0, seed, ROOT)
        check = fr.verify_run(base, 0, seed, level_lists(manifest, 0)[0], DATASET)
        predictions, summary = fd.evaluation_files(base)
        records = fd.sra.load_val_records(predictions)
        run = fd.sra.build_run(f"{fr.ARM}@L0", seed, records, frame["index"])
        fd.sra.verify_point_estimates(run, json.loads(summary.read_text(encoding="utf-8")))
        clean[seed], sizes[seed] = run, fr.size_arrays(records, frame["index"])
        check["predictions_rederived_match_summary"] = True
        check["validation_records"] = len(frame["names"])
        identity = json.loads((base / "session_identity.json").read_text(encoding="utf-8"))
        check["model_architecture_sha256"] = identity["model_architecture_sha256"]
        check["initialization_donor_sha256"] = identity["initialization_donor_sha256"]
        check["dataset_release"] = identity["dataset_release"]
        audit.append(check)
    arm = parent["arms"][fr.ARM]
    for check in audit:
        if not check["compatible"] or check["model_architecture_sha256"] != arm["model"]["sha256"]:
            raise ValueError(f"Level-0 run not compatible: {check}")
        if check["dataset_release"] != parent["dataset_release"]["release_id"]:
            raise ValueError("Level-0 run used another dataset release")
    leaky = {s: d.exists() for s, d in leaky_dirs(parent).items()}
    import numpy as np
    dataset_rows = [r for r in read_csv(DATASET / "dataset_manifest.csv") if r["new_split"] in ("train", "val")]
    # Embedding rows are selected only by the SHA-256 of Clean_v2 Train/Validation images (the
    # injection manifest has no Test row); old_split names the original DUT split, not Clean_v2's.
    test_hashes = {r["image_sha256"] for r in read_csv(DATASET / "dataset_manifest.csv") if r["new_split"] == "test"}
    wanted = {r["image_sha256"] for r in manifest}
    if wanted & test_hashes:
        raise ValueError("Injection manifest overlaps Clean_v2 Test")
    index_rows = [r for r in read_csv(DATASET / "embedding_image_index.csv") if r["sha256"] in wanted]
    vectors = np.load(DATASET / "embedding_vectors_cls.npy", mmap_mode="r")  # rows indexed by Train/Val hash only
    report, groups = fr.overlap_report(manifest, dataset_rows, embedding_index=index_rows, embeddings=vectors)
    masks, strata = fr.reduced_masks(frame, manifest), fr.scene_strata(frame, manifest)
    support = fr.support(frame, masks, sizes[fr.SEEDS[0]])
    support["strata_groups"] = {name: int((strata == k).sum()) for k, name in enumerate(fr.STRATA)}
    pairing = pairing_self_test(clean, sizes, masks, frame, strata, config)
    out = output_dir("followup_reduced_partB_preflight")
    (out / "design_support.json").write_text(json.dumps(support, indent=2) + "\n", encoding="utf-8")
    (out / "bootstrap_pairing_self_test.json").write_text(json.dumps(pairing, indent=2) + "\n", encoding="utf-8")
    (out / "overlap_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    fr.write_csv(out / "exposed_scene_groups_L40.csv", groups)
    (out / "level0_compatibility.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    files = {p.name: fr.sha256(p) for p in sorted(out.iterdir())}
    manifest_out = dict(created_at_utc=now().isoformat(), mode="preflight", performance_metrics_reported=False,
                        parent_locks=locks, reduced_config_sha256=fr.sha256(CONFIG),
                        injection_manifest_sha256=fr.sha256(MANIFEST), level0_runs_compatible=True,
                        level40_runs_existing={str(s): v for s, v in leaky.items()},
                        test_read=False, split="train/val only", outputs_sha256=files,
                        sources={p: fr.sha256(ROOT / p) for p in ("src/drone_detection/followup_reduced.py",
                                                                    "tools/analyze_followup_reduced.py")})
    (out / "manifest.json").write_text(json.dumps(manifest_out, indent=2) + "\n", encoding="utf-8")
    return dict(status="PREFLIGHT_WRITTEN_NO_PERFORMANCE_METRICS", output=str(out.relative_to(ROOT)),
                level0_compatible=[c["seed"] for c in audit], level40_runs_existing=leaky,
                multi_image_DiD_sufficient=support["multi_image_DiD_sufficient"],
                pairing_self_test=pairing["status"])


def pairing_self_test(clean, sizes, masks, frame, strata, config, draws=20):
    """Real level-0 predictions used as BOTH arms. With paired weights every change and DiD is
    exactly 0 in every draw of both bootstrap schemes; an unpaired bootstrap would not give 0.
    Only the maximum absolute paired difference is recorded, never a metric value."""
    import numpy as np
    runs = {(level, s): clean[s] for level in (0, fr.LEVEL) for s in fr.SEEDS}
    size_map = {(level, s): sizes[s] for level in (0, fr.LEVEL) for s in fr.SEEDS}
    started = time.time()
    _, rows = fr.bootstrap(runs, masks, frame, draws=draws, seed=config["bootstrap"]["seed"],
                           sizes=size_map, strata=strata)
    seconds = time.time() - started
    worst = 0.0
    for r in rows:
        if r["estimand"].startswith("cell_mean"):
            continue
        for key in ("estimate", "ci95_low", "ci95_high", "ci95_low_stratified", "ci95_high_stratified"):
            if np.isfinite(r[key]):
                worst = max(worst, abs(r[key]))
    return dict(status="PASS" if worst == 0.0 else "FAIL", draws=draws, schemes=["sealed (321 groups)", "stratified"],
                max_abs_paired_difference=worst, contrasts_checked=sum(not r["estimand"].startswith("cell_mean") for r in rows),
                seconds=round(seconds, 1), projected_seconds_for_2000_draws=round(seconds / draws * 2000),
                metric_values_recorded=False)


def seal():
    if LOCK.exists():
        raise FileExistsError("Never overwrite the reduced lock; write a new version")
    locks = check_parent_locks()
    config, parent, _, _ = context()
    existing = [str(d) for d in leaky_dirs(parent).values() if d.exists()]
    if existing:
        raise ValueError(f"Level-40 runs already exist; cannot pre-register: {existing}")
    lock = dict(status="SEALED", sealed_at_utc=now().isoformat(),
                purpose="Reduced Part B (Deviation 2): E0_960 @ L40, seeds 17/42/123; pre-registered reduced analysis",
                level40_runs_existing_at_seal=0, parent_locks=locks,
                sha256={n: fr.sha256(ROOT / n) for n in REDUCED_INPUTS}, test_locked=True)
    with LOCK.open("x", encoding="utf-8") as handle:
        json.dump(lock, handle, indent=2)
        handle.write("\n")
    return lock


def analyze():
    check_parent_locks()
    lock = check_reduced_lock()
    config, parent, manifest, frame = context()
    runs, sizes, audit = fr.load_runs(parent, manifest, frame, ROOT, DATASET)
    masks, strata = fr.reduced_masks(frame, manifest), fr.scene_strata(frame, manifest)
    support = fr.support(frame, masks, sizes[(0, fr.SEEDS[0])])
    draws = config["bootstrap"]["draws"]  # pre-registered; not a command-line option
    started = time.time()
    point, rows = fr.bootstrap(runs, masks, frame, draws=draws, seed=config["bootstrap"]["seed"],
                               sizes=sizes, strata=strata, sup=support)
    out = output_dir("followup_reduced_partB")
    fr.write_csv(out / "estimates.csv", rows)
    fr.write_csv(out / "per_seed_paired.csv", fr.per_seed_rows(point, support))
    (out / "design_support.json").write_text(json.dumps(support, indent=2) + "\n", encoding="utf-8")
    fr.write_csv(out / "per_run_metrics.csv", fr.per_run_rows(point))
    (out / "run_audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    files = {p.name: fr.sha256(p) for p in sorted(out.iterdir())}
    (out / "manifest.json").write_text(json.dumps(dict(
        created_at_utc=now().isoformat(), mode="analyze", draws=draws, bootstrap_seed=config["bootstrap"]["seed"],
        bootstrap_unit="Clean_v2 Validation scene_group_id (321); paired; seeds averaged within draw",
        bootstrap_schemes={"ci95_*": "sealed: all 321 groups resampled together",
                           "ci95_*_stratified": "within strata " + "/".join(fr.STRATA)},
        seconds=round(time.time() - started, 1), reduced_lock_sha256=fr.sha256(LOCK),
        reduced_lock_sealed_at_utc=lock["sealed_at_utc"], outputs_sha256=files, test_read=False, split="val",
        wording="Reduced, exploratory, Validation-only. Descriptive 95% percentile intervals; no significance language."),
        indent=2) + "\n", encoding="utf-8")
    return dict(status="WRITTEN", output=str(out.relative_to(ROOT)), estimates=len(rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mode", choices=["preflight", "seal", "analyze"], required=True)
    parser.add_argument("--split", default="val")
    args = parser.parse_args()
    allow_split(args.split)  # Test guard precedes every file read
    result = dict(preflight=preflight, seal=seal, analyze=analyze)[args.mode]()
    print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()
