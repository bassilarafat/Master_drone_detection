# Phase 0 — Evidence Audit (Clean_v2 paper)

Audit date: 2026-11-30. Read-only. No dataset, result, weight or notebook was modified.
All paths are repository-relative. Percentages are rounded to 2 decimals **after** aggregation from the full-precision source fractions; nothing is rounded up.

## Status legend

| Status | Meaning |
| --- | --- |
| **FROZEN** | Produced under a sealed protocol/lock, hash-bound, replay-verified in the repo. Usable in the paper. |
| **FROZEN-TEST (needs your confirmation)** | Sealed one-shot Clean_v2 Test run of 2026-11-28 exists (see Conflict C1). Not used in any draft until you confirm. |
| **DERIVED** | Computed by me in this audit from FROZEN per-seed files (paired Test differences, E0@1280 Val means). Arithmetic only; reproducible. |
| **DIAGNOSTIC** | Real repo output, but exploratory / not a sealed endpoint. Methods or discussion only. |
| **HISTORICAL** | Original DUT split or pre-Clean_v2 runs. **Possibly affected by leakage.** Motivation bucket only. |
| **UNVERIFIED / MISSING** | Not found or not checked. Shown as `[MISSING: …]`. |

---

## A. Dataset and Clean_v2 construction

| # | Quantity | Value | Source | Status |
| --- | --- | --- | --- | --- |
| A1 | Original local DUT copy (pre-cleaning) | 9,999 images (5,199 / 2,600 / 2,200); 10,110 paired annotation rows | `MASTER_PROJECT_SUMMARY.md` §4 (audit of 2026-09-20) | HISTORICAL |
| A2 | Exact duplicates in original Test | 539 duplicate pairs; 1,661 unique byte contents out of 2,200 | `MASTER_PROJECT_SUMMARY.md` §4; `EXPERIMENT_REGISTRY.md` | HISTORICAL (counts are an audit result) |
| A3 | Clean_v1 exclusions | 539 redundant exact duplicates; 8 quarantined for conflicting annotations; 1 invalid annotation/image | `configs/datasets/DUT_Anti_UAV_Clean_v1.release.json` (`excluded_reasons`) | FROZEN |
| A4 | Clean_v1 totals (split membership unchanged) | 9,451 images, 9,561 objects; 5,193 / 2,597 / 1,661 images | same file; `02_datasets/DUT_Anti_UAV_Clean_v2/BUILD.json` | FROZEN |
| A5 | Historical cross-split scene overlap (in Clean_v1, original splits) | 322 scene groups spanning ≥2 original splits; 8,177 affected images (4,620 Train / 2,313 Val / 1,244 Test); 158,285 confirmed cross-split pairs (21,944 direct + 136,341 transitive) | `06_results/Gate2_scene_sequence_audit_v1_20261109/complete_cross_split_scene_leakage/leakage_summary.json` | DIAGNOSTIC (protocol-defined; not native-video leaks) |
| A6 | Retrieval | DINOv2 ViT-B/14, CLS-768 and mean-patch-768 (L2), 518 px letterbox; construction kNN k=60 + pHash20 → 459,118 pairs; fresh audit k=120 + pHash40 → 1,106,070 pairs; +1 targeted pair → 1,106,071 | `METHODOLOGY.md`, `embedding_extraction.json`, `construction_retrieval_report.json`, `fresh_retrieval_report.json`, `targeted_visual_extension.json` (all in `02_datasets/DUT_Anti_UAV_Clean_v2/`) | FROZEN |
| A7 | Background verification | RootSIFT, GT boxes masked with 8 px margin, max side 640, ≤1,024 kp; Lowe 0.75 mutual; RANSAC 3 px; ≥24 inliers; inlier ratio ≥0.55; hull ≥0.10; ≥6 of 4×4 cells; median err ≤1.5 px; p95 ≤3.5 px | `METHODOLOGY.md`, `background_feature_settings.json`, `fresh_geometry_report.json` | FROZEN |
| A8 | Conservative co-allocation policy v5 | DINO cosine ≥0.85 ⇒ co-allocate (not scene confirmation); weak local patch, partial geometry, low-texture rules; all 329 images with <16 background keypoints in one family | `scene_grouping_policy.json`, `METHODOLOGY.md` | FROZEN |
| A9 | Ledger decisions | CONFIRMED_SAME_SCENE 39,378; CONFIRMED_PATH 247,358; UNCERTAIN_COLOCATE 95,356; NO_CONFIRMED_LINK 723,979 | `scene_grouping_policy.json` | FROZEN |
| A10 | Groups / blocks | 1,571 scene groups (1,233 singletons; largest 219 images); 313 allocation blocks; **largest block = 6,299 images = the entire Train split** (Train has 1 block, Val 192, Test 120) | `scene_group_components_report.json`, `allocation_report.json` | FROZEN |
| A11 | Allocation | Seed 17, whole-block multistart + minimum-change repair; 504 images moved in last repair | `allocation_report.json` | FROZEN |
| A12 | Gate 2 (final) | PASS; all 11 checks = 0; 282,293 boundary pairs directly checked | `gate2_report.json` | FROZEN |
| A13 | Failed gates before release | 5 failed iterations preserved (e.g. visual-fail v1: 5 confirmed Train–Val links, 36 unresolved high-risk crossings) | `release_audit_history.json` | FROZEN |
| A14 | Final split counts | Train 6,299 img / 6,317 obj; Val 1,827 / 1,867; Test 1,325 / 1,377 | `FREEZE.json`, `allocation_report.json` | FROZEN |
| A15 | Size counts (area bins, original pixels) | Train T/S/M/L 3,344 / 2,082 / 671 / 220; Val 715 / 765 / 289 / 98; Test 577 / 544 / 192 / 64 | `FREEZE.json` | FROZEN |
| A16 | Tiny share by split (size shift) | Train 52.94%; Val 38.30%; Test 41.90% (= Tiny/objects) | DERIVED from `FREEZE.json` | DERIVED |
| A17 | Negatives | 1 annotation-empty image (Train); 0 in Val/Test | `FREEZE.json` | FROZEN |
| A18 | Image resolutions (Test) | 32 distinct sizes; 980 × 1920×1080, 309 × 1280×720, rest heterogeneous (min 392×392 … max 2370×1770) | `06_results/DUT_Clean_v2_Test_20261128/test_manifest.json` | FROZEN (Train/Val not tabulated: `[MISSING: resolution histogram for Train/Val]`) |
| A19 | Historical prefixes inside Clean_v2 Test | 709 of 1,325 Clean_v2 Test images come from the original Train split; 1,032 original-Test images are in Clean_v2 Train | `04_experiments/evaluation/COMPARISON.md` (from `dataset_changes.csv`) | FROZEN (provenance fact) |
| A20 | Visual review identity | Scene/boundary visual decisions made by an AI assistant ("Codex"), **not independent human ground truth** | `METHODOLOGY.md`, `targeted_visual_extension.json` | FROZEN (limitation) |
| A21 | Dataset source / licence / DOI of DUT Anti-UAV | Official repo github.com/wangdongdut/DUT-Anti-UAV (Apache-2.0 LICENSE = software licence; no image terms in README). Citation: Zhao, Zhang, Li, Wang, "Vision-based Anti-UAV Detection and Tracking", IEEE T-ITS 2022, arXiv 2205.10851 | `06_results/clean_v2_human_scene_review_20261204/SAMPLING_PROTOCOL_APPROVED.md` §7 | PARTIAL (`[MISSING: checksum of the local download]`) |
| A22 | Independent human boundary audit (2 blinded reviewers, no adjudication) | 334 pairs (245 boundary, 89 positive controls). Agreement: 4-label 53.6 %, κ 0.293; same-vs-other 81.4 %, κ 0.497. Boundary: **3 confirmed same** (both reviewers; 1 B1 census, 2 cos ≥ 0.80; 2 Train–Test), **30 unresolved** (one reviewer same), 25 both related, 96 both different. Confirmed-rate upper bounds (one-sided 95 %): low texture ≤ 5.0 %, cos 0.70–0.80 ≤ 5.0 %, cos < 0.70 ≤ 9.5 %, cos ≥ 0.80 3.4 % (≤ 10.3 %). Conservative (either same): 22.0 / 8.5 / 11.9 / 3.3 %. Unit-weighted boundary rate: primary 0.02 %, conservative 5.6 %. Positive controls either-same: H1 93.2 %, H2 80.0 %. Linked Test images: 4 (0.3 %) confirmed, 140 (10.6 %) conservative | `06_results/clean_v2_human_scene_review_20261204/analysis/final/{REPORT.md, final_summary.json}` | OFFICIAL (protocol frozen 2026-12-04; amendments §8: fast reviews, A unblinded to author early, adjudication cancelled) |

## B. Architecture, training and evaluation protocol (E0, E1, E0@1280)

| # | Item | Value | Source | Status |
| --- | --- | --- | --- | --- |
| B1 | E0 architecture | Ultralytics YOLO26-s (`end2end: True`, `reg_max: 1`, nc=1), Detect on layers 16/19/22 → strides 8/16/32 | `configs/paper/yolo26s-paper.yaml` | FROZEN |
| B2 | E1 architecture | Official `yolo26-p2` derivative: extra upsample+concat with layer 2 (C3k2 128 ch), Detect on 19/22/25/28 → strides 4/8/16/32 | `configs/paper/yolo26s-p2-paper.yaml`; `run/initialization.json` (`strides [4,8,16,32]`) | FROZEN |
| B3 | Params / GFLOPs (unfused, THOP, square input) | E0@960: 9,948,638 / 51.86; E1@960: 9,663,464 / 60.55; E0@1280: 9,948,638 / 93.91 | `04_experiments/controlled_yolo26_resolution_v1/latency_benchmark_20261126/latency_per_arm.csv` | FROZEN (operation-count estimate) |
| B4 | Initialization (all arms) | COCO YOLO26s donor (SHA `646f8bc3…`), **backbone modules 0–10 only** (240 tensors); neck and heads seed-initialised; `pretrained: false` | `configs/paper/YOLO26_LAPTOP_V3_LOCK.json`; `run/initialization.json` | FROZEN |
| B5 | Training settings (identical across all 9 runs except `imgsz`, `seed`, paths, `resume`) | 100 epochs; batch 4; nbs 16 (accumulation 4); MuSGD; lr0 0.01; lrf 0.01; momentum 0.937; wd 5e-4; cos_lr true; warmup 0; AMP; deterministic; patience 0; workers 2; mosaic 0; mixup/cutmix/copy-paste 0; erasing 0; HSV 0.015/0.7/0.4; translate 0.1; scale 0.5; fliplr 0.5; flipud 0; box/cls/dfl 7.5/0.5/1.5; rect false; multi_scale 0 | 9 × `04_experiments/controlled_yolo26_v3/*/seed_*/run/args.yaml`, 3 × `…/controlled_yolo26_resolution_v1/E0_Y26_1280/seed_*/run/args.yaml` (diffed programmatically in this audit) | FROZEN |
| B6 | Seeds | 17, 42, 123 | `configs/paper/yolo26_laptop_v3.review.yaml` | FROZEN |
| B7 | Checkpoint rule | epoch-100 `last.pt` (no best.pt, no early stopping) | lock files; `verification.json` | FROZEN |
| B8 | Actual optimizer steps / resumes | E0: 39,352/1, 39,351/1, 39,351/0; E1: 39,353/4, 39,351/0, 39,353/0; E0@1280: 39,353/0, 39,352/1, 39,354/2 (seeds 17/42/123) | `06_results/controlled_yolo26_v3_three_seed_audit_20261120/per_run.csv`; `verified_results_20261123/per_seed.csv` | FROZEN |
| B9 | Environment | Python 3.11.0; PyTorch 2.11.0+cu128; CUDA 12.8; Ultralytics 8.4.157; NVIDIA RTX 5050 Laptop GPU (8,546,484,224 B); Windows 10.0.26200; git `e3bf9595`, **dirty tree at seal** | `configs/paper/YOLO26_LAPTOP_V3_LOCK.json`, `configs/paper/environment.lock.json` | FROZEN |
| B10 | Wall-clock training time (last `results.csv` row, s) | E0: 24,770.8 / 31,013 / 29,965.1; E1: 23,014.4 / 41,713 / 40,565.6; E0@1280: 50,553.2 / 28,968.3 / 32,160.8 | each `run/results.csv` | DIAGNOSTIC (includes interruptions; not a cost metric) |
| B11 | Evaluator | `src/drone_detection/paper_metrics.py`, SHA-256 `9041288b…` (recomputed now; matches all locks) | file + `ANALYSIS_PLAN_YOLO26_V1_LOCK.json` | FROZEN |
| B12 | Inference settings | prediction floor conf 0.001; operating conf 0.25; **standard NMS IoU 0.70 (effective_end2end = false, i.e. YOLO26's NMS-free head not used)**; maxDet 300; batch 1; rect false; no TTA | `configs/paper/E0_1280_RESOLUTION_CONTROL_V2.json` (`evaluation`); `test_manifest.json` | FROZEN |
| B13 | Matching | Score-descending greedy one-to-one, IoU ≥ 0.50, class-equal, best-IoU unmatched GT (ties → lower GT index); IoU on original-pixel boxes, continuous coordinates (no +1) | `paper_metrics.py::match`, `metrics.py::calculate_iou` | FROZEN |
| B14 | AP | Per IoU ∈ {0.50,…,0.95}: one-to-one matching on all predictions ≥0.001, 101-point precision envelope; mAP50-95 = mean of 10 thresholds; maxDet 300; no crowd/area-ignore | `paper_metrics.py::average_precision` | FROZEN |
| B15 | Size bins | GT box **area** in original pixels: Tiny < 32² (1,024); Small [1,024, 9,216); Medium [9,216, 65,536); Large ≥ 65,536 | `src/drone_detection/paper_common.py::size_bin` | FROZEN |
| B16 | FP taxonomy (geometric) | Duplicate: IoU ≥0.5 with a same-class GT already matched; ClassConfusion: IoU ≥0.5 only with other class; Localization: 0 < max IoU < 0.5; **Background: max IoU = 0 with every GT (geometric, not semantic)**; InvalidBox: degenerate box | `paper_metrics.py::match` | FROZEN |
| B17 | FN accounting | Every GT not matched at conf ≥0.25 / IoU ≥0.5 is FN, binned by GT size; per-image ledger kept | `paper_metrics.py::evaluate_records` | FROZEN |
| B18 | Independent AP re-implementation | NumPy re-implementation matched all 10 AP thresholds for 6 runs within 1e-12 | `06_results/controlled_yolo26_v3_three_seed_audit_20261120/independent_ap_check.json` | FROZEN |

## C. Validation — E0 vs E1 (P2), 960 px, 1,827 images / 1,867 GT

Source: `06_results/controlled_yolo26_v3_three_seed_audit_20261120/{per_run.csv, aggregate_statistics.csv, paired_differences.csv, fp_subtype_changes.csv}`. Protocol: project evaluator, conf 0.25, match IoU 0.50, NMS 0.70. Status: **FROZEN**. Mean ± sample SD (n = 3, ddof 1).

| Metric | E0 | E1 | E1 − E0 (paired) | Per-seed Δ (17 / 42 / 123) |
| --- | --- | --- | --- | --- |
| mAP50 (%) | 79.62 ± 0.87 | 81.36 ± 0.99 | +1.74 ± 0.66 pp | +1.93 / +2.28 / +1.01 |
| mAP50-95 (%) | 51.90 ± 0.26 | 53.01 ± 0.89 | +1.11 ± 0.89 pp | +1.99 / +1.12 / +0.21 |
| Precision (%) | 87.38 ± 0.84 | 86.26 ± 1.31 | −1.12 ± 1.29 pp | +0.33 / −2.14 / −1.57 |
| Recall (%) | 74.36 ± 1.57 | 76.54 ± 1.39 | +2.18 ± 0.29 pp | +1.98 / +2.52 / +2.04 |
| F1 (%) | 80.34 ± 0.91 | 81.11 ± 1.33 | +0.77 ± 0.43 pp | +1.27 / +0.56 / +0.48 |
| Tiny recall (%) | 61.91 ± 2.04 | 66.15 ± 2.91 | +4.24 ± 1.05 pp | +5.31 / +4.20 / +3.22 |
| Small recall (%) | 83.79 ± 1.93 | 85.53 ± 0.74 | +1.74 ± 1.47 pp | +0.13 / +3.01 / +2.09 |
| Medium recall (%) | 78.55 ± 0.35 | 78.20 ± 1.51 | −0.35 ± 1.80 pp | −1.38 / −1.38 / +1.73 |
| Large recall (%) | 79.25 ± 1.18 | 77.21 ± 3.12 | −2.04 ± 4.08 pp | +2.04 / −2.04 / −6.12 |
| TP | 1,388.33 ± 29.37 | 1,429.00 ± 26.00 | +40.67 ± 5.51 | +37 / +47 / +38 |
| FP | 200.67 ± 16.44 | 227.67 ± 21.50 | +27.00 ± 24.76 | −1 / +46 / +36 |
| FN | 478.67 ± 29.37 | 438.00 ± 26.00 | −40.67 ± 5.51 | −37 / −47 / −38 |
| FP/image | 0.1098 ± 0.0090 | 0.1246 ± 0.0118 | +0.0148 ± 0.0136 | — |
| FP Background (IoU = 0, geometric) | 135.67 ± 19.86 | 168.33 ± 23.59 | +32.67 ± 27.02 | +2 / +53 / +43 |
| FP Localization | 58.33 ± 5.13 | 50.67 ± 2.08 | −7.67 ± 7.02 | −1 / −15 / −7 |
| FP Duplicate | 6.67 ± 2.08 | 8.67 ± 3.79 | +2.00 ± 5.29 | −2 / +8 / 0 |

Tiny GT recoveries/losses (E1 vs E0): seed 17 +55/−17, seed 42 +55/−25, seed 123 +55/−32 (`docs/CONTROLLED_P2_THREE_SEED_RESULTS.md`, from `object_transitions.csv`) — FROZEN.

## D. Validation — resolution study, E0@1280 (same settings, `imgsz` only)

Source: `04_experiments/controlled_yolo26_resolution_v1/verified_results_20261123/{per_seed.csv, paired_statistics.csv}`. Status: **FROZEN** (arm means: **DERIVED** from `per_seed.csv`).

| Metric | E0@1280 mean ± SD | E0@1280 − E0@960 (paired) | E0@1280 − E1@960 (paired) |
| --- | --- | --- | --- |
| mAP50 (%) | 83.49 ± 0.72 | +3.87 ± 0.28 pp | +2.13 ± 0.44 pp |
| mAP50-95 (%) | 54.66 ± 0.51 | +2.76 ± 0.63 pp | +1.65 ± 0.49 pp |
| Precision (%) | 87.92 ± 1.21 | +0.54 ± 1.29 pp | +1.67 ± 0.16 pp |
| Recall (%) | 78.29 ± 0.08 | +3.93 ± 1.65 pp | +1.75 ± 1.47 pp |
| Tiny recall (%) | 69.00 ± 0.49 | +7.09 ± 2.24 pp | +2.84 ± 2.99 pp |
| FP | 201.00 ± 22.91 | +0.33 ± 28.29 | −26.67 ± 4.16 |
| FN | 405.33 ± 1.53 | −73.33 ± 30.86 | −32.67 ± 27.43 |

## E. Clean_v2 Test — sealed one-shot run, 2026-11-28 (1,325 images / 1,377 GT)

Source: `06_results/DUT_Clean_v2_Test_20261128/{test_per_arm.csv, test_per_seed.csv, test_fp_subtypes.csv, execution_state.json, test_manifest.json}`; protocol `docs/DUT_CLEAN_V2_TEST_PROTOCOL_20261128.md`; lock `932c44c3…`, sealed 11:17:55 UTC, access started 11:18:54 UTC, dataset verified before/after. Same evaluator and settings as Val. Status: **FROZEN-TEST (needs your confirmation, see C1)**. Paired differences: **DERIVED** by me from `test_per_seed.csv`.

| Metric | E0@960 | E1-P2@960 | E0@1280 | E1 − E0 (paired) | E0@1280 − E0@960 (paired) |
| --- | --- | --- | --- | --- | --- |
| mAP50 (%) | 81.04 ± 0.73 | 80.30 ± 1.41 | 84.39 ± 2.42 | **−0.74 ± 1.55** (+0.86 / −2.23 / −0.86) | +3.35 ± 1.88 |
| mAP50-95 (%) | 52.70 ± 0.45 | 52.15 ± 0.75 | 55.83 ± 1.72 | **−0.55 ± 0.50** (+0.02 / −0.78 / −0.88) | +3.13 ± 1.29 |
| Precision (%) | 84.79 ± 2.50 | 83.79 ± 2.93 | 87.39 ± 4.38 | −1.00 ± 1.01 | +2.60 ± 5.65 |
| Recall (%) | 76.81 ± 0.89 | 77.63 ± 0.91 | 79.45 ± 1.83 | +0.82 ± 1.43 | +2.64 ± 1.54 |
| Tiny recall (%) | 66.90 ± 0.87 | 69.38 ± 1.91 | 71.87 ± 2.26 | +2.48 ± 1.70 (+3.47 / +3.47 / +0.52) | +4.97 ± 2.05 |
| Small recall (%) | 83.27 ± 0.66 | 83.76 ± 1.53 | 85.78 ± 1.67 | +0.49 ± 2.13 | +2.51 ± 1.18 |
| Medium recall (%) | 85.42 ± 1.38 | 82.99 ± 2.87 | 83.16 ± 3.39 | −2.43 ± 4.21 | −2.26 ± 3.35 |
| Large recall (%) | 85.42 ± 3.25 | 83.85 ± 3.25 | 82.81 ± 4.69 | −1.56 ± 5.63 | −2.60 ± 5.02 |
| FP | 190.7 ± 39.3 | 208.0 ± 45.7 | 159.3 ± 60.0 | +17.33 ± 18.04 | −31.33 ± 79.10 |
| FN | 319.3 ± 12.2 | 308.0 ± 12.5 | 283.0 ± 25.2 | −11.33 ± 19.66 | −36.33 ± 21.22 |
| FP Background (geometric), per seed | 190 / 134 / 99 | 192 / 166 / 115 | 116 / 48 / 161 | — | — |

## F. Latency (relative, laptop GPU)

Source: `04_experiments/controlled_yolo26_resolution_v1/latency_benchmark_20261126/{README.md, latency_per_arm.csv, output_validation.json}`. 300 seeded **Validation** images, batch 1, 50 warm-ups + 300 timed × 3 repeats, conf 0.25, images pre-decoded in RAM; RTX 5050 Laptop, Windows WDDM, clocks/power not locked. Status: **FROZEN** (output validation PASS) — usable only as a relative comparison on this hardware.

| Arm | FP32 end-to-end ms | FP16 end-to-end ms | FP32 forward ms | FP16 forward ms |
| --- | --- | --- | --- | --- |
| E0@960 | 28.80 ± 0.24 | 21.35 ± 0.82 | 23.67 ± 0.30 | 16.90 ± 1.19 |
| E1-P2@960 | 35.93 ± 0.48 | 25.46 ± 2.17 | 30.40 ± 0.09 | 19.97 ± 0.33 |
| E0@1280 | 53.25 ± 0.71 | 23.73 ± 1.46 | 45.18 ± 0.67 | 16.36 ± 0.59 |

(± = SD across the three seed checkpoints. FP16 accuracy was not re-evaluated. Some FP16 differences fall within repeat noise per README.)

## G. HISTORICAL / motivation bucket (possibly leakage-affected — never mix with A–F)

| # | Result | Value | Source | Why historical |
| --- | --- | --- | --- | --- |
| G1 | EXP001 YOLOv8s@640, original Test (Ultralytics val) | P 0.966, R 0.927, mAP50 0.951, mAP50-95 0.652 (rounded in source) | `EXPERIMENT_REGISTRY.md` | Original split; test used during development; 1 known train/test exact duplicate at the time |
| G2 | EXP002 YOLOv8s@960, original Val (custom) | P 0.9276, R 0.9283, F1 0.9279; Tiny recall 86.81% (720 GT) | `06_results/EXP002_object_level_error_analysis/val/` | Original split; dimension-based size bins (w<32 AND h<32), not area bins |
| G3 | EXP003 YOLOv8s-P2@960, original Val (custom) | P 0.9327, R 0.9309, F1 0.9318; Tiny recall 88.61% | `06_results/EXP003_object_level_evaluation/` | As G2; single seed; batch differs from EXP002 (8 vs 4) |
| G4 | YOLO26s 2×2 split matrix (Ultralytics val, best.pt) | Std→Std mAP50-95 0.720; Std→Clean_v2 0.703; Clean_v2→Std 0.724; Clean_v2→Clean_v2 0.598 | `04_experiments/evaluation/COMPARISON.md` | Confounded optimizers/seeds; Std model trained on 709 of the 1,325 Clean_v2 Test images; **this run also constitutes prior exposure of Clean_v2 Test (2026-11-16)** |
| G5 | Original-Test duplicate statistics | 24.5% of 2,200 Test files redundant copies | `MASTER_PROJECT_SUMMARY.md` §4 | Valid as motivation fact (dataset audit), not a model result |

---

## Conflicts and gaps (not resolved by guessing)

**C1 — Test is no longer "locked/pending" (blocking).** A sealed, one-shot Clean_v2 Test evaluation of all nine epoch-100 checkpoints was executed on 2026-11-28 (`execution_state.json`: `COMPLETED`, `test_access_started: true`). Your brief assumes Test is locked. Until you confirm this run was authorised and should count as the frozen Test, I will write `[PENDING: final Test]` everywhere.

**C2 — Val and Test disagree on the direction of the P2 effect on AP.** Val: E1 − E0 mAP50 +1.74 ± 0.66 pp, mAP50-95 +1.11 ± 0.89 pp (all three seeds positive). Test: −0.74 ± 1.55 pp and −0.55 ± 0.50 pp (2 of 3 seeds negative). Tiny recall goes up in both (Val +4.24, Test +2.48 pp). So the claim we can defend is "P2 raises Tiny recall, at the cost of precision and FP". "P2 improves detection" is not defensible.

**C3 — Prior exposure of Clean_v2 Test.** On 2026-11-16, before the controlled runs were sealed (21:25 UTC that day), Clean_v2 Test was evaluated with two YOLO26s models (G4): aggregate metrics plus three prediction mosaics. No controlled model or threshold was chosen from it, but this has to be disclosed (`docs/CONTROLLED_P2_THREE_SEED_RESULTS.md` l.128 already calls it "prior descriptive exposure").

**C4 — E0@1280 was added after the E0/E1 Val results.** The resolution protocol was written on 2026-11-21. The E0/E1 Val audit is dated 2026-11-20. It was sealed before training and before Test, so the arm is legitimate, but it was not part of the original analysis plan (sealed 2026-11-16). Report it as a follow-up control, not a pre-registered arm.

**C5 — Stale top-level documents.** `MASTER_PROJECT_SUMMARY.md`, `EXPERIMENT_REGISTRY.md` and `NOTEBOOK_REGISTRY.md` are dated 2026-09-20. They cover only the YOLOv8 EXP001–EXP003 era and know nothing about Clean_v1/v2, YOLO26 or the controlled runs. For example, the registry says a YOLO26 filename "does not establish a YOLO26 experiment". They are valid only for bucket G. The current documents are under `docs/` (2026-11-16 to 11-28).

**C6 — Stale claim in `paper/contribution_audit.md`.** It says latency/FPS/GFLOPs are "unmeasured". A validated latency benchmark (F) exists, dated 2026-11-26. I have not edited that file.

**C7 — Two incompatible size-bin definitions.** Historical (G2/G3): pixel dimensions, w<32 AND h<32. Clean_v2 evaluator: area < 32², etc. (B15). The two sets of Tiny numbers must never be compared.

**C8 — Train is one allocation block.** The giant conservative block of 6,299 images became all of Train (A10). Consequences: (i) split ratios were not chosen freely (Train ≈ 66.6% of images versus a target of 54.9%), (ii) a Tiny-share shift (Train 52.9% vs Val 38.3% vs Test 41.9%), and (iii) no within-Train grouped CV is possible.

**C9 — Evaluation does not use YOLO26's native NMS-free head.** The YAMLs say `end2end: True`, but every reported metric uses `effective_end2end: false` with standard NMS 0.70 (B12). This has to be stated, and a reviewer may ask why.

**C10 — Initialization is backbone-only.** Neck and head start from random weights in all arms (B4). This is not standard full-COCO fine-tuning, so absolute numbers are not comparable with literature results that use full pretraining.

**C11 — Unequal resume histories.** E1 seed 17 has 4 resumes; step counts differ by up to 2 within pairs (B8). The nominal schedule matches. Bitwise equivalence is explicitly not claimed.

**C12 — Scene review was done by an AI assistant, not a human (A20).** *Resolved 2026-12-06 (A22).* A blinded two-reviewer human audit of the final boundaries was completed. It found residual cross-split overlap: 3 confirmed same-scene pairs and 30 unresolved pairs out of 245 sampled. The claim is downgraded from "passed the gate" to "scene-group-aware with quantified residual overlap". (The older `06_results/independent_adjudication_v2_20261124/` package is a separate FP/FN error review and is still blank.)

**C13 — No range/distance metadata.** "Long-range" is not measurable from the repo; only apparent size in pixels is. Images have heterogeneous native resolutions (A18). `[MISSING: target distance or GSD metadata]`. I suggest wording the topic as "small apparent size" rather than "long-range".

**C14 — No verified negatives in Val/Test.** FP/image is descriptive only. No false-alarm rate can be claimed.

**C15 — Uncertainty is seed-only (n = 3).** No image- or scene-level bootstrap exists. No significance claim is possible yet. `[MISSING: scene-block bootstrap CI from saved predictions.jsonl]`

**C16 — Clean_v1 dataset folder is not on disk.** Only its release record is present (`configs/datasets/…Clean_v1.release.json`). Clean_v2 inherits its bytes, so the counts are verifiable, but the Clean_v1 cleaning ledger cannot be inspected directly. `[MISSING: Clean_v1 folder or archived exclusion ledger]`

**C17 — Phase 2 sources.** No survey sheet (xlsx/csv) was found. `09_papers/` holds 15 PDFs, including Kapoor & Narayanan 2023, plus a draft `09_papers/my paper/Leakage-Aware Re-Benchmarking … .docx` that I have not audited yet. `[MISSING: survey sheet path]`

**C18 — The seal was taken on a dirty git tree** (B9). The hashes of all relevant sources are recorded in the lock, which mitigates this. It still belongs in the reproducibility statement.
