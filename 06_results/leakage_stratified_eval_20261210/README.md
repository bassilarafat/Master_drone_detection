# Leakage-stratified evaluation of the original-split model (2026-12-10)

Protocol: `docs/LEAKAGE_STRATIFIED_EVAL_PROTOCOL_20261210.md` (SHA-256 `34f37b3c5e2b…`, recorded before inference). Checkpoint `YOLO26s_baseline-5/best.pt` (`13360cdd9631…`), imgsz 960, conf 0.001 (AP) / 0.25 (operating), NMS IoU 0.7, evaluator `paper_metrics`. Stratified scene-group bootstrap, 10,000 draws, seed 20261210. Values in %.

## Per stratum

| Subset | Images | Scene groups | mAP50 | mAP50-95 | Recall | Precision | Tiny recall | Size-std. recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| pool | 1398 | 598 | 97.58 | 73.44 | 97.39 | 96.70 | 97.49 | 97.37 |
| train_linked | 988 | 210 | 97.79 | 71.57 | 97.30 | 97.01 | 97.36 | 97.52 |
| unlinked | 372 | 357 | 97.59 | 78.86 | 97.88 | 96.34 | 100.00 | 98.18 |
| val_only_linked | 38 | 31 | 92.72 | 74.83 | 94.74 | 92.31 | 100.00 | 93.88 |

## Contrasts (pp, 95% scene-bootstrap interval)

| Contrast | mAP50 | mAP50-95 | Recall | Tiny recall | Size-std. recall |
| --- | --- | --- | --- | --- | --- |
| train_linked - unlinked | +0.21 [-1.41, +1.73] | -7.29 [-10.99, -3.88] | -0.58 [-2.25, +1.28] | -2.64 [-4.27, -1.19] | -0.67 [-2.21, +1.00] |
| pool - unlinked | -0.01 [-1.24, +1.09] | -5.42 [-7.99, -3.02] | -0.49 [-1.74, +0.86] | -2.51 [-4.05, -1.14] | -0.81 [-1.95, +0.42] |
| val_only_linked - unlinked | -4.87 [-15.74, +2.63] | -4.03 [-13.80, +4.48] | -3.14 [-11.63, +2.67] | +0.00 [+0.00, +0.00] | -4.30 [-14.23, +2.38] |

## Comparability

| Subset | Objects | Tiny % | Small % | Medium % | Large % | Area ratio median | p10–p90 | Largest group % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| pool | 1416 | 30.9 | 36.6 | 26.8 | 5.7 | 0.00216 | 0.00021–0.04655 | 1.6 |
| train_linked | 1001 | 41.7 | 37.6 | 18.4 | 2.4 | 0.00070 | 0.00018–0.02806 | 2.2 |
| unlinked | 377 | 4.8 | 34.5 | 45.9 | 14.9 | 0.01628 | 0.00195–0.11366 | 1.9 |
| val_only_linked | 38 | 7.9 | 31.6 | 57.9 | 2.6 | 0.01375 | 0.00172–0.04753 | 5.3 |

## Overlap counts

- Retained original-Test images scene-linked to original Train: 1201 / 1661 (72.3%); byte-identical image in original Train: 0.
- Pool: 988 / 1398 (70.7%) scene-linked; byte-identical: 0.
- Context (provenance only): 709 / 1325 Clean_v2 Test images are original-Train images.

Size-standardised recall uses the pooled train_linked ∪ unlinked size mix over bins present in both: Tiny 31.6%, Small 36.7%, Medium 25.9%, Large 5.8%.

## Limits

One model, one seed, one dataset. The strata are not randomised: recurring scenes can differ in difficulty from one-off scenes, and the AP contrast is not size-standardised. Scene groups follow the declared audit, not native video identifiers; uncertain links do not count, which biases the contrast toward zero. The bootstrap covers scene sampling only. Not a measure of inflation in published results or of differences between architectures.
