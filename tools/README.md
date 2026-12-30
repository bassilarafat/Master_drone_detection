# Tools index

Standalone analysis and orchestration scripts. Run them from the repository root with the project environment,
and read a script's docstring first. Many write to a fixed, dated results folder, and some are bound by locks,
so do not edit or rerun one just to see what it does. Index written 2026-12-30.

## Locked Test (already used; do not rerun)

| Script | Purpose |
|---|---|
| [run_clean_v2_test.py](run_clean_v2_test.py) | One-shot Test evaluation of the nine checkpoints |
| [run_test_scene_bootstrap.py](run_test_scene_bootstrap.py) | Scene-group bootstrap on saved Test predictions |
| [run_test_overlap_sensitivity.py](run_test_overlap_sensitivity.py) | Test contrasts after removing linked scene groups |

## Paper tables and checks

| Script | Purpose |
|---|---|
| [build_paper_tables.py](build_paper_tables.py) | Freeze the paper tables and main figure from saved evidence |
| [summarize_manuscript_facts.py](summarize_manuscript_facts.py) | Derive facts for the manuscript review |
| [model_complexity.py](model_complexity.py) | Parameters and GFLOPs of the controlled arms |
| [audit_weighted_bounds.py](audit_weighted_bounds.py) | Upper bounds for the human boundary audit |
| [run_scene_redundancy_analysis.py](run_scene_redundancy_analysis.py) | Validation scene-redundancy diagnostic |
| [scene_fp_panels.py](scene_fp_panels.py) | Review panels for Validation false positives |
| [leakage_stratified_eval.py](leakage_stratified_eval.py) | Historical-overlap diagnostic (single execution) |
| [verify_leakage_stratified_eval.py](verify_leakage_stratified_eval.py) | Independent check of that diagnostic |

## Follow-up study of 2026-12-15

| Script | Purpose |
|---|---|
| [build_leakage_injection_sets.py](build_leakage_injection_sets.py) | Build the leakage-injection plan |
| [run_followup_p2t_leakage.py](run_followup_p2t_leakage.py) | Sealed study runner |
| [run_followup_queue.py](run_followup_queue.py) | Sequential queue |
| [run_followup_thermal_queue.py](run_followup_thermal_queue.py) | Thermal-supervised queue |
| [analyze_followup_did.py](analyze_followup_did.py) | Pre-specified analysis |
| [analyze_followup_reduced.py](analyze_followup_reduced.py) | Reduced Part B analysis |
| [verify_sealed_bytes.py](verify_sealed_bytes.py) | Check files bound by the follow-up locks (read-only by default) |

## Controlled YOLO26 and resolution runs

| Script | Purpose |
|---|---|
| [preflight_controlled.py](preflight_controlled.py) | E0/E1 execution check on a Train/Val subset |
| [run_controlled.py](run_controlled.py) | Start or resume sealed controlled training |
| [compare_yolo26_seed17.py](compare_yolo26_seed17.py) | Seed 17 comparison |
| [audit_controlled_yolo26.py](audit_controlled_yolo26.py) | Reproduce the three-seed Validation statistics |
| [preflight_e0_1280.py](preflight_e0_1280.py) | E0@1280 memory and loss preflight |
| [preflight_e0_resolution_optimizer.py](preflight_e0_resolution_optimizer.py) | E0@1280 optimizer and resume preflight |
| [run_e0_resolution_control.py](run_e0_resolution_control.py) | Sealed E0@1280 runner |
| [queue_resolution_training.py](queue_resolution_training.py) | Queue for the resolution study |
| [summarize_resolution_endpoints.py](summarize_resolution_endpoints.py) | Resolution-study contrasts |
| [publish_resolution_control_progress.py](publish_resolution_control_progress.py) | Add the resolution snapshot to the dashboard |

## Human adjudication

| Script | Purpose |
|---|---|
| [prepare_independent_adjudication_v2.py](prepare_independent_adjudication_v2.py) | Build the blinded two-reviewer package |
| [summarize_independent_adjudication.py](summarize_independent_adjudication.py) | Summarize the reviewers' labels |

## Negative mining and external data

| Script | Purpose |
|---|---|
| [analyze_negative_mining_folds.py](analyze_negative_mining_folds.py) | Train-only buffered mining designs |
| [inspect_external_negative_sources.py](inspect_external_negative_sources.py) | Inventory the external Train source |
| [check_external_sample_geometry.py](check_external_sample_geometry.py) | Geometry check of an external sample |
| [screen_negative_source_similarity.py](screen_negative_source_similarity.py) | Similarity screen of an external sample |
| [audit_external_discovery_pool.py](audit_external_discovery_pool.py) | Allocation screen of the full external pool |
| [check_external_negative_yield.py](check_external_negative_yield.py) | Exploratory candidate-yield check |
| [publish_external_negative_yield_v2.py](publish_external_negative_yield_v2.py) | Publish the version 2 yield snapshot |
| [summarize_negative_preparation.py](summarize_negative_preparation.py) | Publish negative-source diagnostics to the dashboard |
| [validate_negative_preparation.py](validate_negative_preparation.py) | Verify the saved negative-source evidence |
| [inventory_external_antiuav.py](inventory_external_antiuav.py) | Inventory the local Anti-UAV RGB-T copy |
| [antiuav_prefix_overlap.py](antiuav_prefix_overlap.py) | Count filename-prefix groups shared across its splits |

Older launchers, preflights and report builders are in [scripts/](../scripts/).
