# Results index

One line per entry in this folder. Index written 2026-12-30; it describes the evidence and does not replace it.
Results are append-only: add a new dated folder and a line here. Do not rename, move or overwrite existing entries,
because locks, manifests and tools refer to these paths.

| Label | Meaning |
|---|---|
| **Paper** | A source or frozen output of the manuscript (see [EVIDENCE_MAP.md](../paper/latex/EVIDENCE_MAP.md)) |
| **Follow-up** | The sealed study of 2026-12-15 and its amendments; not listed in the evidence map |
| **Supporting** | Audits, preparation and verification behind the work |
| **Historical** | Earlier experiments on the original split; not controlled Clean_v2 results |
| **Superseded** | Replaced by a later version; kept for the record |

Allowed claim wording is in [SCIENTIFIC_CLAIMS_STATUS.md](../docs/SCIENTIFIC_CLAIMS_STATUS.md).

## Paper

| Entry | Contents |
|---|---|
| [paper_tables_20261204](paper_tables_20261204/) | Frozen tables T1–T7 and the Test-contrast figure. **Start here.** |
| [DUT_Clean_v2_Test_20261128](DUT_Clean_v2_Test_20261128/) | One-shot locked Test evaluation of nine checkpoints. Do not rerun. |
| [DUT_Clean_v2_Test_redundancy_v1](DUT_Clean_v2_Test_redundancy_v1/) | Scene-group bootstrap intervals for Test (second access, analysis only) |
| [DUT_Clean_v2_Test_overlap_sensitivity_v1](DUT_Clean_v2_Test_overlap_sensitivity_v1/) | Test contrasts after removing linked scene groups (third access, analysis only) |
| [controlled_yolo26_v3_three_seed_audit_20261120](controlled_yolo26_v3_three_seed_audit_20261120/) | E0/E1 Validation results, three seeds |
| [scene_redundancy_phase0_20261203](scene_redundancy_phase0_20261203/) | Validation scene-redundancy diagnostic and bootstrap intervals |
| [Gate2_scene_sequence_audit_v1_20261109](Gate2_scene_sequence_audit_v1_20261109/) | Scene-leakage audit of the historical split (about 1.4 GB) |
| [clean_v2_human_scene_review_20261204](clean_v2_human_scene_review_20261204/) | Blinded two-reviewer boundary audit |
| [leakage_stratified_eval_20261210](leakage_stratified_eval_20261210/) | Historical-overlap diagnostic of the original-split model |
| [leakage_stratified_eval_verification_20261210](leakage_stratified_eval_verification_20261210/) | Its verification. The interpretation addendum here takes precedence over that run's README. |
| [model_complexity_20261204](model_complexity_20261204/) | Parameters and GFLOPs of the three controlled arms |
| [manuscript_facts_20261207](manuscript_facts_20261207/) | Facts derived for the 2026-12-07 manuscript review |

The E0@1280 results and the latency benchmark are outside this folder, in
`04_experiments/controlled_yolo26_resolution_v1/`.

## Follow-up

| Entry | Contents |
|---|---|
| [followup_p2t_leakage_20261221_partA](followup_p2t_leakage_20261221_partA/) | Part A estimates (Validation only) |
| [followup_reduced_partB_20261228](followup_reduced_partB_20261228/) | Reduced Part B: E0_960 at leakage level 40, seeds 17/42/123 (Validation only) |
| [followup_reduced_partB_preflight_20261227_v2](followup_reduced_partB_preflight_20261227_v2/) | Reduced Part B preflight, version 2 |
| [followup_reduced_partB_preflight_20261227](followup_reduced_partB_preflight_20261227/) | **Superseded** by version 2 |

## Supporting

| Entry | Contents |
|---|---|
| [DUT_Clean_v2_Test_replay_verification_20261218](DUT_Clean_v2_Test_replay_verification_20261218/) | Saved Test predictions re-scored without inference; status MATCH |
| [paper_figure_scene_leakage_example_20261221](paper_figure_scene_leakage_example_20261221/) | Illustrative figure: same scene across the original train/test split |
| `paper_figure_scene_retrieval_20261227/` | Schematic figure: Clean_v2 candidate retrieval |
| [controlled_yolo26_v3_seed17_comparison](controlled_yolo26_v3_seed17_comparison/) | Seed 17 E0/E1 comparison; the three-seed audit is the full result |
| [dataset_normalization](dataset_normalization/) | Label normalization record and backups |
| [dataset_review_clean_v2_20261114](dataset_review_clean_v2_20261114/) | Clean_v2 dataset review (Arabic report) |
| [independent_adjudication_v2_20261124](independent_adjudication_v2_20261124/) | Blinded two-reviewer adjudication package |
| [paper](paper/) | Gate 3 evidence, control history, dry runs and evaluator fixtures |
| [paper_yolo26](paper_yolo26/) | YOLO26 v1 preflight |
| [paper_yolo26_v2](paper_yolo26_v2/) | **Superseded** v2 preflight; bound by a lock |
| [paper_yolo26_v3](paper_yolo26_v3/) | Controlled v3 preflight and validation |
| [e0_1280_preflight_20261121](e0_1280_preflight_20261121/) | E0@1280 memory and loss preflight |
| [e0_1280_optimizer_preflight_20261121](e0_1280_optimizer_preflight_20261121/) | E0@1280 optimizer preflight, first attempt; bound by a lock |
| [e0_1280_optimizer_preflight_20261121_attempt2](e0_1280_optimizer_preflight_20261121_attempt2/) | E0@1280 optimizer preflight, second attempt; bound by a lock |
| [e0_1280_launch_audit_20261121](e0_1280_launch_audit_20261121/) | E0@1280 launch snapshot |
| [e0_1280_dry_run_20261121.json](e0_1280_dry_run_20261121.json) | E0@1280 dry run |
| [resolution_queue_activation_20261121](resolution_queue_activation_20261121/) | Resolution-study queue snapshot |

### Negative mining and external data

Design and source audits only. They establish no E2/E3 efficacy.

| Entry | Contents |
|---|---|
| [negative_mining_design_20261120](negative_mining_design_20261120/) | Mining design; internal out-of-fold mining was rejected |
| [external_negative_source_audit_20261120](external_negative_source_audit_20261120/) | External source inventory |
| [external_discovery_pool_audit_20261121](external_discovery_pool_audit_20261121/) | Allocation screen of 2,398 external frames (about 1.5 GB) |
| [external_negative_yield_check_v2_20261121](external_negative_yield_check_v2_20261121/) | Candidate yield at confidence 0.25 |
| [external_negative_yield_check_20261121](external_negative_yield_check_20261121/) | Candidate yield, version 1, at confidence 0.50 |
| [external_generalization_phase0_20261207](external_generalization_phase0_20261207/) | External-set feasibility; Phase 1 was not run |

## Historical

| Entry | Contents |
|---|---|
| [EXP001_baseline](EXP001_baseline/) | Baseline example images |
| [EXP002_object_level_error_analysis](EXP002_object_level_error_analysis/) | Object-level error analysis |
| [EXP003_object_level_evaluation](EXP003_object_level_evaluation/) | EXP002 vs EXP003 object-level comparison |
| [EXP004_targeted](EXP004_targeted/) | Preparation only; the data audit failed and fine-tuning never started |
| [YOLO26s_baseline_fp_review_20261011](YOLO26s_baseline_fp_review_20261011/) | False-positive review; the tested box shrink made results worse |
| [heatmaps](heatmaps/) | Baseline vs P2 heatmaps |
| [no_drone_images](no_drone_images/) | One example image |

## Loose log files

The `*.log` files here are local and not in git. Several (`paper_yolo26_v3_preflight*`,
`e0_1280_runner_checks_20261121.log`) are named in lock files. Do not move or delete them.
