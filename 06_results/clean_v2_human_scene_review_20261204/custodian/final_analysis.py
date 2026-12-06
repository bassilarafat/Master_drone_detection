"""Final analysis of the two independent reviews (no adjudication). Read-only on all inputs.
Outputs: analysis/final/{final_summary.json, per_stratum_final.csv, boundary_case_register_PRIVATE.csv}"""
import csv, json
from collections import Counter, defaultdict
from pathlib import Path
import pandas as pd
from scipy.stats import beta
R = Path(__file__).resolve().parents[1]; ROOT = R.parents[1]; OUT = R / "analysis/final"
DS = ROOT / "02_datasets/DUT_Anti_UAV_Clean_v2"
A = list(csv.DictReader(open(R / "returns/Reviewer_A/basel_e9818efe91f4_decisions.csv", encoding="utf-8")))
B = {r["pair_id"]: r for r in csv.DictReader(open(R / "returns/Reviewer_B/Reviewer_B_e9818efe91f4_decisions.csv", encoding="utf-8"))}
mp = {r["blind_pair_id"]: r["source_pair_id"] for r in csv.DictReader(open(R / "custodian/Clean_v2_Scene_Review_v1_PRIVATE_mapping.csv", encoding="utf-8"))}
sel = {r["source_pair_id"]: r for r in csv.DictReader(open(R / "custodian/selected_pairs_PRIVATE.csv", encoding="utf-8"))}
man = pd.read_csv(DS / "dataset_manifest.csv", usecols=["image", "scene_group_id", "new_split"])
grp = dict(zip(man.image, man.scene_group_id)); gsize = man.groupby("scene_group_id").size().to_dict()
gsplit = man.groupby("scene_group_id").new_split.agg(lambda s: "|".join(sorted(set(s)))).to_dict()
n_split = man.new_split.value_counts().to_dict()
L = ["same_scene", "related_scene", "different_scene", "uncertain"]
def kappa(x, y):
    n = len(x); po = sum(a == b for a, b in zip(x, y)) / n; cx, cy = Counter(x), Counter(y)
    pe = sum(cx[k] * cy[k] for k in set(x) | set(y)) / n ** 2; return po, (po - pe) / (1 - pe)
def cp(k, n):
    return [0.0 if k == 0 else float(beta.ppf(.025, k, n - k + 1)), 1.0 if k == n else float(beta.ppf(.975, k + 1, n - k)),
            float(1 - .05 ** (1 / n)) if k == 0 else float(beta.ppf(.95, k + 1, n - k))]
rows = []
for a in A:
    s = sel[mp[a["pair_id"]]]; st = s["stratum"]
    g = "CENSUS_B1" if "B1" in st else ("CENSUS_B2_only" if st.startswith("CENSUS") else st)
    ga, gb = grp[s["image_a_id"]], grp[s["image_b_id"]]
    rows.append(dict(pair=a["pair_id"], src=s["source_pair_id"], stratum=g, a=a["decision"], b=B[a["pair_id"]]["decision"],
                     split_a=s["split_a"], split_b=s["split_b"], grp_a=ga, grp_b=gb, units=s["stratum_units"]))
# 1. Agreement on all 334
xa, xb = [r["a"] for r in rows], [r["b"] for r in rows]
po4, k4 = kappa(xa, xb); po2, k2 = kappa([x == "same_scene" for x in xa], [x == "same_scene" for x in xb])
po3, k3 = kappa([x in L[:2] for x in xa], [x in L[:2] for x in xb])
conf = [[sum(r["a"] == i and r["b"] == j for r in rows) for j in L] for i in L]
bd = [r for r in rows if not r["stratum"].startswith("H")]
def cls(r):
    if r["a"] == r["b"] == "same_scene": return "confirmed_same"
    if "same_scene" in (r["a"], r["b"]): return "disputed_same"
    if r["a"] == r["b"] == "related_scene": return "both_related"
    if "related_scene" in (r["a"], r["b"]): return "one_related"
    if "uncertain" in (r["a"], r["b"]): return "uncertain_involved"
    return "both_different"
for r in rows: r["case"] = cls(r)
units = {"CENSUS_B1": 13, "B3_low_texture": 16904, "B4_cos_ge_0.80": 312, "B5_cos_0.70_0.80": 5711, "B6_cos_lt_0.70": 39715}
order = ["CENSUS_B1", "CENSUS_B2_only", "B4_cos_ge_0.80", "B3_low_texture", "B5_cos_0.70_0.80", "B6_cos_lt_0.70", "H1_hist_direct", "H2_hist_transitive"]
per = []
for s in order:
    P = [r for r in rows if r["stratum"] == s]; n = len(P); c = Counter(r["case"] for r in P)
    k_conf = c["confirmed_same"]; k_cons = k_conf + c["disputed_same"]
    k_ext = k_cons + c["both_related"] + c["one_related"]
    per.append(dict(stratum=s, n=n, confirmed_same=k_conf, disputed_same=c["disputed_same"], both_related=c["both_related"],
                    one_related=c["one_related"], uncertain_involved=c["uncertain_involved"], both_different=c["both_different"],
                    primary_rate=k_conf / n, primary_ci=cp(k_conf, n), conservative_rate=k_cons / n, conservative_ci=cp(k_cons, n),
                    extreme_rate=k_ext / n, extreme_ci=cp(k_ext, n)))
W = sum(units.values()); wt = lambda key: sum(units[p["stratum"]] / W * p[key] for p in per if p["stratum"] in units)
# 8. Scene-group-level implications (boundary pairs only)
def impact(cases):
    P = [r for r in bd if r["case"] in cases]
    links = {tuple(sorted((r["grp_a"], r["grp_b"]))) for r in P}
    groups = {g for l in links for g in l}
    test_groups = {g for g in groups if gsplit[g] == "test"}
    return dict(pairs=len(P), scene_group_links=len(links), scene_groups=len(groups),
                split_pairs=dict(Counter("-".join(sorted((r["split_a"], r["split_b"]))) for r in P)),
                test_groups=len(test_groups), test_images_in_linked_groups=int(sum(gsize[g] for g in test_groups)),
                test_images_total=int(n_split.get("test", 0)),
                test_share_pct=100 * sum(gsize[g] for g in test_groups) / n_split.get("test", 1))
summ = dict(
    n_pairs=len(rows), raw_agreement_4label=po4, kappa_4label=k4, raw_agreement_same_vs_other=po2, kappa_same_vs_other=k2,
    raw_agreement_same_or_related_vs_other=po3, kappa_same_or_related_vs_other=k3, confusion_rows_A_cols_B=dict(labels=L, matrix=conf),
    disagreements_4label=sum(a != b for a, b in zip(xa, xb)),
    boundary_pairs=len(bd), boundary_case_counts=dict(Counter(r["case"] for r in bd)),
    historical_case_counts=dict(Counter(r["case"] for r in rows if r["stratum"].startswith("H"))),
    per_stratum=per,
    boundary_unit_weighted=dict(primary=wt("primary_rate"), conservative=wt("conservative_rate"), extreme=wt("extreme_rate")),
    scene_group_impact=dict(confirmed=impact({"confirmed_same"}), conservative=impact({"confirmed_same", "disputed_same"})),
    definitions=dict(primary="both reviewers same_scene", conservative="either reviewer same_scene (disputed counted as leakage)",
                     extreme="either reviewer same_scene or related_scene"),
    adjudication="cancelled before any decision; disputed pairs are unresolved")
(OUT / "final_summary.json").write_text(json.dumps(summ, indent=2), encoding="utf-8")
pd.DataFrame([{k: v for k, v in p.items() if not k.endswith("_ci")} | {f"{k}_lo": p[k][0] for k in ("primary_ci", "conservative_ci", "extreme_ci")}
              | {f"{k}_hi": p[k][1] for k in ("primary_ci", "conservative_ci", "extreme_ci")}
              | {f"{k}_up1": p[k][2] for k in ("primary_ci", "conservative_ci", "extreme_ci")} for p in per]).to_csv(OUT / "per_stratum_final.csv", index=False)
pd.DataFrame([r for r in bd if r["case"] in ("confirmed_same", "disputed_same")]).sort_values(["case", "stratum", "pair"]).to_csv(OUT / "boundary_case_register_PRIVATE.csv", index=False)
print(json.dumps({k: v for k, v in summ.items() if k != "per_stratum"}, indent=1))
for p in per: print(f'{p["stratum"]:20s} n={p["n"]:2d} conf={p["confirmed_same"]:2d} disp={p["disputed_same"]:2d} rel2={p["both_related"]:2d} rel1={p["one_related"]:2d} unc={p["uncertain_involved"]} diff={p["both_different"]:2d} | prim {100*p["primary_rate"]:.1f}% up {100*p["primary_ci"][2]:.1f} | cons {100*p["conservative_rate"]:.1f}% [{100*p["conservative_ci"][0]:.1f},{100*p["conservative_ci"][1]:.1f}] | ext {100*p["extreme_rate"]:.1f}%')
