"""Leakage-stratified evaluation of the original-split YOLO26s checkpoint (single execution).

Implements docs/LEAKAGE_STRATIFIED_EVAL_PROTOCOL_20261210.md. The model is fixed and is not
retrained. The pool is every retained original-Test image that Clean_v2 places in Train or Val.
It is split by whether the image's scene group also holds original-Train images. No Clean_v2
Test image or label is opened.

Run (repo root, .venv active):
    python tools/leakage_stratified_eval.py
Output: 06_results/leakage_stratified_eval_20261210/ (refuses to run if it exists).
"""
from __future__ import annotations

import argparse
import importlib.metadata as metadata
import json
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from drone_detection import scene_redundancy_analysis as sra  # noqa: E402
from drone_detection.clean_v2_test import SETTINGS as TEST_SETTINGS  # noqa: E402
from drone_detection.data_audit import digest  # noqa: E402
from drone_detection.dataset_snapshot import _annotations  # noqa: E402
from drone_detection.paper_common import SIZES, pin_release, read_csv, write_csv, write_json  # noqa: E402
from drone_detection.paper_metrics import evaluate_records, export_metrics  # noqa: E402
from drone_detection.yolo26_validation import targets_for  # noqa: E402

PROTOCOL = ROOT / "docs" / "LEAKAGE_STRATIFIED_EVAL_PROTOCOL_20261210.md"
DATASET = ROOT / "02_datasets" / "DUT_Anti_UAV_Clean_v2"
OUTPUT = ROOT / "06_results" / "leakage_stratified_eval_20261210"
CHECKPOINT = ROOT / "04_experiments" / "YOLO26s_baseline-5" / "weights" / "best.pt"
CHECKPOINT_SHA = "13360cdd96314739c8b22ae56161d065bf03387ad2676094e321a02643ccaf67"
EXPECTED_POOL = 1398
IMGSZ = 960
DRAWS = 10_000
SEED = 20261210
STRATA = ("train_linked", "unlinked", "val_only_linked")
SETTINGS = {k: TEST_SETTINGS[k] for k in ("prediction_conf", "operating_conf", "matching_iou", "nms_iou", "max_det",
                                          "batch", "rect", "augment", "agnostic_nms", "nms", "quantize", "device")}
METRICS = ("mAP50", "mAP50_95", "recall", "precision", "tiny_recall")


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def git_head() -> str:
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()


# ---------------------------------------------------------------- pool, strata, overlap
def build_pool(rows: list[dict]):
    groups: dict[str, set] = {}
    for r in rows:
        groups.setdefault(r["scene_group_id"], set()).add(r["old_split"])

    def stratum(r):
        s = groups[r["scene_group_id"]]
        return "train_linked" if "train" in s else "val_only_linked" if "val" in s else "unlinked"

    pool = sorted((r for r in rows if r["old_split"] == "test" and r["new_split"] in ("train", "val")),
                  key=lambda r: r["image"])
    if len(pool) != EXPECTED_POOL:
        raise ValueError(f"Pool has {len(pool)} images, protocol expects {EXPECTED_POOL}")
    for r in pool:
        parts = Path(r["new_relative_image"]).parts + Path(r["new_relative_label"]).parts
        if "test" in parts or r["new_split"] == "test":
            raise ValueError(f"Clean_v2 Test path in pool: {r['new_relative_image']}")
    train_sha = {r["image_sha256"] for r in rows if r["old_split"] == "train"}
    old_test = [r for r in rows if r["old_split"] == "test"]

    def share(subset, pred):
        k = sum(1 for r in subset if pred(r))
        return dict(n=k, of=len(subset), pct=100 * k / len(subset))

    overlap = dict(
        retained_original_test=dict(
            scene_linked_to_original_train=share(old_test, lambda r: stratum(r) == "train_linked"),
            byte_identical_image_in_original_train=share(old_test, lambda r: r["image_sha256"] in train_sha)),
        pool=dict(
            scene_linked_to_original_train=share(pool, lambda r: stratum(r) == "train_linked"),
            byte_identical_image_in_original_train=share(pool, lambda r: r["image_sha256"] in train_sha)),
        context_clean_v2_test_from_provenance_only=dict(
            original_train_images_in_clean_v2_test=share([r for r in rows if r["new_split"] == "test"],
                                                         lambda r: r["old_split"] == "train"),
            note="Counted from split_assignment.csv; no Clean_v2 Test image, label or prediction was opened."),
        definition="Scene-linked: the image's confirmed scene group (declared audit) holds an original-Train image.")
    return pool, {r["image"]: stratum(r) for r in pool}, overlap


# ---------------------------------------------------------------- inference
def infer(pool: list[dict], out: Path) -> list[dict]:
    from drone_detection.models import load_model
    from drone_detection.paper_runner import configure_runtime

    configure_runtime()
    model = load_model(CHECKPOINT)
    records = []
    for n, r in enumerate(pool, 1):
        image = DATASET / r["new_relative_image"]
        label = DATASET / r["new_relative_label"]
        if digest(image) != r["image_sha256"] or digest(label) != r["label_sha256"]:
            raise ValueError(f"Hash mismatch for {r['image']}")
        parsed, issues = _annotations(label)
        if issues:
            raise ValueError(f"Label audit failed for {r['image']}: {issues}")
        width, height = int(r["width"]), int(r["height"])
        result = model.predict(str(image), imgsz=IMGSZ, conf=SETTINGS["prediction_conf"], iou=SETTINGS["nms_iou"],
                               max_det=SETTINGS["max_det"], batch=SETTINGS["batch"], rect=SETTINGS["rect"],
                               augment=SETTINGS["augment"], quantize=SETTINGS["quantize"],
                               agnostic_nms=SETTINGS["agnostic_nms"], nms=SETTINGS["nms"], device=SETTINGS["device"],
                               save=False, save_txt=False, save_crop=False, verbose=False)[0]
        if model.predictor.model.end2end:
            raise ValueError("Inference resolved to the NMS-free path")
        b = result.boxes
        records.append(dict(
            image=r["image"], width=width, height=height, targets=targets_for(parsed, width, height),
            predictions=[dict(box=list(map(float, box)), confidence=float(s), **{"class": int(c)})
                         for box, s, c in zip(b.xyxy.cpu().tolist(), b.conf.cpu().tolist(), b.cls.cpu().tolist())],
            image_sha256=r["image_sha256"], label_sha256=r["label_sha256"], scene_group_id=r["scene_group_id"],
            clean_v2_split=r["new_split"], negative_verified=False))
        if n % 200 == 0:
            print(f"  {n}/{len(pool)} images", flush=True)
    with (out / "predictions.jsonl").open("w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, allow_nan=False) + "\n")
    return records


# ---------------------------------------------------------------- analysis
def size_arrays(records, image_index):
    gt = {s: np.zeros(len(records)) for s in SIZES}
    tp = {s: np.zeros(len(records)) for s in SIZES}
    _, _, objects, _ = evaluate_records(records, confidence=SETTINGS["operating_conf"],
                                        matching_iou=SETTINGS["matching_iou"])
    for o in objects:
        if o["kind"] == "GT":
            i = image_index[o["image"]]
            gt[o["size"]][i] += 1
            tp[o["size"]][i] += o["status"] == "TP"
    return gt, tp


def metrics_for(run, gt, tp, w, std_share):
    m = sra.weighted_metrics(run, w, with_ap=True)
    for s in SIZES:
        g = float(w @ gt[s])
        m[f"recall_{s}"] = float(w @ tp[s]) / g if g > 0 else float("nan")
    m["recall_size_standardised"] = sum(std_share[s] * m[f"recall_{s}"] for s in std_share)
    return m


def comparability(records, strata):
    rows = []
    for name in ("pool",) + STRATA:
        recs = [r for r in records if name == "pool" or strata[r["image"]] == name]
        ratios, sizes, res, groups = [], Counter(), Counter(), Counter()
        for r in recs:
            res[f"{r['width']}x{r['height']}"] += 1
            groups[r["scene_group_id"]] += 1
            for t in r["targets"]:
                x1, y1, x2, y2 = t["box"]
                ratios.append((x2 - x1) * (y2 - y1) / (r["width"] * r["height"]))
                sizes[t["size"]] += 1
        q = np.percentile(ratios, [10, 25, 50, 75, 90]) if ratios else [float("nan")] * 5
        row = dict(subset=name, images=len(recs), objects=len(ratios), scene_groups=len(groups),
                   largest_group_image_share=100 * max(groups.values()) / len(recs) if recs else float("nan"),
                   area_ratio_p10=q[0], area_ratio_p25=q[1], area_ratio_median=q[2], area_ratio_p75=q[3],
                   area_ratio_p90=q[4], area_ratio_mean=float(np.mean(ratios)) if ratios else float("nan"),
                   resolutions=json.dumps(dict(res.most_common())))
        for s in SIZES:
            row[f"{s}_n"] = sizes[s]
            row[f"{s}_pct"] = 100 * sizes[s] / len(ratios) if ratios else float("nan")
        rows.append(row)
    return rows


def analyse(records, strata, out: Path) -> dict:
    image_index = {r["image"]: i for i, r in enumerate(records)}
    run = sra.build_run("YOLO26s_original_split", 0, records, image_index)
    for name in ("pool",) + STRATA:
        (out / f"metrics_{name}").mkdir()
    pool_summary = export_metrics(out / "metrics_pool", records, confidence=SETTINGS["operating_conf"],
                                  matching_iou=SETTINGS["matching_iou"])
    sra.verify_point_estimates(run, pool_summary)
    masks = {s: np.array([strata[r["image"]] == s for r in records], dtype=float) for s in STRATA}
    for s in STRATA:
        export_metrics(out / f"metrics_{s}", [r for r in records if strata[r["image"]] == s],
                       confidence=SETTINGS["operating_conf"], matching_iou=SETTINGS["matching_iou"])
    gt, tp = size_arrays(records, image_index)
    both = masks["train_linked"] + masks["unlinked"]
    pooled = {s: float(both @ gt[s]) for s in SIZES}
    present = [s for s in SIZES if (masks["train_linked"] @ gt[s]) > 0 and (masks["unlinked"] @ gt[s]) > 0]
    total = sum(pooled[s] for s in present)
    std_share = {s: pooled[s] / total for s in present}

    def all_metrics(w_by_stratum):
        res = {s: metrics_for(run, gt, tp, w_by_stratum[s], std_share) for s in STRATA}
        res["pool"] = metrics_for(run, gt, tp, sum(w_by_stratum.values()), std_share)
        return res

    point = all_metrics(masks)
    for s in STRATA:  # exact-evaluator cross-check of the stratum point estimates
        ref = json.loads((out / f"metrics_{s}" / "summary.json").read_text(encoding="utf-8"))
        for k in ("mAP50", "mAP50_95", "recall", "precision"):
            if abs(point[s][k] - ref[k]) > 1e-9:
                raise ValueError(f"{s} {k}: weighted {point[s][k]} != evaluator {ref[k]}")

    scenes = {s: sorted({records[i]["scene_group_id"] for i in np.flatnonzero(masks[s])}) for s in STRATA}
    local = {s: np.array([scenes[s].index(r["scene_group_id"]) if strata[r["image"]] == s else -1
                          for r in records]) for s in STRATA}
    rng = np.random.default_rng(SEED)
    names = list(point["train_linked"])
    contrasts = (("train_linked", "unlinked"), ("pool", "unlinked"), ("val_only_linked", "unlinked"))
    draws = {c: {m: [] for m in names} for c in contrasts}
    for d in range(DRAWS):
        w = {}
        for s in STRATA:
            counts = np.bincount(rng.integers(0, len(scenes[s]), len(scenes[s])), minlength=len(scenes[s]))
            w[s] = np.where(local[s] >= 0, counts[np.maximum(local[s], 0)], 0).astype(float)
        res = all_metrics(w)
        for a, b in contrasts:
            for m in names:
                draws[(a, b)][m].append(res[a][m] - res[b][m])
        if (d + 1) % 1000 == 0:
            print(f"  bootstrap {d + 1}/{DRAWS}", flush=True)
    rows = []
    for a, b in contrasts:
        for m in names:
            x = np.array(draws[(a, b)][m])
            x = x[np.isfinite(x)]
            rows.append(dict(contrast=f"{a} - {b}", metric=m, value_a=point[a][m], value_b=point[b][m],
                             delta=point[a][m] - point[b][m],
                             ci95_low=float(np.percentile(x, 2.5)) if len(x) else float("nan"),
                             ci95_high=float(np.percentile(x, 97.5)) if len(x) else float("nan"),
                             valid_draws=len(x)))
    write_csv(out / "contrasts.csv", rows, list(rows[0]))
    per_stratum = [dict(subset=s, **point[s]) for s in ("pool",) + STRATA]
    write_csv(out / "per_stratum_metrics.csv", per_stratum, list(per_stratum[0]))
    comp = comparability(records, strata)
    write_csv(out / "comparability.csv", comp, list(comp[0]))
    return dict(point=point, contrasts=rows, comparability=comp, std_share=std_share,
                scenes={s: len(v) for s, v in scenes.items()})


def pct(v):
    return "n/a" if v != v else f"{100 * v:.2f}"


def write_report(out: Path, res: dict, overlap: dict, ctx: dict) -> None:
    c = {(r["contrast"], r["metric"]): r for r in res["contrasts"]}
    lines = [f"# Leakage-stratified evaluation of the original-split model ({ctx['created'][:10]})", "",
             f"Protocol: `{ctx['protocol']}` (SHA-256 `{ctx['protocol_sha256'][:12]}…`, recorded before inference). "
             f"Checkpoint `YOLO26s_baseline-5/best.pt` (`{CHECKPOINT_SHA[:12]}…`), imgsz {IMGSZ}, conf "
             f"{SETTINGS['prediction_conf']} (AP) / {SETTINGS['operating_conf']} (operating), NMS IoU "
             f"{SETTINGS['nms_iou']}, evaluator `paper_metrics`. Stratified scene-group bootstrap, {DRAWS:,} draws, "
             f"seed {SEED}. Values in %.", "", "## Per stratum", "",
             "| Subset | Images | Scene groups | mAP50 | mAP50-95 | Recall | Precision | Tiny recall | Size-std. recall |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    comp = {r["subset"]: r for r in res["comparability"]}
    for s in ("pool",) + STRATA:
        p = res["point"][s]
        lines.append(f"| {s} | {comp[s]['images']} | {comp[s]['scene_groups']} | {pct(p['mAP50'])} | "
                     f"{pct(p['mAP50_95'])} | {pct(p['recall'])} | {pct(p['precision'])} | {pct(p['tiny_recall'])} | "
                     f"{pct(p['recall_size_standardised'])} |")
    lines += ["", "## Contrasts (pp, 95% scene-bootstrap interval)", "",
              "| Contrast | mAP50 | mAP50-95 | Recall | Tiny recall | Size-std. recall |", "| --- | --- | --- | --- | --- | --- |"]
    for con in ("train_linked - unlinked", "pool - unlinked", "val_only_linked - unlinked"):
        cell = lambda m: (f"{100 * c[(con, m)]['delta']:+.2f} [{100 * c[(con, m)]['ci95_low']:+.2f}, "
                          f"{100 * c[(con, m)]['ci95_high']:+.2f}]")
        lines.append(f"| {con} | " + " | ".join(cell(m) for m in ("mAP50", "mAP50_95", "recall", "tiny_recall",
                                                                    "recall_size_standardised")) + " |")
    lines += ["", "## Comparability", "",
              "| Subset | Objects | Tiny % | Small % | Medium % | Large % | Area ratio median | p10–p90 | Largest group % |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |"]
    for s in ("pool",) + STRATA:
        r = comp[s]
        lines.append(f"| {s} | {r['objects']} | {r['Tiny_pct']:.1f} | {r['Small_pct']:.1f} | {r['Medium_pct']:.1f} | "
                     f"{r['Large_pct']:.1f} | {r['area_ratio_median']:.5f} | {r['area_ratio_p10']:.5f}–"
                     f"{r['area_ratio_p90']:.5f} | {r['largest_group_image_share']:.1f} |")
    o = overlap
    lines += ["", "## Overlap counts", "",
              f"- Retained original-Test images scene-linked to original Train: "
              f"{o['retained_original_test']['scene_linked_to_original_train']['n']} / "
              f"{o['retained_original_test']['scene_linked_to_original_train']['of']} "
              f"({o['retained_original_test']['scene_linked_to_original_train']['pct']:.1f}%); byte-identical image in "
              f"original Train: {o['retained_original_test']['byte_identical_image_in_original_train']['n']}.",
              f"- Pool: {o['pool']['scene_linked_to_original_train']['n']} / {o['pool']['scene_linked_to_original_train']['of']}"
              f" ({o['pool']['scene_linked_to_original_train']['pct']:.1f}%) scene-linked; byte-identical: "
              f"{o['pool']['byte_identical_image_in_original_train']['n']}.",
              f"- Context (provenance only): {o['context_clean_v2_test_from_provenance_only']['original_train_images_in_clean_v2_test']['n']}"
              f" / {o['context_clean_v2_test_from_provenance_only']['original_train_images_in_clean_v2_test']['of']} "
              "Clean_v2 Test images are original-Train images.", "",
              f"Size-standardised recall uses the pooled train_linked ∪ unlinked size mix over bins present in both: "
              + ", ".join(f"{k} {100 * v:.1f}%" for k, v in res["std_share"].items()) + ".", "",
              "## Limits", "",
              "One model, one seed, one dataset. The strata are not randomised: recurring scenes can differ in "
              "difficulty from one-off scenes, and the AP contrast is not size-standardised. Scene groups follow the "
              "declared audit, not native video identifiers; uncertain links do not count, which biases the contrast "
              "toward zero. The bootstrap covers scene sampling only. Not a measure of inflation in published results "
              "or of differences between architectures."]
    (out / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None) -> None:
    argparse.ArgumentParser(description=__doc__).parse_args(argv)
    if OUTPUT.exists():
        raise SystemExit(f"{OUTPUT} exists: single execution only")
    if digest(CHECKPOINT) != CHECKPOINT_SHA:
        raise ValueError("Checkpoint SHA-256 differs from the protocol")
    OUTPUT.mkdir(parents=True)
    state = dict(status="RUNNING", started_at_utc=now(), protocol=PROTOCOL.relative_to(ROOT).as_posix(),
                 protocol_sha256=digest(PROTOCOL), git_head=git_head(), checkpoint=CHECKPOINT.relative_to(ROOT).as_posix(),
                 checkpoint_sha256=CHECKPOINT_SHA, imgsz=IMGSZ, settings=SETTINGS, draws=DRAWS, seed=SEED,
                 source_sha256={p: digest(ROOT / p) for p in (
                     "tools/leakage_stratified_eval.py", "src/drone_detection/paper_metrics.py",
                     "src/drone_detection/scene_redundancy_analysis.py", "src/drone_detection/clean_v2_test.py")},
                 environment={k: metadata.version(k) for k in ("ultralytics", "torch", "numpy")},
                 command="python tools/leakage_stratified_eval.py", clean_v2_test_opened=False, retraining=False)
    write_json(OUTPUT / "execution_state.json", state)
    release = pin_release(DATASET, full=True)
    rows = read_csv(DATASET / "split_assignment.csv")
    pool, strata, overlap = build_pool(rows)
    write_json(OUTPUT / "overlap_counts.json", overlap)
    write_csv(OUTPUT / "pool.csv", [dict(image=r["image"], clean_v2_split=r["new_split"], scene_group_id=r["scene_group_id"],
                                         stratum=strata[r["image"]]) for r in pool],
              ["image", "clean_v2_split", "scene_group_id", "stratum"])
    print(f"Pool {len(pool)}: {dict(Counter(strata.values()))}", flush=True)
    records = infer(pool, OUTPUT)
    res = analyse(records, strata, OUTPUT)
    created = now()
    write_report(OUTPUT, res, overlap, dict(created=created, protocol=state["protocol"],
                                            protocol_sha256=state["protocol_sha256"]))
    outputs = {p.relative_to(OUTPUT).as_posix(): digest(p) for p in sorted(OUTPUT.rglob("*"))
               if p.is_file() and p.name not in ("execution_state.json", "manifest.json")}
    write_json(OUTPUT / "manifest.json", dict(status="COMPLETED", created_at_utc=created,
                                              classification="DIAGNOSTIC_POST_HOC_PRESPECIFIED", dataset_release=release,
                                              protocol_sha256=state["protocol_sha256"], checkpoint_sha256=CHECKPOINT_SHA,
                                              strata_scene_groups=res["scenes"], outputs_sha256=outputs))
    write_json(OUTPUT / "execution_state.json", dict(state, status="COMPLETED", finished_at_utc=created))
    print(f"Done: {OUTPUT}", flush=True)


if __name__ == "__main__":
    main()
