# Paper tables (frozen)

Generated 2026-12-04T00:34:41.883509+00:00 by `tools/build_paper_tables.py`. Every value is read from a saved evidence file; sources and hashes are in `manifest.json`. Mean ± sample SD (ddof = 1) over training seeds 17, 42, 123. Brackets: 95% paired scene-group bootstrap interval over the 186 Test scenes (10,000 draws); scene bootstrap is reported for Test only.

## T1. Historical split -> Clean_v2 split (retained images)

| historical_split | to_train | to_val | to_test | retained |
| --- | --- | --- | --- | --- |
| train | 3503 | 981 | 709 | 5193 |
| val | 1764 | 480 | 353 | 2597 |
| test | 1032 | 366 | 263 | 1661 |

5,205 of 9,451 retained images (55.07%) changed split; 709 of 1,325 Clean_v2 Test images were historical Train images.

## T2. Clean_v2 composition

| split | images | objects | scene_groups | tiny | small | medium | large | tiny_or_small_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| train | 6299 | 6317 | 1064 | 3344 | 2082 | 671 | 220 | 85.9 |
| val | 1827 | 1867 | 321 | 715 | 765 | 289 | 98 | 79.3 |
| test | 1325 | 1377 | 186 | 577 | 544 | 192 | 64 | 81.4 |

Total 9,451 images, 1,571 scene groups, 313 allocation blocks. Size bins: Tiny < 32², Small < 96², Medium < 256² px (original image).

## T3. Validation (1,827 images, 1,867 objects), per arm

| arm | mAP50 | mAP50-95 | Precision | Recall | F1 | Tiny recall | FP / image | Small recall | Medium recall | Large recall |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E0@960 | 79.62 ± 0.87 | 51.90 ± 0.26 | 87.38 ± 0.84 | 74.36 ± 1.57 | 80.34 ± 0.91 | 61.91 ± 2.04 | 0.110 ± 0.009 | 83.79 ± 1.93 | 78.55 ± 0.35 | 79.25 ± 1.18 |
| E1-P2@960 | 81.36 ± 0.99 | 53.01 ± 0.89 | 86.26 ± 1.31 | 76.54 ± 1.39 | 81.11 ± 1.33 | 66.15 ± 2.91 | 0.125 ± 0.012 | 85.53 ± 0.74 | 78.20 ± 1.51 | 77.21 ± 3.12 |
| E0@1280 | 83.49 ± 0.72 | 54.66 ± 0.51 | 87.92 ± 1.21 | 78.29 ± 0.08 | 82.82 ± 0.50 | 69.00 ± 0.49 | 0.110 ± 0.013 | 86.75 ± 1.06 | 78.55 ± 1.93 | 79.25 ± 0.59 |

## T4. Validation paired differences (same seed)

| contrast | metric | seed_17 | seed_42 | seed_123 | mean | seeds_positive |
| --- | --- | --- | --- | --- | --- | --- |
| E1-P2@960 − E0@960 | mAP50 (pp) | +1.93 | +2.28 | +1.01 | +1.74 | 3/3 |
| E1-P2@960 − E0@960 | mAP50-95 (pp) | +1.99 | +1.12 | +0.21 | +1.11 | 3/3 |
| E1-P2@960 − E0@960 | Precision (pp) | +0.33 | -2.14 | -1.57 | -1.12 | 1/3 |
| E1-P2@960 − E0@960 | Recall (pp) | +1.98 | +2.52 | +2.04 | +2.18 | 3/3 |
| E1-P2@960 − E0@960 | Tiny recall (pp) | +5.31 | +4.20 | +3.22 | +4.24 | 3/3 |
| E1-P2@960 − E0@960 | FP / image | -0.001 | +0.025 | +0.020 | +0.015 | 2/3 |
| E0@1280 − E0@960 | mAP50 (pp) | +3.78 | +4.19 | +3.64 | +3.87 | 3/3 |
| E0@1280 − E0@960 | mAP50-95 (pp) | +3.09 | +3.16 | +2.03 | +2.76 | 3/3 |
| E0@1280 − E0@960 | Precision (pp) | +1.95 | -0.60 | +0.28 | +0.54 | 2/3 |
| E0@1280 − E0@960 | Recall (pp) | +2.04 | +5.09 | +4.66 | +3.93 | 3/3 |
| E0@1280 − E0@960 | Tiny recall (pp) | +4.76 | +9.23 | +7.27 | +7.09 | 3/3 |
| E0@1280 − E0@960 | FP / image | -0.017 | +0.013 | +0.004 | +0.000 | 2/3 |
| E0@1280 − E1-P2@960 | mAP50 (pp) | +1.84 | +1.91 | +2.64 | +2.13 | 3/3 |
| E0@1280 − E1-P2@960 | mAP50-95 (pp) | +1.10 | +2.04 | +1.82 | +1.65 | 3/3 |
| E0@1280 − E1-P2@960 | Precision (pp) | +1.61 | +1.53 | +1.85 | +1.67 | 3/3 |
| E0@1280 − E1-P2@960 | Recall (pp) | +0.05 | +2.57 | +2.62 | +1.75 | 3/3 |
| E0@1280 − E1-P2@960 | Tiny recall (pp) | -0.56 | +5.03 | +4.06 | +2.84 | 2/3 |
| E0@1280 − E1-P2@960 | FP / image | -0.016 | -0.012 | -0.015 | -0.015 | 0/3 |

## T5. Locked Test (1,325 images, 1,377 objects), per arm

| arm | mAP50 | mAP50-95 | Precision | Recall | F1 | Tiny recall | FP / image | Small recall | Medium recall | Large recall |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E0@960 | 81.04 ± 0.73 [70.54, 88.90] | 52.70 ± 0.45 [44.29, 60.54] | 84.79 ± 2.50 [74.29, 92.95] | 76.81 ± 0.89 [66.10, 85.51] | 80.58 ± 0.79 | 66.90 ± 0.87 [46.79, 83.02] | 0.144 ± 0.030 [0.064, 0.261] | 83.27 ± 0.66 | 85.42 ± 1.38 | 85.42 ± 3.25 |
| E1-P2@960 | 80.30 ± 1.41 [70.26, 88.45] | 52.15 ± 0.75 [44.01, 60.09] | 83.79 ± 2.93 [71.59, 93.27] | 77.63 ± 0.91 [67.38, 85.84] | 80.57 ± 1.11 | 69.38 ± 1.91 [49.60, 84.93] | 0.157 ± 0.034 [0.061, 0.314] | 83.76 ± 1.53 | 82.99 ± 2.87 | 83.85 ± 3.25 |
| E0@1280 | 84.39 ± 2.42 [75.40, 90.91] | 55.83 ± 1.72 [47.51, 62.91] | 87.39 ± 4.38 [77.98, 94.53] | 79.45 ± 1.83 [69.81, 87.09] | 83.21 ± 2.74 | 71.87 ± 2.26 [53.66, 86.52] | 0.120 ± 0.045 [0.050, 0.224] | 85.78 ± 1.67 | 83.16 ± 3.39 | 82.81 ± 4.69 |

## T6. Locked Test paired differences and scene-level intervals

| contrast | metric | seed_17 | seed_42 | seed_123 | mean | seeds_positive | scene_ci95 | ci_excludes_0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E1-P2@960 − E0@960 | mAP50 (pp) | +0.86 | -2.23 | -0.86 | -0.74 | 1/3 | [-4.33, +2.30] | no |
| E1-P2@960 − E0@960 | mAP50-95 (pp) | +0.02 | -0.78 | -0.88 | -0.55 | 1/3 | [-2.77, +1.58] | no |
| E1-P2@960 − E0@960 | Precision (pp) | -1.01 | -2.00 | +0.01 | -1.00 | 1/3 | [-5.21, +3.25] | no |
| E1-P2@960 − E0@960 | Recall (pp) | -0.07 | +2.47 | +0.07 | +0.82 | 2/3 | [-0.84, +2.28] | no |
| E1-P2@960 − E0@960 | Tiny recall (pp) | +3.47 | +3.47 | +0.52 | +2.48 | 3/3 | [-0.42, +5.12] | no |
| E1-P2@960 − E0@960 | FP / image | +0.012 | +0.027 | +0.000 | +0.013 | 2/3 | [-0.033, +0.072] | no |
| E0@1280 − E0@960 | mAP50 (pp) | +5.04 | +3.68 | +1.32 | +3.35 | 3/3 | [+1.16, +5.56] | yes |
| E0@1280 − E0@960 | mAP50-95 (pp) | +3.80 | +3.95 | +1.64 | +3.13 | 3/3 | [+0.72, +4.81] | yes |
| E0@1280 − E0@960 | Precision (pp) | +5.60 | +6.11 | -3.93 | +2.60 | 2/3 | [-0.05, +5.05] | no |
| E0@1280 − E0@960 | Recall (pp) | +3.34 | +3.70 | +0.87 | +2.64 | 3/3 | [+0.71, +4.58] | yes |
| E0@1280 − E0@960 | Tiny recall (pp) | +6.24 | +6.07 | +2.60 | +4.97 | 3/3 | [+1.75, +8.56] | yes |
| E0@1280 − E0@960 | FP / image | -0.058 | -0.058 | +0.045 | -0.024 | 1/3 | [-0.056, +0.005] | no |
| E0@1280 − E1-P2@960 | mAP50 (pp) | +4.18 | +5.91 | +2.18 | +4.09 | 3/3 | [+1.80, +6.62] | yes |
| E0@1280 − E1-P2@960 | mAP50-95 (pp) | +3.77 | +4.73 | +2.53 | +3.68 | 3/3 | [+1.44, +5.33] | yes |
| E0@1280 − E1-P2@960 | Precision (pp) | +6.61 | +8.11 | -3.94 | +3.60 | 2/3 | [-1.05, +8.83] | no |
| E0@1280 − E1-P2@960 | Recall (pp) | +3.41 | +1.23 | +0.80 | +1.82 | 3/3 | [+0.43, +3.37] | yes |
| E0@1280 − E1-P2@960 | Tiny recall (pp) | +2.77 | +2.60 | +2.08 | +2.48 | 3/3 | [+0.29, +4.98] | yes |
| E0@1280 − E1-P2@960 | FP / image | -0.070 | -0.085 | +0.045 | -0.037 | 1/3 | [-0.113, +0.015] | no |

## T7. Model complexity (fused inference model, Ultralytics get_flops)

| arm | input | params_M | GFLOPs | relative_GFLOPs | strides |
| --- | --- | --- | --- | --- | --- |
| E0@960 | 960 | 9.47 | 47.4 | ×1.00 | 8 16 32 |
| E1-P2@960 | 960 | 9.41 | 55.4 | ×1.17 | 4 8 16 32 |
| E0@1280 | 1280 | 9.47 | 86.0 | ×1.81 | 8 16 32 |

Latency was not measured under a controlled protocol and is not reported.

## F1. Test contrasts with scene-level intervals

![F1](F1_test_contrasts.png)
