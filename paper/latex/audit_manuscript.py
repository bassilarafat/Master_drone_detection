"""Consistency audit of paper/latex/main.tex against the frozen evidence files. Read-only.

Usage (repo root): .venv/Scripts/python.exe -I paper/latex/audit_manuscript.py
Writes paper/latex/AUDIT_REPORT.md. Exit code 1 if any check fails.
"""
import csv, json, re, statistics as st, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAIN = (ROOT / "paper/latex/main.tex").read_text(encoding="utf-8")
FIG = (ROOT / "paper/latex/fig_pipeline.tex").read_text(encoding="utf-8")
TEX = MAIN + "\n" + FIG  # main text plus the \input figure
BIB = (ROOT / "paper/latex/references.bib").read_text(encoding="utf-8")
FLAT = re.sub(r"\s+", " ", TEX)
FIGFLAT = re.sub(r"\s+", " ", FIG)
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))


# ---- 0. Figure 1 numbers (each must match the evidence used elsewhere in this audit) ----
check("main.tex inputs fig_pipeline", "\\input{fig_pipeline}" in MAIN and "\\usepackage{tikz}" in MAIN)
for s in ("9,999 images", "Train 5,199 / Val 2,600", "Test 2,200", "539 duplicates", "8 conflicting, 1 invalid", "9,451 images, 9,561 UAVs",
          "322 cross-split groups", "8,177 images", "158,285 confirmed pairs", "1,106,071 pairs", "1,571 groups", "313 blocks",
          "Train 6,299 / Val 1,827", "Test 1,325", "282,293", "334 pairs, 2 reviewers", "3 confirmed, 30 unresolved",
          "rate 0.02\\% (95\\% UB 11.3\\%)", "seeds 17, 42, 123", "9 epoch-100 checkpoints"):
    check(f"Fig. 1 contains '{s}'", s in FIGFLAT)


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))


def abstract_text():
    return re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", TEX, re.S).group(1)


def has(s):
    return s in FLAT


def f2(x):
    return f"{x:.2f}"


def rows(p):
    with open(ROOT / p, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


# ---- 1. Dataset (gate2_report.json) ----
g = json.load(open(ROOT / "02_datasets/DUT_Anti_UAV_Clean_v2/gate2_report.json"))
for split, label in [("train", "Train"), ("val", "Validation"), ("test", "Test")]:
    c = g["counts"][split]
    row = " & ".join(f"{c[k]:,}" for k in ("images", "objects", "tiny", "small", "medium", "large"))
    check(f"Table I {label} row", has(f"{label} & {row}") or has(f"{label}      & {row}"), row)
check("scene groups 1,571", g["scene_groups"] == 1571 and has("1,571 scene groups"))
check("allocation blocks 313", g["allocation_blocks"] == 313 and has("313 allocation blocks"))
check("boundary pairs 282,293", g["new_boundary_pairs_checked"] == 282293 and has("282,293"))
check("gate all zero", all(v == 0 for v in g["checks"].values()) and g["status"] == "PASS")
tot = {k: sum(g["counts"][s][k] for s in ("train", "val", "test")) for k in ("images", "objects", "tiny")}
for s in ("train", "val", "test"):
    share = 100 * g["counts"][s]["tiny"] / g["counts"][s]["objects"]
    check(f"Tiny share {s}", has(f2(share) + "\\%"), f2(share))
check("Train share 66.6%", has("66.6\\%") and abs(100 * 6299 / tot["images"] - 66.65) < 0.01)

# ---- 2. Historical leakage ----
hl = json.load(open(ROOT / "06_results/Gate2_scene_sequence_audit_v1_20261109/complete_cross_split_scene_leakage/leakage_summary.json"))
hl_txt = json.dumps(hl)
for v in ("322", "8177", "158285", "21944", "136341", "4620", "2313", "1244"):
    check(f"historical leakage value {v} in source", v in hl_txt.replace(",", ""))
for v in ("322 scene groups", "8,177", "158,285", "21,944", "136,341", "4,620", "2,313", "1,244"):
    check(f"historical leakage '{v}' in text", has(v))

# ---- 3. Validation ----
agg = {r["metric"]: r for r in rows("06_results/controlled_yolo26_v3_three_seed_audit_20261120/aggregate_statistics.csv")}
res = [r for r in rows("04_experiments/controlled_yolo26_resolution_v1/verified_results_20261123/per_seed.csv") if r["arm"] == "E0_1280"]
vmap = {"mAP50": "mAP50", "mAP50-95": "mAP50_95", "Precision": "precision", "Recall": "recall", "Tiny recall": "Tiny_recall"}
for lab, key in vmap.items():
    a = agg.get(key) or agg.get(key.lower())
    if a is None:
        check(f"Val {lab} source row", False, "missing in aggregate_statistics"); continue
    e0 = f"{100*float(a['E0_mean']):.2f} $\\pm$ {100*float(a['E0_sample_sd']):.2f}"
    e1 = f"{100*float(a['E1_mean']):.2f} $\\pm$ {100*float(a['E1_sample_sd']):.2f}"
    vals = [100 * float(r[key]) for r in res]
    e2 = f"{st.mean(vals):.2f} $\\pm$ {st.stdev(vals):.2f}"
    check(f"Table III {lab}", has(f"{e0} & {e1} & {e2}"), f"{e0} | {e1} | {e2}")
    if lab in ("mAP50", "Tiny recall"):
        d = f"{100*float(a['delta_mean']):+.2f}\\pm{100*float(a['delta_sample_sd']):.2f}"
        check(f"Val E1-E0 {lab} delta", has(f"${d}$"), d)
ps = {(r["contrast"], r["metric"]): r for r in rows("04_experiments/controlled_yolo26_resolution_v1/verified_results_20261123/paired_statistics.csv")}
for (c, m), lab in [(("E0_1280_minus_E0_960", "mAP50"), "mAP50 vs E0"), (("E0_1280_minus_E0_960", "Tiny_recall"), "Tiny vs E0"),
                    (("E0_1280_minus_E1_P2_960", "mAP50"), "mAP50 vs E1"), (("E0_1280_minus_E1_P2_960", "Tiny_recall"), "Tiny vs E1")]:
    r = ps.get((c, m)) or next((v for k, v in ps.items() if k[1] == m and k[0].startswith(c.split("_minus_")[0]) and c.split("_minus_")[1][:5] in k[0]), None)
    if r is None:
        check(f"Val resolution {lab}", False, f"contrast {c} not found; available: {sorted({k[0] for k in ps})}"); continue
    d = f"{100*float(r['difference_mean']):+.2f}\\pm{100*float(r['difference_sample_sd']):.2f}"
    check(f"Val resolution {lab}", has(f"${d}$"), d)
check("Val background FP 135.67 -> 168.33", has("135.67") and has("168.33"))

# ---- 4. Test ----
arm_lab = {"E0_960": "E0@960", "E1_P2_960": "E1-P2@960", "E0_1280": "E0@1280"}
for r in rows("06_results/DUT_Clean_v2_Test_20261128/test_per_arm.csv"):
    lab = arm_lab[r["arm"]]
    for k in ("mAP50", "mAP50_95", "precision", "recall", "Tiny_recall", "Small_recall", "Medium_recall", "Large_recall"):
        s = f"{float(r[k+'_mean_pct']):.2f} $\\pm$ {float(r[k+'_sample_sd_pct']):.2f}"
        check(f"Test {lab} {k}", has(s), s)
    for k in ("FP", "FN"):
        s = f"{float(r[k+'_mean']):.1f} $\\pm$ {float(r[k+'_sample_sd']):.1f}"
        check(f"Test {lab} {k}", has(s), s)
check("Test 1,325 images / 1,377 UAVs", has("1,325 images, 1,377 UAVs"))
rep = (ROOT / "06_results/DUT_Clean_v2_Test_redundancy_v1/report.md").read_text(encoding="utf-8")
for line in rep.splitlines():
    m = re.match(r"\| (mAP50|mAP50_95|tiny_recall) \| (.+) \|$", line)
    if m and "[" in line:
        cells = [c.strip() for c in m.group(2).split("|")]
        for c in cells:
            ci = re.search(r"\[(-?[\d.]+), (-?[\d.]+)\]", c)
            if not ci:
                continue
            lo, hi = ci.groups()
            fmt = lambda v: f"$-{v[1:]}$" if v.startswith("-") else v
            ok = has(f"[{lo}, {hi}]") or has(f"[{fmt(lo)}, {fmt(hi)}]")
            check(f"bootstrap interval {m.group(1)} [{lo}, {hi}]", ok)
for line in rep.splitlines():
    m = re.match(r"\| (recall|precision) \| (.+) \|$", line)
    if m and "% > 0" in line:
        for c in [c.strip() for c in m.group(2).split("|")]:
            ci = re.search(r"\[(-?[\d.]+), (-?[\d.]+)\]", c)
            lo, hi = ci.groups()
            fmt = lambda v: f"$-{v[1:]}$" if v.startswith("-") else v
            check(f"contrast interval {m.group(1)} [{lo}, {hi}]", has(f"[{fmt(lo)}, {fmt(hi)}]"))
check("186 Test scene groups", "186 Test scene groups" in rep and has("186 Test scene groups"))

# ---- 5. Cost ----
cx = json.load(open(ROOT / "06_results/model_complexity_20261204/complexity.json"))["rows"]
lat = {(r["arm"], r["precision"]): r for r in rows("04_experiments/controlled_yolo26_resolution_v1/latency_benchmark_20261126/latency_per_arm.csv") if r["mode"] == "end_to_end"}
base = st.mean(r["gflops_fused"] for r in cx if r["arm"] == "E0_960")
for arm, lab in arm_lab.items():
    rr = [r for r in cx if r["arm"] == arm]
    gf = st.mean(r["gflops_fused"] for r in rr); pm = st.mean(r["params_fused"] for r in rr) / 1e6
    l32 = lat[(lab, "FP32")]; l16 = lat[(lab, "FP16")]
    s = (f"{lab} & {pm:.2f} & {gf:.1f} ($\\times${gf/base:.2f}) & {float(l32['mean_ms_seed_mean']):.2f} $\\pm$ {float(l32['mean_ms_seed_sd']):.2f} & "
         f"{float(l16['mean_ms_seed_mean']):.2f} $\\pm$ {float(l16['mean_ms_seed_sd']):.2f}")
    check(f"Table VI {lab}", has(s) or has(s.replace(f"{lab} &", f"{lab}    &")) or has(s.replace(f"{lab} &", f"{lab}   &")), s)

# ---- 6. Human audit ----
fs = json.load(open(ROOT / "06_results/clean_v2_human_scene_review_20261204/analysis/final/final_summary.json"))
check("4-label agreement 53.6% / kappa 0.29", has(f"{100*fs['raw_agreement_4label']:.1f}\\%") and has(f"\\kappa={fs['kappa_4label']:.2f}"))
check("binary agreement 81.4% / kappa 0.50", has(f"{100*fs['raw_agreement_same_vs_other']:.1f}\\%") and has(f"\\kappa={fs['kappa_same_vs_other']:.2f}"))
check("179 of 334 / 272 of 334", has(f"{round(fs['raw_agreement_4label']*334)} of 334") and has(f"{round(fs['raw_agreement_same_vs_other']*334)} of 334"))
check("155 four-way disagreements", fs["disagreements_4label"] == 155 and has("155 four-way"))
bc = fs["boundary_case_counts"]; hc = fs["historical_case_counts"]
check("3 confirmed / 30 unresolved boundary", bc["confirmed_same"] == 3 and bc["disputed_same"] == 30)
check("62 binary disagreements = 30 + 32", 334 - round(fs["raw_agreement_same_vs_other"] * 334) == 62 == bc["disputed_same"] + hc["disputed_same"] and has("62 binary"))
w = fs["boundary_unit_weighted"]
check("weighted 0.02% / 5.6% / 49.3%", has(f"{100*w['primary']:.2f}\\%") and has(f"{100*w['conservative']:.1f}\\%") and has(f"{100*w['extreme']:.1f}\\%"),
      f"{100*w['primary']:.3f} {100*w['conservative']:.2f} {100*w['extreme']:.2f}")
names = {"CENSUS_B1": "Geometry borderline$^\\ast$", "CENSUS_B2_only": "AI-reviewed$^\\ast$", "B4_cos_ge_0.80": "No geometry, cos $\\geq$ 0.80",
         "B3_low_texture": "Low local texture", "B5_cos_0.70_0.80": "No geometry, cos 0.70--0.80", "B6_cos_lt_0.70": "No geometry, cos $<$ 0.70",
         "H1_hist_direct": "Direct geometry", "H2_hist_transitive": "Transitive path"}
for p in fs["per_stratum"]:
    lab = names[p["stratum"]]
    rate = f"{100*p['primary_rate']:.1f}\\%" if p["primary_rate"] else "0\\%"
    cons = f"{100*p['conservative_rate']:.1f}\\%"
    pat = re.escape(f"{lab}") + r"\s*& " + f"{p['n']} & {p['confirmed_same']} & {p['disputed_same']} & " + re.escape(rate)
    ok = re.search(pat, FLAT) and cons in FLAT
    check(f"Table VII {p['stratum']}", ok, f"n={p['n']} conf={p['confirmed_same']} unres={p['disputed_same']} rate={rate} cons={cons}")
    if not p["stratum"].startswith(("CENSUS", "H")):
        up = f"{100*p['primary_ci'][2]:.1f}"
        check(f"upper bound {p['stratum']} {up}%", has(f"$\\leq${up}\\%"))
ic, iv = fs["scene_group_impact"]["confirmed"], fs["scene_group_impact"]["conservative"]
check("impact confirmed 6 groups, 2 Test groups, 4 images, 0.3%", (ic["scene_groups"], ic["test_groups"], ic["test_images_in_linked_groups"]) == (6, 2, 4)
      and has("six scene groups") and has("4 of the 1,325") and has(f"{ic['test_share_pct']:.1f}\\%"))
check("impact conservative 59 groups, 15 Test groups, 140 images, 10.6%", (iv["scene_groups"], iv["test_groups"], iv["test_images_in_linked_groups"]) == (59, 15, 140)
      and has("59 scene groups") and has("15 Test groups") and has("140 Test images") and has(f"{iv['test_share_pct']:.1f}\\%"))
sl = json.load(open(ROOT / "06_results/clean_v2_human_scene_review_20261204/custodian/selection_log.json"))
check("sample 334 / 660 / 471 / splits", (sl["total_pairs"], sl["unique_images"], sl["unique_scene_groups"]) == (334, 660, 471)
      and sl["splits_of_images"] == {"train": 337, "val": 186, "test": 137} and has("660 unique images (337 Train, 186 Validation, 137 Test)") and has("471 scene groups"))
check("164 skipped units", sl["skips"] == 164 and has("164 units"))
A = rows("06_results/clean_v2_human_scene_review_20261204/returns/Reviewer_A/basel_e9818efe91f4_decisions.csv")
B = rows("06_results/clean_v2_human_scene_review_20261204/returns/Reviewer_B/Reviewer_B_e9818efe91f4_decisions.csv")
ca = {k: sum(r["decision"] == k for r in A) for k in ("same_scene", "different_scene")}
cb = {k: sum(r["decision"] == k for r in B) for k in ("same_scene", "different_scene")}
check("reviewer label counts 91/71, 133/170", (ca["same_scene"], cb["same_scene"], ca["different_scene"], cb["different_scene"]) == (91, 71, 133, 170) and has("91 vs.\\ 71") and has("133 vs.\\ 170"))

wb = json.load(open(ROOT / "06_results/clean_v2_human_scene_review_20261204/analysis/final/weighted_bounds.json"))
for d, val in (("primary", "11.3"), ("conservative", "20.2")):
    check(f"weighted upper bound {d} {val}%", f"{100*wb[d]['simultaneous_upper_95']:.1f}" == val and has(f"{val}\\%"))
check("B6 unit share 63.4%", f"{100*wb['unit_share']['B6_cos_lt_0.70']:.1f}" == "63.4" and has("63.4\\%"))

# ---- 6b. Test overlap sensitivity and Validation intervals ----
sens = {(r["set"], r["quantity"], r["metric"]): r for r in rows("06_results/DUT_Clean_v2_Test_overlap_sensitivity_v1/sensitivity_ci.csv")}
pp = lambda r: (f"{100*float(r['estimate']):+.2f}", f"{100*float(r['ci95_low']):.2f}", f"{100*float(r['ci95_high']):.2f}")
for s in ("full", "X1", "X2"):
    e, lo, hi = pp(sens[(s, "E0_1280 - E0_960", "mAP50")])
    check(f"sensitivity {s} E0@1280-E0 mAP50", has(f"${e}$\\pp{{}} $[{lo}, {hi}]$"), f"{e} [{lo}, {hi}]")
e, lo, hi = pp(sens[("X2", "E1_P2_960 - E0_960", "tiny_recall")])
check("sensitivity X2 P2 Tiny recall", has(f"${e}$\\pp{{}} $[{lo}, {hi}]$"), f"{e} [{lo}, {hi}]")
for q in ("E1_P2_960 - E0_960", "E0_1280 - E0_960", "E0_1280 - E1_P2_960"):
    for m in ("mAP50", "mAP50_95", "recall", "tiny_recall"):
        st_ = {s: (float(sens[(s, q, m)]["estimate"]) > 0, float(sens[(s, q, m)]["ci95_low"]) > 0 or float(sens[(s, q, m)]["ci95_high"]) < 0)
               for s in ("full", "X1", "X2")}
        check(f"headline robust {q} {m}", len(set(st_.values())) == 1, str(st_))
changed = [(q, m) for q in ("E0_1280 - E0_960",) for m in ("precision", "fp_per_image")
           if (float(sens[("X2", q, m)]["ci95_high"]) < 0 or float(sens[("X2", q, m)]["ci95_low"]) > 0)
           != (float(sens[("full", q, m)]["ci95_high"]) < 0 or float(sens[("full", q, m)]["ci95_low"]) > 0)]
check("status changes reported: precision and FP/image", len(changed) == 2 and has("precision and FP per image"))
vci = {(r["quantity"], r["metric"]): r for r in rows("06_results/scene_redundancy_phase0_20261203/bootstrap_ci.csv") if r["subset"] == "all"}
for m, txt in (("tiny_recall", "$[+0.80, +7.72]$"), ("mAP50", "$[+0.35, +3.07]$")):
    r = vci[("E1_P2_960 - E0_960", m)]
    check(f"Validation interval P2 {m}", f"$[{100*float(r['ci95_low']):+.2f}, {100*float(r['ci95_high']):+.2f}]$" == txt and has(txt))
mo = {(r["arm"], r["precision"]): r for r in rows("04_experiments/controlled_yolo26_resolution_v1/latency_benchmark_20261126/latency_per_arm.csv") if r["mode"] == "model_only"}
for lab in ("E0@960", "E0@1280"):
    v = f"{float(mo[(lab, 'FP16')]['mean_ms_seed_mean']):.2f}\\,ms"
    check(f"FP16 model-only {lab} {v}", has(v))
check("CUDA synchronization stated", has("CUDA synchronization") and "torch.cuda.synchronize()" in
      (ROOT / "04_experiments/controlled_yolo26_resolution_v1/latency_benchmark_20261126/benchmark.py").read_text(encoding="utf-8"))
check("backbone-only initialization in abstract", "backbone-only COCO initialization" in re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", TEX, re.S).group(1))

# ---- 7. Historical matrix ----
cmp_txt = (ROOT / "04_experiments/evaluation/COMPARISON.md").read_text(encoding="utf-8")
for v in ("0.720", "0.703", "0.724", "0.598"):
    check(f"2x2 value {v}", v in cmp_txt and has(v))
check("709 / 1,032 / 53.5%", "709" in cmp_txt and "1,032" in cmp_txt and has("709 of the 1,325") and has("1,032") and has("53.5\\%"))

# ---- 7b. Historical-model diagnostic (Section 6.5.1, Table 8) ----
HS = "06_results/leakage_stratified_eval_20261210"
hv = json.load(open(ROOT / "06_results/leakage_stratified_eval_verification_20261210/verification.json", encoding="utf-8"))
check("diagnostic verification all passed", hv["passed"] == hv["total"], f"{hv['passed']}/{hv['total']}")
per = {r["subset"]: r for r in rows(f"{HS}/per_stratum_metrics.csv")}
comp = {r["subset"]: r for r in rows(f"{HS}/comparability.csv")}
con = {(r["contrast"], r["metric"]): r for r in rows(f"{HS}/contrasts.csv")}


def sg(x):  # signed pp as typeset: +0.21 / $-$1.41
    v = f"{100 * float(x):.2f}"
    return v.replace("-", "$-$") if v.startswith("-") else "+" + v


names = {"train_linked": "Train-linked", "unlinked": "No known overlap", "val_only_linked": "Validation-only linked",
         "pool": "All evaluated"}
for key, label in names.items():
    p, c = per[key], comp[key]
    row = " & ".join([label, f"{int(c['images']):,}", f"{int(c['scene_groups']):,}"]
                     + [f"{100 * float(p[m]):.2f}" for m in ("mAP50", "mAP50_95", "recall", "recall_size_standardised")]
                     + [f"{float(c['Tiny_pct']):.1f}", f"{float(c['area_ratio_median']):.5f}"])
    check(f"Table 8 row {label}", has(row), row)
for a, label in (("train_linked", "Train-linked $-$ no known"), ("val_only_linked", "Validation-only $-$ no known")):
    cells = [f"{sg(con[(a + ' - unlinked', m)]['delta'])} [{sg(con[(a + ' - unlinked', m)]['ci95_low'])}, "
             f"{sg(con[(a + ' - unlinked', m)]['ci95_high'])}]" for m in ("mAP50", "mAP50_95", "recall", "recall_size_standardised")]
    check(f"Table 8 contrast {label}", has(f"{label} & & & " + " & ".join(cells)), " | ".join(cells))
for m in ("recall_Small", "recall_Medium", "tiny_recall"):
    r = con[("train_linked - unlinked", m)]
    s = f"{sg(r['delta'])}\\pp{{}} [{sg(r['ci95_low'])}, {sg(r['ci95_high'])}]"
    check(f"text contrast {m}", has(s), s)
r = con[("pool - unlinked", "mAP50")]
check("text pool-level mAP50 contrast", has(f"{sg(r['delta'])}\\pp{{}} [{sg(r['ci95_low'])}, {sg(r['ci95_high'])}]"))
check("Tiny objects in no-known-overlap category (18)", int(comp["unlinked"]["Tiny_n"]) == 18 and has("only 18 Tiny objects"))
check("Tiny shares 41.7% vs 4.8%", has(f"{float(comp['train_linked']['Tiny_pct']):.1f}\\% vs.\\ {float(comp['unlinked']['Tiny_pct']):.1f}\\%"))
check("median area ratios", has(f"{float(comp['train_linked']['area_ratio_median']):.5f} vs.\\ {float(comp['unlinked']['area_ratio_median']):.5f}"))
oc = json.load(open(ROOT / f"{HS}/overlap_counts.json", encoding="utf-8"))
check("pool split 1,032 / 366 and 263 excluded",
      has("Train (1,032) or Validation (366)") and has("The 263 original-Test images") and oc["pool"]["scene_linked_to_original_train"]["of"] == 1398)
check("category counts reconcile to 1,398", sum(int(comp[k]["images"]) for k in ("train_linked", "unlinked", "val_only_linked")) == 1398
      and has("(988 images, 210 scene groups)") and has("(372 images, 357 groups)") and has("(38 images, 31 groups)"))
info = hv["info"]
n336, n323 = info["unlinked_images_with_uncertain_colocate_pair_to_train_val"], info["unlinked_images_with_uncertain_colocate_pair_to_train"]
check("unresolved candidate pairs 336 (90.3%) / 323", has(f"{n336} ({100 * n336 / 372:.1f}\\%)") and has(f"{n323} of them"))
check("Val-only standardized recall valid draws", has(f"{int(con[('val_only_linked - unlinked', 'recall_size_standardised')]['valid_draws']):,} draws"))
check("Fig. 1 contains '1,398 original-Test images'", "1,398 original-Test images" in FIGFLAT)
check("10,000 draws, stratified", has("stratified by category (10,000 draws)"))

# ---- 7c. Design coverage and unequal compute (2026-12-11) ----
ratio = {arm: st.mean(r["gflops_fused"] for r in cx if r["arm"] == arm) / base for arm in arm_lab}
r1280, rp2 = ratio["E0_1280"], ratio["E1_P2_960"]
check("compute ratios in text match complexity.json",
      has(f"1280\\,px input and the P2 head used {r1280:.2f}$\\times$ and {rp2:.2f}$\\times$")
      and has(f"E0@1280 needs {r1280:.2f}$\\times$ and E1-P2@960 {rp2:.2f}$\\times$"), f"{r1280:.2f} / {rp2:.2f}")
LIMIT = ("The experimental design is not fully factorial. The P2 variant was evaluated only at 960\\,px; therefore, "
         "interactions between detection-head design and input resolution were not investigated. Furthermore, the evaluated "
         "configurations differ in computational cost, preventing conclusions about their relative effectiveness under matched computational budgets.")
check("factorial/compute limitation present (verbatim)", has(LIMIT))
FUTURE = ("Future work should investigate a full factorial design combining standard and P2 detection heads at multiple input "
          "resolutions, together with compute-matched comparisons, additional training seeds, and an independently defined evaluation protocol.")
check("future-work direction present (verbatim)", has(FUTURE))
QUAL = "Under the shared training recipe and the evaluated computational budgets, E0@1280"
check("qualified E0@1280 wording in contribution and Discussion (2x)", FLAT.count(QUAL) == 2, str(FLAT.count(QUAL)))
check("qualified wording in Conclusion", has("under the shared training recipe and the evaluated computational budgets, E0@1280 (YOLO26-s at 1280\\,px)"))
check("abstract states differing compute", "whose computational costs differ" in abstract_text())
for bad in ("helped more than an extra", "improved accuracy more than the P2", "more than adding a P2 head",
            "Head or Pixels", "pixels beat", "instead of a P2", "no need for P2", "replaces the P2",
            "at equal cost, the", "interaction between the P2 head and input resolution was measured"):
    check(f"unqualified resolution-vs-P2 phrase absent: {bad}", bad.lower() not in FLAT.lower())

n_ineff = FLAT.count("P2 head is ineffective")
check("'P2 head is ineffective' only in negated context", n_ineff == FLAT.count("does not establish that the P2 head is ineffective"), str(n_ineff))

# ---- 8. Terminology ----
for bad in ("statistically significant", "significantly", "outperform", "real-time", "long-range", "proves", "state-of-the-art"):
    check(f"forbidden phrase absent: {bad}", bad.lower() not in TEX.lower())
for term in ("leakage-free", "scene-disjoint"):
    ctx = [FLAT[max(0, m.start()-60):m.end()+10] for m in re.finditer(term, FLAT)]
    neg = all(re.search(r"\bnot\b|\bnever\b|not as", c) for c in ctx)
    check(f"'{term}' only in negated contexts ({len(ctx)} uses)", neg, " || ".join(ctx))
check("approved terminology used", has("scene-grouped split with measured residual overlap"))

# ---- 9. Citations and cross-references ----
cited = set(k.strip() for grp in re.findall(r"\\cite\{([^}]*)\}", TEX) for k in grp.split(","))
bibkeys = set(re.findall(r"@\w+\{([^,]+),", BIB))
check("every \\cite key exists in references.bib", cited <= bibkeys, f"missing: {sorted(cited - bibkeys)}")
check("every bib entry is cited", bibkeys <= cited, f"uncited: {sorted(bibkeys - cited)}")
labels = set(re.findall(r"\\label\{([^}]*)\}", TEX)); refs = set(re.findall(r"\\ref\{([^}]*)\}", TEX))
check("every \\ref has a \\label", refs <= labels, f"missing: {sorted(refs - labels)}")
check("every table and figure label is referenced", {l for l in labels if l.startswith(("tab:", "fig:"))} <= refs, f"unreferenced: {sorted({l for l in labels if l.startswith(('tab:', 'fig:'))} - refs)}")
check("braces balanced", TEX.count("{") == TEX.count("}"), f"{TEX.count('{')} vs {TEX.count('}')}")
check("begin/end balanced", len(re.findall(r"\\begin\{", TEX)) == len(re.findall(r"\\end\{", TEX)))
abstract = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", TEX, re.S).group(1)
check("abstract <= 250 words", len(abstract.split()) <= 250, f"{len(abstract.split())} words")

# ---- report ----
fails = [r for r in results if not r[1]]
lines = ["# Manuscript consistency audit", "", f"Checks: {len(results)} · passed: {len(results)-len(fails)} · failed: {len(fails)}", "",
         "| Result | Check | Detail |", "|---|---|---|"]
lines += [f"| {'PASS' if ok else '**FAIL**'} | {n} | {d.replace('|', '/')[:160]} |" for n, ok, d in results]
(ROOT / "paper/latex/AUDIT_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"{len(results)} checks, {len(fails)} failed")
for n, ok, d in fails:
    print("FAIL:", n, "|", d)
sys.exit(1 if fails else 0)
