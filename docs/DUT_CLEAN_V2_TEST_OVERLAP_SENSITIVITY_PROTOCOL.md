# DUT Clean_v2 Test: residual-overlap sensitivity protocol

Status: **PRE-SPECIFIED, not executed.** Committed to git before the analysis
runs; the script refuses to run while this file has uncommitted changes.

## 1. Purpose

The blinded two-reviewer boundary audit
(`06_results/clean_v2_human_scene_review_20261204/`) found Clean_v2 boundary
pairs judged as the same scene. In the audit's own impact count:

- **Confirmed** (both reviewers *same scene*): the pairs link 2 Test scene
  groups holding 4 Test images.
- **Conservative** (either reviewer *same scene*): the pairs link 15 Test scene
  groups holding 140 Test images.

This protocol checks whether the Test contrasts reported in the paper change
when those Test scene groups are removed. It is a sensitivity analysis. It does
not claim to remove all residual overlap: the counts come from a sample of
boundary pairs, and unsampled pairs may link further groups.

## 2. Nature of this Test access (disclosure)

- **Third, analysis-only access to Test outcomes**, after the 28 Nov one-shot
  evaluation and the scene-level uncertainty re-analysis (protocol
  `DUT_CLEAN_V2_TEST_REDUNDANCY_PROTOCOL.md`). No inference, no checkpoint, no
  Test image is opened. Inputs are the same nine hash-verified
  `predictions.jsonl` and `summary.json` files.
- Nothing is selected using Test. The exclusion sets are defined only by the
  audit register, which was completed before this protocol was written.
- All three Test accesses must be disclosed wherever Test results are reported.

## 3. Exclusion sets (fixed)

From `analysis/final/boundary_case_register_PRIVATE.csv`, take every pair in
the given cases and collect the scene groups on its Test side
(`split_a == test` → `grp_a`, `split_b == test` → `grp_b`):

| Set | Cases | Expected Test groups / images |
| --- | --- | --- |
| X1 | `confirmed_same` | 2 / 4 |
| X2 | `confirmed_same`, `disputed_same` | 15 / 140 |

The script aborts if the derived counts differ from this table. Whole scene
groups are removed, because the scene group is the bootstrap unit.

## 4. Analysis

For each set, remove its Test scene groups and, on the remaining images:

- recompute each run's metrics with the project evaluator, and each arm's mean
  over seeds 17, 42 and 123;
- compute the paired scene-group bootstrap exactly as in the redundancy
  protocol: same draw for all nine runs, seeds averaged within a draw,
  **10,000 draws, RNG seed 20261204**, 95% percentile intervals.

Arms, contrasts and metrics are those of the redundancy protocol: E0@960,
E1-P2@960 and E0@1280; E1-P2 − E0@960, E0@1280 − E0@960 and
E0@1280 − E1-P2; mAP50, mAP50-95, recall, precision, Tiny recall, FP per image
and Background FP per image.

Before the subsets are analysed, the full Test set must replay every run's
`summary.json` within 1e-9.

## 5. Reporting rules (fixed before execution)

- Report every contrast for both sets next to the full-Test values, whatever
  the direction.
- Same wording rules as before: "the 95% scene-bootstrap interval excluded /
  included zero"; no p-values and no significance language.
- A full-Test conclusion is called "robust to the audited overlap" only if,
  for both X1 and X2, the point estimate keeps its sign and the
  interval-excludes-zero status is unchanged. Any change is reported as such.

## 6. Execution

`src/drone_detection/test_overlap_sensitivity.py`, run once via
`tools/run_test_overlap_sensitivity.py`. Single use: an execution record is
written to `06_results/DUT_Clean_v2_Test_overlap_sensitivity_v1/` before any
prediction is read. Outputs: `sensitivity_ci.csv`, `report.md` and
`manifest.json` (protocol, source, register and input hashes).
