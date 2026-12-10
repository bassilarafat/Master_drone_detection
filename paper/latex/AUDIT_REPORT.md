# Manuscript consistency audit

Checks: 228 · passed: 228 · failed: 0

| Result | Check | Detail |
|---|---|---|
| PASS | main.tex inputs fig_pipeline |  |
| PASS | Fig. 1 contains '9,999 images' |  |
| PASS | Fig. 1 contains 'Train 5,199 / Val 2,600' |  |
| PASS | Fig. 1 contains 'Test 2,200' |  |
| PASS | Fig. 1 contains '539 duplicates' |  |
| PASS | Fig. 1 contains '8 conflicting, 1 invalid' |  |
| PASS | Fig. 1 contains '9,451 images, 9,561 UAVs' |  |
| PASS | Fig. 1 contains '322 cross-split groups' |  |
| PASS | Fig. 1 contains '8,177 images' |  |
| PASS | Fig. 1 contains '158,285 confirmed pairs' |  |
| PASS | Fig. 1 contains '1,106,071 pairs' |  |
| PASS | Fig. 1 contains '1,571 groups' |  |
| PASS | Fig. 1 contains '313 blocks' |  |
| PASS | Fig. 1 contains 'Train 6,299 / Val 1,827' |  |
| PASS | Fig. 1 contains 'Test 1,325' |  |
| PASS | Fig. 1 contains '282,293' |  |
| PASS | Fig. 1 contains '334 pairs, 2 reviewers' |  |
| PASS | Fig. 1 contains '3 confirmed, 30 unresolved' |  |
| PASS | Fig. 1 contains 'rate 0.02\% (95\% UB 11.3\%)' |  |
| PASS | Fig. 1 contains 'seeds 17, 42, 123' |  |
| PASS | Fig. 1 contains '9 epoch-100 checkpoints' |  |
| PASS | Table I Train row | 6,299 & 6,317 & 3,344 & 2,082 & 671 & 220 |
| PASS | Table I Validation row | 1,827 & 1,867 & 715 & 765 & 289 & 98 |
| PASS | Table I Test row | 1,325 & 1,377 & 577 & 544 & 192 & 64 |
| PASS | scene groups 1,571 |  |
| PASS | allocation blocks 313 |  |
| PASS | boundary pairs 282,293 |  |
| PASS | gate all zero |  |
| PASS | Tiny share train | 52.94 |
| PASS | Tiny share val | 38.30 |
| PASS | Tiny share test | 41.90 |
| PASS | Train share 66.6% |  |
| PASS | historical leakage value 322 in source |  |
| PASS | historical leakage value 8177 in source |  |
| PASS | historical leakage value 158285 in source |  |
| PASS | historical leakage value 21944 in source |  |
| PASS | historical leakage value 136341 in source |  |
| PASS | historical leakage value 4620 in source |  |
| PASS | historical leakage value 2313 in source |  |
| PASS | historical leakage value 1244 in source |  |
| PASS | historical leakage '322 scene groups' in text |  |
| PASS | historical leakage '8,177' in text |  |
| PASS | historical leakage '158,285' in text |  |
| PASS | historical leakage '21,944' in text |  |
| PASS | historical leakage '136,341' in text |  |
| PASS | historical leakage '4,620' in text |  |
| PASS | historical leakage '2,313' in text |  |
| PASS | historical leakage '1,244' in text |  |
| PASS | Table III mAP50 | 79.62 $\pm$ 0.87 / 81.36 $\pm$ 0.99 / 83.49 $\pm$ 0.72 |
| PASS | Val E1-E0 mAP50 delta | +1.74\pm0.66 |
| PASS | Table III mAP50-95 | 51.90 $\pm$ 0.26 / 53.01 $\pm$ 0.89 / 54.66 $\pm$ 0.51 |
| PASS | Table III Precision | 87.38 $\pm$ 0.84 / 86.26 $\pm$ 1.31 / 87.92 $\pm$ 1.21 |
| PASS | Table III Recall | 74.36 $\pm$ 1.57 / 76.54 $\pm$ 1.39 / 78.29 $\pm$ 0.08 |
| PASS | Table III Tiny recall | 61.91 $\pm$ 2.04 / 66.15 $\pm$ 2.91 / 69.00 $\pm$ 0.49 |
| PASS | Val E1-E0 Tiny recall delta | +4.24\pm1.05 |
| PASS | Val resolution mAP50 vs E0 | +3.87\pm0.28 |
| PASS | Val resolution Tiny vs E0 | +7.09\pm2.24 |
| PASS | Val resolution mAP50 vs E1 | +2.13\pm0.44 |
| PASS | Val resolution Tiny vs E1 | +2.84\pm2.99 |
| PASS | Val background FP 135.67 -> 168.33 |  |
| PASS | Test E0@960 mAP50 | 81.04 $\pm$ 0.73 |
| PASS | Test E0@960 mAP50_95 | 52.70 $\pm$ 0.45 |
| PASS | Test E0@960 precision | 84.79 $\pm$ 2.50 |
| PASS | Test E0@960 recall | 76.81 $\pm$ 0.89 |
| PASS | Test E0@960 Tiny_recall | 66.90 $\pm$ 0.87 |
| PASS | Test E0@960 Small_recall | 83.27 $\pm$ 0.66 |
| PASS | Test E0@960 Medium_recall | 85.42 $\pm$ 1.38 |
| PASS | Test E0@960 Large_recall | 85.42 $\pm$ 3.25 |
| PASS | Test E0@960 FP | 190.7 $\pm$ 39.3 |
| PASS | Test E0@960 FN | 319.3 $\pm$ 12.2 |
| PASS | Test E1-P2@960 mAP50 | 80.30 $\pm$ 1.41 |
| PASS | Test E1-P2@960 mAP50_95 | 52.15 $\pm$ 0.75 |
| PASS | Test E1-P2@960 precision | 83.79 $\pm$ 2.93 |
| PASS | Test E1-P2@960 recall | 77.63 $\pm$ 0.91 |
| PASS | Test E1-P2@960 Tiny_recall | 69.38 $\pm$ 1.91 |
| PASS | Test E1-P2@960 Small_recall | 83.76 $\pm$ 1.53 |
| PASS | Test E1-P2@960 Medium_recall | 82.99 $\pm$ 2.87 |
| PASS | Test E1-P2@960 Large_recall | 83.85 $\pm$ 3.25 |
| PASS | Test E1-P2@960 FP | 208.0 $\pm$ 45.7 |
| PASS | Test E1-P2@960 FN | 308.0 $\pm$ 12.5 |
| PASS | Test E0@1280 mAP50 | 84.39 $\pm$ 2.42 |
| PASS | Test E0@1280 mAP50_95 | 55.83 $\pm$ 1.72 |
| PASS | Test E0@1280 precision | 87.39 $\pm$ 4.38 |
| PASS | Test E0@1280 recall | 79.45 $\pm$ 1.83 |
| PASS | Test E0@1280 Tiny_recall | 71.87 $\pm$ 2.26 |
| PASS | Test E0@1280 Small_recall | 85.78 $\pm$ 1.67 |
| PASS | Test E0@1280 Medium_recall | 83.16 $\pm$ 3.39 |
| PASS | Test E0@1280 Large_recall | 82.81 $\pm$ 4.69 |
| PASS | Test E0@1280 FP | 159.3 $\pm$ 60.0 |
| PASS | Test E0@1280 FN | 283.0 $\pm$ 25.2 |
| PASS | Test 1,325 images / 1,377 UAVs |  |
| PASS | bootstrap interval mAP50 [70.54, 88.90] |  |
| PASS | bootstrap interval mAP50 [70.26, 88.45] |  |
| PASS | bootstrap interval mAP50 [75.40, 90.91] |  |
| PASS | bootstrap interval mAP50_95 [44.29, 60.54] |  |
| PASS | bootstrap interval mAP50_95 [44.01, 60.09] |  |
| PASS | bootstrap interval mAP50_95 [47.51, 62.91] |  |
| PASS | bootstrap interval tiny_recall [46.79, 83.02] |  |
| PASS | bootstrap interval tiny_recall [49.60, 84.93] |  |
| PASS | bootstrap interval tiny_recall [53.66, 86.52] |  |
| PASS | bootstrap interval mAP50 [-4.33, 2.30] |  |
| PASS | bootstrap interval mAP50 [1.16, 5.56] |  |
| PASS | bootstrap interval mAP50 [1.80, 6.62] |  |
| PASS | bootstrap interval mAP50_95 [-2.77, 1.58] |  |
| PASS | bootstrap interval mAP50_95 [0.72, 4.81] |  |
| PASS | bootstrap interval mAP50_95 [1.44, 5.33] |  |
| PASS | bootstrap interval tiny_recall [-0.42, 5.12] |  |
| PASS | bootstrap interval tiny_recall [1.75, 8.56] |  |
| PASS | bootstrap interval tiny_recall [0.29, 4.98] |  |
| PASS | contrast interval recall [-0.84, 2.28] |  |
| PASS | contrast interval recall [0.71, 4.58] |  |
| PASS | contrast interval recall [0.43, 3.37] |  |
| PASS | contrast interval precision [-5.21, 3.25] |  |
| PASS | contrast interval precision [-0.05, 5.05] |  |
| PASS | contrast interval precision [-1.05, 8.83] |  |
| PASS | 186 Test scene groups |  |
| PASS | Table VI E0@960 | E0@960 & 9.47 & 47.4 ($\times$1.00) & 28.80 $\pm$ 0.24 & 21.35 $\pm$ 0.82 |
| PASS | Table VI E1-P2@960 | E1-P2@960 & 9.41 & 55.4 ($\times$1.17) & 35.93 $\pm$ 0.48 & 25.46 $\pm$ 2.17 |
| PASS | Table VI E0@1280 | E0@1280 & 9.47 & 86.0 ($\times$1.81) & 53.25 $\pm$ 0.71 & 23.73 $\pm$ 1.46 |
| PASS | 4-label agreement 53.6% / kappa 0.29 |  |
| PASS | binary agreement 81.4% / kappa 0.50 |  |
| PASS | 179 of 334 / 272 of 334 |  |
| PASS | 155 four-way disagreements |  |
| PASS | 3 confirmed / 30 unresolved boundary |  |
| PASS | 62 binary disagreements = 30 + 32 |  |
| PASS | weighted 0.02% / 5.6% / 49.3% | 0.018 5.60 49.35 |
| PASS | Table VII CENSUS_B1 | n=21 conf=1 unres=4 rate=4.8\% cons=23.8\% |
| PASS | Table VII CENSUS_B2_only | n=17 conf=0 unres=2 rate=0\% cons=11.8\% |
| PASS | Table VII B4_cos_ge_0.80 | n=59 conf=2 unres=11 rate=3.4\% cons=22.0\% |
| PASS | upper bound B4_cos_ge_0.80 10.3% |  |
| PASS | Table VII B3_low_texture | n=59 conf=0 unres=5 rate=0\% cons=8.5\% |
| PASS | upper bound B3_low_texture 5.0% |  |
| PASS | Table VII B5_cos_0.70_0.80 | n=59 conf=0 unres=7 rate=0\% cons=11.9\% |
| PASS | upper bound B5_cos_0.70_0.80 5.0% |  |
| PASS | Table VII B6_cos_lt_0.70 | n=30 conf=0 unres=1 rate=0\% cons=3.3\% |
| PASS | upper bound B6_cos_lt_0.70 9.5% |  |
| PASS | Table VII H1_hist_direct | n=59 conf=34 unres=21 rate=57.6\% cons=93.2\% |
| PASS | Table VII H2_hist_transitive | n=30 conf=13 unres=11 rate=43.3\% cons=80.0\% |
| PASS | impact confirmed 6 groups, 2 Test groups, 4 images, 0.3% |  |
| PASS | impact conservative 59 groups, 15 Test groups, 140 images, 10.6% |  |
| PASS | sample 334 / 660 / 471 / splits |  |
| PASS | 164 skipped units |  |
| PASS | reviewer label counts 91/71, 133/170 |  |
| PASS | weighted upper bound primary 11.3% |  |
| PASS | weighted upper bound conservative 20.2% |  |
| PASS | B6 unit share 63.4% |  |
| PASS | sensitivity full E0@1280-E0 mAP50 | +3.35 [1.16, 5.56] |
| PASS | sensitivity X1 E0@1280-E0 mAP50 | +3.35 [1.16, 5.57] |
| PASS | sensitivity X2 E0@1280-E0 mAP50 | +3.83 [1.35, 6.26] |
| PASS | sensitivity X2 P2 Tiny recall | +2.66 [-0.57, 5.62] |
| PASS | headline robust E1_P2_960 - E0_960 mAP50 | {'full': (False, False), 'X1': (False, False), 'X2': (False, False)} |
| PASS | headline robust E1_P2_960 - E0_960 mAP50_95 | {'full': (False, False), 'X1': (False, False), 'X2': (False, False)} |
| PASS | headline robust E1_P2_960 - E0_960 recall | {'full': (True, False), 'X1': (True, False), 'X2': (True, False)} |
| PASS | headline robust E1_P2_960 - E0_960 tiny_recall | {'full': (True, False), 'X1': (True, False), 'X2': (True, False)} |
| PASS | headline robust E0_1280 - E0_960 mAP50 | {'full': (True, True), 'X1': (True, True), 'X2': (True, True)} |
| PASS | headline robust E0_1280 - E0_960 mAP50_95 | {'full': (True, True), 'X1': (True, True), 'X2': (True, True)} |
| PASS | headline robust E0_1280 - E0_960 recall | {'full': (True, True), 'X1': (True, True), 'X2': (True, True)} |
| PASS | headline robust E0_1280 - E0_960 tiny_recall | {'full': (True, True), 'X1': (True, True), 'X2': (True, True)} |
| PASS | headline robust E0_1280 - E1_P2_960 mAP50 | {'full': (True, True), 'X1': (True, True), 'X2': (True, True)} |
| PASS | headline robust E0_1280 - E1_P2_960 mAP50_95 | {'full': (True, True), 'X1': (True, True), 'X2': (True, True)} |
| PASS | headline robust E0_1280 - E1_P2_960 recall | {'full': (True, True), 'X1': (True, True), 'X2': (True, True)} |
| PASS | headline robust E0_1280 - E1_P2_960 tiny_recall | {'full': (True, True), 'X1': (True, True), 'X2': (True, True)} |
| PASS | status changes reported: precision and FP/image |  |
| PASS | Validation interval P2 tiny_recall |  |
| PASS | Validation interval P2 mAP50 |  |
| PASS | FP16 model-only E0@960 16.90\,ms |  |
| PASS | FP16 model-only E0@1280 16.36\,ms |  |
| PASS | CUDA synchronization stated |  |
| PASS | backbone-only initialization in abstract |  |
| PASS | 2x2 value 0.720 |  |
| PASS | 2x2 value 0.703 |  |
| PASS | 2x2 value 0.724 |  |
| PASS | 2x2 value 0.598 |  |
| PASS | 709 / 1,032 / 53.5% |  |
| PASS | diagnostic verification all passed | 17/17 |
| PASS | Table 8 row Train-linked | Train-linked & 988 & 210 & 97.79 & 71.57 & 97.30 & 97.52 & 41.7 & 0.00070 |
| PASS | Table 8 row No known overlap | No known overlap & 372 & 357 & 97.59 & 78.86 & 97.88 & 98.18 & 4.8 & 0.01628 |
| PASS | Table 8 row Validation-only linked | Validation-only linked & 38 & 31 & 92.72 & 74.83 & 94.74 & 93.88 & 7.9 & 0.01375 |
| PASS | Table 8 row All evaluated | All evaluated & 1,398 & 598 & 97.58 & 73.44 & 97.39 & 97.37 & 30.9 & 0.00216 |
| PASS | Table 8 contrast Train-linked $-$ no known | +0.21 [$-$1.41, +1.73] / $-$7.29 [$-$10.99, $-$3.88] / $-$0.58 [$-$2.25, +1.28] / $-$0.67 [$-$2.21, +1.00] |
| PASS | Table 8 contrast Validation-only $-$ no known | $-$4.87 [$-$15.74, +2.63] / $-$4.03 [$-$13.80, +4.48] / $-$3.14 [$-$11.63, +2.67] / $-$4.30 [$-$14.23, +2.38] |
| PASS | text contrast recall_Small | +0.12\pp{} [$-$3.42, +4.09] |
| PASS | text contrast recall_Medium | +0.07\pp{} [$-$2.11, +2.31] |
| PASS | text contrast tiny_recall | $-$2.64\pp{} [$-$4.27, $-$1.19] |
| PASS | text pool-level mAP50 contrast |  |
| PASS | Tiny objects in no-known-overlap category (18) |  |
| PASS | Tiny shares 41.7% vs 4.8% |  |
| PASS | median area ratios |  |
| PASS | pool split 1,032 / 366 and 263 excluded |  |
| PASS | category counts reconcile to 1,398 |  |
| PASS | unresolved candidate pairs 336 (90.3%) / 323 |  |
| PASS | Val-only standardized recall valid draws |  |
| PASS | Fig. 1 contains '1,398 original-Test images' |  |
| PASS | 10,000 draws, stratified |  |
| PASS | compute ratios in text match complexity.json | 1.81 / 1.17 |
| PASS | factorial/compute limitation present (verbatim) |  |
| PASS | future-work direction present (verbatim) |  |
| PASS | qualified E0@1280 wording in contribution and Discussion (2x) | 2 |
| PASS | qualified wording in Conclusion |  |
| PASS | abstract states differing compute |  |
| PASS | unqualified resolution-vs-P2 phrase absent: helped more than an extra |  |
| PASS | unqualified resolution-vs-P2 phrase absent: improved accuracy more than the P2 |  |
| PASS | unqualified resolution-vs-P2 phrase absent: more than adding a P2 head |  |
| PASS | unqualified resolution-vs-P2 phrase absent: Head or Pixels |  |
| PASS | unqualified resolution-vs-P2 phrase absent: pixels beat |  |
| PASS | unqualified resolution-vs-P2 phrase absent: instead of a P2 |  |
| PASS | unqualified resolution-vs-P2 phrase absent: no need for P2 |  |
| PASS | unqualified resolution-vs-P2 phrase absent: replaces the P2 |  |
| PASS | unqualified resolution-vs-P2 phrase absent: at equal cost, the |  |
| PASS | unqualified resolution-vs-P2 phrase absent: interaction between the P2 head and input resolution was measured |  |
| PASS | 'P2 head is ineffective' only in negated context | 1 |
| PASS | forbidden phrase absent: statistically significant |  |
| PASS | forbidden phrase absent: significantly |  |
| PASS | forbidden phrase absent: outperform |  |
| PASS | forbidden phrase absent: real-time |  |
| PASS | forbidden phrase absent: long-range |  |
| PASS | forbidden phrase absent: proves |  |
| PASS | forbidden phrase absent: state-of-the-art |  |
| PASS | 'leakage-free' only in negated contexts (1 uses) | it with measured residual overlap, not as scene-disjoint or leakage-free. The posi |
| PASS | 'scene-disjoint' only in negated contexts (1 uses) |  scene-grouped split with measured residual overlap, not as scene-disjoint or leakag |
| PASS | approved terminology used |  |
| PASS | every \cite key exists in references.bib | missing: [] |
| PASS | every bib entry is cited | uncited: [] |
| PASS | every \ref has a \label | missing: [] |
| PASS | every table and figure label is referenced | unreferenced: [] |
| PASS | braces balanced | 403 vs 403 |
| PASS | begin/end balanced |  |
| PASS | abstract <= 250 words | 248 words |
