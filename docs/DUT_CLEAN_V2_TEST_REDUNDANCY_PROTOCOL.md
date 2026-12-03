# DUT Clean_v2 Test: scene-level uncertainty re-analysis protocol

Status: **PRE-SPECIFIED, not executed.** This document is committed to git before
the analysis runs; the commit timestamp is the pre-registration record. The
analysis script refuses to run while this file has uncommitted changes and
records its SHA-256 and commit in the output.

## 1. Purpose

The sealed one-shot Test evaluation of 28 November 2026
([protocol](DUT_CLEAN_V2_TEST_PROTOCOL_20261128.md), lock `932c44c3…`) reports
each arm's mean and sample SD over three training seeds. That SD describes
training-seed variability only. It does not describe uncertainty from the
sample of scenes in Test, which matters because Test is scene-redundant: the 10
largest of its 186 scene groups contain 60.5% of the 1,325 Test images.

This protocol adds one thing: a 95% scene-level interval for each arm and each
pre-specified contrast, computed from the **already saved** Test predictions.
It does not test new models, change any setting, or add new metrics.

## 2. Nature of this Test access (disclosure)

- **Second, analysis-only access to Test outcomes.** No inference, no checkpoint
  access, no Test image is opened. Inputs are the nine `predictions.jsonl` files
  and `summary.json` files written by the 28 November run, and the scene group
  of each Test image from the release metadata.
- **Prior knowledge.** Arm means, seed SDs and point estimates of every contrast
  are already known from the first access. The only new information is their
  scene-level interval.
- While preparing this protocol, the first record of one Test prediction file
  was displayed to check the file format. No metric was computed from it.
- **No selection.** Checkpoints, operating confidence, NMS, matching IoU and all
  evaluator settings are those of the first access. Nothing here is used to
  choose a model, threshold or metric.
- Both Test accesses must be disclosed wherever Test results are reported.

## 3. Frozen inputs and integrity checks (any failure aborts)

- Dataset release `DUT_Anti_UAV_Clean_v2@ad46c518…` (pinned identity check).
- For each arm (E0_960, E1_P2_960, E0_1280) and seed (17, 42, 123):
  `06_results/DUT_Clean_v2_Test_20261128/test_predictions/<arm>_seed_<seed>/predictions.jsonl`
  and `summary.json`. Each SHA-256 must equal the value recorded in
  `06_results/DUT_Clean_v2_Test_20261128/execution_state.json`.
- Evaluator `src/drone_detection/paper_metrics.py`: SHA-256 must equal the value
  in the first access's `test_manifest.json`.
- Every record must have `split == "test"`, and its `scene_group_id` must match
  `split_assignment.csv`.
- Replay: with unit weights, recomputed precision, recall, mAP50, mAP50-95,
  Tiny recall and Background-FP count must equal each run's `summary.json`
  within 1e-9.

## 4. The analysis (the only one)

- Paired scene-group bootstrap: resample the 186 Test scene groups with
  replacement; the same draw is applied to all nine runs. Within a draw, each
  arm's value is the mean of its three seeds.
- **10,000 draws, RNG seed 20261204**, 95% percentile intervals.
- Arms: E0@960, E1-P2@960, E0@1280. Contrasts: E1-P2 − E0@960,
  E0@1280 − E0@960, E0@1280 − E1-P2.
- Metrics: mAP50, mAP50-95, recall, precision, Tiny recall, FP per image,
  Background FP per image (operating point: confidence 0.25, IoU 0.50).
- Reported for each arm and contrast: point estimate, 95% interval, and share
  of draws above zero (contrasts).

Not part of this protocol: scene-macro metrics, unique FP sites and
Train-exposure analyses. They remain Validation-only diagnostics.

## 5. Interpretation rules (fixed before execution)

- Wording: "the 95% scene-bootstrap interval excluded / included zero". No
  p-values, no "statistically significant".
- All quantities are reported whatever their direction. There is no
  multiplicity correction; the three contrasts are interpreted as a set.
- Point estimates equal those of the first access by construction; the paper
  keeps reporting them as mean ± seed SD, with the scene interval added.

## 6. Known limitations (stated in advance)

- With 186 scenes and the largest 10 holding 60.5% of images, intervals will
  be wide and percentile intervals may under-cover.
- The interval describes scene-sampling uncertainty only. Seed variability is
  averaged within each draw and reported separately as seed SD.
- Scene groups come from a conservative co-allocation that may merge distinct
  scenes.
- Test is not an external benchmark.

## 7. Execution

- Code: `src/drone_detection/test_scene_bootstrap.py`, run with
  `tools/run_test_scene_bootstrap.py`. It reuses the Validation-tested
  bootstrap functions of `scene_redundancy_analysis`.
- Single use: an execution record is written to
  `06_results/DUT_Clean_v2_Test_redundancy_v1/execution_record.json`
  **before** any prediction is read; a second execution is refused.
- Outputs: `bootstrap_ci.csv`, `report.md` and `manifest.json` (input, source
  and protocol hashes). One claims-table update follows.
