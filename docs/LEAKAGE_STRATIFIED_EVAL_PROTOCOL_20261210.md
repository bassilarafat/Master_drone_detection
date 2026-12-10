# Leakage-stratified evaluation of the original-split model (protocol)

Date: 2026-12-10. Status: written before any inference or result of this analysis exists.
Classification: DIAGNOSTIC, post hoc with respect to the paper protocol, pre-specified with respect to this analysis.
Executor: `tools/leakage_stratified_eval.py`. Output: `06_results/leakage_stratified_eval_20261210/`.

## 1. Question

How much better does a detector trained on the original DUT-Anti-UAV split perform on original-test images whose
scene also appears in its training split than on original-test images whose scene does not?
This is the leakage advantage of one model on one image pool. It is not a measure of inflation in any published result.

## 2. Why not "original Test vs Clean_v2 Test"

That comparison is rejected, for three reasons:

- 709 of the 1,325 Clean_v2 Test images (53.5%) are original-Train images, so the original-split model trained on them.
- The two test sets contain different images, so the difference mixes leakage with a change in population.
- A new evaluation on Clean_v2 Test breaks the Test lock.

## 3. Model (fixed, no retraining)

- Checkpoint: `04_experiments/YOLO26s_baseline-5/weights/best.pt`
- SHA-256: `13360cdd96314739c8b22ae56161d065bf03387ad2676094e321a02643ccaf67`
- Training: original split, seed 0, 100 epochs, COCO-pretrained `yolo26s.pt`, optimizer auto, batch 4, mosaic 1.0.
- `best.pt` was selected on the original Validation split.

This is the only complete original-split checkpoint. `baseline-2` and `baseline-3` also use seed 0 and stopped at 37 and 35 epochs. Seed variation cannot be estimated.

## 4. Image pool and strata

The pool is every retained original-Test image (Clean_v1 identity) that Clean_v2 places in Train or Validation (expected: 1,398 = 1,032 + 366).

- Original-Test images placed in Clean_v2 Test (263) are excluded. No Clean_v2 Test image or label is opened.
- Images and labels are read from the frozen Clean_v2 release (Train/Val folders, byte-identical to Clean_v1), after `pin_release`.

Each pool image gets one stratum, from `scene_group_id` in `split_assignment.csv` and the `old_split` of every image in that group:

| Stratum | Definition | Role |
| --- | --- | --- |
| `train_linked` | The group contains at least one original-Train image | Leaked |
| `unlinked` | The group contains only original-Test images | Reference |
| `val_only_linked` | The group contains original-Validation images but no original-Train image | Reported separately; excluded from the primary contrast (Validation was used for checkpoint selection) |

Scene groups are the confirmed same-scene groups of the declared audit, not native video identifiers.
Pairs labelled `UNCERTAIN_COLOCATE` do not link groups, so `unlinked` can contain residual same-scene images. That would bias the contrast toward zero.

## 5. Inference and scoring (identical for every image)

Settings are copied from the sealed Clean_v2 Test evaluation (`src/drone_detection/clean_v2_test.py`, `SETTINGS`):

- Inference: imgsz 960, prediction conf 0.001, NMS IoU 0.7, max_det 300, batch 1, rect False, augment False, agnostic_nms False, nms True (an NMS-free path is refused), FP32, device 0.
- Scoring: `drone_detection.paper_metrics`, operating confidence 0.25, matching IoU 0.5, 101-point AP over IoU 0.50:0.95, size bins Tiny < 32², Small < 96², Medium < 256² px of original-image area.

The model is loaded through `drone_detection.models.load_model`.

## 6. Estimands

**Primary:** Δ = metric(`train_linked`) − metric(`unlinked`) for mAP50 and mAP50-95.

**Secondary:**

1. The same Δ for recall, precision and Tiny recall, and recall for each size bin.
2. Size-standardised recall: per-stratum recall by size bin, weighted by the pooled size distribution of `train_linked` ∪ `unlinked`, and the Δ of that recall.
3. Pool-level advantage: metric(whole pool) − metric(`unlinked`). This is how far a score on the leaky pool sits above the score on its unlinked part.

**Uncertainty:** a stratified scene-group bootstrap. In each draw, the scene groups of each stratum are resampled with replacement within that stratum. Settings: 10,000 draws, seed 20261210, 95% percentile intervals. The bootstrap does not cover seed variation.

## 7. Comparability (descriptive, per stratum and for the whole pool)

- Images, objects, scene groups, and the largest group's share of the stratum's images.
- Size-bin counts and shares.
- Object area ratio (box area / image area): p10, p25, median, p75, p90 and mean.
- Native-resolution mix.

## 8. Overlap counts

- Retained original-Test images (1,661) and pool images whose scene group contains an original-Train image: number and %.
- Images with a byte-identical (SHA-256) image in original Train: number and %.
- For context only, taken from existing provenance (no evaluation): Clean_v2 Test images that are original-Train images (709 / 1,325).

## 9. Interpretation rules

- **Allowed:** "On this pool, the original-split model scored X pp higher mAP50 on images whose scene appears in its training split than on images whose scene does not."
- **Forbidden:**
  - "Leakage inflated published DUT-Anti-UAV results by X."
  - Any causal claim stated without the size-confound caveat.
  - Statistical-significance language.
- If the size distributions differ, the size-standardised recall is reported next to the raw Δ, and the AP Δ is described as size-confounded.
- One model, one seed, one dataset: no transfer to other architectures, training recipes or papers.

## 10. Execution rules

- Single execution. The executor writes `execution_state.json` before inference and refuses to run if the output folder exists.
- The executor verifies the checkpoint SHA-256, the protocol SHA-256 (recorded at start), the dataset release and the pool size, and asserts that no Clean_v2 Test path is read.
- Any deviation from this protocol is recorded in the result folder's README.
