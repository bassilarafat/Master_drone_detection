"""Scene-level uncertainty for the locked Clean_v2 Test results (analysis-only second access).

Implements docs/DUT_CLEAN_V2_TEST_REDUNDANCY_PROTOCOL.md exactly: a paired scene-group bootstrap
over the nine saved Test prediction files of the 28 November 2026 one-shot evaluation. No inference,
no checkpoint access, no image is opened. Single use: the execution record is written before any
prediction is read, and a second execution is refused.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from . import scene_redundancy_analysis as sra
from .data_audit import digest
from .paper_common import PROJECT_ROOT, pin_release, read_csv, write_csv, write_json

PROTOCOL = PROJECT_ROOT / "docs" / "DUT_CLEAN_V2_TEST_REDUNDANCY_PROTOCOL.md"
FIRST_ACCESS = PROJECT_ROOT / "06_results" / "DUT_Clean_v2_Test_20261128"
OUTPUT = PROJECT_ROOT / "06_results" / "DUT_Clean_v2_Test_redundancy_v1"
EVALUATOR = PROJECT_ROOT / "src" / "drone_detection" / "paper_metrics.py"
RELEASE_ID = "DUT_Anti_UAV_Clean_v2@ad46c518a7953ca3bafeeaa6d475cebe8fb196706cc078aa70b10d7e67a1a1d5"
DRAWS = 10_000
SEED = 20261204
REPORT_METRICS = ("mAP50", "mAP50_95", "recall", "precision", "tiny_recall", "fp_per_image", "bg_fp_per_image")


# ---------------------------------------------------------------- guards
def start_execution(output: Path, payload: dict) -> Path:
    """Write the single-use execution record; refuse if any earlier execution exists."""
    record = output / "execution_record.json"
    if record.exists():
        raise RuntimeError(f"Refusing a second execution: {record} already exists")
    output.mkdir(parents=True, exist_ok=True)
    write_json(record, dict(status="STARTED", started_at_utc=datetime.now(timezone.utc).isoformat(), **payload))
    return record


def check_hashes(expected: dict[str, str], root: Path) -> dict[str, str]:
    """Every file (path relative to root) must exist and match its recorded SHA-256."""
    seen = {}
    for rel, sha in expected.items():
        actual = digest(root / rel)
        if actual != sha:
            raise ValueError(f"Hash mismatch for {rel}: {actual} != recorded {sha}")
        seen[rel] = actual
    return seen


def load_test_records(path: Path) -> list[dict]:
    records = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    bad = {r.get("split") for r in records} - {"test"}
    if bad:
        raise ValueError(f"Expected Test records only; found split {sorted(map(str, bad))}")
    return records


def protocol_commit(protocol: Path = PROTOCOL) -> str:
    """The protocol must be committed and unchanged; returns the commit that last touched it."""
    rel = protocol.relative_to(PROJECT_ROOT).as_posix()
    git = lambda *a: subprocess.run(["git", *a], cwd=PROJECT_ROOT, capture_output=True, text=True, check=True).stdout.strip()
    if git("status", "--porcelain", "--", rel):
        raise RuntimeError(f"{rel} has uncommitted changes; commit the protocol before running")
    commit = git("log", "-1", "--format=%H", "--", rel)
    if not commit:
        raise RuntimeError(f"{rel} is not committed")
    return commit


# ---------------------------------------------------------------- report
def write_report(output: Path, rows: list[dict], ctx: dict) -> None:
    pct = lambda m: m not in ("fp_per_image", "bg_fp_per_image")
    fmt = lambda v, m: f"{100 * v:.2f}" if pct(m) else f"{v:.4f}"
    get = lambda q, m: next(r for r in rows if r["quantity"] == q and r["metric"] == m)
    cell = lambda r: f"{fmt(r['estimate'], r['metric'])} [{fmt(r['ci95_low'], r['metric'])}, {fmt(r['ci95_high'], r['metric'])}]"
    arms = [a for a, _ in sra.ARMS]
    contrasts = [f"{a} - {b}" for a, b in sra.CONTRASTS]
    md = ["# Clean_v2 Test: scene-level uncertainty (second, analysis-only Test access)", "",
          f"Generated {ctx['created']}. Protocol `{PROTOCOL.name}` (SHA-256 `{ctx['protocol_sha256'][:12]}…`, "
          f"commit `{ctx['protocol_commit'][:8]}`). Inputs: the nine saved prediction files of the 28 Nov 2026 one-shot "
          "Test evaluation, hash-verified; point estimates replayed against each `summary.json` within 1e-9.", "",
          f"Rates in %, FP rates per image. Brackets: 95% paired scene-group bootstrap percentile interval over "
          f"{ctx['scenes']} Test scene groups ({ctx['draws']:,} draws, seed {ctx['seed']}); the three training seeds "
          "are averaged inside each draw.", "",
          "## Arms", "", "| Metric | " + " | ".join(arms) + " |", "| --- |" + " --- |" * len(arms)]
    md += [f"| {m} | " + " | ".join(cell(get(a, m)) for a in arms) + " |" for m in REPORT_METRICS]
    md += ["", "## Contrasts", "", "| Metric | " + " | ".join(contrasts) + " |", "| --- |" + " --- |" * len(contrasts)]
    md += [f"| {m} | " + " | ".join(cell(get(q, m)) + f" ({100 * get(q, m)['share_draws_above_zero']:.1f}% > 0)"
                                     for q in contrasts) + " |" for m in REPORT_METRICS]
    md += ["", "## Reading rules (from the protocol, fixed before execution)", "",
           "- Say \"the 95% scene-bootstrap interval excluded / included zero\". No p-values, no \"statistically significant\".",
           "- The interval covers scene-sampling uncertainty only; seed variability is reported separately as seed SD.",
           "- With few dominant scenes, percentile intervals may under-cover. Test is not an external benchmark.",
           "- `bg_fp_per_image` counts FPs with IoU = 0 to every GT (geometric), not semantically verified background.", ""]
    (output / "report.md").write_text("\n".join(md), encoding="utf-8")


# ---------------------------------------------------------------- main
def run(output: Path = OUTPUT, *, draws: int = DRAWS, seed: int = SEED) -> dict:
    output = Path(output)
    commit = protocol_commit()
    protocol_sha = digest(PROTOCOL)
    state = json.loads((FIRST_ACCESS / "execution_state.json").read_text(encoding="utf-8"))
    manifest = json.loads((FIRST_ACCESS / "test_manifest.json").read_text(encoding="utf-8"))
    if state.get("status") != "COMPLETED" or state.get("lock_sha256") != manifest.get("lock_sha256"):
        raise RuntimeError("First Test access is not a completed run of the sealed manifest")
    if digest(EVALUATOR) != manifest["source_sha256"]["src/drone_detection/paper_metrics.py"]:
        raise ValueError("paper_metrics.py differs from the evaluator used in the first Test access")
    source_sha = {p: digest(PROJECT_ROOT / p) for p in ("src/drone_detection/test_scene_bootstrap.py",
                                                        "src/drone_detection/scene_redundancy_analysis.py")}
    record = start_execution(output, dict(protocol_sha256=protocol_sha, protocol_commit=commit, source_sha256=source_sha,
                                          first_access_lock_sha256=state["lock_sha256"], draws=draws, seed=seed))

    release = pin_release(sra.DATASET)
    if release.get("release_id") != RELEASE_ID:
        raise ValueError(f"Dataset release {release.get('release_id')} is not {RELEASE_ID}")
    expected = {f"test_predictions/{a}_seed_{s}/{f}": state["artifacts_sha256"][f"test_predictions/{a}_seed_{s}/{f}"]
                for a, _ in sra.ARMS for s in sra.SEEDS for f in ("predictions.jsonl", "summary.json")}
    inputs = check_hashes(expected, FIRST_ACCESS)

    rows = read_csv(sra.DATASET / "split_assignment.csv")
    test_rows = sorted((r for r in rows if r["new_split"] == "test"), key=lambda r: r["new_filename"])
    scene_of = {r["new_filename"]: r["scene_group_id"] for r in test_rows}
    image_index = {r["new_filename"]: i for i, r in enumerate(test_rows)}
    scenes = sorted(set(scene_of.values()))
    scene_id = {s: g for g, s in enumerate(scenes)}
    scene_of_image = np.array([scene_id[r["scene_group_id"]] for r in test_rows])

    runs = {}
    for arm, _ in sra.ARMS:
        for s in sra.SEEDS:
            folder = FIRST_ACCESS / "test_predictions" / f"{arm}_seed_{s}"
            records = load_test_records(folder / "predictions.jsonl")
            for r in records:
                if r["scene_group_id"] != scene_of.get(r["image"]):
                    raise ValueError(f"Scene id mismatch for {r['image']}")
            data = sra.build_run(arm, s, records, image_index)
            sra.verify_point_estimates(data, json.loads((folder / "summary.json").read_text(encoding="utf-8")))
            runs[(arm, s)] = data

    ci = sra.bootstrap(runs, scene_of_image, len(scenes), {"all": np.ones(len(test_rows))}, draws, seed)
    for r in ci:
        r.pop("subset")
    write_csv(output / "bootstrap_ci.csv", ci, list(ci[0]))
    created = datetime.now(timezone.utc).isoformat()
    ctx = dict(created=created, protocol_sha256=protocol_sha, protocol_commit=commit, scenes=len(scenes),
               draws=draws, seed=seed)
    write_report(output, ci, ctx)
    outputs = {p: digest(output / p) for p in ("bootstrap_ci.csv", "report.md")}
    write_json(output / "manifest.json", dict(
        status="COMPLETED", created_at_utc=created, classification="OFFICIAL_TEST_SECOND_ACCESS_ANALYSIS_ONLY",
        protocol=PROTOCOL.relative_to(PROJECT_ROOT).as_posix(), protocol_sha256=protocol_sha, protocol_commit=commit,
        first_access_lock_sha256=state["lock_sha256"], dataset_release=release, inputs_sha256=inputs,
        evaluator_sha256=digest(EVALUATOR), source_sha256=source_sha, images=len(test_rows), scene_groups=len(scenes),
        bootstrap=dict(draws=draws, seed=seed, unit="Test scene_group_id, paired across all nine runs; seeds averaged within draw",
                       interval="95% percentile"),
        operating_conf=sra.OPERATING_CONF, matching_iou=sra.MATCHING_IOU, outputs_sha256=outputs,
        inference_performed=False, images_opened=False))
    started = json.loads(record.read_text(encoding="utf-8"))
    write_json(record, dict(started, status="COMPLETED", finished_at_utc=datetime.now(timezone.utc).isoformat(),
                            outputs_sha256=outputs))
    return dict(output=str(output), images=len(test_rows), scenes=len(scenes), draws=draws)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.parse_args(argv)  # no options: every setting is fixed by the protocol
    print(json.dumps(run(), indent=2))


if __name__ == "__main__":
    main()
