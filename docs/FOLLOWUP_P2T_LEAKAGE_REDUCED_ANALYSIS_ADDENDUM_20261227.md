# Follow-up study 2026-12-15: reduced Part B analysis addendum (2026-12-27)

**Status:** pre-registered analysis for Deviation 2
(`docs/FOLLOWUP_P2T_LEAKAGE_DEVIATION2_20261227.md`). It is fixed before any level-40 run starts,
and it is hash-bound with its code by `configs/paper/FOLLOWUP_REDUCED_PARTB_20261227_LOCK.json`.

**Sealed analysis:** the addendum `docs/FOLLOWUP_P2T_LEAKAGE_ANALYSIS_ADDENDUM_20261215.md` and
`src/drone_detection/followup_did.py` are unchanged and are imported.

**Code:**
- `src/drone_detection/followup_reduced.py`
- `tools/analyze_followup_reduced.py --mode analyze`
- tests in `tests/test_followup_reduced.py`

## 1. Inputs

Six runs of arm `E0_960`:
- level 0 (clean), seeds 17, 42 and 123, from `04_experiments/controlled_yolo26_v3/E0_Y26`;
- level 40 (leaky), seeds 17, 42 and 123, from `04_experiments/followup_20261215/E0_960/L40`.

The analysis refuses unless every run passes all of these checks:
- `state.json` COMPLETED at epoch 100;
- Validation evaluation COMPLETED with `last.pt` (checkpoint SHA-256 match), with no Test flag;
- evaluation at imgsz 960, confidence 0.25 and matching IoU 0.5;
- a training list identical, in set and order, to `leakage_injection.level_lists(manifest, level)`;
- point metrics re-derived from `predictions.jsonl` matching the run's `summary.json` (sealed
  check);
- size-stratified Tiny counts agreeing with the sealed run data;
- the parent locks and the reduced lock verifying in full.

The level-0 check has already passed for all three seeds
(`06_results/followup_reduced_partB_preflight_20261227*/level0_compatibility.json`).

## 2. Subsets and strata

All subsets are fixed by the sealed injection plan. Donor images are excluded from every subset.
Exposure is a property of a scene group, so every group lies entirely in one stratum.

| Subset | Definition | Groups | Images | GT Tiny / Small / Medium / Large |
|---|---|---|---|---|
| E | evaluation subset; never trained at any level | 321 | 1046 | 355 / 442 / 194 / 84 |
| E_exp_40 | E images of groups that supplied donors at level ≤ 40 | 29 | 343 | 146 / 169 / 27 / 6 |
| E_unexp_40 | the other E images | 292 | 703 | 209 / 273 / 167 / 78 |
| E_unexp_multi_40 | E_unexp_40 restricted to multi-image groups (sensitivity 2) | 65 | 476 | 208 / 192 / 74 / 10 |

Bootstrap strata, by scene group:

| Stratum | Groups |
|---|---|
| exposed | 29 |
| unexposed, multi-image | 65 |
| unexposed, single-image | 227 |

The counts are GT-only design support
(`06_results/followup_reduced_partB_preflight_20261227_v2/design_support.json`).

## 3. Metrics

Definitions follow `paper_metrics` (sealed) and are identical for both arms:
- operating confidence 0.25;
- one-to-one, score-ordered matching at IoU 0.5;
- prediction floor 0.001, NMS IoU 0.7, max_det 300;
- 101-point AP;
- object sizes by GT box area in original pixels: Tiny < 1024 ≤ Small < 9216 ≤ Medium < 65536 ≤ Large.

| Metric | Definition | Role |
|---|---|---|
| `tiny_recall` | recall of Tiny GT boxes | **primary (DiD)** |
| `mAP50` | AP at IoU 0.5 | **primary (DiD)** |
| `mAP50_95` | mean AP over IoU 0.50:0.05:0.95 | secondary |
| `precision`, `recall` | at the operating point | secondary |
| `fppi` | all false positives per image | secondary |
| `bg_fppi` | Background FPs per image | secondary |
| `bg_fp` | Background FP count | secondary; no DiD |
| `recall_tiny`, `recall_small`, `recall_medium`, `recall_large` | recall per GT size class | **sensitivity 1** |

A Background FP is an unmatched prediction with confidence ≥ 0.25 and IoU 0 to every GT box.

`bg_fp` is a count, so it is compared only between arms on the same fixed subset. Its DiD uses
the rate `bg_fppi`. `recall_tiny` equals `tiny_recall`, and a test checks this.

Precision, FP rates and AP are not stratified by size, because a false positive has no GT size.

## 4. Estimands

Let M_L(S) be the seed-mean metric of level L on subset S.

1. **Overall change on fixed E:** M_40(E) − M_0(E), the apparent inflation.
2. **Exposed and unexposed change:** M_40(S) − M_0(S) for S = E_exp_40, E_unexp_40 and
   E_unexp_multi_40.
3. **DiD (primary for `tiny_recall` and `mAP50`):**
   DiD = [M_40(E_exp) − M_0(E_exp)] − [M_40(E_unexp) − M_0(E_unexp)].
   This is the sealed B-primary estimand (`followup_did.did`), and a test checks the equality.
4. **Sensitivity 2, multi-image DiD:**
   DiD_multi = [M_40(E_exp) − M_0(E_exp)] − [M_40(E_unexp_multi) − M_0(E_unexp_multi)].
   This removes the 227 single-image groups, which can never be exposed, from the control.
   - It is computed for every metric except `bg_fp`.
   - It is interpreted only if E_exp and E_unexp_multi each have ≥ 10 groups and ≥ 30 Tiny GT.
     They do (29 / 65 groups; 146 / 208 Tiny). Otherwise it would be a point estimate only.
5. **Sensitivity 1, size-stratified recall:** estimands 1–4 for each `recall_<size>`. A row is
   flagged `sparse` when a subset it uses has fewer than 30 GT objects of that size. This is
   known in advance for:
   - Medium in E_exp (27);
   - Large in E_exp (6) and in E_unexp_multi (10).

   Sparse rows are reported, but never interpreted.
6. **Cell means** M_0(S) and M_40(S), for every subset and metric.
7. **Per-seed paired differences.** For each seed s, the level-40 run is paired with the level-0
   run of the same seed. Estimands 1–5 are computed per seed, then reported as seed 17 / 42 / 123,
   mean, SD (ddof = 1), min, max, and whether all three share a sign.

## 5. Intervals

Two paired scene-group bootstraps are run, each with 2000 draws and numpy seed 20261204, with
seeds averaged inside each draw and 95 % percentile intervals.

- **(a) Sealed procedure, used for every reading in §6:** all 321 Validation groups are resampled
  together, exactly as in the sealed analysis.
  - It respects the strata, because a group never crosses them.
  - The number of exposed groups varies between draws (expected 29).
- **(b) Stratified check, reported alongside (a):** groups are resampled within the three strata
  of §2. Each draw therefore keeps exactly 29 exposed, 65 unexposed multi-image and 227
  unexposed single-image groups, matching the fixed design.
  - If (a) and (b) disagree on whether a primary interval excludes 0, both are reported, and the
    reading says "sensitive to the bootstrap scheme".

**Pairing:** in each draw, one weight vector is applied to every run (clean and leaky, all seeds)
and every subset, so each clean/leaky difference is taken on the same resampled scenes. This is
verified two ways:
- a unit test with identical arms;
- a preflight self-test on the real level-0 predictions used as both arms, with both schemes. Every
  paired difference was exactly 0 in every draw
  (`06_results/followup_reduced_partB_preflight_20261227_v2/bootstrap_pairing_self_test.json`).
  An unpaired bootstrap would not give 0.

**What the intervals cover:** sampling variance from evaluation scenes. They do **not** cover
training variance across seeds, which is shown separately by the per-seed SD (n = 3).

**Language:** intervals are descriptive. No p-values are reported, and the word "significant" is
not used.

## 6. Reading rules, fixed in advance

- **Primary outcomes:** the DiD for `tiny_recall` and for `mAP50` (estimand 3, interval (a)).
  Every other quantity is secondary, sensitivity or descriptive. No sensitivity result can
  replace or overrule a primary result.
- **Wording for a primary DiD:**
  - Positive with the 95 % interval excluding 0 and the same sign in all three seeds: "a
    leakage-associated advantage on exposed scenes at this injection level".
  - Interval including 0: "no difference detected at this sample size". It is never reported as
    "no leakage effect".
- **Sensitivity 2:** if DiD_multi agrees in sign with the primary DiD, the reading is that the
  result does not depend on the single-image control groups. If it differs, the primary result is
  reported as "sensitive to the composition of the control group".
- **Sensitivity 1:** used to describe where a change occurs (which size classes). It does not
  confirm or refute the primary outcome. Sparse rows are not interpreted.
- **Overall change on E:** reported as the apparent change a leaky benchmark would show. It is not
  attributed to leakage alone, because of the donor/removal mismatch (§7).
- **Donor/removal mismatch:** every result table carries the size mismatch of Deviation 2 §4.
- **Extrapolation:** no result is extrapolated to other levels, other architectures, Test, or
  other datasets.

## 7. Donor/removal mismatch and the parallel-trends assumption

**Mismatch.** The sealed removal is stratified only by "contains ≥ 1 Tiny" at the Train share, so
the leaky training set differs from the clean one in object size as well as in scene overlap:

| Size | Donors added | Train removed | Net | Relative to L0 training |
|---|---|---|---|---|
| Tiny | 146 | 175 | **−29** | −0.87 % |
| Small | 155 | 99 | **+56** | +2.69 % |
| Medium | 28 | 46 | −18 | −2.68 % |
| Large | 4 | 11 | −7 | −3.18 % |
| All | 333 | 331 | +2 | +0.03 % |

**Parallel trends.** The DiD reads the change in E_exp minus the change in E_unexp as the effect
of scene exposure. It assumes that, without exposure, E_exp and E_unexp would have changed
equally between the clean and leaky training sets. Threats:

1. **The groups differ in kind.**
   - E_unexp contains all 227 single-image scene groups. E_exp can contain none, since a
     single-image group cannot supply donors.
   - E_unexp is richer in Medium/Large objects: 245 of 727 objects, against 33 of 348 in E_exp.
   - Any change in training that acts differently by object size or scene type violates the
     assumption. Sensitivity 2 removes the single-image groups. Sensitivity 1 shows the change
     per size class.
2. **The size mismatch is such a change.** L40 training has 29 fewer Tiny objects and 56 more
   Small ones. E_exp and E_unexp have similar Tiny shares (42 % and 29 %), but E_exp has
   proportionally more Small objects. The sign of the resulting bias is not known in advance.
   Its size is bounded by a shift of under 3 % in any size class of the training set.
3. **Spill-over into the control.** Donors also lie slightly closer to 156 E_unexp images, and
   2 of them cross CLS cosine 0.85. This would bias the DiD toward 0.
4. **Not testable here.** There is one pre-period (level 0) and one post-period (level 40), so the
   assumption cannot be checked from the data. The exposed and unexposed cell means at level 0
   are reported so that a reader can see the baseline gap.

## 8. Design limitations

- **One architecture (E0, YOLO26s at 960):** nothing is learned about whether P2, P2T or higher
  resolution are more or less sensitive to leakage, or about rank reversals.
- **One injection level (40):** no dose-response. Level 40 exposes 29 groups, with donors making
  up 5.2 % of training. The size of the effect at other levels is unknown, and no linearity is
  assumed.
- **Three seeds:** the seed SD is estimated from n = 3 and is itself imprecise. For calibration
  only, the earlier E0 seed SD on full Validation was 2.0 points for Tiny recall and 0.26 points
  for mAP50-95.
- **E is not fresh:** it is part of the Clean_v2 Validation split, which was already used and
  reported in the first study. It was never used for training or model selection in these arms,
  since `last.pt` is fixed at epoch 100.
- **The scene groups come from the declared audit,** not from video identities. Residual
  undetected overlap affects both arms.
- **Fixed checkpoint:** the leaky runs validate on all 1827 Validation images during training,
  including donors now in training. This changes nothing, because `last.pt` is fixed and no
  selection uses Validation.

## 9. Outputs

The analysis writes once to `06_results/followup_reduced_partB_<UTC date>/`:

| File | Contents |
|---|---|
| `estimates.csv` | estimands 1–6, intervals (a) and (b), role, support flag |
| `per_seed_paired.csv` | estimand 7 |
| `per_run_metrics.csv` | all metrics for 6 runs × 4 subsets |
| `design_support.json` | the GT support of §2 |
| `run_audit.json` | the checks of §1 |
| `manifest.json` | hashes of inputs, outputs and the lock |
