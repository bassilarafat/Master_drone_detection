"""Upper confidence bounds for the boundary-wide same-scene rate of the blinded human audit.

The audit's point estimate weights each boundary stratum by its population units (B1 census, B3-B6
sampled; B2 has no separate units and is not weighted), exactly as final_analysis.py does. This adds
a conservative simultaneous one-sided 95% upper bound: each sampled stratum gets an exact
Clopper-Pearson one-sided bound at level 0.05 / k (Bonferroni over the k sampled strata), the census
stratum uses its observed rate, and the bounds are combined with the same unit weights. If every
stratum bound holds (probability >= 95%), the weighted rate is below the combined bound.
Writes analysis/final/weighted_bounds.{json,md} in the audit folder.
"""
import csv
import json
from datetime import datetime, timezone

from scipy.stats import beta

from drone_detection.data_audit import digest
from drone_detection.paper_common import PROJECT_ROOT

AUDIT = PROJECT_ROOT / "06_results" / "clean_v2_human_scene_review_20261204"
PER_STRATUM = AUDIT / "analysis" / "final" / "per_stratum_final.csv"
SUMMARY = AUDIT / "analysis" / "final" / "final_summary.json"
# Population units from SAMPLING_PROTOCOL_APPROVED.md (scene-group pairs per stratum).
UNITS = {"CENSUS_B1": 13, "B3_low_texture": 16904, "B4_cos_ge_0.80": 312, "B5_cos_0.70_0.80": 5711, "B6_cos_lt_0.70": 39715}
CENSUS = {"CENSUS_B1"}
DEFINITIONS = {"primary": ("confirmed_same",), "conservative": ("confirmed_same", "disputed_same")}


def upper(k: int, n: int, alpha: float) -> float:
    return 1.0 if k == n else float(beta.ppf(1 - alpha, k + 1, n - k))


def main():
    rows = {r["stratum"]: r for r in csv.DictReader(PER_STRATUM.open(encoding="utf-8"))}
    sampled = [s for s in UNITS if s not in CENSUS]
    alpha = 0.05 / len(sampled)
    total = sum(UNITS.values())
    result = dict(method=__doc__.strip(), alpha_per_stratum=alpha, total_units=total,
                  unit_share={s: UNITS[s] / total for s in UNITS})
    for name, cols in DEFINITIONS.items():
        per = {}
        for s, units in UNITS.items():
            n, k = int(rows[s]["n"]), sum(int(rows[s][c]) for c in cols)
            per[s] = dict(n=n, k=k, rate=k / n, upper=k / n if s in CENSUS else upper(k, n, alpha),
                          upper_unadjusted_95=k / n if s in CENSUS else upper(k, n, 0.05))
        result[name] = dict(
            point=sum(UNITS[s] * p["rate"] for s, p in per.items()) / total,
            simultaneous_upper_95=sum(UNITS[s] * p["upper"] for s, p in per.items()) / total,
            sum_of_unadjusted_upper_95=sum(UNITS[s] * p["upper_unadjusted_95"] for s, p in per.items()) / total,
            per_stratum=per)
    reference = json.loads(SUMMARY.read_text(encoding="utf-8"))["boundary_unit_weighted"]
    for name in DEFINITIONS:
        if abs(result[name]["point"] - reference[name]) > 1e-12:
            raise ValueError(f"{name}: point {result[name]['point']} != final_summary {reference[name]}")
    result.update(created_at_utc=datetime.now(timezone.utc).isoformat(),
                  sources_sha256={p.relative_to(PROJECT_ROOT).as_posix(): digest(p) for p in (PER_STRATUM, SUMMARY)},
                  generator_sha256=digest(__file__))
    out = AUDIT / "analysis" / "final"
    (out / "weighted_bounds.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    md = ["# Boundary-wide same-scene rate with upper bounds", "", __doc__.strip(), "",
          "| Definition | Point estimate | Simultaneous 95% upper bound | Sum of unadjusted 95% bounds |", "| --- | --- | --- | --- |"]
    md += [f"| {n} | {100 * result[n]['point']:.3f}% | {100 * result[n]['simultaneous_upper_95']:.1f}% | "
           f"{100 * result[n]['sum_of_unadjusted_upper_95']:.1f}% |" for n in DEFINITIONS]
    md += ["", "| Stratum | Units | Weight | n | Primary k | Conservative k |", "| --- | --- | --- | --- | --- | --- |"]
    md += [f"| {s} | {UNITS[s]:,} | {100 * UNITS[s] / total:.1f}% | {result['primary']['per_stratum'][s]['n']} | "
           f"{result['primary']['per_stratum'][s]['k']} | {result['conservative']['per_stratum'][s]['k']} |" for s in UNITS]
    (out / "weighted_bounds.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[4:]))


if __name__ == "__main__":
    main()
