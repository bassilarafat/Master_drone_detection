"""Per-stratum analysis of ONE returned review (protocol §5). Read-only on inputs.
Usage (repo root): .venv/Scripts/python.exe -I <this> <decisions.csv> <out_dir>"""
import csv, json, sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from statistics import median
from scipy.stats import beta

BASE = Path(__file__).resolve().parents[1]; CUS = BASE / "custodian"
DS = BASE.parents[1] / "02_datasets/DUT_Anti_UAV_Clean_v2"
dec_f, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)

def cp(k, n):
    lo = 0.0 if k == 0 else beta.ppf(.025, k, n - k + 1)
    hi = 1.0 if k == n else beta.ppf(.975, k + 1, n - k)
    up1 = 1 - .05 ** (1 / n) if k == 0 else beta.ppf(.95, k + 1, n - k)
    return lo, hi, up1

dec = list(csv.DictReader(open(dec_f, encoding="utf-8")))
mp = {r["blind_pair_id"]: r["source_pair_id"] for r in csv.DictReader(open(CUS / "Clean_v2_Scene_Review_v1_PRIVATE_mapping.csv", encoding="utf-8"))}
sel = {r["source_pair_id"]: r for r in csv.DictReader(open(CUS / "selected_pairs_PRIVATE.csv", encoding="utf-8"))}
ai = {}
for i in range(2, 7):
    for d in json.load(open(DS / f"visual_iteration{i}_decisions.json", encoding="utf-8")):
        ai[tuple(sorted((d["image_a"], d["image_b"])))] = d["decision"]

ts = sorted((datetime.fromisoformat(r["timestamp_utc"].replace("Z", "+00:00")), r["pair_id"]) for r in dec)
gap = {pid: (t - ts[i - 1][0]).total_seconds() for i, (t, pid) in enumerate(ts) if i}

joined = []
for r in dec:
    s = sel[mp[r["pair_id"]]]
    st = s["stratum"]; grp = "CENSUS_B1" if "B1" in st else st.replace("CENSUS_B2_ai_reviewed", "CENSUS_B2_only")
    key = tuple(sorted((s["image_a_id"], s["image_b_id"])))
    joined.append(dict(blind_pair_id=r["pair_id"], source_pair_id=s["source_pair_id"], stratum=st, group=grp, decision=r["decision"],
                       split_a=s["split_a"], split_b=s["split_b"], ai_decision=ai.get(key, ""), seconds_since_previous=gap.get(r["pair_id"], ""),
                       revision=r["revision"], stratum_units=s["stratum_units"]))
with open(out / "joined_decisions_PRIVATE.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, list(joined[0])); w.writeheader(); w.writerows(joined)

order = ["CENSUS_B1", "CENSUS_B2_only", "B4_cos_ge_0.80", "B3_low_texture", "B5_cos_0.70_0.80", "B6_cos_lt_0.70", "H1_hist_direct", "H2_hist_transitive"]
units = {"B3_low_texture": 16904, "B4_cos_ge_0.80": 312, "B5_cos_0.70_0.80": 5711, "B6_cos_lt_0.70": 39715, "CENSUS_B1": 13}
by = defaultdict(list)
for j in joined: by[j["group"]].append(j)
res = []
for g in order:
    L = by[g]; n = len(L); c = Counter(j["decision"] for j in L)
    k1 = c["same_scene"]; k2 = k1 + c["related_scene"]
    a, b, u = cp(k1, n); a2, b2, u2 = cp(k2, n)
    gaps = [j["seconds_since_previous"] for j in L if j["seconds_since_previous"] != ""]
    res.append(dict(stratum=g, n=n, same=k1, related=c["related_scene"], different=c["different_scene"], uncertain=c["uncertain"],
                    same_rate=k1 / n, same_ci95=[a, b], same_upper95_one_sided=u, same_or_related_rate=k2 / n, same_or_related_ci95=[a2, b2],
                    median_seconds=median(gaps), under_3s=sum(x < 3 for x in gaps)))
# Boundary-wide estimate, weighted by population units (protocol §5); B2-only pairs belong to B3-B6 populations and are excluded here.
W = sum(units.values())
est = sum(units[r["stratum"]] / W * r["same_rate"] for r in res if r["stratum"] in units)
est2 = sum(units[r["stratum"]] / W * r["same_or_related_rate"] for r in res if r["stratum"] in units)
# AI vs human on census B2
b2 = [j for j in joined if "B2" in j["stratum"]]
ai_tab = Counter((j["ai_decision"].split("_")[0] + "_" + j["ai_decision"].split("_")[1] if j["ai_decision"] else "NONE", j["decision"]) for j in b2)
summary = dict(decisions_file=str(dec_f), reviewer_field=dec[0]["reviewer"], n_pairs=len(dec), strata=res,
               boundary_unit_weighted_same_rate=est, boundary_unit_weighted_same_or_related_rate=est2,
               census_B2_ai_vs_human={f"{a} -> {h}": v for (a, h), v in sorted(ai_tab.items())},
               note="Single review only. No inter-rater agreement possible. Not a whole-dataset guarantee.")
(out / "single_review_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
for r in res:
    print(f'{r["stratum"]:22s} n={r["n"]:3d} same={r["same"]:2d} rel={r["related"]:2d} diff={r["different"]:2d} unc={r["uncertain"]} '
          f'same%={100*r["same_rate"]:5.1f} [{100*r["same_ci95"][0]:4.1f},{100*r["same_ci95"][1]:5.1f}] s|r%={100*r["same_or_related_rate"]:5.1f} med_s={r["median_seconds"]:.1f} <3s={r["under_3s"]}')
print("boundary weighted same", round(100 * est, 2), "same|related", round(100 * est2, 2))
print(summary["census_B2_ai_vs_human"])
