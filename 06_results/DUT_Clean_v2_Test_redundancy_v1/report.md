# Clean_v2 Test: scene-level uncertainty (second, analysis-only Test access)

Generated 2026-12-03T23:37:44.932080+00:00. Protocol `DUT_CLEAN_V2_TEST_REDUNDANCY_PROTOCOL.md` (SHA-256 `6ad10c19ee49…`, commit `a83423f5`). Inputs: the nine saved prediction files of the 28 Nov 2026 one-shot Test evaluation, hash-verified; point estimates replayed against each `summary.json` within 1e-9.

Rates in %, FP rates per image. Brackets: 95% paired scene-group bootstrap percentile interval over 186 Test scene groups (10,000 draws, seed 20261204); the three training seeds are averaged inside each draw.

## Arms

| Metric | E0_960 | E1_P2_960 | E0_1280 |
| --- | --- | --- | --- |
| mAP50 | 81.04 [70.54, 88.90] | 80.30 [70.26, 88.45] | 84.39 [75.40, 90.91] |
| mAP50_95 | 52.70 [44.29, 60.54] | 52.15 [44.01, 60.09] | 55.83 [47.51, 62.91] |
| recall | 76.81 [66.10, 85.51] | 77.63 [67.38, 85.84] | 79.45 [69.81, 87.09] |
| precision | 84.79 [74.29, 92.95] | 83.79 [71.59, 93.27] | 87.39 [77.98, 94.53] |
| tiny_recall | 66.90 [46.79, 83.02] | 69.38 [49.60, 84.93] | 71.87 [53.66, 86.52] |
| fp_per_image | 0.1439 [0.0642, 0.2612] | 0.1570 [0.0612, 0.3137] | 0.1203 [0.0502, 0.2242] |
| bg_fp_per_image | 0.1064 [0.0264, 0.2214] | 0.1190 [0.0225, 0.2741] | 0.0818 [0.0153, 0.1813] |

## Contrasts

| Metric | E1_P2_960 - E0_960 | E0_1280 - E0_960 | E0_1280 - E1_P2_960 |
| --- | --- | --- | --- |
| mAP50 | -0.74 [-4.33, 2.30] (39.2% > 0) | 3.35 [1.16, 5.56] (99.9% > 0) | 4.09 [1.80, 6.62] (100.0% > 0) |
| mAP50_95 | -0.55 [-2.77, 1.58] (37.4% > 0) | 3.13 [0.72, 4.81] (99.2% > 0) | 3.68 [1.44, 5.33] (100.0% > 0) |
| recall | 0.82 [-0.84, 2.28] (83.9% > 0) | 2.64 [0.71, 4.58] (99.5% > 0) | 1.82 [0.43, 3.37] (99.4% > 0) |
| precision | -1.00 [-5.21, 3.25] (36.6% > 0) | 2.60 [-0.05, 5.05] (97.2% > 0) | 3.60 [-1.05, 8.83] (90.2% > 0) |
| tiny_recall | 2.48 [-0.42, 5.12] (95.8% > 0) | 4.97 [1.75, 8.56] (99.7% > 0) | 2.48 [0.29, 4.98] (98.6% > 0) |
| fp_per_image | 0.0131 [-0.0334, 0.0718] (65.6% > 0) | -0.0236 [-0.0559, 0.0050] (5.5% > 0) | -0.0367 [-0.1132, 0.0153] (13.2% > 0) |
| bg_fp_per_image | 0.0126 [-0.0316, 0.0701] (64.8% > 0) | -0.0247 [-0.0544, -0.0009] (1.9% > 0) | -0.0372 [-0.1141, 0.0101] (11.1% > 0) |

## Reading rules (from the protocol, fixed before execution)

- Say "the 95% scene-bootstrap interval excluded / included zero". No p-values, no "statistically significant".
- The interval covers scene-sampling uncertainty only; seed variability is reported separately as seed SD.
- With few dominant scenes, percentile intervals may under-cover. Test is not an external benchmark.
- `bg_fp_per_image` counts FPs with IoU = 0 to every GT (geometric), not semantically verified background.
