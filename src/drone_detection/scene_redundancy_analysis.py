"""Phase 0 diagnostic: does scene redundancy relate to detector errors on Clean_v2 Validation?

Read-only over the frozen epoch-100 Validation predictions of the nine controlled runs
(E0@960, E1-P2@960, E0@1280 x seeds 17/42/123). No training, no inference, and the
locked Test split is never read: every record must declare split == "val".

Outputs (all DIAGNOSTIC, exploratory, Validation-only):
  * Train scene-redundancy profile (group sizes, Tiny share by group size).
  * Per-scene metrics per run and per arm, and the concentration of P2's extra FPs.
  * Micro (image-pooled) versus scene-macro metrics.
  * Paired scene-group bootstrap CIs for arm means and arm contrasts.
  * "Train exposure" of each Val image (DINOv2 CLS similarity to Train) and
    metrics by exposure tercile, with bootstrap CIs.

Point estimates are checked against the evaluator (paper_metrics.evaluate_records) and
the stored summary.json of each run; any disagreement aborts the analysis.
"""
from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from .data_audit import digest
from .paper_common import PROJECT_ROOT, pin_release, read_csv, write_csv, write_json
from .paper_metrics import evaluate_records, match

DATASET = PROJECT_ROOT / "02_datasets" / "DUT_Anti_UAV_Clean_v2"
OUTPUT = PROJECT_ROOT / "06_results" / "scene_redundancy_phase0_20261203"
SEEDS = (17, 42, 123)
ARMS = (
    ("E0_960", "04_experiments/controlled_yolo26_v3/E0_Y26"),
    ("E1_P2_960", "04_experiments/controlled_yolo26_v3/E1_Y26_P2"),
    ("E0_1280", "04_experiments/controlled_yolo26_resolution_v1/E0_Y26_1280"),
)
CONTRASTS = (("E1_P2_960", "E0_960"), ("E0_1280", "E0_960"), ("E0_1280", "E1_P2_960"))
IOUS = tuple(i / 100 for i in range(50, 96, 5))
OPERATING_CONF = 0.25
MATCHING_IOU = 0.5
OPERATING_METRICS = ("recall", "precision", "tiny_recall", "fp_per_image", "bg_fp_per_image")
AP_METRICS = ("mAP50", "mAP50_95")
EXPOSURE_BINS = ("low", "mid", "high")


# ---------------------------------------------------------------- data loading
def load_scene_table(dataset: Path = DATASET):
    """Map (split, new_filename) -> scene/old id, plus Train scene-group sizes."""
    rows = read_csv(dataset / "split_assignment.csv")
    table = {(r["new_split"], r["new_filename"]): r for r in rows}
    train_sizes: dict[str, int] = {}
    for r in rows:
        if r["new_split"] == "train":
            train_sizes[r["scene_group_id"]] = train_sizes.get(r["scene_group_id"], 0) + 1
    return rows, table, train_sizes


def load_val_records(path: Path):
    records = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    bad = {r.get("split") for r in records} - {"val"}
    if bad:
        raise ValueError(f"Phase 0 is Validation-only; refusing records with split {sorted(map(str, bad))}")
    return records


# ---------------------------------------------------------------- per-run data
@dataclass
class RunData:
    arm: str
    seed: int
    gt: np.ndarray
    tp: np.ndarray
    fp: np.ndarray
    fn: np.ndarray
    fp_bg: np.ndarray
    tiny_gt: np.ndarray
    tiny_tp: np.ndarray
    ap_tables: list = field(default_factory=list)  # per IoU: (image index, hit) in rank order
    summary: dict = field(default_factory=dict)
    fp_boxes: dict = field(default_factory=dict)  # image -> [(box, geometric subtype)] at the operating point


def build_run(arm: str, seed: int, records, image_index: dict[str, int]) -> RunData:
    """Per-image outcomes on the global Val image order, plus ranked AP tables."""
    n = len(image_index)
    if len(records) != n or {r["image"] for r in records} != set(image_index):
        raise ValueError(f"{arm} seed {seed}: Val image set differs from the frozen Val split")
    summary, _, objects, per_image = evaluate_records(records, confidence=OPERATING_CONF, matching_iou=MATCHING_IOU)
    arrays = {k: np.zeros(n) for k in ("gt", "tp", "fp", "fn", "fp_bg", "tiny_gt", "tiny_tp")}
    fp_boxes: dict[str, list] = {}
    for row in per_image:
        i = image_index[row["image"]]
        for key, col in (("gt", "GT"), ("tp", "TP"), ("fp", "FP"), ("fn", "FN")):
            arrays[key][i] = row[col]
    for obj in objects:
        i = image_index[obj["image"]]
        if obj["kind"] == "PRED":
            fp_boxes.setdefault(obj["image"], []).append((obj["box"], obj["fp_subtype"]))
            arrays["fp_bg"][i] += obj["fp_subtype"] == "Background"
        elif obj["kind"] == "GT" and obj["size"] == "Tiny":
            arrays["tiny_gt"][i] += 1
            arrays["tiny_tp"][i] += obj["status"] == "TP"
    run = RunData(arm, seed, summary=summary, fp_boxes=fp_boxes, **arrays)
    # Rank order identical to paper_metrics.average_precision: (-confidence, record number, prediction index).
    for iou in IOUS:
        ranked = []
        for number, r in enumerate(records):
            hits, _, _ = match(r["predictions"], r["targets"], iou)
            ranked.extend((p["confidence"], number, k, image_index[r["image"]], int(k in hits))
                          for k, p in enumerate(r["predictions"]))
        ranked.sort(key=lambda t: (-t[0], t[1], t[2]))
        run.ap_tables.append((np.array([t[3] for t in ranked], dtype=np.int64),
                              np.array([t[4] for t in ranked], dtype=float)))
    return run


# ---------------------------------------------------------------- weighted metrics
def weighted_ap(image_idx: np.ndarray, hit: np.ndarray, weights: np.ndarray, total: float) -> float:
    """101-point envelope AP where image i counts weights[i] times (scene bootstrap multiplicity)."""
    if total <= 0:
        return math.nan
    w = weights[image_idx]
    keep = w > 0
    w, h = w[keep], hit[keep]
    if not len(w):
        return 0.0
    tp = np.cumsum(w * h)
    recall = tp / total
    precision = tp / np.cumsum(w)
    envelope = np.maximum.accumulate(precision[::-1])[::-1]
    first = np.searchsorted(recall, np.arange(101) / 100, side="left")
    values = np.where(first < len(recall), envelope[np.minimum(first, len(recall) - 1)], 0.0)
    return float(values.sum() / 101)


def _ratio(a: float, b: float) -> float:
    return a / b if b > 0 else math.nan


def weighted_metrics(run: RunData, weights: np.ndarray, *, with_ap: bool = True) -> dict:
    s = {k: float(weights @ getattr(run, k)) for k in ("gt", "tp", "fp", "fp_bg", "tiny_gt", "tiny_tp")}
    images = float(weights.sum())
    out = dict(recall=_ratio(s["tp"], s["gt"]), precision=_ratio(s["tp"], s["tp"] + s["fp"]),
               tiny_recall=_ratio(s["tiny_tp"], s["tiny_gt"]), fp_per_image=_ratio(s["fp"], images),
               bg_fp_per_image=_ratio(s["fp_bg"], images))
    if with_ap:
        aps = [weighted_ap(idx, hit, weights, s["gt"]) for idx, hit in run.ap_tables]
        out.update(mAP50=aps[0], mAP50_95=float(np.mean(aps)))
    return out


def verify_point_estimates(run: RunData, stored_summary: dict, tolerance: float = 1e-9) -> None:
    ones = np.ones(len(run.gt))
    mine = weighted_metrics(run, ones)
    for key in ("recall", "precision", "mAP50", "mAP50_95"):
        for reference in (run.summary, stored_summary):
            if abs(mine[key] - reference[key]) > tolerance:
                raise ValueError(f"{run.arm} seed {run.seed}: {key} {mine[key]} != evaluator {reference[key]}")
    if abs(mine["tiny_recall"] - stored_summary["recall_by_size"]["Tiny"]["recall"]) > tolerance:
        raise ValueError(f"{run.arm} seed {run.seed}: Tiny recall disagrees with summary.json")
    if int(run.fp_bg.sum()) != stored_summary["fp_subtype_counts"]["Background"]:
        raise ValueError(f"{run.arm} seed {run.seed}: Background FP count disagrees with summary.json")


# ---------------------------------------------------------------- bootstrap
def scene_bootstrap_weights(scene_of_image: np.ndarray, n_scenes: int, rng: np.random.Generator) -> np.ndarray:
    counts = np.bincount(rng.integers(0, n_scenes, n_scenes), minlength=n_scenes)
    return counts[scene_of_image].astype(float)


def arm_means(runs: dict, weights: np.ndarray, *, with_ap: bool) -> dict:
    out = {}
    for arm, _ in ARMS:
        values = [weighted_metrics(runs[(arm, s)], weights, with_ap=with_ap) for s in SEEDS]
        out[arm] = {k: float(np.mean([v[k] for v in values])) for k in values[0]}
    return out


def bootstrap(runs: dict, scene_of_image: np.ndarray, n_scenes: int, masks: dict[str, np.ndarray],
              draws: int, seed: int) -> list[dict]:
    """Paired scene-group bootstrap; the same scene draw is applied to every run and subset."""
    rng = np.random.default_rng(seed)
    point = {name: arm_means(runs, mask.astype(float), with_ap=name == "all") for name, mask in masks.items()}
    samples = {name: [] for name in masks}
    for _ in range(draws):
        w = scene_bootstrap_weights(scene_of_image, n_scenes, rng)
        for name, mask in masks.items():
            samples[name].append(arm_means(runs, w * mask, with_ap=name == "all"))
    rows = []
    for name in masks:
        metrics = OPERATING_METRICS + (AP_METRICS if name == "all" else ())
        targets = [(arm, None) for arm, _ in ARMS] + list(CONTRASTS)
        for a, b in targets:
            label = a if b is None else f"{a} - {b}"
            for m in metrics:
                est = point[name][a][m] - (point[name][b][m] if b else 0)
                dist = np.array([s[a][m] - (s[b][m] if b else 0) for s in samples[name]])
                dist = dist[np.isfinite(dist)]
                rows.append(dict(subset=name, quantity=label, metric=m, estimate=est,
                                 ci95_low=float(np.percentile(dist, 2.5)), ci95_high=float(np.percentile(dist, 97.5)),
                                 share_draws_above_zero=float((dist > 0).mean()) if b else "",
                                 valid_draws=len(dist)))
    return rows


# ---------------------------------------------------------------- exposure
def train_exposure(dataset: Path, val_old_ids: list[str], train_old_ids: list[str], train_group_of: dict[str, str],
                   train_sizes: dict[str, int], k: int):
    index = {r["image"]: int(r["feature_row"]) for r in read_csv(dataset / "embedding_image_index.csv")}
    vectors = np.load(dataset / "embedding_vectors_cls.npy")
    val = vectors[[index[i] for i in val_old_ids]]
    train = vectors[[index[i] for i in train_old_ids]]
    sims = val @ train.T  # vectors are L2-normalized: cosine similarity
    top = np.partition(sims, -k, axis=1)[:, -k:]
    nearest = sims.argmax(axis=1)
    return dict(exposure_topk_mean=top.mean(axis=1), nn_similarity=sims.max(axis=1),
                nn_train_scene=[train_group_of[train_old_ids[j]] for j in nearest],
                nn_train_scene_size=np.array([train_sizes[train_group_of[train_old_ids[j]]] for j in nearest]))


# ---------------------------------------------------------------- summaries
def train_redundancy_profile(rows) -> dict:
    train = [r for r in rows if r["new_split"] == "train"]
    sizes: dict[str, int] = {}
    for r in train:
        sizes[r["scene_group_id"]] = sizes.get(r["scene_group_id"], 0) + 1
    c = np.array(sorted(sizes.values(), reverse=True))
    big = [r for r in train if sizes[r["scene_group_id"]] >= 50]
    small = [r for r in train if sizes[r["scene_group_id"]] < 50]
    tiny_share = lambda rs: sum(int(r["tiny"]) for r in rs) / max(1, sum(int(r["objects"]) for r in rs))
    weighting = {}
    for alpha in (0.0, 0.5, 1.0):
        w = c ** (1 - alpha)  # total sampling mass of a group of size n under w_i = n^-alpha
        weighting[str(alpha)] = dict(top10_groups_share=float(w[:10].sum() / w.sum()),
                                     singleton_groups_share=float(w[c == 1].sum() / w.sum()))
    return dict(images=len(train), scene_groups=len(c), singleton_groups=int((c == 1).sum()),
                largest_groups=c[:15].tolist(), median_group_size=float(np.median(c)),
                top10_groups_image_share=float(c[:10].sum() / c.sum()),
                top10pct_groups_image_share=float(c[:max(1, len(c) // 10)].sum() / c.sum()),
                tiny_share_groups_ge50=tiny_share(big), images_groups_ge50=len(big),
                tiny_share_groups_lt50=tiny_share(small), images_groups_lt50=len(small),
                naive_inverse_size_weighting=weighting,
                note="Naive n^-alpha weighting shifts mass toward small groups, which hold far fewer Tiny objects; "
                     "a Phase 1 sampler must normalise within size strata to avoid confounding redundancy with size.")


def per_scene_tables(runs: dict, scenes: list[str], scene_of_image: np.ndarray, exposure: np.ndarray):
    per_run, per_scene = [], []
    n_scenes = len(scenes)
    agg = lambda x: np.bincount(scene_of_image, weights=x, minlength=n_scenes)
    images = np.bincount(scene_of_image, minlength=n_scenes)
    mean_exposure = agg(exposure) / images
    arm_totals = {}
    for (arm, seed), run in runs.items():
        t = {k: agg(getattr(run, k)) for k in ("gt", "tp", "fp", "fn", "fp_bg", "tiny_gt", "tiny_tp")}
        arm_totals.setdefault(arm, []).append(t)
        for g in range(n_scenes):
            per_run.append(dict(arm=arm, seed=seed, scene_group_id=scenes[g], images=int(images[g]),
                                **{k: int(t[k][g]) for k in t}))
    mean = {arm: {k: np.mean([t[k] for t in ts], axis=0) for k in ts[0]} for arm, ts in arm_totals.items()}
    for g in range(n_scenes):
        row = dict(scene_group_id=scenes[g], images=int(images[g]), GT=int(mean["E0_960"]["gt"][g]),
                   tiny_GT=int(mean["E0_960"]["tiny_gt"][g]), mean_train_exposure=float(mean_exposure[g]))
        for arm in mean:
            m = mean[arm]
            row[f"{arm}_recall"] = _ratio(m["tp"][g], m["gt"][g])
            row[f"{arm}_tiny_recall"] = _ratio(m["tiny_tp"][g], m["tiny_gt"][g])
            row[f"{arm}_FP"] = float(m["fp"][g])
            row[f"{arm}_bg_FP"] = float(m["fp_bg"][g])
        row["delta_bg_FP_E1_minus_E0"] = row["E1_P2_960_bg_FP"] - row["E0_960_bg_FP"]
        row["delta_tiny_recall_E1_minus_E0"] = row["E1_P2_960_tiny_recall"] - row["E0_960_tiny_recall"]
        per_scene.append(row)
    return per_run, per_scene


def micro_macro(per_scene: list[dict]) -> list[dict]:
    """Scene-macro: every Val scene group weighs equally (scenes without the relevant GT are skipped)."""
    rows = []
    for arm, _ in ARMS:
        recall = [r[f"{arm}_recall"] for r in per_scene if r["GT"] > 0]
        tiny = [r[f"{arm}_tiny_recall"] for r in per_scene if r["tiny_GT"] > 0]
        fp = [r[f"{arm}_FP"] / r["images"] for r in per_scene]
        rows.append(dict(arm=arm, macro_recall=float(np.mean(recall)), macro_tiny_recall=float(np.mean(tiny)),
                         macro_fp_per_image=float(np.mean(fp)), scenes_with_gt=len(recall), scenes_with_tiny=len(tiny)))
    return rows


def concentration(per_scene: list[dict]) -> dict:
    delta = np.array([r["delta_bg_FP_E1_minus_E0"] for r in per_scene])
    positive = np.sort(delta[delta > 0])[::-1]
    total = positive.sum()
    order = sorted(per_scene, key=lambda r: -r["delta_bg_FP_E1_minus_E0"])
    return dict(net_delta_bg_FP=float(delta.sum()), positive_delta_sum=float(total),
                scenes_with_increase=int((delta > 0).sum()), scenes_with_decrease=int((delta < 0).sum()),
                top5_share_of_increase=float(positive[:5].sum() / total) if total else None,
                scenes_for_half_of_increase=int(np.searchsorted(np.cumsum(positive), total / 2) + 1) if total else None,
                top_scenes=[dict(scene_group_id=r["scene_group_id"], images=r["images"],
                                 delta_bg_FP=r["delta_bg_FP_E1_minus_E0"],
                                 mean_train_exposure=r["mean_train_exposure"]) for r in order[:10]])


def spearman(x, y) -> dict:
    from scipy.stats import spearmanr
    x, y = np.asarray(x, float), np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y)
    rho, p = spearmanr(x[ok], y[ok])
    return dict(rho=float(rho), p_value_uncorrected=float(p), n_scenes=int(ok.sum()))


# ---------------------------------------------------------------- unique FP sites
SITE_IOU = 0.2
SITE_KINDS = ("all", "Background")


def cluster_sites(frames: list[list], link_iou: float = SITE_IOU) -> list[int]:
    """Greedy spatial linking of FP boxes across the ordered images of one scene.

    frames: per image (in filename order) a list of boxes. A box joins the first site whose most
    recent box overlaps it with IoU >= link_iou (the site box is then updated, which follows slow
    camera drift); otherwise it opens a new site. Returns the number of FPs per site.
    """
    from .metrics import calculate_iou
    last, sizes = [], []
    for boxes in frames:
        claimed = set()
        for box in boxes:
            best = max(((calculate_iou(box, b), s) for s, b in enumerate(last) if s not in claimed), default=(0, -1))
            if best[1] >= 0 and best[0] >= link_iou:
                s = best[1]
                last[s] = box
                sizes[s] += 1
            else:
                s = len(last)
                last.append(box)
                sizes.append(1)
            claimed.add(s)
    return sizes


def fp_site_table(runs: dict, val_names: list[str], scene_of_image: np.ndarray, n_scenes: int):
    """Per run and FP kind: arrays of (FP count, site count) per Val scene, plus per-scene rows."""
    members = [[] for _ in range(n_scenes)]
    for i, name in enumerate(val_names):  # val_names is sorted: filename order inside each scene
        members[scene_of_image[i]].append(name)
    table, rows = {}, []
    for (arm, seed), run in runs.items():
        for kind in SITE_KINDS:
            fps, sites, persistent = np.zeros(n_scenes), np.zeros(n_scenes), np.zeros(n_scenes)
            for g, names in enumerate(members):
                frames = [[b for b, t in run.fp_boxes.get(n, []) if kind == "all" or t == kind] for n in names]
                sizes = cluster_sites(frames)
                fps[g], sites[g], persistent[g] = sum(sizes), len(sizes), sum(s >= 5 for s in sizes)
            table[(arm, seed, kind)] = dict(fp=fps, sites=sites, persistent=persistent)
    return table


def site_bootstrap(table: dict, images_per_scene: np.ndarray, draws: int, seed: int) -> list[dict]:
    """Sites per 100 images: arm means (3 seeds) and contrasts, paired scene bootstrap."""
    n = len(images_per_scene)

    def values(c):
        imgs = float(c @ images_per_scene)
        out = {}
        for kind in SITE_KINDS:
            for stat in ("fp", "sites", "persistent"):
                for arm, _ in ARMS:
                    out[(kind, stat, arm)] = float(np.mean([c @ table[(arm, s, kind)][stat] for s in SEEDS])) / imgs * 100
        return out

    point = values(np.ones(n))
    rng = np.random.default_rng(seed)
    samples = [values(np.bincount(rng.integers(0, n, n), minlength=n).astype(float)) for _ in range(draws)]
    rows = []
    for kind in SITE_KINDS:
        for stat in ("fp", "sites", "persistent"):
            for a, b in [(arm, None) for arm, _ in ARMS] + list(CONTRASTS):
                get = lambda v: v[(kind, stat, a)] - (v[(kind, stat, b)] if b else 0)
                dist = np.array([get(s) for s in samples])
                rows.append(dict(fp_kind=kind, statistic=f"{stat}_per_100_images", quantity=a if b is None else f"{a} - {b}",
                                 estimate=get(point), ci95_low=float(np.percentile(dist, 2.5)),
                                 ci95_high=float(np.percentile(dist, 97.5)),
                                 share_draws_above_zero=float((dist > 0).mean()) if b else ""))
    return rows


def site_raw_counts(table: dict) -> list[dict]:
    rows = []
    for kind in SITE_KINDS:
        for arm, _ in ARMS:
            per_seed = {s: table[(arm, s, kind)] for s in SEEDS}
            rows.append(dict(fp_kind=kind, arm=arm,
                             **{f"fp_seed{s}": int(v["fp"].sum()) for s, v in per_seed.items()},
                             **{f"sites_seed{s}": int(v["sites"].sum()) for s, v in per_seed.items()},
                             **{f"persistent_sites_seed{s}": int(v["persistent"].sum()) for s, v in per_seed.items()},
                             fp_mean=float(np.mean([v["fp"].sum() for v in per_seed.values()])),
                             sites_mean=float(np.mean([v["sites"].sum() for v in per_seed.values()])),
                             sites_sd=float(np.std([v["sites"].sum() for v in per_seed.values()], ddof=1)),
                             persistent_sites_mean=float(np.mean([v["persistent"].sum() for v in per_seed.values()]))))
    return rows


# ---------------------------------------------------------------- report
def _fmt(v, pct=True):
    return "n/a" if v is None or (isinstance(v, float) and not math.isfinite(v)) else (f"{100 * v:.2f}" if pct else f"{v:.4f}")


def write_report(output: Path, ctx: dict) -> None:
    tr, conc, ci = ctx["train"], ctx["concentration"], ctx["bootstrap"]
    pick = lambda subset, q, m: next(r for r in ci if r["subset"] == subset and r["quantity"] == q and r["metric"] == m)
    pct = {"fp_per_image", "bg_fp_per_image"}
    line = lambda r: (f"{_fmt(r['estimate'], r['metric'] not in pct)} "
                      f"[{_fmt(r['ci95_low'], r['metric'] not in pct)}, {_fmt(r['ci95_high'], r['metric'] not in pct)}]")
    md = [
        "# Phase 0: Scene redundancy and detector errors (Clean_v2 Validation)",
        "",
        f"Generated {ctx['created']}. **DIAGNOSTIC / exploratory.** Validation only (1,827 images); Test was not read. "
        "No training or inference. Point estimates verified against `paper_metrics.evaluate_records` and each run's `summary.json`.",
        "",
        "Rates in %, FP rates per image. Brackets: 95% paired scene-group bootstrap percentile interval "
        f"({ctx['draws']} draws, seed {ctx['seed']}); the three seeds are averaged inside each draw.",
        "",
        "## 1. Train redundancy",
        "",
        f"- {tr['images']} Train images in {tr['scene_groups']} scene groups ({tr['singleton_groups']} singletons; "
        f"largest {tr['largest_groups'][:5]}).",
        f"- Top 10% of groups hold {100 * tr['top10pct_groups_image_share']:.1f}% of Train images.",
        f"- Tiny share of objects: {100 * tr['tiny_share_groups_ge50']:.1f}% in groups >=50 images "
        f"({tr['images_groups_ge50']} images) vs {100 * tr['tiny_share_groups_lt50']:.1f}% in smaller groups "
        f"({tr['images_groups_lt50']} images). Redundancy and object size are confounded.",
        "- Sampling mass of singleton groups under naive n^-alpha weighting: "
        + ", ".join(f"alpha={a}: {100 * v['singleton_groups_share']:.1f}%" for a, v in tr["naive_inverse_size_weighting"].items()) + ".",
        "",
        "## 2. Arm contrasts, whole Validation",
        "",
        "| Metric | E1-P2 - E0 | E0@1280 - E0 | E0@1280 - E1-P2 |",
        "| --- | --- | --- | --- |",
    ]
    for m in AP_METRICS + OPERATING_METRICS:
        md.append(f"| {m} | " + " | ".join(line(pick("all", f"{a} - {b}", m)) for a, b in CONTRASTS) + " |")
    md += ["", "## 3. Micro vs scene-macro", "", "| Arm | micro recall | macro recall | micro Tiny recall | macro Tiny recall | macro FP/img |",
           "| --- | --- | --- | --- | --- | --- |"]
    for r in ctx["macro"]:
        micro = ctx["micro"][r["arm"]]
        md.append(f"| {r['arm']} | {_fmt(micro['recall'])} | {_fmt(r['macro_recall'])} | {_fmt(micro['tiny_recall'])} | "
                  f"{_fmt(r['macro_tiny_recall'])} | {_fmt(r['macro_fp_per_image'], False)} |")
    md += ["", "## 4. Where does P2's extra geometric-background FP come from?", "",
           f"- Net change in Background FP (E1 - E0, mean over seeds): {conc['net_delta_bg_FP']:+.2f}; "
           f"{conc['scenes_with_increase']} scenes increase, {conc['scenes_with_decrease']} decrease.",
           f"- Top 5 scenes carry {_fmt(conc['top5_share_of_increase'])}% of the increase; "
           f"{conc['scenes_for_half_of_increase']} scenes carry half of it.", "",
           "| Scene | Images | delta Background FP | Mean Train exposure |", "| --- | --- | --- | --- |"]
    for s in conc["top_scenes"]:
        md.append(f"| {s['scene_group_id']} | {s['images']} | {s['delta_bg_FP']:+.2f} | {s['mean_train_exposure']:.3f} |")
    md += ["", "## 5. Errors by Train exposure (DINOv2 CLS, mean of top-"
           f"{ctx['k']} cosine similarities to Train)", "",
           f"Tercile cut points: {', '.join(f'{c:.4f}' for c in ctx['cuts'])}. Image counts: "
           + ", ".join(f"{b}={n}" for b, n in ctx["bin_counts"].items()) + ".", "",
           "| Metric | Quantity | low | mid | high | low - high |", "| --- | --- | --- | --- | --- | --- |"]
    for m in OPERATING_METRICS:
        for q in ("E0_960", "E1_P2_960 - E0_960", "E0_1280 - E0_960"):
            cells = [line(pick(b, q, m)) for b in EXPOSURE_BINS]
            md.append(f"| {m} | {q} | " + " | ".join(cells) + f" | {line(pick('low_minus_high', q, m))} |")
    md += ["", "## 6. Scene-level rank correlations (Spearman, uncorrected, exploratory)", ""]
    for name, r in ctx["correlations"].items():
        md.append(f"- {name}: rho = {r['rho']:+.3f}, p = {r['p_value_uncorrected']:.3g}, n = {r['n_scenes']} scenes")
    md += ["", "## 7. Unique false-positive sites (added after the visual review of Section 4)", "",
           f"Within each Val scene, operating-point FP boxes are linked across images in filename order when IoU >= {SITE_IOU} "
           "with a site's most recent box. A site is one physical place that keeps firing; a persistent site has >= 5 FPs. "
           "Filename order only approximates frame order and camera motion splits sites, so site counts are an upper bound "
           "on distinct distractors. This section was defined after seeing Sections 1-6 and the panels: post hoc.", "",
           "| FP kind | Arm | FP (mean of seeds) | Sites (mean ± SD) | Persistent sites | FP per site |", "| --- | --- | --- | --- | --- | --- |"]
    for r in ctx["site_counts"]:
        md.append(f"| {r['fp_kind']} | {r['arm']} | {r['fp_mean']:.1f} | {r['sites_mean']:.1f} ± {r['sites_sd']:.1f} | "
                  f"{r['persistent_sites_mean']:.1f} | {r['fp_mean'] / r['sites_mean']:.2f} |")
    md += ["", "Per 100 Val images, 95% paired scene bootstrap:", "",
           "| FP kind | Statistic | E1-P2 - E0 | E0@1280 - E0 | E0@1280 - E1-P2 |", "| --- | --- | --- | --- | --- |"]
    for kind in SITE_KINDS:
        for stat in ("fp_per_100_images", "sites_per_100_images", "persistent_per_100_images"):
            cells = []
            for a, b in CONTRASTS:
                r = next(x for x in ctx["site_ci"] if x["fp_kind"] == kind and x["statistic"] == stat and x["quantity"] == f"{a} - {b}")
                cells.append(f"{r['estimate']:+.2f} [{r['ci95_low']:+.2f}, {r['ci95_high']:+.2f}]")
            md.append(f"| {kind} | {stat} | " + " | ".join(cells) + " |")
    md += ["", "## Reading guide (written before the results were generated)", "",
           "- Phase 1 (scene-balanced sampler) is motivated if the low-exposure tercile shows clearly worse E0 recall/Tiny recall or "
           "higher Background FP than the high tercile (interval excluding 0), or if P2's extra Background FP concentrates in low-exposure images.",
           "- If errors do not depend on exposure, redundancy is unlikely to be the bottleneck; report this as a negative diagnostic.",
           "- All findings are exploratory: one Validation population that was already used for model comparison, "
           "a DINOv2 proxy that also sees the object, and Val scene groups that are disjoint from Train by construction "
           "(exposure measures background similarity, not same-scene memorisation). They do not replace a controlled Phase 1/2 run.",
           "- `Background` FP means IoU = 0 with every GT (geometric), not a semantically verified background detection.", ""]
    (output / "report.md").write_text("\n".join(md), encoding="utf-8")


# ---------------------------------------------------------------- main
def run(output: Path = OUTPUT, *, draws: int = 2000, seed: int = 20261203, k: int = 20, dataset: Path = DATASET) -> dict:
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    release = pin_release(dataset)
    rows, table, train_sizes = load_scene_table(dataset)
    val_rows = sorted((r for r in rows if r["new_split"] == "val"), key=lambda r: r["new_filename"])
    image_index = {r["new_filename"]: i for i, r in enumerate(val_rows)}
    scenes = sorted({r["scene_group_id"] for r in val_rows})
    scene_id = {s: g for g, s in enumerate(scenes)}
    scene_of_image = np.array([scene_id[r["scene_group_id"]] for r in val_rows])
    if set(scenes) & set(train_sizes):
        raise ValueError("A Val scene group also occurs in Train; the frozen release says this cannot happen")

    runs, inputs = {}, []
    for arm, root in ARMS:
        for s in SEEDS:
            folder = PROJECT_ROOT / root / f"seed_{s}" / "evaluation" / "val"
            records = load_val_records(folder / "predictions.jsonl")
            for r in records:
                if r["scene_group_id"] != table[("val", r["image"])]["scene_group_id"]:
                    raise ValueError(f"Scene id mismatch for {r['image']}")
            data = build_run(arm, s, records, image_index)
            verify_point_estimates(data, json.loads((folder / "summary.json").read_text(encoding="utf-8")))
            runs[(arm, s)] = data
            inputs.append(dict(arm=arm, seed=s, predictions=str((folder / "predictions.jsonl").relative_to(PROJECT_ROOT).as_posix()),
                               sha256=digest(folder / "predictions.jsonl")))

    train_rows = [r for r in rows if r["new_split"] == "train"]
    exp = train_exposure(dataset, [r["image"] for r in val_rows], [r["image"] for r in train_rows],
                         {r["image"]: r["scene_group_id"] for r in train_rows}, train_sizes, k)
    exposure = exp["exposure_topk_mean"]
    cuts = np.quantile(exposure, [1 / 3, 2 / 3])
    bins = np.digitize(exposure, cuts)
    masks = {"all": np.ones(len(val_rows))}
    masks.update({name: (bins == b).astype(float) for b, name in enumerate(EXPOSURE_BINS)})

    ci = bootstrap(runs, scene_of_image, len(scenes), masks, draws, seed)
    ci += low_minus_high(runs, scene_of_image, len(scenes), masks, draws, seed)

    per_run, per_scene = per_scene_tables(runs, scenes, scene_of_image, exposure)
    macro = micro_macro(per_scene)
    micro = arm_means(runs, masks["all"], with_ap=False)
    conc = concentration(per_scene)
    with_tiny = [r for r in per_scene if r["tiny_GT"] >= 5]
    correlations = {
        "exposure vs E0 recall (scenes with GT)": spearman([r["mean_train_exposure"] for r in per_scene if r["GT"]],
                                                         [r["E0_960_recall"] for r in per_scene if r["GT"]]),
        "exposure vs E0 Background FP per image": spearman([r["mean_train_exposure"] for r in per_scene],
                                                           [r["E0_960_bg_FP"] / r["images"] for r in per_scene]),
        "exposure vs P2 delta Background FP per image": spearman([r["mean_train_exposure"] for r in per_scene],
                                                                 [r["delta_bg_FP_E1_minus_E0"] / r["images"] for r in per_scene]),
        "exposure vs P2 delta Tiny recall (scenes with >=5 Tiny GT)": spearman([r["mean_train_exposure"] for r in with_tiny],
                                                                               [r["delta_tiny_recall_E1_minus_E0"] for r in with_tiny]),
    }
    train = train_redundancy_profile(rows)
    site_table = fp_site_table(runs, [r["new_filename"] for r in val_rows], scene_of_image, len(scenes))
    site_ci = site_bootstrap(site_table, np.bincount(scene_of_image, minlength=len(scenes)).astype(float), draws, seed)
    site_counts = site_raw_counts(site_table)
    site_scene_rows = [dict(scene_group_id=scenes[g], arm=arm, seed=s, fp_kind=kind, fp=int(v["fp"][g]),
                            sites=int(v["sites"][g]), persistent_sites=int(v["persistent"][g]))
                       for (arm, s, kind), v in site_table.items() for g in range(len(scenes)) if v["fp"][g]]

    write_csv(output / "fp_sites_counts.csv", site_counts, list(site_counts[0]))
    write_csv(output / "fp_sites_bootstrap_ci.csv", site_ci, list(site_ci[0]))
    write_csv(output / "fp_sites_per_scene.csv", site_scene_rows, list(site_scene_rows[0]))
    write_json(output / "train_redundancy.json", train)
    write_csv(output / "val_image_exposure.csv",
              [dict(image=r["new_filename"], scene_group_id=r["scene_group_id"], exposure_topk_mean=float(exposure[i]),
                    nn_similarity=float(exp["nn_similarity"][i]), nn_train_scene=exp["nn_train_scene"][i],
                    nn_train_scene_size=int(exp["nn_train_scene_size"][i]), exposure_bin=EXPOSURE_BINS[bins[i]])
               for i, r in enumerate(val_rows)],
              ["image", "scene_group_id", "exposure_topk_mean", "nn_similarity", "nn_train_scene", "nn_train_scene_size", "exposure_bin"])
    write_csv(output / "per_scene_per_run.csv", per_run, list(per_run[0]))
    write_csv(output / "per_scene_summary.csv", per_scene, list(per_scene[0]))
    write_csv(output / "micro_vs_macro.csv", macro, list(macro[0]))
    write_csv(output / "bootstrap_ci.csv", ci, list(ci[0]))
    write_json(output / "concentration.json", conc)
    write_json(output / "correlations.json", correlations)
    created = datetime.now(timezone.utc).isoformat()
    manifest = dict(status="COMPLETED", created_at_utc=created, classification="DIAGNOSTIC_EXPLORATORY",
                    split="val", test_read=False, training_performed=False, inference_performed=False,
                    dataset_release=release, inputs=inputs, bootstrap_draws=draws, bootstrap_seed=seed,
                    bootstrap_unit="Validation scene_group_id (paired across runs; seeds averaged within draw)",
                    exposure=dict(embedding="DINOv2 ViT-B/14 CLS (frozen release)", statistic=f"mean of top-{k} cosine to Train",
                                  tercile_cuts=cuts.tolist()),
                    operating_conf=OPERATING_CONF, matching_iou=MATCHING_IOU,
                    source_sha256=digest(Path(__file__)))
    write_json(output / "manifest.json", manifest)
    write_report(output, dict(created=created, draws=draws, seed=seed, k=k, train=train, concentration=conc, bootstrap=ci,
                              macro=macro, micro=micro, cuts=cuts.tolist(), correlations=correlations,
                              site_ci=site_ci, site_counts=site_counts,
                              bin_counts={b: int((bins == i).sum()) for i, b in enumerate(EXPOSURE_BINS)}))
    return dict(output=str(output), scenes=len(scenes), images=len(val_rows), draws=draws)


def low_minus_high(runs, scene_of_image, n_scenes, masks, draws, seed) -> list[dict]:
    """Bootstrap CI for (low-exposure tercile) - (high-exposure tercile), same paired draws as bootstrap()."""
    rng = np.random.default_rng(seed)
    quantities = [(arm, None) for arm, _ in ARMS] + list(CONTRASTS)

    def values(w):
        lo = arm_means(runs, w * masks["low"], with_ap=False)
        hi = arm_means(runs, w * masks["high"], with_ap=False)
        return {(a, b, m): (lo[a][m] - (lo[b][m] if b else 0)) - (hi[a][m] - (hi[b][m] if b else 0))
                for a, b in quantities for m in OPERATING_METRICS}

    point = values(np.ones(len(scene_of_image)))
    samples = [values(scene_bootstrap_weights(scene_of_image, n_scenes, rng)) for _ in range(draws)]
    rows = []
    for key, est in point.items():
        dist = np.array([s[key] for s in samples])
        dist = dist[np.isfinite(dist)]
        a, b, m = key
        rows.append(dict(subset="low_minus_high", quantity=a if b is None else f"{a} - {b}", metric=m, estimate=est,
                         ci95_low=float(np.percentile(dist, 2.5)), ci95_high=float(np.percentile(dist, 97.5)),
                         share_draws_above_zero=float((dist > 0).mean()), valid_draws=len(dist)))
    return rows


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--draws", type=int, default=2000, help="scene-group bootstrap draws")
    parser.add_argument("--seed", type=int, default=20261203, help="bootstrap RNG seed")
    parser.add_argument("--k", type=int, default=20, help="top-k Train neighbours for the exposure statistic")
    args = parser.parse_args(argv)
    print(json.dumps(run(args.output, draws=args.draws, seed=args.seed, k=args.k), indent=2))


if __name__ == "__main__":
    main()
