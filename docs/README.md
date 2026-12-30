# Documentation index

Index written 2026-12-30. Protocols, addenda and deviations are dated records: do not edit them.
A change needs a new, dated file. Many status lines describe the day a file was written, so
"not executed" in a protocol does not mean the analysis is still pending.

## Start here

| Document | Purpose |
|---|---|
| [SCIENTIFIC_CLAIMS_STATUS.md](SCIENTIFIC_CLAIMS_STATUS.md) | Allowed and forbidden wording for every claim |
| [dataset_clean_v2.md](dataset_clean_v2.md) | The dataset release in use |
| [architecture.md](architecture.md) | Code layout and module boundaries |
| [Results index](../06_results/README.md) | Where the evidence is |

## Protocols

| Document | Status |
|---|---|
| [paper_protocol.md](paper_protocol.md) | Original E0–E3 design |
| [paper_protocol_yolo26.md](paper_protocol_yolo26.md) | YOLO26 version of the design |
| [CONTROLLED_STUDY_DECISION_20261116.md](CONTROLLED_STUDY_DECISION_20261116.md) | Approved analysis and decision rules; hash-bound |
| [YOLO26_CONTROLLED_V2.md](YOLO26_CONTROLLED_V2.md) | Superseded by v3 |
| [YOLO26_V3_VALIDATION_REPORT.md](YOLO26_V3_VALIDATION_REPORT.md) | v3 settings, validated and sealed |
| [E0_1280_RESOLUTION_CONTROL.md](E0_1280_RESOLUTION_CONTROL.md) | Resolution control, E0 at 1280 |
| [20261121_next_protocols.md](20261121_next_protocols.md) | Protocol freeze of 21 November 2026 |
| [DUT_CLEAN_V2_TEST_PROTOCOL_20261128.md](DUT_CLEAN_V2_TEST_PROTOCOL_20261128.md) | One-shot Test evaluation; executed |
| [DUT_CLEAN_V2_TEST_REDUNDANCY_PROTOCOL.md](DUT_CLEAN_V2_TEST_REDUNDANCY_PROTOCOL.md) | Test scene bootstrap; executed |
| [DUT_CLEAN_V2_TEST_OVERLAP_SENSITIVITY_PROTOCOL.md](DUT_CLEAN_V2_TEST_OVERLAP_SENSITIVITY_PROTOCOL.md) | Test overlap sensitivity; executed |
| [LEAKAGE_STRATIFIED_EVAL_PROTOCOL_20261210.md](LEAKAGE_STRATIFIED_EVAL_PROTOCOL_20261210.md) | Historical-overlap diagnostic; executed |

### Follow-up study of 2026-12-15, in reading order

1. [Protocol](FOLLOWUP_P2T_LEAKAGE_INJECTION_PROTOCOL_20261215.md) (sealed)
2. [Analysis addendum](FOLLOWUP_P2T_LEAKAGE_ANALYSIS_ADDENDUM_20261215.md)
3. [Deviation 1](FOLLOWUP_P2T_LEAKAGE_DEVIATION_20261220.md): Part B deferred
4. [Deviation 2](FOLLOWUP_P2T_LEAKAGE_DEVIATION2_20261227.md): reduced Part B
5. [Reduced analysis addendum](FOLLOWUP_P2T_LEAKAGE_REDUCED_ANALYSIS_ADDENDUM_20261227.md)
6. [Thermal schedule](FOLLOWUP_THERMAL_SCHEDULE_20261227.md): execution note

[P2_TCONV_ARM_PROTOCOL_20261215.md](P2_TCONV_ARM_PROTOCOL_20261215.md) was never sealed and is superseded by the protocol above.

## Results summaries

| Document | Purpose |
|---|---|
| [CONTROLLED_P2_THREE_SEED_RESULTS.md](CONTROLLED_P2_THREE_SEED_RESULTS.md) | E0/E1 Validation results, cutoff 20 November 2026 |
| [RESULTS_MASTER_TABLE.md](RESULTS_MASTER_TABLE.md) | Master results table |
| [research_questions_and_evidence.md](research_questions_and_evidence.md) | Research questions mapped to evidence |
| [RESEARCH_PROGRESS_DASHBOARD.md](RESEARCH_PROGRESS_DASHBOARD.md), [HTML version](research_progress_dashboard.html), [flowchart](RESEARCH_PROGRESS_FLOWCHART.md) | Progress snapshot; the dashboard is dated 21 November 2026 |
| [experiment_registry.csv](experiment_registry.csv) | Experiment registry behind the dashboard |
| [YOL026_PAPER_MILESTONE_20261111.md](YOL026_PAPER_MILESTONE_20261111.md) | Milestone snapshot, 11 November 2026 |

## Dataset

| Document | Purpose |
|---|---|
| [dataset_clean_v1.md](dataset_clean_v1.md) | Clean_v1; blocked for new training |
| [scene_sequence_audit.md](scene_sequence_audit.md) | Scene audit that Clean_v1 failed |
| [dataset_clean_v2_review_ar_20261114.md](dataset_clean_v2_review_ar_20261114.md) | Clean_v2 review (Arabic) |
| [NEGATIVE_MINING_DESIGN_REVIEW.md](NEGATIVE_MINING_DESIGN_REVIEW.md) | Negative-mining design; E2/E3 not run |

## How-to and history

| Document | Purpose |
|---|---|
| [HOW_TO_RESUME_CONTROLLED_TRAINING.md](HOW_TO_RESUME_CONTROLLED_TRAINING.md) | Start, stop and resume v3 training |
| [yolo26_local_performance.md](yolo26_local_performance.md) | Local throughput measurements |
| [heatmaps.md](heatmaps.md) | Heatmap command |
| [yolo26_fp_review.md](yolo26_fp_review.md) | False-positive review workflow |
| [targeted_finetuning.md](targeted_finetuning.md) | EXP004 plan; training never started |
| [LAPTOP_TRAINING_V3_REVIEW_AR.md](LAPTOP_TRAINING_V3_REVIEW_AR.md) | Early v3 settings draft (Arabic); superseded |
| [YOLO26_COLAB_TRANSFER_CHECKLIST.md](YOLO26_COLAB_TRANSFER_CHECKLIST.md) | Colab transfer steps |
| [OPTIONAL_FUTURE_EXPERIMENTS.md](OPTIONAL_FUTURE_EXPERIMENTS.md) | Optional experiments, status on 11 December 2026 |
