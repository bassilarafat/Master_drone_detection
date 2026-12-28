# Interpretation addendum: stratified historical-overlap diagnostic

Date: 2026-12-10. This file adds to the protocol (`docs/LEAKAGE_STRATIFIED_EVAL_PROTOCOL_20261210.md`) and the run folder (`06_results/leakage_stratified_eval_20261210/`). Neither of those has been edited. This addendum takes precedence where they differ. No training, inference or Test access was done to write it.

## 1. Superseded statement: "bias toward zero"

Protocol §4 and the run README say that unrecognized (`UNCERTAIN_COLOCATE`) links would bias the train-linked minus no-known contrast toward zero. That statement is withdrawn. Misclassifying exposure moves the estimate toward zero only under assumptions that are not established here: the misclassification would have to be non-differential, and it would have to be independent of scene difficulty and object size. The direction of the bias is unknown. In the read-only verification:

- 336 of the 372 no-known-overlap images (90.3%) have at least one `UNCERTAIN_COLOCATE` pair to original Train or Validation.
- 323 of those 336 have such a pair to Train.
- No confirmed pair involves a no-known-overlap image.

## 2. Pre-specification of the three categories

Protocol §4 names the three strata before execution:

| Stratum | Images | Scene groups |
|---|---:|---:|
| `train_linked` | 988 | 210 |
| `unlinked` (no known Train or Validation overlap) | 372 | 357 |
| `val_only_linked` | 38 | 31 |
| Total | 1,398 | 598 |

The strata partition the pool: 988 + 372 + 38 = 1,398 (check 17/17 in `verification.json`). The primary contrast (`train_linked − unlinked`) was also pre-specified. `val_only_linked` is descriptive only. Its standardized-recall interval rests on 5,576 valid draws and its Tiny-recall interval on 8,798, because some bootstrap draws contain no object of a given size class.

**Deviation disclosed.** The protocol hash was recorded in the run manifest at execution start, at 2026-12-10T20:47:36Z. The protocol was not committed to git before the run, so pre-specification is supported by that recorded hash and not by version-control history.

## 3. Interpretation wording

- **Allowed:** "No clear positive performance advantage associated with known training-scene overlap was detected in mAP50 or size-standardized recall."
- **Not allowed:** "no measurable difference" and "leakage had no effect".
- **mAP50-95:** lower on train-linked images, at −7.2948 pp [−10.9879, −3.8850]. The interval excludes zero. The result is consistent with the object-size imbalance (Tiny 41.7% vs 4.8% of objects), but its cause cannot be isolated.
- **Explanations:** COCO initialization and mosaic augmentation are possible explanations only, and neither was tested.
- **Size standardization:** it applies to Recall only. AP is not size-standardized. Standardization does not remove other confounders, such as scene difficulty, resolution mix and recording conditions.

## 4. Unrounded values and rounding

Values are taken from `contrasts.csv` and `per_stratum_metrics.csv`, in percentage points.

| Metric | Train-linked | No known overlap | Delta | 95% interval |
|---|---:|---:|---:|---:|
| mAP50 | 97.7940 | 97.5881 | +0.2060 | [−1.4068, +1.7323] |
| mAP50-95 | 71.5700 | 78.8647 | −7.2948 | [−10.9879, −3.8850] |
| Recall | 97.3027 | 97.8780 | −0.5753 | [−2.2455, +1.2777] |
| Size-standardized recall | 97.5185 | 98.1845 | −0.6661 | [−2.2132, +1.0001] |

The manuscript reports two decimals. Two of the reported deltas differ from the difference of the rounded means:

- **mAP50:** 97.79 − 97.59 = 0.20, but the unrounded delta rounds to +0.21.
- **Size-standardized recall:** 97.52 − 98.18 = −0.66, but the unrounded delta rounds to −0.67.

The Table 8 caption states this rounding difference of 0.01 pp.

## 5. Limitations retained

The diagnostic has these limitations:

- It uses a single checkpoint and seed.
- The strata are not randomized.
- Object sizes are imbalanced across strata.
- mAP50 and recall are near ceiling.
- Scene groups are defined by the protocol, not by native video identity.
- Exposure may be misclassified (§1).
- The population is restricted to original-Test images in Clean_v2 Train/Validation.
- It gives no causal estimate of inflation.
- It supports no inference about architecture ranking.
