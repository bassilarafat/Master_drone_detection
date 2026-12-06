"""Joint per-stratum results of Reviewer_A and Reviewer_B (protocol §5). Read-only on inputs."""
import csv, json, sys
from collections import Counter, defaultdict
from pathlib import Path
from scipy.stats import beta
R = Path(__file__).resolve().parents[1]
A = {r["blind_pair_id"]: r for r in csv.DictReader(open(R / "analysis/Reviewer_A_single/joined_decisions_PRIVATE.csv", encoding="utf-8"))}
B = {r["blind_pair_id"]: r for r in csv.DictReader(open(R / "analysis/Reviewer_B_single/joined_decisions_PRIVATE.csv", encoding="utf-8"))}
def cp(k, n): return (0 if k == 0 else beta.ppf(.025, k, n-k+1), 1 if k == n else beta.ppf(.975, k+1, n-k), 1-.05**(1/n) if k == 0 else beta.ppf(.95, k+1, n-k))
def kappa(x, y):
    n = len(x); po = sum(a == b for a, b in zip(x, y)) / n
    cx, cy = Counter(x), Counter(y); pe = sum(cx[k]*cy[k] for k in set(x)|set(y)) / n**2
    return (po - pe) / (1 - pe) if pe < 1 else None
order = ["CENSUS_B1", "CENSUS_B2_only", "B4_cos_ge_0.80", "B3_low_texture", "B5_cos_0.70_0.80", "B6_cos_lt_0.70", "H1_hist_direct", "H2_hist_transitive"]
g = defaultdict(list)
for p in A: g[A[p]["group"]].append(p)
out, rows = [], []
for s in order:
    P = g[s]; n = len(P); a = [A[p]["decision"] for p in P]; b = [B[p]["decision"] for p in P]
    both = sum(x == y == "same_scene" for x, y in zip(a, b)); either = sum("same_scene" in (x, y) for x, y in zip(a, b))
    lo, hi, up = cp(both, n)
    out.append(dict(stratum=s, n=n, A_same=a.count("same_scene"), B_same=b.count("same_scene"), both_same=both, either_same=either,
                    both_same_ci95=[lo, hi], both_same_upper95=up, agree4=sum(x == y for x, y in zip(a, b)) / n,
                    kappa_same_vs_other=kappa([x == "same_scene" for x in a], [y == "same_scene" for y in b])))
    print(f"{s:20s} n={n:2d} A={a.count('same_scene'):2d} B={b.count('same_scene'):2d} both={both:2d} either={either:2d} both%={100*both/n:4.1f} [{100*lo:.1f},{100*hi:.1f}] agree4={100*out[-1]['agree4']:.0f}%")
allA = [A[p]["decision"] for p in A]; allB = [B[p]["decision"] for p in A]
bd = [p for p in A if not A[p]["group"].startswith("H")]
k2 = kappa([x == "same_scene" for x in allA], [y == "same_scene" for y in allB])
k3 = kappa([A[p]["decision"] in ("same_scene", "related_scene") for p in A], [B[p]["decision"] in ("same_scene", "related_scene") for p in A])
both_bd = [p for p in bd if A[p]["decision"] == B[p]["decision"] == "same_scene"]
for p in sorted(A):
    rows.append(dict(blind_pair_id=p, source_pair_id=A[p]["source_pair_id"], stratum=A[p]["stratum"], split_a=A[p]["split_a"], split_b=A[p]["split_b"],
                     A=A[p]["decision"], B=B[p]["decision"], agree=A[p]["decision"] == B[p]["decision"], ai_decision=A[p]["ai_decision"]))
with open(R / "analysis/joint/joint_decisions_PRIVATE.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
with open(R / "analysis/joint/disagreements_for_third_adjudicator_PRIVATE.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows([r for r in rows if not r["agree"]])
summ = dict(strata=out, kappa_same_vs_other_all=k2, kappa_same_or_related_vs_other_all=k3,
            boundary_pairs_both_same=[(p, A[p]["stratum"], A[p]["split_a"], A[p]["split_b"]) for p in both_bd],
            boundary_A_same_B_same_given_A=f"{len(both_bd)}/{sum(A[p]['decision']=='same_scene' for p in bd)}")
(R / "analysis/joint/joint_summary.json").write_text(json.dumps(summ, indent=2), encoding="utf-8")
print("kappa same-vs-other", round(k2, 3), "kappa same|related-vs-other", round(k3, 3))
print("boundary both same:", summ["boundary_pairs_both_same"], summ["boundary_A_same_B_same_given_A"])
