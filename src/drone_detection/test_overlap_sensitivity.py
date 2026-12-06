"""Residual-overlap sensitivity of the Clean_v2 Test contrasts (third, analysis-only Test access).

Implements docs/DUT_CLEAN_V2_TEST_OVERLAP_SENSITIVITY_PROTOCOL.md: remove the Test scene groups
linked by the human audit's confirmed (X1) or confirmed + disputed (X2) boundary pairs, then repeat
the paired scene-group bootstrap of the redundancy protocol on the remaining images. Reuses the
guards of test_scene_bootstrap and the metrics of scene_redundancy_analysis. Single use.
"""
from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from . import scene_redundancy_analysis as sra
from . import test_scene_bootstrap as tsb
from .data_audit import digest
from .paper_common import PROJECT_ROOT, pin_release, read_csv, write_csv, write_json

PROTOCOL = PROJECT_ROOT / "docs" / "DUT_CLEAN_V2_TEST_OVERLAP_SENSITIVITY_PROTOCOL.md"
REGISTER = (PROJECT_ROOT / "06_results" / "clean_v2_human_scene_review_20261204" / "analysis" / "final"
            / "boundary_case_register_PRIVATE.csv")
OUTPUT = PROJECT_ROOT / "06_results" / "DUT_Clean_v2_Test_overlap_sensitivity_v1"
SETS = {"X1": ({"confirmed_same"}, 2, 4), "X2": ({"confirmed_same", "disputed_same"}, 15, 140)}
DRAWS, SEED = tsb.DRAWS, tsb.SEED


def exclusion_groups(register_rows: list[dict], cases: set[str]) -> set[str]:
    """Test-side scene groups of every register pair whose case is in `cases`."""
    groups = set()
    for r in register_rows:
        if r["case"] in cases:
            groups |= {r[f"grp_{s}"] for s in "ab" if r[f"split_{s}"] == "test"}
    return groups


def subset(records: list[dict], drop: set[str]) -> list[dict]:
    return [r for r in records if r["scene_group_id"] not in drop]


def analyse(records_by_run: dict, test_rows: list[dict], drop: set[str], draws: int, seed: int) -> list[dict]:
    kept = [r for r in test_rows if r["scene_group_id"] not in drop]
    index = {r["new_filename"]: i for i, r in enumerate(kept)}
    scenes = sorted({r["scene_group_id"] for r in kept})
    sid = {s: g for g, s in enumerate(scenes)}
    scene_of_image = np.array([sid[r["scene_group_id"]] for r in kept])
    runs = {key: sra.build_run(*key, subset(recs, drop), index) for key, recs in records_by_run.items()}
    rows = sra.bootstrap(runs, scene_of_image, len(scenes), {"all": np.ones(len(kept))}, draws, seed)
    for r in rows:
        r.update(subset=None, images=len(kept), scene_groups=len(scenes))
    return rows


def write_report(output: Path, rows: list[dict], ctx: dict) -> None:
    pct = lambda m: m not in ("fp_per_image", "bg_fp_per_image")
    f = lambda v, m: f"{100 * v:+.2f}" if pct(m) else f"{v:+.4f}"
    get = lambda s, q, m: next(r for r in rows if r["set"] == s and r["quantity"] == q and r["metric"] == m)
    md = ["# Clean_v2 Test: residual-overlap sensitivity (third, analysis-only Test access)", "",
          f"Generated {ctx['created']}. Protocol `{PROTOCOL.name}` (commit `{ctx['commit'][:8]}`). Removed Test scene groups: "
          f"X1 = {ctx['sizes']['X1']}, X2 = {ctx['sizes']['X2']}. 95% paired scene-group bootstrap, {ctx['draws']:,} draws, "
          f"seed {ctx['seed']}; seeds averaged within draw. Rates in pp, FP rates per image.", ""]
    for a, b in sra.CONTRASTS:
        q = f"{a} - {b}"
        md += [f"## {q}", "", "| Metric | Full Test | X1 removed | X2 removed | Robust |", "| --- | --- | --- | --- | --- |"]
        for m in tsb.REPORT_METRICS:
            cells, status = [], []
            for s in ("full", "X1", "X2"):
                r = get(s, q, m)
                excl = r["ci95_low"] > 0 or r["ci95_high"] < 0
                status.append((np.sign(r["estimate"]), excl))
                cells.append(f"{f(r['estimate'], m)} [{f(r['ci95_low'], m)}, {f(r['ci95_high'], m)}]{' *' if excl else ''}")
            md.append(f"| {m} | " + " | ".join(cells) + f" | {'yes' if len(set(status)) == 1 else 'NO'} |")
        md.append("")
    md += ["`*` interval excludes zero. Robust = same sign and same excludes-zero status in all three columns (protocol §5).",
           "The removed groups come from a sample of boundary pairs; unsampled pairs may link further Test groups.", ""]
    (output / "report.md").write_text("\n".join(md), encoding="utf-8")


def run(output: Path = OUTPUT, *, draws: int = DRAWS, seed: int = SEED) -> dict:
    output = Path(output)
    commit = tsb.protocol_commit(PROTOCOL)
    state = json.loads((tsb.FIRST_ACCESS / "execution_state.json").read_text(encoding="utf-8"))
    manifest = json.loads((tsb.FIRST_ACCESS / "test_manifest.json").read_text(encoding="utf-8"))
    if digest(tsb.EVALUATOR) != manifest["source_sha256"]["src/drone_detection/paper_metrics.py"]:
        raise ValueError("paper_metrics.py differs from the evaluator used in the first Test access")
    register = list(csv.DictReader(REGISTER.open(encoding="utf-8")))
    test_rows = sorted((r for r in read_csv(sra.DATASET / "split_assignment.csv") if r["new_split"] == "test"),
                       key=lambda r: r["new_filename"])
    size = {}
    for r in test_rows:
        size[r["scene_group_id"]] = size.get(r["scene_group_id"], 0) + 1
    drops = {}
    for name, (cases, n_groups, n_images) in SETS.items():
        drops[name] = exclusion_groups(register, cases)
        found = (len(drops[name]), sum(size[g] for g in drops[name]))
        if found != (n_groups, n_images):
            raise ValueError(f"{name}: derived {found} groups/images, protocol expects {(n_groups, n_images)}")
    sources = {p: digest(PROJECT_ROOT / p) for p in ("src/drone_detection/test_overlap_sensitivity.py",
                                                     "src/drone_detection/test_scene_bootstrap.py",
                                                     "src/drone_detection/scene_redundancy_analysis.py")}
    record = tsb.start_execution(output, dict(protocol_sha256=digest(PROTOCOL), protocol_commit=commit, source_sha256=sources,
                                              register_sha256=digest(REGISTER), draws=draws, seed=seed,
                                              excluded_groups={k: sorted(v) for k, v in drops.items()}))
    release = pin_release(sra.DATASET)
    expected = {f"test_predictions/{a}_seed_{s}/{f}": state["artifacts_sha256"][f"test_predictions/{a}_seed_{s}/{f}"]
                for a, _ in sra.ARMS for s in sra.SEEDS for f in ("predictions.jsonl", "summary.json")}
    inputs = tsb.check_hashes(expected, tsb.FIRST_ACCESS)

    scene_of = {r["new_filename"]: r["scene_group_id"] for r in test_rows}
    full_index = {r["new_filename"]: i for i, r in enumerate(test_rows)}
    records_by_run = {}
    for arm, _ in sra.ARMS:
        for s in sra.SEEDS:
            folder = tsb.FIRST_ACCESS / "test_predictions" / f"{arm}_seed_{s}"
            records = tsb.load_test_records(folder / "predictions.jsonl")
            if any(r["scene_group_id"] != scene_of.get(r["image"]) for r in records):
                raise ValueError(f"{arm} seed {s}: scene id mismatch")
            sra.verify_point_estimates(sra.build_run(arm, s, records, full_index),
                                       json.loads((folder / "summary.json").read_text(encoding="utf-8")))
            records_by_run[(arm, s)] = records

    rows = []
    for name, drop in (("full", set()), ("X1", drops["X1"]), ("X2", drops["X2"])):
        for r in analyse(records_by_run, test_rows, drop, draws, seed):
            r.pop("subset")
            rows.append(dict(set=name, **r))
    write_csv(output / "sensitivity_ci.csv", rows, list(rows[0]))
    created = datetime.now(timezone.utc).isoformat()
    write_report(output, rows, dict(created=created, commit=commit, draws=draws, seed=seed,
                                    sizes={k: f"{len(v)} groups / {sum(size[g] for g in v)} images" for k, v in drops.items()}))
    outputs = {p: digest(output / p) for p in ("sensitivity_ci.csv", "report.md")}
    write_json(output / "manifest.json", dict(
        status="COMPLETED", created_at_utc=created, classification="OFFICIAL_TEST_THIRD_ACCESS_ANALYSIS_ONLY",
        protocol=PROTOCOL.relative_to(PROJECT_ROOT).as_posix(), protocol_sha256=digest(PROTOCOL), protocol_commit=commit,
        register=REGISTER.relative_to(PROJECT_ROOT).as_posix(), register_sha256=digest(REGISTER),
        excluded_groups={k: sorted(v) for k, v in drops.items()}, dataset_release=release, inputs_sha256=inputs,
        evaluator_sha256=digest(tsb.EVALUATOR), source_sha256=sources, bootstrap=dict(draws=draws, seed=seed),
        outputs_sha256=outputs, inference_performed=False, images_opened=False))
    started = json.loads(record.read_text(encoding="utf-8"))
    write_json(record, dict(started, status="COMPLETED", finished_at_utc=datetime.now(timezone.utc).isoformat(),
                            outputs_sha256=outputs))
    return dict(output=str(output), excluded={k: len(v) for k, v in drops.items()})


def main(argv: list[str] | None = None) -> None:
    argparse.ArgumentParser(description=__doc__).parse_args(argv)
    print(json.dumps(run(), indent=2))


if __name__ == "__main__":
    main()
