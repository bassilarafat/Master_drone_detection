# Phase 0: candidate external set for the Clean_v2 vs original-split generalization question

Date: 2026-12-07. Status: **Phase 0 complete, Phase 1 not run** (stopped for author decision; see §5).
No model was trained or run. Clean_v2 Train/Val/Test were not opened. No existing artifact was changed.

Every number below comes from a file in this folder:

| File | Produced by |
| --- | --- |
| `sequences.csv`, `summary.json` | `tools/inventory_external_antiuav.py` |
| `prefix_overlap.json` | `tools/antiuav_prefix_overlap.py` |

## 1. Pipeline to reuse in Phase 1 (re-read, not rewritten)

- **Retrieval:** `src/drone_detection/scene_embeddings.py` computes DINOv2 CLS and patch embeddings, followed by top-k retrieval.
- **Geometric verification:** `src/drone_detection/scene_geometry.py` uses a `GeometryPolicy` whose defaults are the paper's thresholds:
  - Lowe ratio 0.75, RANSAC 3 px
  - ≥24 inliers, inlier ratio ≥0.55
  - hull coverage ≥0.10, ≥6/16 grid cells
  - median reprojection ≤1.5 px, p95 ≤3.5 px
  - reflected or folded homographies rejected (`signed_area <= 0`)
- `scene_gpu_geometry.py` is the GPU path; its CPU/GPU parity is recorded in `02_datasets/DUT_Anti_UAV_Clean_v2/cpu_gpu_parity.json`.
- `REVISION_NOTES.md` (paper/word) states that an external test set is a documented limitation, listed in §8 of the manuscript.

## 2. Candidates found on this machine

| Candidate | Local? | Path | Usable as external? |
| --- | --- | --- | --- |
| **Anti-UAV RGB-T** (ref. [13], "Anti-UAV300") | Yes | `02_datasets/antiuav_rgpt/{train,val,test}/<seq>/visible.mp4 + visible.json` | **Yes, with caveats (§3)** |
| DUT Anti-UAV Tracking | Yes | `02_datasets/DUT Anti-UAV tracking/` | **No.** This is DUT's own tracking release, the documented source of DUT Detection images (Gate 2 audit). It is not independent |
| Converted YOLO copy `datasets/AntiUAV_YOLO` (notebook 04) | No | Path does not exist | Not available. The notebook expects a `visible/*.jpg` layout that is not present locally |

No other visible-light UAV detection set was found under `D:\` (searched four levels deep).

## 3. Anti-UAV RGB-T, visible channel: facts

| | Train | Val | Test | All |
| --- | ---: | ---: | ---: | ---: |
| Sequences | 160 | 67 | 91 | 318 |
| Recording-prefix groups (date_time) | 27 | 26 | 10 | 37 |
| Frames (JSON = video header, 0 mismatches) | 149,528 | 61,999 | 85,374 | 296,901 |
| Frames with target (`exist=1`) | 142,192 | 58,302 | 79,724 | 280,218 |
| Frames without target | 7,336 | 3,697 | 5,650 | 16,683 |
| Boxes with non-positive w/h (excluded from bins) | 86 | 40 | 25 | 151 |
| Tiny (<32²) | 2,309 | 173 | 837 | 3,319 |
| Small (<96²) | 97,580 | 38,028 | 45,135 | 180,743 |
| Medium (<256²) | 42,204 | 20,061 | 33,727 | 95,992 |
| Large | 13 | 0 | 0 | 13 |

- **Resolution:** 1920×1080 for all 318 visible videos, at 20 fps.
- **Annotation format:** per-frame `exist` flag and `gt_rect = [x, y, w, h]` in pixels, with one target per frame. The data is box-level and single-class (UAV), so it is compatible with the project's single-class evaluator after conversion to YOLO format.
- **Prefix groups:** Test's 10 groups are not shared with Anti-UAV Train or Val. Train and Val share 26 groups. The prefix is a filename heuristic, not a verified recording identity.
- **Licence:** no dataset licence is stated. The repository (github.com/ZhaoJ9014/Anti-UAV) says "released under the MIT License", and the LICENSE text covers "this software". It does not mention data. Reporting metrics is standard practice, but redistributing frames or figures needs the authors' permission. This is not legal advice.

## 4. Issues that bear on validity (found in Phase 0)

1. **Prior exposure of Anti-UAV Test (important).** `runs/rgpt_evaluation/` already holds a historical stride-50 evaluation of both a "standard" model and a "clean_v2" model on all 91 Test videos (1,717 frames, 1,608 targets):

   | Model | mAP50 | Recall |
   | --- | ---: | ---: |
   | standard | 84.68% | 79.04% |
   | clean_v2 | 83.42% | 77.72% |

   The checkpoints, sample manifest and settings are not bound (see `docs/research_questions_and_evidence.md`, RQ4). This is the same question asked here, and its outcome is already known, with the direction slightly *against* the hypothesis. A new evaluation of Anti-UAV Test therefore cannot be called blind and must disclose this result. Anti-UAV **Val** has no known model evaluation, so it is the least-exposed pool. Anti-UAV **Train** was opened for the negative-mining source screen (annotation-absent frames only; `tools/inspect_external_negative_sources.py`); no model was trained on it.
2. **The endpoint does not match.** The paper's main result concerns Tiny objects. In Anti-UAV, Tiny boxes are 1.0% of Test boxes (837 / 79,699) and 0.3% of Val boxes (173 / 58,262). The dataset mostly tests Small/Medium detection. A Tiny-recall comparison here would rest on very few independent sessions.
3. **Few independent units.** The correct statistical unit is the recording session, not the frame: 10 in Test, 26 in Val. Consecutive frames at 20 fps are near-duplicates.
4. **What the two arms really differ in (design).** "Original split" and "Clean_v2" arms differ in *which images* are in Train, and in the Validation set used for checkpoint selection. Scene grouping is a property of the evaluation split. It is not expected by itself to make a model generalize better. The only plausible mechanisms are different training content and a different selection signal. A "no difference" outcome is therefore a reasonable prior. The comparison is valid only if selection is removed (fixed last-epoch checkpoint) and the training-set difference is reported as the actual treatment.
5. **Size of the arms.** Original DUT: Train 5,199, Val 2,600, Test 2,200 images (folder counts). Clean_v2 Train: 6,299 images. The arms differ in size as well as in grouping.

## 5. Why Phase 1 was not run

Phase 1 is a heavy GPU job (DINOv2 plus geometry over sampled 1080p frames, compared against two DUT training pools). Phase 0 found two issues that change *which* external pool Phase 1 should check, and these are the author's decisions:

- **A. Which external pool?**
  - Anti-UAV Val (least exposed, 26 sessions, 173 Tiny boxes), or
  - Test (10 sessions, already evaluated historically), or
  - all 318 sequences (37 sessions, mixed exposure).
- **B. Frame sampling** for the contamination check and evaluation. One option is a fixed stride such as 50, the stride the historical run used. The sampling seed and rule must be fixed before any model output is seen.

Once those are decided, Phase 1 runs the existing pipeline unchanged against original DUT Train and Clean_v2 Train, writes to a new dated folder, and stops at the decision point as specified.
