# Clean_v2 independent human scene review — final report (two reviewers, no adjudication)

Date: 2026-12-06. Inputs are unchanged raw files in `../../returns/`. Script: `../../custodian/final_analysis.py`. Numbers: `final_summary.json`, `per_stratum_final.csv`. Pair-level register (private): `boundary_case_register_PRIVATE.csv`.

## 1. Agreement (all 334 pairs, original decisions)

| Outcome | Raw agreement | Cohen's κ |
|---|---:|---:|
| 4 labels (same / related / different / uncertain) | 53.6 % (179/334) | 0.293 |
| `same_scene` vs other (primary outcome) | 81.4 % (272/334) | 0.497 |
| `same_scene` ∪ `related_scene` vs other | 68.0 % (227/334) | 0.365 |

Confusion matrix (rows Reviewer_A, columns Reviewer_B; order same, related, different, uncertain):
`[50 25 14 2] / [16 33 56 1] / [5 29 96 3] / [0 0 4 0]`. Reviewer_A labelled `same_scene` more often (91 vs 71) and `different_scene` less often (133 vs 170).

## 2. Boundary pairs (Q1): 245 pairs crossing Clean_v2 splits

| Case | Pairs |
|---|---:|
| **Confirmed same scene** (both `same_scene`) | **3** |
| **Unresolved: one reviewer `same_scene`** (always Reviewer_A) | **30** |
| Both `related_scene` | 25 |
| One `related_scene`, other `different` or `uncertain` | 84 |
| `uncertain` involved, no `same`/`related` | 7 |
| Both `different_scene` | 96 |

Per stratum (one-sided 95 % exact upper bound in brackets for the primary rate; two-sided 95 % CI for the conservative rate):

| Stratum | n | Confirmed | Unresolved | Primary rate | Conservative rate (either same) | Extreme (either same/related) |
|---|---:|---:|---:|---|---|---:|
| Census B1: geometry borderline | 21 | 1 | 4 | 4.8 % (census) | 23.8 % (census) | 85.7 % |
| Census B2: AI-reviewed | 17 | 0 | 2 | 0 % (census) | 11.8 % (census) | 47.1 % |
| B4: cosine ≥ 0.80 | 59 | 2 | 11 | 3.4 % [≤ 10.3 %] | 22.0 % [12.3, 34.7] | 67.8 % |
| B3: low texture | 59 | 0 | 5 | 0 % [≤ 5.0 %] | 8.5 % [2.8, 18.7] | 44.1 % |
| B5: cosine 0.70–0.80 | 59 | 0 | 7 | 0 % [≤ 5.0 %] | 11.9 % [4.9, 22.9] | 59.3 % |
| B6: cosine < 0.70 | 30 | 0 | 1 | 0 % [≤ 9.5 %] | 3.3 % [0.1, 17.2] | 50.0 % |

Boundary-wide estimate, weighted by population units (protocol §5): primary 0.02 %, conservative 5.6 %, extreme 49.3 %. The extreme bound counts every `related_scene` judgement as leakage. `related_scene` means a shared location or shooting context without the same shot, so this bound is very loose.

## 3. Positive controls (Q2): 89 historical cross-split pairs the pipeline had confirmed

| Stratum | n | Both same | One same | No `different` from either reviewer? |
|---|---:|---:|---:|---|
| H1: direct geometry | 59 | 34 (57.6 %) | 21 | Yes. Reviewer_B never said `different`; Reviewer_A said `different` 5 times |
| H2: transitive path | 30 | 13 (43.3 %) | 11 | Reviewer_B never said `different`; Reviewer_A said `different` 2 times |

At least one reviewer said `same_scene` for 93.2 % (H1) and 80.0 % (H2) of positive controls, versus 3.3–23.8 % in the boundary strata. Both reviewers separate pipeline-confirmed links from Clean_v2 boundary pairs.

## 4. Scene-group-level implications

| Definition | Boundary pairs | Scene-group links | Scene groups | Split pairs | Test groups | Test images in those groups |
|---|---:|---:|---:|---|---:|---:|
| Confirmed | 3 | 3 | 6 | Train–Test 2, Train–Val 1 | 2 | 4 of 1,325 (0.3 %) |
| Conservative (confirmed + unresolved) | 33 | 31 | 59 | Train–Val 17, Train–Test 12, Val–Test 4 | 15 | 140 of 1,325 (10.6 %) |

These counts cover only sampled pairs. Unsampled boundary pairs in the same strata may link further groups, so the counts describe the sample. They are not a census of contaminated Test images.

## 5. Interpretation for Clean_v2 integrity

- Two independent blinded reviewers jointly confirmed 3 of 245 sampled boundary pairs as the same scene. All 3 are in the highest-risk strata (one geometry-borderline census pair, two pairs with DINOv2 cosine ≥ 0.80). Reviewers jointly confirmed no same-scene pair in the low-texture, mid-similarity or low-similarity strata.
- Residual scene overlap therefore exists across Clean_v2 boundaries. Under the primary definition it is rare and concentrated where the pipeline's own risk scores were highest. Under the conservative definition it reaches about one pair in five in the highest-similarity stratum.
- Clean_v2 is frozen and is not corrected. The 3 confirmed pairs are disclosed. Any repair would be a new dataset version.
- Permitted claim: *"scene-group-aware split with residual cross-split scene overlap, quantified by a blinded two-reviewer audit."* Not permitted: "leakage-free", "scene-disjoint", "sequence-disjoint".

## 6. Limitations of this review

1. Moderate agreement on the primary outcome (κ = 0.50) and fair agreement on 4 labels (κ = 0.29). Most 4-label disagreement is `related` vs `different`.
2. Both reviewers worked fast (median about 3.3–3.5 s per pair, against the planned 20–30 s).
3. No adjudication: 30 boundary pairs remain unresolved. Every one of them is a pair Reviewer_A called `same_scene` and Reviewer_B did not.
4. The author unblinded Reviewer_A's results before Reviewer_B finished. Reviewer_B was not informed of them.
5. Sample, not census: per-stratum upper bounds apply to sampled strata only. Pairs never retrieved by the pipeline are outside the review population.
6. Scene judgement only. Sequence or video identity cannot be judged from image pairs.
7. Inclusion probabilities are approximate (164 units skipped to avoid image reuse).
