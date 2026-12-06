# Clean_v2 Test: residual-overlap sensitivity (third, analysis-only Test access)

Generated 2026-12-06T22:35:09.609513+00:00. Protocol `DUT_CLEAN_V2_TEST_OVERLAP_SENSITIVITY_PROTOCOL.md` (commit `bdda5341`). Removed Test scene groups: X1 = 2 groups / 4 images, X2 = 15 groups / 140 images. 95% paired scene-group bootstrap, 10,000 draws, seed 20261204; seeds averaged within draw. Rates in pp, FP rates per image.

## E1_P2_960 - E0_960

| Metric | Full Test | X1 removed | X2 removed | Robust |
| --- | --- | --- | --- | --- |
| mAP50 | -0.74 [-4.33, +2.30] | -0.85 [-4.38, +2.22] | -0.63 [-4.62, +2.75] | yes |
| mAP50_95 | -0.55 [-2.77, +1.58] | -0.55 [-2.79, +1.57] | -0.69 [-3.07, +1.62] | yes |
| recall | +0.82 [-0.84, +2.28] | +0.83 [-0.88, +2.29] | +1.08 [-0.76, +2.69] | yes |
| precision | -1.00 [-5.21, +3.25] | -1.00 [-5.21, +3.31] | -0.88 [-5.56, +4.01] | yes |
| tiny_recall | +2.48 [-0.42, +5.12] | +2.49 [-0.47, +5.10] | +2.66 [-0.57, +5.62] | yes |
| fp_per_image | +0.0131 [-0.0334, +0.0718] | +0.0131 [-0.0337, +0.0710] | +0.0127 [-0.0409, +0.0793] | yes |
| bg_fp_per_image | +0.0126 [-0.0316, +0.0701] | +0.0126 [-0.0321, +0.0699] | +0.0127 [-0.0375, +0.0778] | yes |

## E0_1280 - E0_960

| Metric | Full Test | X1 removed | X2 removed | Robust |
| --- | --- | --- | --- | --- |
| mAP50 | +3.35 [+1.16, +5.56] * | +3.35 [+1.16, +5.57] * | +3.83 [+1.35, +6.26] * | yes |
| mAP50_95 | +3.13 [+0.72, +4.81] * | +3.14 [+0.78, +4.82] * | +3.22 [+0.47, +5.05] * | yes |
| recall | +2.64 [+0.71, +4.58] * | +2.62 [+0.72, +4.54] * | +2.80 [+0.66, +4.89] * | yes |
| precision | +2.60 [-0.05, +5.05] | +2.60 [-0.10, +5.09] | +3.28 [+0.57, +5.94] * | NO |
| tiny_recall | +4.97 [+1.75, +8.56] * | +4.98 [+1.84, +8.49] * | +5.32 [+1.83, +9.28] * | yes |
| fp_per_image | -0.0236 [-0.0559, +0.0050] | -0.0237 [-0.0563, +0.0055] | -0.0304 [-0.0664, -0.0007] * | NO |
| bg_fp_per_image | -0.0247 [-0.0544, -0.0009] * | -0.0247 [-0.0555, -0.0008] * | -0.0276 [-0.0613, -0.0011] * | yes |

## E0_1280 - E1_P2_960

| Metric | Full Test | X1 removed | X2 removed | Robust |
| --- | --- | --- | --- | --- |
| mAP50 | +4.09 [+1.80, +6.62] * | +4.20 [+1.84, +6.62] * | +4.46 [+1.92, +7.06] * | yes |
| mAP50_95 | +3.68 [+1.44, +5.33] * | +3.69 [+1.49, +5.32] * | +3.91 [+1.42, +5.55] * | yes |
| recall | +1.82 [+0.43, +3.37] * | +1.80 [+0.36, +3.35] * | +1.72 [+0.16, +3.38] * | yes |
| precision | +3.60 [-1.05, +8.83] | +3.60 [-1.01, +8.75] | +4.16 [-0.73, +9.76] | yes |
| tiny_recall | +2.48 [+0.29, +4.98] * | +2.49 [+0.31, +4.94] * | +2.66 [+0.29, +5.56] * | yes |
| fp_per_image | -0.0367 [-0.1132, +0.0153] | -0.0368 [-0.1138, +0.0147] | -0.0430 [-0.1313, +0.0124] | yes |
| bg_fp_per_image | -0.0372 [-0.1141, +0.0101] | -0.0373 [-0.1139, +0.0100] | -0.0402 [-0.1293, +0.0129] | yes |

`*` interval excludes zero. Robust = same sign and same excludes-zero status in all three columns (protocol §5).
The removed groups come from a sample of boundary pairs; unsampled pairs may link further Test groups.
