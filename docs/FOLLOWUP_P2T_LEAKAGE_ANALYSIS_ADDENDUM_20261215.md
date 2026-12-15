# Follow-up study 2026-12-15: analysis addendum (pre-registered before any new run)

| Item | Value |
|---|---|
| Status | Pre-registered on 2026-12-15, **before the first follow-up training run started** (0 of 36 runs existed). Bound by `configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215_ANALYSIS_LOCK.json`. |
| Parent protocol | `docs/FOLLOWUP_P2T_LEAKAGE_INJECTION_PROTOCOL_20261215.md` (sealed; unchanged) |
| Code | `src/drone_detection/followup_did.py`, `tools/analyze_followup_did.py`; tests `tests/test_followup_did.py` |

This addendum fixes the implementation details that the parent protocol (§A.5, §B.5, §C.2) left open. It changes no estimand, level, arm, seed or run.

## 1. Inputs and checks

- **Inputs.** For every run, the saved epoch-100 Validation predictions (`evaluation/val/predictions.jsonl`, all 1,827 Validation images) and its `summary.json`.
  - Level 0 of E0@960, E1-P2@960 and E0@1280 uses the existing laptop runs.
- **Checks before any estimate is computed.** The analysis aborts on any failure:
  - every record has split `val`;
  - the image set equals the frozen Validation set;
  - the follow-up lock hashes match;
  - recall, precision, mAP50, mAP50-95, Tiny recall and the Background-FP count, re-derived from the predictions, match both the evaluator and the stored `summary.json` (tolerance 1e-9).
- **Verify mode.** `--part verify` performs these checks and reports only counts, never a metric. On 2026-12-15 it verified the 9 existing reference runs and listed the 36 planned runs as missing.

## 2. Subsets

- **VAL:** all 1,827 Validation images (part A).
- **E:** the 1,046 evaluation images (role `E`). Donor images (role `D`) are excluded from every part-B subset, for every run, including runs that never trained on them.
- **E_exp(p) / E_unexp(p):** E images whose scene group is, or is not, exposed at level p, as defined by the sealed injection manifest.

## 3. Estimands as implemented

**Part A** (level-0 runs, subset VAL):
- **A.5 primary:** E4-P2T@960 − E1-P2@960 and E4-P2T@960 − E0@960.
- **A.6** (labelled secondary): E0@1024 − E1-P2@960 and E0@1024 − E0@960.
- Arm means are also reported for E0@960, E1-P2@960, E4-P2T@960, E0@1024 and E0@1280.

**Part B** (subset E and its exposure split):
- **B-primary:** DiD_a(p) for every planned (arm, p > 0):
  - E0@960 at 20, 40, 60 and 80;
  - E1-P2@960, E4-P2T@960 and E0@1280 at 40 and 80.
- **B-secondary-1:** M_a,p(E) − M_a,0(E).
- **B-secondary-2:**
  - Pairwise gaps G_ab(p) for all six pairs of the four part-B arms, at levels 0, 40 and 80, on E, E_exp(p) and E_unexp(p).
  - Rank reversal (on E): opposite sign from level 0 **and** both 95 % intervals excluding 0. Otherwise the reading is "no reversal detected at this sample size".
  - Kendall's τ of the arm ordering against level 0, at levels 40 and 80, descriptive only.

**Metrics:**
- Primary: Tiny recall (at operating confidence 0.25) and mAP50.
- Secondary: recall, precision, FP per image, and mAP50-95.

## 4. Intervals

- **Method.** Paired scene-group bootstrap over the 321 Validation scene groups. Every group keeps at least one E image.
  - 2,000 draws, seed 20261204.
  - The same draw is applied to every run and every subset.
  - Seed means are averaged inside each draw.
  - 95 % percentile intervals.
- **Undefined draws.** A draw in which a subset has no Tiny ground truth gives an undefined Tiny recall. Such draws are dropped for that estimand, and `valid_draws` is reported.
- **mAP50-95** is reported as a point estimate only. Intervals are computed only if `--ap5095-intervals` is used, and that choice is recorded in the output manifest.
- **Reporting.** Descriptive only: no significance language and no multiplicity adjustment. Every pre-specified row is reported.

## 5. When each part is analysed

- **Part A** runs once all level-0 cells exist (E4-P2T@960 and E0@1024, 3 seeds each). Its result cannot change part B, whose plan is sealed.
- **Part B** runs only when every planned part-B cell has all three seeds. The tool refuses an incomplete part.
- **Per-run summaries.** Each run's own end-of-run `summary.json` covers all Validation images, including donors that the run trained on. It is not used for any decision, and it is not reported as a study result.
- **Outputs.** `06_results/followup_p2t_leakage_<UTC date>_part<A|B>/` (`estimates.csv`, `rank_reversals.csv`, `kendall_tau.csv`, `manifest.json` with input hashes). Written once; never overwritten.
