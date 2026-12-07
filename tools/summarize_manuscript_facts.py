"""Facts requested by the 2026-12-07 manuscript review, derived from saved evidence only.

1. Native image resolution of Clean_v2, from the frozen split_assignment.csv (width/height columns;
   no image is opened).
2. Per-reviewer boundary-wide same-scene rates, from the existing two-reviewer audit register
   (same stratum weights and simultaneous Bonferroni bound as tools/audit_weighted_bounds.py).
   Only aggregates are written; the private pair-level register is read, not copied.
3. Rounding check: paired differences printed in the manuscript are computed from unrounded means.

No model is run, no review is collected, and no frozen file is modified.
Writes 06_results/manuscript_facts_20261207/{facts.json, README.md}.
"""
import collections
import csv
import json
from datetime import datetime, timezone

from scipy.stats import beta

from drone_detection.data_audit import digest
from drone_detection.paper_common import PROJECT_ROOT

SPLITS = PROJECT_ROOT / "02_datasets" / "DUT_Anti_UAV_Clean_v2" / "split_assignment.csv"
PER_STRATUM = (PROJECT_ROOT / "06_results" / "clean_v2_human_scene_review_20261204" / "analysis" / "final"
               / "per_stratum_final.csv")
REGISTER = (PROJECT_ROOT / "06_results" / "clean_v2_human_scene_review_20261204" / "analysis" / "final"
            / "boundary_case_register_PRIVATE.csv")
TEST_ARM = PROJECT_ROOT / "06_results" / "DUT_Clean_v2_Test_20261128" / "test_per_arm.csv"
VAL_PAIRED = (PROJECT_ROOT / "04_experiments" / "controlled_yolo26_resolution_v1" / "verified_results_20261123"
              / "paired_statistics.csv")
OUT = PROJECT_ROOT / "06_results" / "manuscript_facts_20261207"
UNITS = {"CENSUS_B1": 13, "B3_low_texture": 16904, "B4_cos_ge_0.80": 312, "B5_cos_0.70_0.80": 5711,
         "B6_cos_lt_0.70": 39715}
CENSUS = {"CENSUS_B1"}


def upper(k: int, n: int, alpha: float) -> float:
    return 1.0 if k == n else float(beta.ppf(1 - alpha, k + 1, n - k))


def resolution():
    sizes, by_split = collections.Counter(), collections.defaultdict(collections.Counter)
    for r in csv.DictReader(SPLITS.open(encoding="utf-8")):
        wh = f"{r['width']}x{r['height']}"
        sizes[wh] += 1
        by_split[r["new_split"]][wh] += 1
    longs = [max(map(int, k.split("x"))) for k in sizes for _ in range(sizes[k])]
    return dict(images=sum(sizes.values()), sizes=dict(sizes.most_common()),
                by_split={s: dict(c.most_common()) for s, c in sorted(by_split.items())},
                long_side_min=min(longs), long_side_max=max(longs),
                share_long_side_ge_1280=sum(x >= 1280 for x in longs) / len(longs),
                share_long_side_le_960=sum(x <= 960 for x in longs) / len(longs))


def per_reviewer():
    # The register lists only boundary pairs with at least one same_scene label; n comes from per_stratum_final.
    reg = list(csv.DictReader(REGISTER.open(encoding="utf-8")))
    n_by = {r["stratum"]: int(r["n"]) for r in csv.DictReader(PER_STRATUM.open(encoding="utf-8"))}
    rows = [r for r in reg if r["stratum"] in UNITS]
    total = sum(UNITS.values())
    alpha = 0.05 / (len(UNITS) - len(CENSUS))
    out = {}
    for who in ("a", "b"):
        per = {}
        for s in UNITS:
            n, k = n_by[s], sum(r[who] == "same_scene" for r in rows if r["stratum"] == s)
            per[s] = dict(n=n, k=k, rate=k / n, upper=k / n if s in CENSUS else upper(k, n, alpha))
        out["Reviewer_A" if who == "a" else "Reviewer_B"] = dict(
            point=sum(UNITS[s] * p["rate"] for s, p in per.items()) / total,
            simultaneous_upper_95=sum(UNITS[s] * p["upper"] for s, p in per.items()) / total,
            boundary_same_scene_all_245=sum(r[who] == "same_scene" for r in reg),
            per_stratum=per)
    return out


def rounding():
    arm = {r["arm"]: r for r in csv.DictReader(TEST_ARM.open(encoding="utf-8"))}
    t = float(arm["E0_1280"]["Tiny_recall_mean_pct"]) - float(arm["E1_P2_960"]["Tiny_recall_mean_pct"])
    val = {(r["contrast"], r["metric"]): float(r["difference_mean"]) * 100
           for r in csv.DictReader(VAL_PAIRED.open(encoding="utf-8-sig"))}
    return dict(test_tiny_recall_E0_1280_minus_E1_P2_960_pp=t,
                test_rounded_means_difference_pp=round(round(float(arm["E0_1280"]["Tiny_recall_mean_pct"]), 2)
                                                       - round(float(arm["E1_P2_960"]["Tiny_recall_mean_pct"]), 2), 2),
                val_tiny_recall_E0_1280_minus_E1_P2_960_pp=val[("E0_1280_minus_E1_P2_960", "Tiny_recall")])


def main():
    OUT.mkdir(parents=True, exist_ok=False)  # append-only: never overwrite
    facts = dict(resolution=resolution(), per_reviewer_boundary_rates=per_reviewer(), rounding=rounding(),
                 created_at_utc=datetime.now(timezone.utc).isoformat(),
                 sources_sha256={p.relative_to(PROJECT_ROOT).as_posix(): digest(p)
                                 for p in (SPLITS, PER_STRATUM, REGISTER, TEST_ARM, VAL_PAIRED)},
                 generator_sha256=digest(__file__))
    (OUT / "facts.json").write_text(json.dumps(facts, indent=2), encoding="utf-8")
    res, rev, rnd = facts["resolution"], facts["per_reviewer_boundary_rates"], facts["rounding"]
    md = ["# Manuscript facts (2026-12-07)", "", __doc__.strip(), "",
          "## Native image resolution (Clean_v2, all 9,451 images)", "",
          "| Size (w x h) | Images |", "|---|---|"]
    top = list(res["sizes"].items())[:2]
    md += [f"| {k} | {v:,} |" for k, v in top]
    md += [f"| {len(res['sizes']) - 2} other sizes | {res['images'] - sum(v for _, v in top):,} |"]
    md += ["", f"Long side: {res['long_side_min']}-{res['long_side_max']} px; share with long side >= 1280 px: "
               f"{res['share_long_side_ge_1280']:.1%}; <= 960 px: {res['share_long_side_le_960']:.1%}.", "",
           "## Per-reviewer boundary-wide same-scene rate (unit-weighted)", "",
           "| Reviewer | Point | Simultaneous 95% UB | `same_scene` among 245 boundary pairs |", "|---|---|---|---|"]
    md += [f"| {w} | {d['point']:.3%} | {d['simultaneous_upper_95']:.1%} | {d['boundary_same_scene_all_245']} |"
           for w, d in rev.items()]
    md += ["", "## Rounding", "",
           f"Test Tiny recall, E0@1280 - E1-P2@960: {rnd['test_tiny_recall_E0_1280_minus_E1_P2_960_pp']:.4f} pp "
           f"(difference of rounded means: {rnd['test_rounded_means_difference_pp']:.2f}).",
           f"Validation Tiny recall, same contrast: {rnd['val_tiny_recall_E0_1280_minus_E1_P2_960_pp']:.4f} pp.", ""]
    (OUT / "README.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
