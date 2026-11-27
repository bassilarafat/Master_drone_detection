# YOLO26s YOLO26s Drone Detection Experimental Audit

Audit date: 2026-11-10

## Executive summary

The exact candidate experiment is `04_experiments/YOLO26s_baseline-5`, not YOLO26n, YOLOv8s, or a P2/GAM variant. Its checkpoint metadata identifies YOLO26s and Ultralytics 8.4.157. A fresh Ultralytics test evaluation on the current DUT Anti-UAV test split reproduced the reported mAP50:95 after rounding (0.719649 -> 0.720), but not the other three exact reported values. The test result is therefore reproducible for this checkpoint/configuration, but scientific reliability is limited by extensive exact duplication within test and documented cross-split scene overlap.

## Original experiment identification

| Item | Evidence |
|---|---|
| Checkpoint | `04_experiments/YOLO26s_baseline-5/weights/best.pt` |
| Checkpoint SHA-256 | `13360cdd96314739c8b22ae56161d065bf03387ad2676094e321a02643ccaf67` |
| Architecture | YOLO26s, fused: 120 layers, 9,465,567 parameters, 20.8 GFLOPs |
| Metadata version | Ultralytics 8.4.157 |
| Dataset | `02_datasets/DUT_Anti_UAV/data.yaml`, one class `UAV` |
| Training output | `04_experiments/YOLO26s_baseline-5/` |

Other YOLO26s checkpoints exist (`baseline-2`, `baseline-3`, P2 transfer learning, GAM), so a filename alone would not identify the model. The selected checkpoint is the one whose metadata and training output correspond to the baseline-5 run.

## Training configuration

`args.yaml` reports: pretrained `yolo26s.pt`; 100 epochs; batch 4; image size 960; device 0; workers 2; seed 0; deterministic true; optimizer auto; configured `lr0=0.01`, `lrf=0.01`, momentum 0.937, weight decay 0.0005; AMP true; mosaic 1.0 with close-mosaic 10; HSV 0.015/0.7/0.4; translate 0.1; scale 0.5; horizontal flip 0.5; no rotation/shear/perspective/vertical flip/mixup/cutmix/copy-paste; `rect=false`; NMS IoU 0.7; max detections 300; training validation split `val`.

The training CSV has 100 rows. Its best validation mAP50:95 is 0.66897 at epoch 90, and the final row is 0.66712. These are validation metrics, not test metrics. The training log/config does not establish a separate historical test evaluation, original test dataset snapshot, or test-time checkpoint-selection protocol.

## Dataset integrity

The current independent counts are train 5,199 images/5,244 paired objects, validation 2,600/2,621, and test 2,200/2,245. See [DATASET_INTEGRITY_REPORT.md](./DATASET_INTEGRITY_REPORT.md) for missing labels, invalid annotations, exact hashes, pHash candidates, and scene leakage evidence.

## Fresh reproduced evaluation

Command-equivalent configuration: `model.val(data=data.yaml, split="test", imgsz=960, batch=4, conf=0.001, iou=0.7, max_det=300, rect=False, device=0, workers=0)`. `conf=0.001` is appropriate for AP calculation; it does not impose the custom fixed-confidence threshold 0.25. The run used the original `best.pt`, evaluated 2,200 images and 2,245 objects, and wrote plots/log artifacts to `Reproduced_Evaluation/ultralytics_test-2/`.

| Metric | Reported | Reproduced | Absolute difference |
|---|---:|---:|---:|
| Precision | 0.981 | 0.979963919 | 0.001036081 |
| Recall | 0.960 | 0.961247216 | 0.001247216 |
| mAP50 | 0.978 | 0.979687174 | 0.001687174 |
| mAP50:95 | 0.720 | 0.719649295 | 0.000350705 |

The complete machine-readable comparison is [METRICS_COMPARISON.csv](./METRICS_COMPARISON.csv).

## Validation versus test

The training validation curve peaks at 0.66897 mAP50:95; the fresh test run is 0.719649. This is a split difference, not evidence that the model improved between validation and test. The repository also contains earlier validation-only experiments and custom fixed-threshold analyses. Their P/R values cannot be substituted for standard test metrics. The available evidence does not show that the four reported numbers were copied from one historical output line; only the fresh test run demonstrates their joint behavior for the identified checkpoint.

## Custom object-level evaluation

The repository’s object-level notebook protocol uses confidence 0.25, prediction NMS IoU 0.70 where configured, matching IoU 0.50, and descending-confidence greedy one-to-one GT assignment. It explicitly prevents reusing a matched GT and counts unmatched GTs as FN. This is a fixed-threshold object-count protocol and is not equivalent to Ultralytics AP or its threshold-selected P/R.

The claimed `TP=2176, FP=85, FN=69` gives:

- Precision = `2176/(2176+85) = 0.962406015`
- Recall = `2176/(2176+69) = 0.969265033`
- F1 = `0.965823347`

Those calculations are arithmetically correct. However, the repository does not contain a test prediction ledger or custom test summary proving those counts belong to the selected baseline-5 checkpoint and current test labels. The prominent `2176` occurrence in the relevant notebook is a processing-progress output, not proof of TP. The saved final object-level analyses found in the repository are validation analyses with different totals.

The separate error table has 47 misses (`13+14+14+6`). It is a restricted error-characteristics table, not a complete FN ledger: it contains 47 reviewed/characterized cases, while an object-level FN total counts every unmatched GT under its protocol. There is no evidence sufficient to identify the missing 22 cases precisely; they should not be forced to match.

## Identified problems and scientific limitations

1. The current test set has 539 exact duplicate pairs and 1,661 unique byte contents among 2,200 files.
2. The repository’s scene audit documents cross-split shared scenes despite non-identical bytes; sequence IDs and a complete source crosswalk are unresolved.
3. Historical run dataset snapshots are not immutable, so exact historical provenance is incomplete.
4. Validation metrics, built-in test metrics, and custom confidence-0.25 object metrics were mixed in prior reporting.
5. The reported P/R/mAP50 values are not exactly reproduced by the fresh run, although differences are small; this may reflect rounding, version, preprocessing, NMS, or an undocumented evaluation context.
6. There is no auditable prediction ledger tying the claimed custom TP/FP/FN counts to the selected test run.

## Final researcher verdict

1. **Is mAP@50:95 = 0.720 correct?** **REPRODUCED** as a rounded value: exact fresh result 0.719649295.
2. **Is Precision = 0.981 correct?** **NOT VERIFIED**; fresh result 0.979963919.
3. **Is Recall = 0.960 correct?** **NOT VERIFIED**; fresh result 0.961247216.
4. **Is mAP50 = 0.978 correct?** **NOT VERIFIED**; fresh result 0.979687174.
5. **Are all four metrics from the same checkpoint and same test evaluation?** **PARTIALLY VERIFIED**. One fresh evaluation gives all four, but historical provenance of the reported tuple is not proven.
6. **Are the test results scientifically reliable?** **PARTIALLY VERIFIED** technically reproducible, but weakened by duplicate weighting, scene overlap, and missing immutable dataset provenance.
7. **Is there evidence of data leakage?** **YES, evidence of scene-level cross-split overlap**; exact-byte cross-split duplication is zero in the current state, but scene independence is not established.
8. **Can these results be confidently reported to a thesis supervisor?** **Only with qualifications**. Report the exact reproduced values, checkpoint/configuration, dataset caveats, and do not present the four rounded values as an independently verified historical tuple.
