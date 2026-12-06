"""Draw the approved stratified sample for the Clean_v2 independent human scene review.

Approved by the author on 2026-12-04: standard design, Test images included.
Protocol: ../SAMPLING_PROTOCOL_APPROVED.md. Read-only on all inputs.

Usage (repo root):  .venv/Scripts/python.exe <this file>
"""
import csv, hashlib, json, random, sys
from pathlib import Path
import pandas as pd

SEED = 20261204
ROOT = Path(__file__).resolve().parents[3]
DS = ROOT / "02_datasets/DUT_Anti_UAV_Clean_v2"
HIST = ROOT / "06_results/Gate2_scene_sequence_audit_v1_20261109/complete_cross_split_scene_leakage/complete_confirmed_scene_pairs.csv"
OUT = Path(__file__).resolve().parent
# Processing order is fixed (risk order); later strata skip images already used.
PLAN = [("B4_cos_ge_0.80", 59), ("B3_low_texture", 59), ("B5_cos_0.70_0.80", 59),
        ("B6_cos_lt_0.70", 30), ("H1_hist_direct", 59), ("H2_hist_transitive", 30)]

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

def main():
    inputs = {p: sha(p) for p in [DS / "fresh_boundary_geometry.csv", DS / "scene_groups.csv",
              DS / "dataset_manifest.csv", HIST] + [DS / f"visual_iteration{i}_decisions.json" for i in range(2, 7)]}
    man = pd.read_csv(DS / "dataset_manifest.csv", usecols=["image", "new_relative_image", "new_split", "image_sha256", "scene_group_id"])
    path = dict(zip(man.image, man.new_relative_image)); split = dict(zip(man.image, man.new_split))
    isha = dict(zip(man.image, man.image_sha256)); grp = dict(zip(man.image, man.scene_group_id))

    g = pd.read_csv(DS / "fresh_boundary_geometry.csv", low_memory=False,
                    usecols=["image_a", "image_b", "cosine_similarity", "geometry_decision", "geometry_reason"])
    g["key"] = [tuple(sorted(x)) for x in zip(g.image_a, g.image_b)]
    g["unit"] = [tuple(sorted((grp[a], grp[b]))) for a, b in zip(g.image_a, g.image_b)]
    low = g.geometry_reason.eq("insufficient_local_texture"); ng = g.geometry_decision.eq("NO_GEOMETRIC_SUPPORT"); c = g.cosine_similarity
    strata = {"B1_geometry_borderline": g[g.geometry_decision.eq("REVIEW") & ~low],
              "B3_low_texture": g[low], "B4_cos_ge_0.80": g[ng & (c >= .80)],
              "B5_cos_0.70_0.80": g[ng & (c >= .70) & (c < .80)], "B6_cos_lt_0.70": g[ng & (c < .70)]}
    assert sum(len(v) for k, v in strata.items()) == len(g) == 282293

    h = pd.read_csv(HIST, usecols=["image_a", "image_b", "scene_group_id_a", "review_decision"])
    h["key"] = [tuple(sorted(x)) for x in zip(h.image_a, h.image_b)]; h["unit"] = h.scene_group_id_a
    strata["H1_hist_direct"] = h[h.review_decision.eq("CONFIRMED_SAME_SCENE")]
    strata["H2_hist_transitive"] = h[h.review_decision.eq("CONFIRMED_PATH")]

    # Census: B1 plus every AI-reviewed final-boundary pair (AI decision is never read for selection).
    bkeys = set(g.key); ai = set()
    for i in range(2, 7):
        for d in json.load(open(DS / f"visual_iteration{i}_decisions.json")):
            k = tuple(sorted((d["image_a"], d["image_b"])))
            if k in bkeys: ai.add(k)
    b1 = set(strata["B1_geometry_borderline"].key)
    rows, used, skips, census_keys = [], set(), [], sorted(b1 | ai)
    unit_of = dict(zip(g.key, g.unit))
    for k in census_keys:
        lab = "+".join(x for x, s in [("B1", b1), ("B2_ai_reviewed", ai)] if k in s)
        rows.append(dict(stratum="CENSUS_" + lab, key=k, unit=unit_of[k], incl_prob_unit=1.0, incl_prob_within=1.0, stratum_units=None))
        used.update(k)

    rng = random.Random(SEED); order_log = {}
    for name, n in PLAN:
        df = strata[name].drop(columns=[], errors="ignore")
        by_unit = {u: sorted(map(tuple, grp_df.key)) for u, grp_df in df.groupby("unit")}
        units = sorted(by_unit, key=str); rng.shuffle(units)
        order_log[name] = {"units_total": len(units), "pairs_total": int(len(df))}
        got = 0
        for u in units:
            if got == n: break
            cand = by_unit[u][:]; rng.shuffle(cand)
            pick = next((k for k in cand if not (set(k) & used)), None)
            if pick is None:
                skips.append(dict(stratum=name, unit=str(u), reason="all pairs reuse an already-selected image")); continue
            rows.append(dict(stratum=name, key=pick, unit=u, incl_prob_unit=None, incl_prob_within=1 / len(by_unit[u]), stratum_units=len(units)))
            used.update(pick); got += 1
        order_log[name]["selected"] = got
        if got < n: sys.exit(f"Stratum {name}: only {got}/{n} selectable")
        for r in rows:
            if r["stratum"] == name: r["incl_prob_unit"] = n / len(units)  # approximate; skips logged

    # Write custodian table (private) and the neutral pairs.csv for prepare_package.py
    with open(OUT / "selected_pairs_PRIVATE.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["source_pair_id", "stratum", "image_a_id", "image_b_id", "split_a", "split_b", "path_a", "path_b",
                                       "sha256_a", "sha256_b", "sampling_unit", "unit_inclusion_prob_approx", "within_unit_prob", "stratum_units"])
        pairs = []
        for i, r in enumerate(rows, 1):
            a, b = r["key"]
            if rng.random() < .5: a, b = b, a  # random A/B side so side never encodes split
            pid = f"S{i:04d}"
            w.writerow([pid, r["stratum"], a, b, split[a], split[b], path[a], path[b], isha[a], isha[b], str(r["unit"]),
                        r["incl_prob_unit"], r["within_prob"] if "within_prob" in r else r["incl_prob_within"], r["stratum_units"]])
            pairs.append([pid, path[a], path[b]])
    with open(OUT / "pairs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["pair_id", "image_a", "image_b"]); w.writerows(pairs)
    with open(OUT / "skip_log.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["stratum", "unit", "reason"]); w.writeheader(); w.writerows(skips)
    imgs = {x for r in rows for x in r["key"]}
    log = dict(seed=SEED, plan=PLAN, processing_order=["CENSUS"] + [p[0] for p in PLAN], census_pairs=len(census_keys),
               census_B1=len(b1), census_B2_ai_reviewed=len(ai), census_overlap=len(b1 & ai), strata=order_log,
               total_pairs=len(rows), unique_images=len(imgs), unique_scene_groups=len({grp[x] for x in imgs}),
               splits_of_images={s: sum(split[x] == s for x in imgs) for s in ("train", "val", "test")},
               skips=len(skips), input_sha256={str(k.relative_to(ROOT)): v for k, v in inputs.items()},
               pairs_csv_sha256=sha(OUT / "pairs.csv"), ai_decisions_used_for_selection=False)
    (OUT / "selection_log.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in log.items() if k != "input_sha256"}, indent=2))

if __name__ == "__main__":
    main()
