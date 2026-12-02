# Phase 0: Scene redundancy and detector errors (Clean_v2 Validation)

Generated 2026-12-02T23:28:53.606692+00:00. **DIAGNOSTIC / exploratory.** Validation only (1,827 images); Test was not read. No training or inference. Point estimates verified against `paper_metrics.evaluate_records` and each run's `summary.json`.

Rates in %, FP rates per image. Brackets: 95% paired scene-group bootstrap percentile interval (2000 draws, seed 20261203); the three seeds are averaged inside each draw.

## 1. Train redundancy

- 6299 Train images in 1064 scene groups (879 singletons; largest [219, 145, 125, 120, 111]).
- Top 10% of groups hold 83.2% of Train images.
- Tiny share of objects: 63.4% in groups >=50 images (4554 images) vs 25.9% in smaller groups (1745 images). Redundancy and object size are confounded.
- Sampling mass of singleton groups under naive n^-alpha weighting: alpha=0.0: 14.0%, alpha=0.5: 52.5%, alpha=1.0: 82.6%.

## 2. Arm contrasts, whole Validation

| Metric | E1-P2 - E0 | E0@1280 - E0 | E0@1280 - E1-P2 |
| --- | --- | --- | --- |
| mAP50 | 1.74 [0.35, 3.07] | 3.87 [1.79, 5.70] | 2.13 [0.29, 3.83] |
| mAP50_95 | 1.11 [-0.16, 2.16] | 2.76 [0.81, 4.13] | 1.65 [0.28, 2.75] |
| recall | 2.18 [0.40, 3.93] | 3.93 [1.45, 6.25] | 1.75 [-0.06, 3.60] |
| precision | -1.12 [-4.15, 1.69] | 0.54 [-2.97, 3.30] | 1.67 [-2.10, 5.06] |
| tiny_recall | 4.24 [0.80, 7.72] | 7.09 [2.66, 11.96] | 2.84 [-0.10, 6.59] |
| fp_per_image | 0.0148 [-0.0148, 0.0503] | 0.0002 [-0.0279, 0.0358] | -0.0146 [-0.0506, 0.0238] |
| bg_fp_per_image | 0.0179 [-0.0118, 0.0544] | -0.0148 [-0.0361, 0.0077] | -0.0327 [-0.0635, -0.0066] |

## 3. Micro vs scene-macro

| Arm | micro recall | macro recall | micro Tiny recall | macro Tiny recall | macro FP/img |
| --- | --- | --- | --- | --- | --- |
| E0_960 | 74.36 | 85.44 | 61.91 | 71.60 | 0.0766 |
| E1_P2_960 | 76.54 | 85.02 | 66.15 | 75.17 | 0.0732 |
| E0_1280 | 78.29 | 84.63 | 69.00 | 76.91 | 0.1132 |

## 4. Where does P2's extra geometric-background FP come from?

- Net change in Background FP (E1 - E0, mean over seeds): +32.67; 21 scenes increase, 16 decrease.
- Top 5 scenes carry 85.38% of the increase; 2 scenes carry half of it.

| Scene | Images | delta Background FP | Mean Train exposure |
| --- | --- | --- | --- |
| SCENE_00370 | 71 | +23.00 | 0.729 |
| SCENE_00412 | 67 | +11.67 | 0.656 |
| SCENE_00413 | 37 | +10.00 | 0.677 |
| SCENE_00392 | 139 | +3.00 | 0.655 |
| SCENE_00033 | 8 | +1.00 | 0.347 |
| SCENE_00185 | 25 | +1.00 | 0.512 |
| SCENE_00369 | 73 | +1.00 | 0.670 |
| SCENE_00795 | 1 | +0.67 | 0.611 |
| SCENE_00206 | 2 | +0.67 | 0.400 |
| SCENE_00305 | 43 | +0.67 | 0.589 |

## 5. Errors by Train exposure (DINOv2 CLS, mean of top-20 cosine similarities to Train)

Tercile cut points: 0.5370, 0.6134. Image counts: low=609, mid=609, high=609.

| Metric | Quantity | low | mid | high | low - high |
| --- | --- | --- | --- | --- | --- |
| recall | E0_960 | 61.48 [49.00, 75.07] | 82.50 [73.61, 90.83] | 79.13 [67.69, 92.46] | -17.66 [-34.10, 0.26] |
| recall | E1_P2_960 - E0_960 | 0.96 [-1.66, 3.24] | 2.95 [0.40, 5.86] | 2.62 [-0.78, 5.96] | -1.66 [-5.80, 2.38] |
| recall | E0_1280 - E0_960 | 5.14 [0.92, 7.78] | 2.79 [0.00, 5.18] | 3.85 [-0.33, 8.46] | 1.28 [-4.95, 6.26] |
| precision | E0_960 | 82.60 [75.80, 89.47] | 92.08 [86.73, 96.12] | 86.82 [78.01, 96.89] | -4.22 [-16.22, 7.36] |
| precision | E1_P2_960 - E0_960 | 1.75 [-1.55, 5.25] | 1.91 [-0.19, 4.28] | -6.04 [-10.50, -0.62] | 7.79 [1.59, 13.32] |
| precision | E0_1280 - E0_960 | 0.82 [-6.27, 6.35] | 1.23 [-1.98, 4.07] | -0.19 [-5.80, 2.68] | 1.01 [-6.40, 8.55] |
| tiny_recall | E0_960 | 41.62 [24.15, 70.54] | 67.00 [56.25, 81.48] | 68.88 [44.65, 90.56] | -27.27 [-54.20, 10.89] |
| tiny_recall | E1_P2_960 - E0_960 | 2.17 [-5.91, 8.33] | 6.33 [1.72, 10.52] | 4.05 [-0.65, 9.66] | -1.88 [-11.81, 6.23] |
| tiny_recall | E0_1280 - E0_960 | 12.82 [6.98, 17.42] | 4.83 [-0.61, 8.33] | 5.59 [-1.03, 14.24] | 7.23 [-3.40, 15.11] |
| fp_per_image | E0_960 | 0.1336 [0.0751, 0.2108] | 0.0728 [0.0358, 0.1239] | 0.1232 [0.0303, 0.2122] | 0.0104 [-0.0961, 0.1341] |
| fp_per_image | E1_P2_960 - E0_960 | -0.0148 [-0.0515, 0.0138] | -0.0170 [-0.0418, 0.0028] | 0.0761 [0.0094, 0.1474] | -0.0909 [-0.1694, -0.0175] |
| fp_per_image | E0_1280 - E0_960 | 0.0022 [-0.0532, 0.0744] | -0.0104 [-0.0377, 0.0223] | 0.0088 [-0.0235, 0.0650] | -0.0066 [-0.0845, 0.0711] |
| bg_fp_per_image | E0_960 | 0.0755 [0.0269, 0.1276] | 0.0465 [0.0130, 0.0933] | 0.1007 [0.0106, 0.1810] | -0.0252 [-0.1202, 0.0847] |
| bg_fp_per_image | E1_P2_960 - E0_960 | -0.0148 [-0.0460, 0.0116] | -0.0104 [-0.0334, 0.0072] | 0.0788 [0.0073, 0.1550] | -0.0936 [-0.1725, -0.0188] |
| bg_fp_per_image | E0_1280 - E0_960 | -0.0285 [-0.0700, 0.0108] | -0.0213 [-0.0438, -0.0032] | 0.0055 [-0.0225, 0.0553] | -0.0339 [-0.0961, 0.0172] |

## 6. Scene-level rank correlations (Spearman, uncorrected, exploratory)

- exposure vs E0 recall (scenes with GT): rho = +0.290, p = 1.18e-07, n = 321 scenes
- exposure vs E0 Background FP per image: rho = -0.104, p = 0.0636, n = 321 scenes
- exposure vs P2 delta Background FP per image: rho = +0.081, p = 0.147, n = 321 scenes
- exposure vs P2 delta Tiny recall (scenes with >=5 Tiny GT): rho = +0.204, p = 0.432, n = 17 scenes

## 7. Unique false-positive sites (added after the visual review of Section 4)

Within each Val scene, operating-point FP boxes are linked across images in filename order when IoU >= 0.2 with a site's most recent box. A site is one physical place that keeps firing; a persistent site has >= 5 FPs. Filename order only approximates frame order and camera motion splits sites, so site counts are an upper bound on distinct distractors. This section was defined after seeing Sections 1-6 and the panels: post hoc.

| FP kind | Arm | FP (mean of seeds) | Sites (mean ± SD) | Persistent sites | FP per site |
| --- | --- | --- | --- | --- | --- |
| all | E0_960 | 200.7 | 80.0 ± 4.0 | 10.0 | 2.51 |
| all | E1_P2_960 | 227.7 | 85.3 ± 6.7 | 11.3 | 2.67 |
| all | E0_1280 | 201.0 | 99.7 ± 12.7 | 8.7 | 2.02 |
| Background | E0_960 | 135.7 | 34.0 ± 1.7 | 8.0 | 3.99 |
| Background | E1_P2_960 | 168.3 | 41.3 ± 3.2 | 9.7 | 4.07 |
| Background | E0_1280 | 108.7 | 42.0 ± 13.2 | 3.7 | 2.59 |

Per 100 Val images, 95% paired scene bootstrap:

| FP kind | Statistic | E1-P2 - E0 | E0@1280 - E0 | E0@1280 - E1-P2 |
| --- | --- | --- | --- | --- |
| all | fp_per_100_images | +1.48 [-1.48, +5.03] | +0.02 [-2.79, +3.58] | -1.46 [-5.06, +2.38] |
| all | sites_per_100_images | +0.29 [-0.53, +1.22] | +1.08 [+0.05, +2.46] | +0.78 [+0.12, +1.73] |
| all | persistent_per_100_images | +0.07 [-0.06, +0.23] | -0.07 [-0.31, +0.24] | -0.15 [-0.41, +0.21] |
| Background | fp_per_100_images | +1.79 [-1.18, +5.44] | -1.48 [-3.61, +0.77] | -3.27 [-6.35, -0.66] |
| Background | sites_per_100_images | +0.40 [-0.20, +1.17] | +0.44 [-0.30, +1.51] | +0.04 [-0.42, +0.56] |
| Background | persistent_per_100_images | +0.09 [-0.03, +0.24] | -0.24 [-0.40, -0.08] | -0.33 [-0.49, -0.16] |

## Reading guide (written before the results were generated)

- Phase 1 (scene-balanced sampler) is motivated if the low-exposure tercile shows clearly worse E0 recall/Tiny recall or higher Background FP than the high tercile (interval excluding 0), or if P2's extra Background FP concentrates in low-exposure images.
- If errors do not depend on exposure, redundancy is unlikely to be the bottleneck; report this as a negative diagnostic.
- All findings are exploratory: one Validation population that was already used for model comparison, a DINOv2 proxy that also sees the object, and Val scene groups that are disjoint from Train by construction (exposure measures background similarity, not same-scene memorisation). They do not replace a controlled Phase 1/2 run.
- `Background` FP means IoU = 0 with every GT (geometric), not a semantically verified background detection.
