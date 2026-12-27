"""Reduced Part B of the 2026-12-15 follow-up study (Deviation 2, 2026-12-27). Validation only.

One sealed cell: E0_960 at injection level 40, seeds 17/42/123, against the existing level-0
runs of the same arm (04_experiments/controlled_yolo26_v3/E0_Y26). The sealed analysis
(followup_did) refuses an incomplete Part B, so this module imports its sealed building blocks
(image frame, masks, run directories, evaluation files, metric function) and the sealed
evaluator path (scene_redundancy_analysis -> paper_metrics) without editing them.

Pre-registered in docs/FOLLOWUP_P2T_LEAKAGE_REDUCED_ANALYSIS_ADDENDUM_20261227.md:
  subsets      E (1046 images), E_exp_40 (exposed scene groups), E_unexp_40, and for sensitivity 2
               E_unexp_multi_40 (unexposed E images of multi-image scene groups only)
  estimands    cell means (L0, L40), change L40 - L0 per subset, DiD on E_exp vs E_unexp,
               DiD_multi_image on E_exp vs E_unexp_multi
  primary      DiD for tiny_recall and mAP50 (unchanged from the sealed addendum)
  secondary    mAP50_95, precision, recall, fppi (all FP / image), bg_fppi (Background FP / image),
               bg_fp (Background FP count; change on a fixed subset only, never in a DiD)
  sensitivity  1: size-stratified recall (recall_tiny/small/medium/large) for every estimand;
               2: DiD_multi_image for every metric, interpreted only if the strata are sufficient
  seeds        per-seed paired differences, mean and SD (ddof=1) over the three seeds
  intervals    paired scene-group bootstrap, 2000 draws, seed 20261204, seeds averaged within draw,
               95 % percentile intervals: (a) sealed procedure over all 321 groups; (b) the same,
               stratified by exposed / unexposed multi-image / unexposed single-image groups.
               Descriptive only, no significance language.

Nothing here reads Test: records are loaded with sra.load_val_records (refuses non-Validation
records) and the overlap report selects embedding rows only for Train/Validation image hashes.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from . import followup_did as fd
from . import scene_redundancy_analysis as sra
from .leakage_injection import exposed_groups, level_lists

ARM, LEVEL = "E0_960", 40
SEEDS = fd.SEEDS
EXP, UNEXP, UNEXP_MULTI = f"E_exp_{LEVEL}", f"E_unexp_{LEVEL}", f"E_unexp_multi_{LEVEL}"
SUBSETS = ("E", EXP, UNEXP, UNEXP_MULTI)
PRIMARY = ("tiny_recall", "mAP50")
RATE_METRICS = ("tiny_recall", "mAP50", "mAP50_95", "precision", "recall", "fppi", "bg_fppi")
COUNT_METRICS = ("bg_fp",)
SIZES = ("tiny", "small", "medium", "large")
SIZE_METRICS = tuple(f"recall_{s}" for s in SIZES)  # sensitivity 1: size-stratified recall
METRICS = RATE_METRICS + COUNT_METRICS + SIZE_METRICS
MIN_GT_SUPPORT = 30          # a recall stratum with fewer GT objects in a subset it uses is flagged sparse
MIN_GROUPS_MULTI = 10        # sensitivity 2 needs >= 10 groups and >= 30 Tiny GT in E_exp and E_unexp_multi
STRATA = ("exposed", "unexposed_multi_image", "unexposed_single_image")
COSINE_THRESHOLDS = (0.85, 0.94, 0.97)  # Clean_v2 scene policy v5: strong retrieval, corroborated, dual descriptor


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# ---------------------------------------------------------------- subsets and strata
def multi_image_groups(manifest: list[dict]) -> set[str]:
    """Validation scene groups with more than one Validation image (the 94 groups split into E and D)."""
    counts: dict[str, int] = {}
    for r in manifest:
        if r["new_split"] == "val":
            counts[r["scene_group_id"]] = counts.get(r["scene_group_id"], 0) + 1
    return {g for g, n in counts.items() if n > 1}


def reduced_masks(frame: dict, manifest: list[dict]) -> dict[str, np.ndarray]:
    """Sealed masks (E, E_exp_40, E_unexp_40) plus E_unexp_multi_40 for sensitivity 2."""
    masks = fd.masks_for(frame, manifest, [0, LEVEL])
    multi = np.isin(frame["group_of"], sorted(multi_image_groups(manifest)))
    masks[UNEXP_MULTI] = masks[UNEXP] * multi
    return {k: masks[k] for k in ("VAL", *SUBSETS)}


def scene_strata(frame: dict, manifest: list[dict]) -> np.ndarray:
    """Stratum of every Validation scene group (index order of frame['group_ids'])."""
    exposed, multi = set(exposed_groups(manifest, LEVEL)), multi_image_groups(manifest)
    return np.array([0 if g in exposed else (1 if g in multi else 2) for g in frame["group_ids"]], dtype=np.int64)


def stratified_bootstrap_weights(scene_of_image: np.ndarray, strata: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Scene-group bootstrap within strata: each stratum keeps its number of groups in every draw."""
    counts = np.zeros(len(strata), dtype=np.int64)
    for k in np.unique(strata):
        groups = np.flatnonzero(strata == k)
        counts += np.bincount(rng.choice(groups, size=len(groups), replace=True), minlength=len(strata))
    return counts[scene_of_image].astype(float)


# ---------------------------------------------------------------- metrics
def size_arrays(records, image_index: dict[str, int]) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Per-image GT and TP counts per size class, from the sealed evaluator's object table."""
    from .paper_metrics import evaluate_records
    n = len(image_index)
    out = {s: (np.zeros(n), np.zeros(n)) for s in SIZES}
    _, _, objects, _ = evaluate_records(records, confidence=sra.OPERATING_CONF, matching_iou=sra.MATCHING_IOU)
    for obj in objects:
        if obj["kind"] == "GT":
            gt, tp = out[obj["size"].lower()]
            i = image_index[obj["image"]]
            gt[i] += 1
            tp[i] += obj["status"] == "TP"
    return out


def run_metrics(run: "sra.RunData", weights: np.ndarray, ap: str = "all", sizes: dict | None = None) -> dict:
    """Sealed metric function plus FPPI aliases, the Background FP count and size-stratified recall."""
    out = fd.metrics(run, weights, ap)
    out["fppi"] = out.pop("fp_per_image")
    out["bg_fppi"] = out.pop("bg_fp_per_image")
    out["bg_fp"] = float(weights @ run.fp_bg)
    for s in SIZES:
        if sizes is None:
            out[f"recall_{s}"] = math.nan
            continue
        gt, tp = sizes[s]
        total = float(weights @ gt)
        out[f"recall_{s}"] = float(weights @ tp) / total if total > 0 else math.nan
    return out


def per_run_values(runs: dict, masks: dict, weights: np.ndarray, ap: str = "all", sizes: dict | None = None) -> dict:
    """(level, seed, subset) -> metric dict, under one weight vector (the same for every run)."""
    sizes = sizes or {}
    return {(level, seed, s): run_metrics(runs[(level, seed)], weights * masks[s], ap, sizes.get((level, seed)))
            for (level, seed) in runs for s in SUBSETS}


def contrasts(v: dict, metric: str, seeds=SEEDS) -> dict:
    """Seed-averaged estimands from per-run values. bg_fp (a count) gets no DiD."""
    mean = lambda level, subset: float(np.mean([v[(level, s, subset)][metric] for s in seeds]))
    change = lambda subset: mean(LEVEL, subset) - mean(0, subset)
    out = {}
    for subset in SUBSETS:
        out[("cell_mean_L0", subset)] = mean(0, subset)
        out[("cell_mean_L40", subset)] = mean(LEVEL, subset)
        out[("change_L40_minus_L0", subset)] = change(subset)
    if metric not in COUNT_METRICS:
        out[("DiD", "E_exp vs E_unexp")] = change(EXP) - change(UNEXP)
        out[("DiD_multi_image", "E_exp vs E_unexp_multi")] = change(EXP) - change(UNEXP_MULTI)
    return out


ESTIMAND_LABEL = {"cell_mean_L0": "cell mean, clean (L0)", "cell_mean_L40": "cell mean, leaky (L40)",
                  "change_L40_minus_L0": "leaky - clean", "DiD": "difference-in-differences",
                  "DiD_multi_image": "difference-in-differences, multi-image scene groups only"}


def role(estimand: str, metric: str) -> str:
    if estimand == "DiD" and metric in PRIMARY:
        return "primary"
    if estimand == "DiD_multi_image" or metric in SIZE_METRICS:
        return "sensitivity"
    return "secondary"


def support(frame: dict, masks: dict, sizes: dict) -> dict:
    """Fixed design support per subset: scene groups, images and GT objects per size (no predictions)."""
    out = {}
    for name in SUBSETS:
        m = masks[name]
        out[name] = dict(groups=int(len(set(frame["group_of"][m > 0]))), images=int(m.sum()),
                         **{f"gt_{s}": int(m @ sizes[s][0]) for s in SIZES})
    e, u = out[EXP], out[UNEXP_MULTI]
    out["multi_image_DiD_sufficient"] = bool(min(e["groups"], u["groups"]) >= MIN_GROUPS_MULTI and
                                             min(e["gt_tiny"], u["gt_tiny"]) >= MIN_GT_SUPPORT)
    return out


def _subsets_of(estimand: str, subset: str) -> tuple:
    return {"DiD": (EXP, UNEXP), "DiD_multi_image": (EXP, UNEXP_MULTI)}.get(estimand, (subset,))


def support_flag(estimand: str, subset: str, metric: str, sup: dict | None) -> str:
    if sup is None:
        return ""
    if estimand == "DiD_multi_image" and not sup["multi_image_DiD_sufficient"]:
        return "insufficient multi-image strata: point estimate only"
    size = {"tiny_recall": "tiny", **{f"recall_{s}": s for s in SIZES}}.get(metric)
    if size and min(sup[s][f"gt_{size}"] for s in _subsets_of(estimand, subset)) < MIN_GT_SUPPORT:
        return f"sparse: < {MIN_GT_SUPPORT} {size} GT in a subset used"
    return ""


def per_seed_rows(point: dict, sup: dict | None = None) -> list[dict]:
    """Per-seed paired differences (L40 - L0, same seed) and per-seed DiD; then mean and SD."""
    rows = []
    for metric in METRICS:
        per = {seed: contrasts(point, metric, seeds=(seed,)) for seed in SEEDS}
        for key in per[SEEDS[0]]:
            if key[0].startswith("cell_mean"):
                continue
            values = [per[s][key] for s in SEEDS]
            finite = [x for x in values if np.isfinite(x)]
            rows.append(dict(estimand=key[0], subset=key[1], metric=metric, role=role(key[0], metric),
                             **{f"seed_{s}": per[s][key] for s in SEEDS},
                             mean=float(np.mean(finite)) if finite else math.nan,
                             sd=float(np.std(finite, ddof=1)) if len(finite) > 1 else math.nan,
                             min=float(min(finite)) if finite else math.nan,
                             max=float(max(finite)) if finite else math.nan,
                             same_sign_all_seeds=bool(finite and (all(x > 0 for x in finite) or all(x < 0 for x in finite))),
                             support_flag=support_flag(key[0], key[1], metric, sup)))
    return rows


def per_run_rows(point: dict) -> list[dict]:
    return [dict(level=level, seed=seed, subset=s, **{m: point[(level, seed, s)][m] for m in METRICS})
            for (level, seed, s) in sorted(point)]


def _percentiles(dist):
    return (float(np.percentile(dist, 2.5)), float(np.percentile(dist, 97.5))) if len(dist) else (math.nan, math.nan)


def bootstrap(runs: dict, masks: dict, frame: dict, *, draws: int, seed: int, ap: str = "all",
              sizes: dict | None = None, strata: np.ndarray | None = None, sup: dict | None = None):
    """Point estimates (unit weights) and two paired scene-group bootstraps with the same seed:
      ci95_*            sealed procedure: all 321 Validation groups resampled together;
      ci95_*_stratified pre-registered check: groups resampled within the strata of scene_strata().
    Pairing: in each draw ONE weight vector is applied to every run (clean and leaky, all seeds)
    and every subset, so each clean/leaky difference is taken on the same resampled scenes."""
    n = len(frame["names"])
    point = per_run_values(runs, masks, np.ones(n), ap, sizes)
    keys = [(m, k) for m in METRICS for k in contrasts(point, m)]
    estimates = {(m, k): contrasts(point, m)[k] for m, k in keys}
    n_scenes = len(frame["group_ids"])
    schemes = {"": lambda rng: sra.scene_bootstrap_weights(frame["scene"], n_scenes, rng)}
    if strata is not None:
        schemes["_stratified"] = lambda rng: stratified_bootstrap_weights(frame["scene"], strata, rng)
    samples = {}
    for tag, draw in schemes.items():
        rng = np.random.default_rng(seed)
        out = np.full((draws, len(keys)), np.nan)
        for d in range(draws):
            v = per_run_values(runs, masks, draw(rng), ap, sizes)
            cache = {m: contrasts(v, m) for m in METRICS}
            for j, (m, k) in enumerate(keys):
                out[d, j] = cache[m][k]
        samples[tag] = out
    rows = []
    for j, (m, (estimand, subset)) in enumerate(keys):
        row = dict(estimand=estimand, label=ESTIMAND_LABEL[estimand], subset=subset, metric=m,
                   role=role(estimand, m), estimate=estimates[(m, (estimand, subset))])
        for tag, out in samples.items():
            dist = out[:, j][np.isfinite(out[:, j])]
            low, high = _percentiles(dist)
            row.update({f"ci95_low{tag}": low, f"ci95_high{tag}": high, f"valid_draws{tag}": int(len(dist)),
                        f"interval_excludes_0{tag}": bool(len(dist) and not estimand.startswith("cell_mean")
                                                          and (low > 0 or high < 0))})
        row["support_flag"] = support_flag(estimand, subset, m, sup)
        rows.append(row)
    return point, rows


# ---------------------------------------------------------------- run verification
def verify_run(base: Path, level: int, seed: int, expected_train: list[str], dataset: Path) -> dict:
    """A run is usable only if COMPLETED at epoch 100, evaluated on Validation with last.pt, and
    trained on exactly the level's Train list (same set and order as leakage_injection.level_lists)."""
    state = json.loads((base / "state.json").read_text(encoding="utf-8"))
    evaluation = json.loads((base / "evaluation/val/evaluation.json").read_text(encoding="utf-8"))
    last = base / "run/weights/last.pt"
    problems = []
    if state.get("status") != "COMPLETED" or state.get("last_completed_epoch") != 100:
        problems.append("run not COMPLETED at epoch 100")
    if state.get("test_evaluated") or evaluation.get("test_evaluated"):
        problems.append("Test flag set")
    if evaluation.get("status") != "COMPLETED" or evaluation.get("split") != "val":
        problems.append("Validation evaluation not COMPLETED")
    if not last.is_file() or evaluation.get("checkpoint_sha256") != sha256(last):
        problems.append("evaluated checkpoint is not last.pt")
    settings = evaluation.get("settings", {})
    if settings.get("imgsz") != 960 or settings.get("operating_conf") != 0.25 or settings.get("matching_iou") != 0.5:
        problems.append("evaluation settings differ")
    lines = [l for l in (base / "runtime_data/train.txt").read_text(encoding="utf-8").splitlines() if l]
    want = [str(dataset / n) for n in expected_train]
    if [l.lower() for l in lines] != [w.lower() for w in want]:
        problems.append("Train list differs from the level's list")
    if json.loads((base / "session_identity.json").read_text(encoding="utf-8")).get("seed") != seed:
        problems.append("seed differs")
    return dict(run=str(base), level=level, seed=seed, train_images=len(lines), epochs=state.get("last_completed_epoch"),
                last_pt_sha256=sha256(last) if last.is_file() else None,
                predictions_sha256=sha256(base / "evaluation/val/predictions.jsonl"),
                compatible=not problems, problems=problems)


def load_runs(config: dict, manifest: list[dict], frame: dict, root: Path, dataset: Path, *, levels=(0, LEVEL)):
    """Verify every run, rebuild per-image outcomes from saved predictions, check them against the
    run's stored summary.json (sealed check), and return runs and size arrays keyed by (level, seed)."""
    runs, sizes, audit = {}, {}, []
    for level in levels:
        train = level_lists(manifest, level)[0]
        for seed in SEEDS:
            base = fd.run_dir(config, ARM, level, seed, root)
            check = verify_run(base, level, seed, train, dataset)
            audit.append(check)
            if not check["compatible"]:
                raise ValueError(f"Run not compatible: {check}")
            predictions, summary = fd.evaluation_files(base)
            records = sra.load_val_records(predictions)  # refuses any non-Validation record
            run = sra.build_run(f"{ARM}@L{level}", seed, records, frame["index"])
            sra.verify_point_estimates(run, json.loads(summary.read_text(encoding="utf-8")))
            runs[(level, seed)] = run
            sizes[(level, seed)] = size_arrays(records, frame["index"])
            if not np.allclose(sizes[(level, seed)]["tiny"][0], run.tiny_gt) or \
                    not np.allclose(sizes[(level, seed)]["tiny"][1], run.tiny_tp):
                raise ValueError("Size-stratified Tiny counts disagree with the sealed run data")
    return runs, sizes, audit


# ---------------------------------------------------------------- pre-training overlap report
def _sizes(rows: list[dict]) -> dict:
    out = {k: int(sum(int(r[k]) for r in rows)) for k in SIZES}
    out["objects"] = sum(out.values())
    out["images"] = len(rows)
    out["images_with_tiny"] = int(sum(int(r["tiny"]) > 0 for r in rows))
    out["negative_images"] = int(sum(int(r["objects"]) == 0 for r in rows))
    return out


def overlap_report(manifest: list[dict], dataset_rows: list[dict], *, embedding_index: list[dict] | None = None,
                   embeddings: np.ndarray | None = None, level: int = LEVEL) -> tuple[dict, list[dict]]:
    """Scene, object-size and near-duplicate overlap of the L0 and L{level} training sets with E.
    Uses only Train/Validation rows (the injection manifest has no Test row)."""
    if any(r["new_split"] not in ("train", "val") for r in manifest):
        raise ValueError("Injection manifest contains a non Train/Validation row")
    info = {r["image_sha256"]: r for r in dataset_rows if r["new_split"] in ("train", "val")}
    by_name = {r["new_relative_image"]: r for r in manifest}
    train0, evaluation, _ = level_lists(manifest, 0)
    trainp, _, _ = level_lists(manifest, level)
    exposed = set(exposed_groups(manifest, level))
    donors = [r for r in manifest if r["role"] == "D" and r["donor_from_level"] and int(r["donor_from_level"]) <= level]
    removed = [r for r in manifest if r["role"] == "train" and r["removed_from_level"] and int(r["removed_from_level"]) <= level]
    e_rows = [by_name[n] for n in evaluation]
    e_exp = [r for r in e_rows if r["scene_group_id"] in exposed]
    e_unexp = [r for r in e_rows if r["scene_group_id"] not in exposed]
    full = lambda rows: [info[r["image_sha256"]] for r in rows]
    s_donor, s_removed = _sizes(full(donors)), _sizes(full(removed))
    s_train0, s_trainp = _sizes(full([by_name[n] for n in train0])), _sizes(full([by_name[n] for n in trainp]))
    hashes_e = {r["image_sha256"] for r in e_rows}
    val_groups = {r["scene_group_id"] for r in manifest if r["new_split"] == "val"}
    multi = {g for g in val_groups if sum(r["scene_group_id"] == g for r in manifest if r["new_split"] == "val") > 1}
    report = dict(
        level=level, arm=ARM,
        train_images=dict(L0=len(train0), **{f"L{level}": len(trainp)}),
        evaluation_images=dict(E=len(e_rows), E_exp=len(e_exp), E_unexp=len(e_unexp),
                               E_exp_share=len(e_exp) / len(e_rows)),
        scene_groups=dict(validation=len(val_groups), multi_image_validation=len(multi), exposed=len(exposed),
                          exposed_share_of_validation=len(exposed) / len(val_groups),
                          exposed_share_of_multi_image=len(exposed) / len(multi),
                          E_groups_exposed=len({r["scene_group_id"] for r in e_exp}),
                          E_groups_unexposed=len({r["scene_group_id"] for r in e_unexp})),
        injected=dict(donor_images=len(donors), removed_train_images=len(removed),
                      donor_share_of_training=len(donors) / len(trainp)),
        evaluation_objects=dict(E=_sizes(full(e_rows)), E_exp=_sizes(full(e_exp)), E_unexp=_sizes(full(e_unexp))),
        donor_vs_removed=dict(donors=s_donor, removed=s_removed,
                              net_change_in_training={k: s_donor[k] - s_removed[k]
                                                      for k in (*SIZES, "objects", "images_with_tiny", "negative_images")}),
        training_objects=dict(L0=s_train0, **{f"L{level}": s_trainp},
                              relative_change={k: (s_trainp[k] - s_train0[k]) / s_train0[k] if s_train0[k] else math.nan
                                               for k in (*SIZES, "objects")}),
        exact_duplicates=dict(E_in_training_L0=len(hashes_e & {by_name[n]["image_sha256"] for n in train0}),
                              E_in_training_Lp=len(hashes_e & {by_name[n]["image_sha256"] for n in trainp}),
                              E_in_donor_pool=len(hashes_e & {r["image_sha256"] for r in manifest if r["role"] == "D"})),
    )
    group_rows = []
    for g in sorted(exposed):
        group_rows.append(dict(scene_group_id=g, donors=sum(r["scene_group_id"] == g for r in donors),
                               E_images=sum(r["scene_group_id"] == g for r in e_rows),
                               donor_from_level=min(int(r["donor_from_level"]) for r in donors if r["scene_group_id"] == g),
                               donor_tiny=sum(int(info[r["image_sha256"]]["tiny"]) for r in donors if r["scene_group_id"] == g),
                               E_tiny=sum(int(info[r["image_sha256"]]["tiny"]) for r in e_rows if r["scene_group_id"] == g)))
    if embeddings is not None:
        report["near_duplicates_cls"] = near_duplicates(embedding_index, embeddings, e_rows, e_exp,
                                                         [by_name[n] for n in train0], [by_name[n] for n in trainp])
    return report, group_rows


def near_duplicates(index_rows, vectors, e_rows, e_exp, train0, trainp) -> dict:
    """For every E image: max DINOv2 CLS cosine to any training image, clean vs leaky set.
    Embedding rows are looked up by image SHA-256 of Train/Validation images only."""
    row_of = {r["sha256"]: int(r["feature_row"]) for r in index_rows}
    pick = lambda rows: np.stack([np.asarray(vectors[row_of[r["image_sha256"]]], dtype=np.float32) for r in rows])
    e, t0, tp = pick(e_rows), pick(train0), pick(trainp)
    best0, bestp = (e @ t0.T).max(axis=1), (e @ tp.T).max(axis=1)
    exp_hashes = {x["image_sha256"] for x in e_exp}
    is_exp = np.array([r["image_sha256"] in exp_hashes for r in e_rows])
    used = {r["image_sha256"] for r in (*e_rows, *train0, *trainp)}
    out = dict(descriptor="DINOv2 ViT-B/14 CLS, L2-normalized (Clean_v2 release embeddings)",
               rows_read=len(used), test_rows_read=0)
    for name, mask in (("E_exp", is_exp), ("E_unexp", ~is_exp), ("E", np.ones(len(e), bool))):
        part = {}
        for tag, best in (("clean_L0", best0), ("leaky_L40", bestp)):
            b = best[mask]
            part[tag] = dict(median=float(np.median(b)), p90=float(np.percentile(b, 90)), max=float(b.max()),
                             **{f"share_ge_{t:.2f}": float(np.mean(b >= t)) for t in COSINE_THRESHOLDS})
        part["images_whose_max_cosine_increased"] = int(np.sum(bestp[mask] > best0[mask] + 1e-6))
        out[name] = part
    return out


def write_csv(path: Path, rows: list[dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]) if rows else ["empty"])
        writer.writeheader()
        writer.writerows(rows)
