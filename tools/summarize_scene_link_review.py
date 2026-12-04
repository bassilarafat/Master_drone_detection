"""Summarize the 50-pair scene-link review: precision per stratum with exact 95% intervals.

Reads 06_results/scene_link_review_20261204/review_sheet.csv (filled by the reviewer) and
custodian/case_key.csv. Precision = SAME / (SAME + DIFFERENT); UNSURE is reported separately
and also bounded conservatively (UNSURE counted as DIFFERENT). Writes summary.json and summary.md.
"""
import csv
import json
from datetime import datetime, timezone

from scipy.stats import beta

from drone_detection.data_audit import digest
from drone_detection.paper_common import PROJECT_ROOT

OUT = PROJECT_ROOT / "06_results" / "scene_link_review_20261204"
VALID = {"SAME", "DIFFERENT", "UNSURE"}


def clopper_pearson(k: int, n: int) -> tuple[float, float]:
    if n == 0:
        return float("nan"), float("nan")
    lo = 0.0 if k == 0 else beta.ppf(0.025, k, n - k + 1)
    hi = 1.0 if k == n else beta.ppf(0.975, k + 1, n - k)
    return float(lo), float(hi)


def main():
    sheet = {r["case_id"]: r for r in csv.DictReader((OUT / "review_sheet.csv").open(encoding="utf-8-sig"))}
    key = list(csv.DictReader((OUT / "custodian" / "case_key.csv").open(encoding="utf-8")))
    bad = [c for c, r in sheet.items() if r["decision"].strip().upper() not in VALID]
    if bad or len(sheet) != len(key):
        raise SystemExit(f"Review incomplete or invalid for: {bad or 'case count'}")
    result = {}
    for stratum in sorted({k["stratum"] for k in key}) + ["all"]:
        rows = [k for k in key if stratum in ("all", k["stratum"])]
        d = [sheet[k["case_id"]]["decision"].strip().upper() for k in rows]
        same, diff, unsure = d.count("SAME"), d.count("DIFFERENT"), d.count("UNSURE")
        decided = same + diff
        result[stratum] = dict(n=len(rows), same=same, different=diff, unsure=unsure,
                               precision_decided=same / decided if decided else None,
                               ci95_decided=clopper_pearson(same, decided),
                               precision_conservative=same / len(rows), ci95_conservative=clopper_pearson(same, len(rows)),
                               different_cases=[k["case_id"] for k in rows if sheet[k["case_id"]]["decision"].strip().upper() == "DIFFERENT"])
    (OUT / "summary.json").write_text(json.dumps(dict(created_at_utc=datetime.now(timezone.utc).isoformat(),
                                                      review_sheet_sha256=digest(OUT / "review_sheet.csv"),
                                                      results=result), indent=2), encoding="utf-8")
    md = ["# Scene-link review summary", "", "| Stratum | n | SAME | DIFFERENT | UNSURE | Precision (decided) [95% CI] | "
          "Precision (UNSURE = wrong) [95% CI] |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for s, r in result.items():
        p = lambda v, ci: "n/a" if v is None else f"{100 * v:.1f}% [{100 * ci[0]:.1f}, {100 * ci[1]:.1f}]"
        md.append(f"| {s} | {r['n']} | {r['same']} | {r['different']} | {r['unsure']} | "
                  f"{p(r['precision_decided'], r['ci95_decided'])} | {p(r['precision_conservative'], r['ci95_conservative'])} |")
    md += ["", "Exact (Clopper-Pearson) 95% intervals. Single reviewer (the author), blinded to stratum and audit scores. "
           "Sample: simple random within stratum, Train/Val pairs only."]
    (OUT / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
