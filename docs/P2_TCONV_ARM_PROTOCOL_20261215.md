# Arm E4-P2T: stride-4 branch from upsampled features only — protocol

| Item | Value |
|---|---|
| Status | **SUPERSEDED (never sealed)** by [`FOLLOWUP_P2T_LEAKAGE_INJECTION_PROTOCOL_20261215.md`](FOLLOWUP_P2T_LEAKAGE_INJECTION_PROTOCOL_20261215.md). Kept for the record only. |
| Date written | 2026-12-15 |
| Model definition | [`configs/paper/yolo26s-p2tconv-paper.yaml`](../configs/paper/yolo26s-p2tconv-paper.yaml) (draft) |
| Relation to sealed work | New, separate extension. The sealed v3 protocol, its locks, the nine existing runs, Clean_v2 and every Test result stay unchanged. |

## 1. Question

The P2 arm (E1-P2@960) differs from E0@960 in two ways at once:

1. it adds a stride-4 detection grid, and
2. it concatenates stride-4 **backbone** features (layer 2) into that branch, which is the only path by which stride-4 image detail reaches the head.

E4-P2T keeps (1) and removes (2). The stride-4 branch is built only from stride-8 neck features, upsampled by a learned 2× transposed convolution and refined by a C3k2 block. The question is:

> At 960 px and at approximately the operation count of E1-P2@960, does a stride-4 detection grid fed only by upsampled deeper features change Validation Tiny-object recall and mAP50 relative to E1-P2@960 and E0@960?

This is a **mechanism ablation of the P2 head**. Upsampling features cannot add image information that the stride-8 features do not already contain. The arm is not expected to "recover" detail lost at the input, and the protocol makes no claim that it does.

**What this arm does not address.** It does not answer the objection that E1-P2@960 and E0@1280 are not compute-matched. The comparison that does answer it is E0@1024 (FE-2 in [`OPTIONAL_FUTURE_EXPERIMENTS.md`](OPTIONAL_FUTURE_EXPERIMENTS.md)), measured below at 54.1 GFLOPs against 55.4 for E1-P2@960. See §9.

## 2. Architecture

The model is identical to [`yolo26s-p2-paper.yaml`](../configs/paper/yolo26s-p2-paper.yaml) except for two lines in the stride-4 branch, plus the resulting shift of Detect indices:

| | E1-P2 (official P2) | E4-P2T |
|---|---|---|
| Upsampling stride 8 → 4 | `nn.Upsample(2, nearest)` | `ConvTranspose(128, k=2, s=2)` (64 channels at scale s) |
| Stride-4 backbone skip | `Concat` with layer 2 | **removed** |
| Refinement | `C3k2(128)` | `C3k2(128)`, unchanged |
| Detect inputs | layers 19, 22, 25, 28 | layers 18, 21, 24, 27 |
| Detection strides | 4, 8, 16, 32 | 4, 8, 16, 32 |

Backbone modules 0–10 are identical to E0 (240 tensors, identical shapes, checked on 2026-12-15), so the backbone-only COCO transfer applies unchanged.

## 3. Complexity (measured 2026-12-15, CPU, untrained models, fused, Ultralytics `get_flops`)

| Arm | Input | Params (M) | GFLOPs | × E0@960 | × E1-P2@960 |
|---|---:|---:|---:|---:|---:|
| E0@960 | 960 | 9.47 | 47.4 | 1.00 | 0.86 |
| E1-P2@960 | 960 | 9.41 | 55.4 | 1.17 | 1.00 |
| **E4-P2T@960** | 960 | 9.43 | **54.9** | 1.16 | **0.99** |
| E0@1024 (FE-2, recommended companion) | 1024 | 9.47 | 54.1 | 1.14 | 0.98 |
| E0@1280 | 1280 | 9.47 | 86.0 | 1.81 | 1.55 |

The values for the three existing arms match the frozen [`model_complexity_20261204`](../06_results/model_complexity_20261204/complexity.md) table.

Candidates measured and rejected while tuning:

| Candidate | GFLOPs | Reason rejected |
|---|---:|---|
| Nearest upsample + extra 3×3 conv + C3k2 | 62.5 | 1.13× P2, not iso-compute |
| Transposed conv + extra 3×3 conv + C3k2 | 59.2 | 1.07× P2 |
| Nearest upsample + C3k2 (no learned upsampling) | 54.5 | Iso-compute, but drops the learned-upsampling element of the request. Kept as an alternative (§10) |
| Whole neck upsampled 2× after the backbone (strides 4/8/16) | 180.5 | 3.3× P2 |

Latency is not part of this protocol. If it is wanted, use the cost-measurement procedure of the manuscript on the same GPU, measured separately and reported as relative only.

## 4. Training recipe (inherited, unchanged)

Inherit every setting from [`E0_1280_RESOLUTION_CONTROL_V2.json`](../configs/paper/E0_1280_RESOLUTION_CONTROL_V2.json), which records the actual sealed v3 settings, except:

- input size 960 (training and evaluation), and
- the model definition above.

That means: dataset release `DUT_Anti_UAV_Clean_v2@ad46c518…`, used through its own `data.yaml`; public `yolo26s.pt` transferring modules 0–10 only, with neck and heads initialized from the run seed; AMP on; physical batch 4, nominal batch 16 (accumulation 4); MuSGD, lr0 0.01, lrf 0.01, cosine; momentum 0.937; weight decay 5e-4; warm-up 0; 100 epochs; patience 0; HSV (0.015, 0.7, 0.4), translate 0.1, scale 0.5, horizontal flip 0.5; mosaic, mixup, copy-paste and erasing off; loss weights 7.5/0.5/1.5; seeds **17, 42, 123**; fixed epoch-100 `last.pt`, with no best-epoch selection. Ultralytics stays pinned at 8.4.157, and the model is built through `drone_detection.models.load_model()`.

Note: [`E1_Y26_P2_v2.yaml`](../configs/paper/E1_Y26_P2_v2.yaml) lists `batch: 1` and `amp: false`. These are not the settings the sealed runs used. Do not copy them.

**Hardware.** If the runs use the new HPC rather than the study laptop, the GPU, driver, CUDA and PyTorch versions differ from the reference arms. Record all of them. Any accuracy difference then mixes architecture with hardware and numerics. See §8.

## 5. Evaluation

- **Validation only.** Clean_v2 Test is locked and **must not be used** in any form for this arm (no inference, no metrics, no plots). `paper evaluate` accepts only `--split train|val`.
- Use the unified evaluator (`paper_metrics`) with the manuscript's settings: prediction floor 0.001, operating confidence 0.25, NMS IoU 0.70, 300 detections, greedy one-to-one matching at IoU ≥ 0.50, and 101-point AP.
- **Primary contrasts** (paired within seed, mean ± SD over three seeds):
  1. E4-P2T − E1-P2@960: Tiny recall and mAP50.
  2. E4-P2T − E0@960: Tiny recall and mAP50.
- **Secondary:** mAP50-95, precision, recall, Small/Medium/Large recall, FP and FN counts.
- **Intervals:** paired scene-group bootstrap over the 321 Validation scene groups, 2,000 draws, with seed means averaged inside each draw, using the same procedure as the manuscript's Validation intervals. Seed: to be fixed when sealing.
- **Reporting.** Descriptive 95% percentile intervals, no multiplicity adjustment, and no significance language. Every pre-specified contrast is reported whatever its direction.
- **Reference arms** reuse the existing saved Validation predictions of E0@960 and E1-P2@960 (seeds 17, 42 and 123). Those models are not re-run.

## 6. Interpretation rules (fixed in advance)

- **Validation was already used** to motivate E0@1280 in the first study, and this study showed a Validation gain (P2) that did not hold on Test. Every E4-P2T result is therefore **exploratory**, and none can enter the current manuscript's Test tables or conclusions.
- If E4-P2T ≈ E1-P2 on Tiny recall, the data are consistent with the stride-4 grid, rather than the stride-4 backbone detail, carrying P2's Validation gain. If E4-P2T < E1-P2, they are consistent with the skip mattering. Neither reading is a causal claim from three seeds.
- **Forbidden wording:** "recovers small-object detail", "more efficient than 1280 px", "iso-compute comparison with 1280 px", "significant", and any claim about Clean_v2 Test.
- A confirmatory claim would need an evaluation set defined and sealed independently, before inference. No such set exists yet.

## 7. Preflight (before sealing; none run yet)

1. `python -m drone_detection train --config <new E4 arm config> --dry-run` builds the model through `load_model()`. Confirm 9.43 M parameters, strides 4/8/16/32, and transfer of exactly the module 0–10 tensors.
2. Memory headroom: at 960 px the stride-4 maps (240 × 240) are the same size as E1-P2's, so batch 4 with AMP is expected to fit. Confirm with the existing optimizer-state preflight procedure (`docs/E0_1280_RESOLUTION_CONTROL.md`), requiring at least 512 MiB of headroom.
3. Dataset verification (`dataset-verify`) before and after.

## 8. Deviations and stopping

- A run that crashes may resume from its own checkpoint. Record the number of resumes; bitwise equivalence is not claimed.
- If batch 4 with AMP does not fit, stop. Changing the recipe ends the comparability with the reference arms and requires a new protocol version.
- If the runs use different hardware from the reference arms, that is a declared deviation (§4). It is acceptable for an exploratory result only if stated with every number.

## 9. Recommended companion arm (separate decision)

**E0@1024**: the stock model at 1024 px, 54.1 GFLOPs (0.98× E1-P2@960), with the same recipe, seeds and evaluation rules. This is the arm that answers the compute-matching objection directly: head versus pixels at approximately equal operations. It has the same Validation-only limit.

## 10. Decisions required from the author before sealing

- [ ] Approve E4-P2T as specified (transposed convolution). Alternatively, choose the nearest-upsample variant (54.5 GFLOPs), or run both.
- [ ] Approve or decline E0@1024 as a companion arm.
- [ ] Hardware: the study laptop (same as the reference arms) or the HPC (declared deviation).
- [ ] Confirm that this is a follow-up study, outside the current manuscript.
- [ ] Bootstrap seed.

After approval, add the arm config, commit the protocol and model YAML, and record their SHA-256 in a new `*_LOCK.json`. Train only after that.
