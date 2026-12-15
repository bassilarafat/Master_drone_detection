"""Pre-specified analysis of the 2026-12-15 follow-up study (Validation only; Test is never read).

Part A (level-0 models, full Clean_v2 Validation, 321 scene groups):
  primary   E4_P2T_960 - E1_P2_960, E4_P2T_960 - E0_960        (Tiny recall, mAP50)
  A.6       E0_1024 - E1_P2_960, E0_1024 - E0_960              (Tiny recall, mAP50)
Part B (fixed evaluation subset E, split per level into E_exp(p) / E_unexp(p)):
  primary   DiD_a(p) = [M_ap(E_exp) - M_a0(E_exp)] - [M_ap(E_unexp) - M_a0(E_unexp)]
  sec. 1    M_ap(E) - M_a0(E)                                   (apparent inflation)
  sec. 2    gaps G_ab(p) on E / E_exp / E_unexp; rank reversal = opposite sign vs level 0
            with both 95 % intervals excluding 0; Kendall tau of arm order vs level 0
  sec. 3    precision, recall, FP per image (mAP50-95 point estimates; intervals optional)

Every run's point metrics are re-derived from its saved Validation predictions and must
match the evaluator (paper_metrics) and the run's stored summary.json, or the analysis aborts.
Intervals: paired scene-group bootstrap (Validation scene groups resampled; the same draw
is applied to every run and subset; seeds averaged inside each draw); 95 % percentile
intervals; descriptive only, no significance language.
"""
from __future__ import annotations

from itertools import combinations
import json
import math
from pathlib import Path

import numpy as np

from .leakage_injection import exposed_groups
from .paper_common import PROJECT_ROOT
from . import scene_redundancy_analysis as sra

SEEDS = (17, 42, 123)
A_CONTRASTS = (("E4_P2T_960", "E1_P2_960", "A.5 primary"), ("E4_P2T_960", "E0_960", "A.5 primary"),
               ("E0_1024", "E1_P2_960", "A.6"), ("E0_1024", "E0_960", "A.6"))
A_ARMS = ("E0_960", "E1_P2_960", "E4_P2T_960", "E0_1024", "E0_1280")
PRIMARY_METRICS = ("tiny_recall", "mAP50")
SECONDARY_METRICS = ("recall", "precision", "fp_per_image")


# ---------------------------------------------------------------- inputs
def run_dir(config: dict, arm: str, level: int, seed: int, root: Path = PROJECT_ROOT) -> Path:
    spec = config["arms"][arm]
    if level == 0 and not spec["level0_source"].startswith("new"):
        return root / spec["level0_source"] / f"seed_{seed}"
    return root / config["output_root"] / arm / f"L{level}" / f"seed_{seed}"


def cells_for(config: dict, part: str) -> list[tuple[str, int]]:
    level0 = [(arm, 0) for arm in A_ARMS]
    if part == "A":
        return level0
    if part == "B":
        b_arms = sorted({arm for arm, level in config["plan"] if level > 0})
        return [(arm, 0) for arm in b_arms] + [tuple(c) for c in config["plan"] if c[1] > 0]
    raise ValueError("part must be A or B")


def evaluation_files(base: Path) -> tuple[Path, Path]:
    folder = base / "evaluation/val"
    state = json.loads((folder / "evaluation.json").read_text(encoding="utf-8"))
    if state.get("status") != "COMPLETED" or state.get("split") not in (None, "val"):
        raise ValueError(f"Evaluation not COMPLETED on Validation: {folder}")
    return folder / "predictions.jsonl", folder / "summary.json"


def image_frame(manifest_rows: list[dict]):
    """Validation image order, scene-group index, and role per Validation image."""
    val = sorted((r for r in manifest_rows if r["new_split"] == "val"), key=lambda r: r["new_relative_image"])
    names = [Path(r["new_relative_image"]).name for r in val]
    if len(set(names)) != len(names):
        raise ValueError("Validation image names are not unique")
    groups = sorted({r["scene_group_id"] for r in val})
    gindex = {g: i for i, g in enumerate(groups)}
    return dict(names=names, index={n: i for i, n in enumerate(names)},
                scene=np.array([gindex[r["scene_group_id"]] for r in val], dtype=np.int64),
                group_ids=groups, role=np.array([r["role"] for r in val]),
                group_of=np.array([r["scene_group_id"] for r in val]))


def masks_for(frame: dict, manifest_rows: list[dict], levels) -> dict[str, np.ndarray]:
    e = (frame["role"] == "E").astype(float)
    masks = {"VAL": np.ones(len(e)), "E": e}
    for p in levels:
        if p == 0:
            continue
        exposed = np.isin(frame["group_of"], exposed_groups(manifest_rows, p))
        masks[f"E_exp_{p}"] = e * exposed
        masks[f"E_unexp_{p}"] = e * ~exposed
    return masks


# ---------------------------------------------------------------- metrics
def metrics(run: "sra.RunData", weights: np.ndarray, ap: str) -> dict:
    """Operating metrics plus AP: ap='50' (mAP50 only), 'all' (mAP50 and mAP50-95) or 'none'."""
    out = sra.weighted_metrics(run, weights, with_ap=False)
    if ap != "none":
        total = float(weights @ run.gt)
        tables = run.ap_tables[:1] if ap == "50" else run.ap_tables
        aps = [sra.weighted_ap(idx, hit, weights, total) for idx, hit in tables]
        out["mAP50"] = aps[0]
        if ap == "all":
            out["mAP50_95"] = float(np.mean(aps))
    return out


def cell_values(runs: dict, needed: dict, masks: dict, weights: np.ndarray, ap: str) -> dict:
    """Seed-mean metrics for every (arm, level, mask) needed, under one weight vector."""
    out = {}
    for (arm, level), names in needed.items():
        for name in names:
            values = [metrics(runs[(arm, level, s)], weights * masks[name], ap) for s in SEEDS]
            out[(arm, level, name)] = {k: float(np.mean([v[k] for v in values])) for k in values[0]}
    return out


# ---------------------------------------------------------------- estimands
def a_estimands(metric_names):
    rows = []
    for arm in A_ARMS:
        for m in metric_names:
            rows.append((dict(part="A", estimand="arm_mean", quantity=arm, level=0, subset="VAL", metric=m),
                         lambda v, arm=arm, m=m: v[(arm, 0, "VAL")][m]))
    for a, b, role in A_CONTRASTS:
        for m in metric_names:
            rows.append((dict(part="A", estimand=role, quantity=f"{a} - {b}", level=0, subset="VAL", metric=m),
                         lambda v, a=a, b=b, m=m: v[(a, 0, "VAL")][m] - v[(b, 0, "VAL")][m]))
    return rows


def a_needed():
    return {(arm, 0): ["VAL"] for arm in A_ARMS}


def b_levels(config) -> dict[str, list[int]]:
    levels: dict[str, list[int]] = {}
    for arm, level in config["plan"]:
        if level > 0:
            levels.setdefault(arm, [0]).append(level)
    return {arm: sorted(v) for arm, v in levels.items()}


def b_needed(config) -> dict:
    needed = {}
    for arm, levels in b_levels(config).items():
        positive = [p for p in levels if p > 0]
        needed[(arm, 0)] = ["E"] + [f"E_{s}_{p}" for p in positive for s in ("exp", "unexp")]
        for p in positive:
            needed[(arm, p)] = ["E", f"E_exp_{p}", f"E_unexp_{p}"]
    return needed


def did(v, arm, p, m):
    return ((v[(arm, p, f"E_exp_{p}")][m] - v[(arm, 0, f"E_exp_{p}")][m])
            - (v[(arm, p, f"E_unexp_{p}")][m] - v[(arm, 0, f"E_unexp_{p}")][m]))


def b_estimands(config, metric_names):
    rows = []
    levels = b_levels(config)
    for arm, ls in levels.items():
        for p in ls:
            for m in metric_names:
                rows.append((dict(part="B", estimand="cell_mean", quantity=arm, level=p, subset="E", metric=m),
                             lambda v, arm=arm, p=p, m=m: v[(arm, p, "E")][m]))
                if p == 0:
                    continue
                rows.append((dict(part="B", estimand="B-primary DiD", quantity=arm, level=p,
                                  subset="E_exp vs E_unexp", metric=m),
                             lambda v, arm=arm, p=p, m=m: did(v, arm, p, m)))
                rows.append((dict(part="B", estimand="B-secondary-1 inflation", quantity=arm, level=p, subset="E", metric=m),
                             lambda v, arm=arm, p=p, m=m: v[(arm, p, "E")][m] - v[(arm, 0, "E")][m]))
    shared = sorted(set.intersection(*(set(ls) for ls in levels.values())))
    arms = sorted(levels)
    for p in shared:
        for a, b in combinations(arms, 2):
            for subset in (["E"] if p == 0 else ["E", f"E_exp_{p}", f"E_unexp_{p}"]):
                for m in metric_names:
                    rows.append((dict(part="B", estimand="B-secondary-2 gap", quantity=f"{a} - {b}", level=p,
                                      subset=subset, metric=m),
                                 lambda v, a=a, b=b, p=p, s=subset, m=m: v[(a, p, s)][m] - v[(b, p, s)][m]))
    return rows


# ---------------------------------------------------------------- bootstrap
def bootstrap_rows(runs, needed, masks, estimands, frame, *, draws, seed, ap="50"):
    """Point estimates on unit weights, then paired scene-group bootstrap percentiles."""
    point = cell_values(runs, needed, masks, np.ones(len(frame["names"])), "all" if ap != "none" else "none")
    values = [fn(point) for _, fn in estimands]
    rng = np.random.default_rng(seed)
    samples = np.full((draws, len(estimands)), np.nan)
    n_scenes = len(frame["group_ids"])
    for d in range(draws):
        w = sra.scene_bootstrap_weights(frame["scene"], n_scenes, rng)
        v = cell_values(runs, needed, masks, w, ap)
        for j, (_, fn) in enumerate(estimands):
            try:
                samples[d, j] = fn(v)
            except KeyError:
                pass
    rows = []
    for j, (label, _) in enumerate(estimands):
        dist = samples[:, j][np.isfinite(samples[:, j])]
        rows.append(dict(label, estimate=values[j],
                         ci95_low=float(np.percentile(dist, 2.5)) if len(dist) else math.nan,
                         ci95_high=float(np.percentile(dist, 97.5)) if len(dist) else math.nan,
                         valid_draws=int(len(dist)), interval="none (point estimate only)" if not len(dist) else "95% percentile"))
    return rows


def rank_reversals(rows) -> list[dict]:
    """Pairs whose gap sign at level p differs from level 0 with both intervals excluding 0 (on E)."""
    gaps = {(r["quantity"], r["level"], r["metric"]): r for r in rows
            if r["estimand"] == "B-secondary-2 gap" and r["subset"] == "E"}
    out = []
    for (pair, level, metric), r in gaps.items():
        if level == 0 or (pair, 0, metric) not in gaps:
            continue
        r0 = gaps[(pair, 0, metric)]
        excl = lambda x: x["ci95_low"] > 0 or x["ci95_high"] < 0
        reversed_ = (np.sign(r0["estimate"]) != np.sign(r["estimate"])) and excl(r0) and excl(r)
        out.append(dict(pair=pair, level=level, metric=metric, gap_level0=r0["estimate"], gap_level=r["estimate"],
                        rank_reversal=bool(reversed_),
                        reading="rank reversal" if reversed_ else "no reversal detected at this sample size"))
    return out


def kendall_tau(order_a: list[str], order_b: list[str]) -> float:
    pos = {x: i for i, x in enumerate(order_b)}
    concordant = discordant = 0
    for x, y in combinations(order_a, 2):
        if pos[x] < pos[y]:
            concordant += 1
        else:
            discordant += 1
    n = concordant + discordant
    return (concordant - discordant) / n if n else math.nan


def kendall_rows(rows) -> list[dict]:
    means = {}
    for r in rows:
        if r["estimand"] == "cell_mean":
            means.setdefault((r["level"], r["metric"]), {})[r["quantity"]] = r["estimate"]
    out = []
    for (level, metric), values in means.items():
        if level == 0 or (0, metric) not in means:
            continue
        arms = sorted(set(values) & set(means[(0, metric)]))
        if len(arms) < 3:
            continue
        order0 = sorted(arms, key=lambda a: -means[(0, metric)][a])
        order = sorted(arms, key=lambda a: -values[a])
        out.append(dict(level=level, metric=metric, arms=len(arms), order_level0=" > ".join(order0),
                        order_level=" > ".join(order), kendall_tau=kendall_tau(order, order0), descriptive_only=True))
    return out
