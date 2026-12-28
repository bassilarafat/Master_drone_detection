"""Independent verification of 06_results/leakage_stratified_eval_20261210 (read-only, no inference).

Checks:
1. Output hashes against the run manifest; protocol and checkpoint SHA-256 against execution_state.
2. Per-stratum metrics recomputed from the saved predictions.jsonl with paper_metrics, compared with
   per_stratum_metrics.csv, contrasts.csv and metrics_*/summary.json. Deltas are recomputed unrounded.
3. Object-size diagnostics recomputed from the saved targets and compared with comparability.csv.
4. Stratum counts reconciled (988 + 372 + 38 = 1,398) and the three-way definition checked against the protocol.
5. Exposure ledger for the 372 "no known Train or Validation overlap" images: confirmed cross-split pairs
   (must be 0) and non-confirmed candidate pairs to original Train/Validation images (misclassification risk).
6. Test-lock compliance from manifests, paths and git state only. No Clean_v2 Test image, label or prediction
   file is opened.

Run (repo root): python tools/verify_leakage_stratified_eval.py
Output: 06_results/leakage_stratified_eval_verification_20261210/verification.json (refuses to overwrite).
"""
from __future__ import annotations

import csv
import json
import math
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from drone_detection.data_audit import digest  # noqa: E402
from drone_detection.paper_metrics import evaluate_records  # noqa: E402

RUN = ROOT / "06_results" / "leakage_stratified_eval_20261210"
OUT = ROOT / "06_results" / "leakage_stratified_eval_verification_20261210"
DATASET = ROOT / "02_datasets" / "DUT_Anti_UAV_Clean_v2"
LEDGER = ROOT / "06_results/Gate2_scene_sequence_audit_v1_20261109/complete_cross_split_scene_leakage/complete_confirmed_scene_pairs.csv"
PROTECTED = ("06_results/DUT_Clean_v2_Test_20261128", "06_results/DUT_Clean_v2_Test_redundancy_v1",
             "06_results/DUT_Clean_v2_Test_overlap_sensitivity_v1")
STRATA = ("train_linked", "unlinked", "val_only_linked")
TOL = 1e-9


def rows(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout


def main():
    if OUT.exists():
        raise SystemExit(f"{OUT} exists")
    checks, info = [], {}

    def check(name, ok, detail=""):
        checks.append(dict(check=name, passed=bool(ok), detail=detail))

    state = json.loads((RUN / "execution_state.json").read_text(encoding="utf-8"))
    manifest = json.loads((RUN / "manifest.json").read_text(encoding="utf-8"))
    # 1. hashes
    bad = [p for p, h in manifest["outputs_sha256"].items() if digest(RUN / p) != h]
    check("run outputs match manifest hashes", not bad, f"{len(manifest['outputs_sha256'])} files; mismatches {bad}")
    check("protocol unchanged since execution start", digest(ROOT / state["protocol"]) == state["protocol_sha256"],
          state["protocol_sha256"])
    check("checkpoint SHA-256 matches", digest(ROOT / state["checkpoint"]) == state["checkpoint_sha256"])
    check("run completed, single execution", state["status"] == "COMPLETED" and manifest["status"] == "COMPLETED")
    info["predictions_sha256"] = manifest["outputs_sha256"]["predictions.jsonl"]

    # 2. metrics from saved predictions
    records = [json.loads(l) for l in (RUN / "predictions.jsonl").read_text(encoding="utf-8").splitlines() if l]
    pool = {r["image"]: r for r in rows(RUN / "pool.csv")}
    check("predictions cover the pool exactly once", len(records) == len(pool) == len({r["image"] for r in records})
          and {r["image"] for r in records} == set(pool), str(len(records)))
    strat = {r["image"]: pool[r["image"]]["stratum"] for r in records}
    counts = Counter(strat.values())
    info["counts"] = dict(counts)
    check("stratum counts reconcile 988 + 372 + 38 = 1,398",
          counts == Counter(train_linked=988, unlinked=372, val_only_linked=38) and sum(counts.values()) == 1398)
    recomputed = {}
    for name in ("pool",) + STRATA:
        sub = [r for r in records if name == "pool" or strat[r["image"]] == name]
        s, _, _, _ = evaluate_records(sub, confidence=0.25, matching_iou=0.5)
        recomputed[name] = dict(mAP50=s["mAP50"], mAP50_95=s["mAP50_95"], recall=s["recall"],
                                precision=s["precision"], tiny_recall=s["recall_by_size"]["Tiny"]["recall"],
                                **{f"recall_{k}": v["recall"] for k, v in s["recall_by_size"].items()},
                                images=s["images"], GT=s["GT"], TP=s["TP"], FP=s["FP"], FN=s["FN"])
    per = {r["subset"]: r for r in rows(RUN / "per_stratum_metrics.csv")}
    diffs = []
    for name, m in recomputed.items():
        for k in ("mAP50", "mAP50_95", "recall", "precision", "tiny_recall", "recall_Tiny", "recall_Small",
                  "recall_Medium", "recall_Large"):
            a, b = m[k], float(per[name][k])
            if a is None:
                a = math.nan
            if not (math.isnan(a) and math.isnan(b)) and abs(a - b) > TOL:
                diffs.append((name, k, a, b))
        summary = json.loads((RUN / f"metrics_{name}" / "summary.json").read_text(encoding="utf-8"))
        for k in ("mAP50", "mAP50_95", "recall", "precision"):
            if abs(summary[k] - m[k]) > TOL:
                diffs.append((name, f"summary.{k}", m[k], summary[k]))
    check("per-stratum metrics recomputed from predictions.jsonl", not diffs, str(diffs[:5]))
    con = rows(RUN / "contrasts.csv")
    cdiffs = []
    for r in con:
        a, b = r["contrast"].split(" - ")
        if r["metric"] in ("mAP50", "mAP50_95", "recall", "precision", "tiny_recall"):
            exp = recomputed[a][r["metric"]] - recomputed[b][r["metric"]]
            if abs(exp - float(r["delta"])) > TOL or abs(float(r["value_a"]) - recomputed[a][r["metric"]]) > TOL:
                cdiffs.append((r["contrast"], r["metric"]))
        if abs(float(r["value_a"]) - float(r["value_b"]) - float(r["delta"])) > TOL:
            cdiffs.append((r["contrast"], r["metric"], "delta != a-b"))
        lo, hi = float(r["ci95_low"]), float(r["ci95_high"])
        if not (lo <= hi):
            cdiffs.append((r["contrast"], r["metric"], "interval order"))
    check("contrasts.csv deltas equal unrounded recomputed differences", not cdiffs, str(cdiffs[:5]))
    info["recomputed_metrics"] = recomputed
    info["contrasts_unrounded"] = {f"{r['contrast']}|{r['metric']}": dict(
        a=float(r["value_a"]), b=float(r["value_b"]), delta=float(r["delta"]), lo=float(r["ci95_low"]),
        hi=float(r["ci95_high"]), valid_draws=int(r["valid_draws"])) for r in con}

    # 3. comparability from saved targets
    comp = {r["subset"]: r for r in rows(RUN / "comparability.csv")}
    sdiffs = []
    for name in ("pool",) + STRATA:
        sub = [r for r in records if name == "pool" or strat[r["image"]] == name]
        sizes = Counter(t["size"] for r in sub for t in r["targets"])
        ratios = [(t["box"][2] - t["box"][0]) * (t["box"][3] - t["box"][1]) / (r["width"] * r["height"])
                  for r in sub for t in r["targets"]]
        groups = {r["scene_group_id"] for r in sub}
        exp = dict(images=len(sub), objects=len(ratios), scene_groups=len(groups),
                   area_ratio_median=float(np.median(ratios)), Tiny_n=sizes["Tiny"], Small_n=sizes["Small"],
                   Medium_n=sizes["Medium"], Large_n=sizes["Large"])
        for k, v in exp.items():
            if abs(float(comp[name][k]) - v) > TOL:
                sdiffs.append((name, k, v, comp[name][k]))
    check("comparability.csv recomputed from saved targets", not sdiffs, str(sdiffs[:5]))

    # 4. protocol pre-specification of the three categories
    protocol = (ROOT / state["protocol"]).read_text(encoding="utf-8")
    check("three-category definition is in the protocol executed",
          all(s in protocol for s in ("`train_linked`", "`unlinked`", "`val_only_linked`",
                                      "The group contains only original-Test images")))
    committed = git("log", "--format=%H %cI", "--", state["protocol"]).strip()
    info["protocol_commits_before_verification"] = committed or "none (protocol not committed before execution)"

    # 5. exposure ledger for the unlinked stratum
    unlinked = {k for k, v in strat.items() if v == "unlinked"}
    confirmed = [r for r in rows(LEDGER) if r["image_a"] in unlinked or r["image_b"] in unlinked]
    check("no confirmed cross-split pair involves an unlinked image", not confirmed, str(len(confirmed)))
    cand = Counter()
    risky_images = set()
    risky_train = set()
    with open(DATASET / "scene_pair_candidates.csv", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            for x, y, sy in ((r["image_a"], r["image_b"], r["original_split_b"]),
                             (r["image_b"], r["image_a"], r["original_split_a"])):
                if x in unlinked and sy in ("train", "val"):
                    cand[(sy, r["review_decision"])] += 1
                    if r["review_decision"] in ("UNCERTAIN_COLOCATE", "CONFIRMED_SAME_SCENE", "CONFIRMED_PATH"):
                        risky_images.add(x)
                        if sy == "train":
                            risky_train.add(x)
    check("no CONFIRMED candidate pair links an unlinked image to original Train/Val",
          not any(k[1].startswith("CONFIRMED") for k in cand), str({f"{a}:{b}": n for (a, b), n in cand.items()}))
    info["unlinked_candidate_pairs_to_original_train_val"] = {f"{a}:{b}": n for (a, b), n in sorted(cand.items())}
    info["unlinked_images_with_uncertain_colocate_pair_to_train_val"] = len(risky_images)
    info["unlinked_images_with_uncertain_colocate_pair_to_train"] = len(risky_train)
    info["note_on_ledger_classes"] = ("UNCERTAIN_COLOCATE: candidate same-scene pair left unresolved by the pipeline; "
        "ALLOCATION_PATH: allocation constraint, not same-scene evidence; NO_CONFIRMED_LINK: retrieved but rejected.")

    # 6. Test-lock compliance (no protected file opened)
    pool_rows = rows(RUN / "pool.csv")
    check("pool contains no Clean_v2 Test image", all(r["clean_v2_split"] in ("train", "val") for r in pool_rows))
    check("saved records carry only Clean_v2 Train/Val membership",
          all(r["clean_v2_split"] in ("train", "val") for r in records))
    check("execution_state declares no Test access and no retraining",
          state.get("clean_v2_test_opened") is False and state.get("retraining") is False)
    status = git("status", "--porcelain", "--", *PROTECTED).strip()
    check("protected Test evidence folders unchanged in git", status == "", status or "clean")
    last = {p: git("log", "-1", "--format=%h %cI", "--", p).strip() for p in PROTECTED}
    info["protected_folders_last_commit"] = last
    src = (ROOT / "tools" / "leakage_stratified_eval.py").read_text(encoding="utf-8")
    check("evaluation source references no protected Test folder",
          not any(Path(p).name in src for p in PROTECTED) and "images/test" not in src)

    OUT.mkdir(parents=True)
    result = dict(created_at_utc=datetime.now(timezone.utc).isoformat(), run=RUN.relative_to(ROOT).as_posix(),
                  passed=sum(c["passed"] for c in checks), total=len(checks), checks=checks, info=info,
                  inference_performed=False, protected_test_files_opened=False)
    (OUT / "verification.json").write_text(json.dumps(result, indent=2, allow_nan=True) + "\n", encoding="utf-8")
    for c in checks:
        print(("PASS " if c["passed"] else "FAIL ") + c["check"] + (f" — {c['detail']}" if c["detail"] else ""))
    print(json.dumps({k: v for k, v in info.items() if k not in ("recomputed_metrics", "contrasts_unrounded")}, indent=1))
    print(f"{result['passed']}/{result['total']} passed")


if __name__ == "__main__":
    main()
