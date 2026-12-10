# Evidence map for `main.tex`

Every number in the manuscript comes from the files below. `audit_manuscript.py` re-derives the values from these files and checks that they appear in `main.tex` (211 checks; results in `AUDIT_REPORT.md`).

| Manuscript part | Values | Source (repo-relative) |
|---|---|---|
| III-A Original audit | 9,999 images (5,199/2,600/2,200); 539 duplicates; 1,661 unique Test files; 8 conflicting; 1 invalid; 9,451 / 9,561 | `configs/datasets/DUT_Anti_UAV_Clean_v1.release.json`; `paper/evidence_table.md` A1–A4 |
| III-A Historical leakage | 322 groups; 8,177 images (4,620/2,313/1,244); 158,285 pairs (21,944 + 136,341) | `06_results/Gate2_scene_sequence_audit_v1_20261109/complete_cross_split_scene_leakage/leakage_summary.json` |
| III-B/C Retrieval and verification | k=60/120, 459,118 / 1,106,070 / 1,106,071 pairs; RootSIFT and RANSAC thresholds | `02_datasets/DUT_Anti_UAV_Clean_v2/METHODOLOGY.md` |
| III-D/E Groups, blocks, gate | 1,571 groups; 313 blocks; 329 low-keypoint images; largest block 6,299; 282,293 pairs; all checks 0; 5 failed iterations | `02_datasets/DUT_Anti_UAV_Clean_v2/{gate2_report.json, METHODOLOGY.md, release_audit_history.json}` |
| Table I | Split and size counts | `02_datasets/DUT_Anti_UAV_Clean_v2/gate2_report.json` |
| IV Audit design | 8,878 images / 60,769 units; census 21 + 25 (8 overlap); 59/59/59/30 + 59/30; 334 / 660 / 471; 164 skips; seed 20261204 | `06_results/clean_v2_human_scene_review_20261204/{SAMPLING_PROTOCOL_APPROVED.md, custodian/selection_log.json}`; `fresh_boundary_geometry.csv` |
| V Protocol, Table II | Settings, seeds, steps, resumes, evaluator, NMS, AP re-implementation | `paper/evidence_table.md` B1–B18 (sources listed there) |
| V-D Test procedure | Sealed lock, 9 checkpoints, 186 scene groups, 10,000 draws | `06_results/DUT_Clean_v2_Test_20261128/test_validation_report.md`; `06_results/DUT_Clean_v2_Test_redundancy_v1/report.md` |
| Table III, VI-A | Validation means, SDs, paired deltas | `06_results/controlled_yolo26_v3_three_seed_audit_20261120/aggregate_statistics.csv`; `04_experiments/controlled_yolo26_resolution_v1/verified_results_20261123/{per_seed.csv, paired_statistics.csv}` |
| Table IV, V | Test means, SDs, bootstrap intervals, contrasts | `06_results/DUT_Clean_v2_Test_20261128/test_per_arm.csv`; `06_results/DUT_Clean_v2_Test_redundancy_v1/report.md` |
| Table VI | Params, GFLOPs (fused); FP32/FP16 end-to-end latency | `06_results/model_complexity_20261204/complexity.json`; `04_experiments/controlled_yolo26_resolution_v1/latency_benchmark_20261126/{latency_per_arm.csv, README.md}` |
| VI-D, Table VII | Agreement, κ, case counts, rates, bounds, weighted estimates, scene-group impact | `06_results/clean_v2_human_scene_review_20261204/analysis/final/{final_summary.json, REPORT.md}`; raw files in `returns/` |
| VI-B Overlap sensitivity | Contrasts after removing 2 / 15 Test groups (4 / 140 images); status changes for precision and FP/image | `06_results/DUT_Clean_v2_Test_overlap_sensitivity_v1/{sensitivity_ci.csv, report.md}`; protocol `docs/DUT_CLEAN_V2_TEST_OVERLAP_SENSITIVITY_PROTOCOL.md` |
| VI-A Validation intervals | P2 mAP50 [+0.35, +3.07], Tiny recall [+0.80, +7.72] (321 scenes, 2,000 draws) | `06_results/scene_redundancy_phase0_20261203/bootstrap_ci.csv` |
| VI-C FP16 model-only latency | 16.90 / 16.36 ms; CUDA synchronization | `04_experiments/controlled_yolo26_resolution_v1/latency_benchmark_20261126/{latency_per_arm.csv, benchmark.py}` |
| VI-D Weighted upper bounds | 11.3% primary, 20.2% conservative; B6 share 63.4% | `06_results/clean_v2_human_scene_review_20261204/analysis/final/weighted_bounds.json`; `tools/audit_weighted_bounds.py` |
| 6.5.1 Historical-overlap diagnostic, Table 8, Fig. 1 diagnostic branch | 1,398 = 988 + 372 + 38 images; 598/210/357/31 scene groups; per-stratum mAP50, mAP50-95, recall, size-standardized recall; contrasts and 95% intervals (10,000 draws, seed 20261210; 5,576 valid draws for Val-only standardized recall); size mix (Tiny 41.7% vs 4.8%); 336/323 unresolved candidate pairs | `06_results/leakage_stratified_eval_20261210/{per_stratum_metrics.csv, contrasts.csv, comparability.csv, overlap_counts.json, manifest.json}`; verification `06_results/leakage_stratified_eval_verification_20261210/{verification.json, INTERPRETATION_ADDENDUM.md}`; protocol `docs/LEAKAGE_STRATIFIED_EVAL_PROTOCOL_20261210.md`; tools `tools/leakage_stratified_eval.py`, `tools/verify_leakage_stratified_eval.py` |
| VI-E Historical matrix | 0.720 / 0.703 / 0.724 / 0.598; 709; 1,032 | `04_experiments/evaluation/COMPARISON.md` |
| References | 15 entries checked on Crossref/arXiv on 2026-12-06 (Clopper–Pearson not checked online); 6 added 2026-12-07 from IEEE Xplore/MDPI/PMLR/CVF/DBLP records (Anti-UAV DOI not verified) | `references.bib` |
