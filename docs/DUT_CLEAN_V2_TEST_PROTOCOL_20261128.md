# DUT Clean_v2 final Test protocol

Status: **executed once and integrity-verified on 28 November 2026**. The
general paper-training and Validation workflows remain Test-locked. This
separate amendment authorized only the nine listed epoch-100 `last.pt`
checkpoints and did not permit model, threshold, NMS, or checkpoint selection
from Test.

## Frozen design

- Dataset: immutable `DUT_Anti_UAV_Clean_v2`; the release and Test membership
  are bound in `test_manifest.json`.
- Arms: E0@960, E1-P2@960, and E0@1280; seeds 17, 42, and 123 for each arm.
- Checkpoint: the completed epoch-100 `last.pt` from each fixed run. No
  `best.pt`, seed selection, or checkpoint replacement.
- Evaluation: project unified evaluator; prediction floor 0.001, operating
  confidence 0.25, NMS IoU 0.70, matching IoU 0.50, max detections 300, batch 1,
  non-rectangular, non-augmented, standard NMS. Image size is 960 for E0/E1 and
  1280 for E0@1280.
- Metrics: precision, recall, mAP50, mAP50-95, size-stratified recall, TP/FP/FN,
  geometric FP subtypes, and images with no predictions. AP uses the documented
  101-point precision-envelope implementation, not the full COCO crowd/area
  ignore protocol.
- Aggregation: report every seed and each arm's mean and sample SD (`ddof=1`).
  The repeated runs share the same images; this SD describes training-seed
  variability, not image-population uncertainty or statistical significance.
- Integrity: record all checkpoint, dataset, evaluator, raw-prediction, and
  output hashes. Verify the frozen dataset before and after the complete run.
- Single use: `seal` creates the immutable protocol manifest without opening
  Test images. `evaluate` creates a one-time execution record before accessing
  dataset content. If execution fails after that point, the Test exposure is
  recorded and the runner refuses a second execution.

## Execution

From the repository root in the pinned project environment:

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe tools\run_clean_v2_test.py seal
.\.venv\Scripts\python.exe tools\run_clean_v2_test.py evaluate
```

The seal step writes `06_results/DUT_Clean_v2_Test_20261128/test_manifest.json`.
Inspect and preserve it before running `evaluate`. Results are written to the
same directory, including `test_per_seed.csv`, `test_per_arm.csv`,
`test_predictions/`, `test_recall_by_size.csv`, `test_fp_subtypes.csv`,
`test_no_detection_images.csv`, `execution_state.json`, and
`test_validation_report.md`.

The sealed lock is
`932c44c3ba1cb591d6dad0ff423561d52a1db94ee8f663ed2139a6ad53f803b2`.
All nine model runs completed on all 1,325 Test images. Dataset verification
passed before and after inference; all 88 recorded output hashes were checked,
and metrics were replayed from the saved predictions.

| Arm | AP50 % | AP50–95 % | Tiny recall % | FP | FN |
|---|---:|---:|---:|---:|---:|
| E0@960 | 81.04 ± 0.73 | 52.70 ± 0.45 | 66.90 ± 0.87 | 190.7 ± 39.3 | 319.3 ± 12.2 |
| E1-P2@960 | 80.30 ± 1.41 | 52.15 ± 0.75 | 69.38 ± 1.91 | 208.0 ± 45.7 | 308.0 ± 12.5 |
| E0@1280 | 84.39 ± 2.42 | 55.83 ± 1.72 | 71.87 ± 2.26 | 159.3 ± 60.0 | 283.0 ± 25.2 |

Values are mean ± sample SD across the three fixed seeds. The complete metric
table and every per-seed result are in
[test_validation_report.md](../06_results/DUT_Clean_v2_Test_20261128/test_validation_report.md)
and [test_per_seed.csv](../06_results/DUT_Clean_v2_Test_20261128/test_per_seed.csv).
One model-seed case produced no detections: `train_00189.jpg` for E1-P2 seed 17;
the filename's historical prefix does not indicate its current split.

## Interpretation limits

This is a held-out Clean_v2 Test evaluation for these controlled runs. It is not
an external benchmark and is not claimed to be independent of all historical
project evaluations or exposure. Test does not provide an independently
verified negative-only population, so FP/image is descriptive and cannot
establish an operational false-alarm rate. Semantic FP interpretation requires
separate human review.
