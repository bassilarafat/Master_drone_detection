# YOLO26 FP review and one correction — 2026-10-11

**Keep the original inference boxes. The tested global shrink made results worse.**
No fine-tuning was performed; checkpoint, original images, annotations and all
EXP003 results remain unchanged.

The checkpoint is `04_experiments/YOLO26s_baseline-5/weights/best.pt`, the trained
YOLO26s baseline associated with the existing historical FP analysis. A fresh
Validation evaluation was used because the old Test CSV lacks confidence values.
The P2 checkpoint was not evaluated in this run.

## Evaluation and complete FP export

2600 Validation images, 2621 GT objects. Protocol: imgsz 960, confidence .25,
matching IoU .50, predict IoU .70, max_det 300, rectangular inference, batch 1.
Runtime: Ultralytics 8.4.157 and Torch 2.11.0+cu128 on device 0 (RTX 5050 Laptop).
Checkpoint and all image/label SHA-256 hashes are recorded.

`false_positives.csv` contains **all 97 FP predictions**, original image paths,
prediction IDs, pixel x1/y1/x2/y2, confidence, best IoU, geometric type and visual
review decisions, plus paths to individual crops and full-image context views.
`predictions.jsonl` includes every returned prediction and all GT objects, so
before/after matching does not omit lost true positives. Crops and full-image
views are under `review/`; all nine crop sheets and nine context sheets are in
this directory. Red boxes mark predictions; green boxes mark GT.

Initial geometric FP types: 60 zero-overlap Background, 34 Localization,
3 Duplicate. These are not counts of birds or other semantic distractors.

## Visual classification of every FP

All 97 crops **and** their full-image contexts were reviewed by Codex. This is
assistant visual inspection, not independently verified human annotation.

| Visual type | Count |
| --- | ---: |
| Box extent/offset mismatch against the labeled target/region | 32 |
| Architectural, window or roof feature | 14 |
| Duplicate | 3 |
| Road vehicle | 3 |
| Suspended non-UAV payload | 1 |
| One box covering multiple adjacent GT regions | 1 |
| Confirmed visual annotation-alignment inconsistency needing adjudication | 1 |
| Uncertain; cannot safely establish object identity/cause | 42 |

The **most frequent category among the 55 visually confirmed cases** is box
extent/offset mismatch (32). This is not a claim that all 97 FPs are dominated
by that cause: 42 unresolved cases could alter the ranking. No confirmed bird
count was established. Small flying blobs and ambiguous foliage were kept
uncertain rather than assigned to birds or treated as training negatives.

Of those 32 alignment cases, 24 have a predicted area larger than the GT area;
8 have a smaller area. Median predicted/GT area ratio is 2.0202. Matching failure
does not establish whether the prediction or the annotation is wrong. Example
`00386_0` shows an overly large detection relative to GT. Example `02449_0` shows
a visible multirotor away from GT in apparently empty sky; it is flagged for
annotation adjudication, not counted as a verified model background confusion.
Each decision has a rationale in the CSV and is summarized in
`visual_review_summary.json`.

## One simple correction, selected before testing

`correction_plan.json` records the decision: shrink **every** predicted box by
10% in width and height around its center. Keep confidence .25 and matching IoU
.50. The choice was motivated by the many oversized confirmed alignment cases.
There was no GT-dependent per-box adjustment, threshold sweep, architecture
change, weight update or second correction trial.

| Metric | Original | Global scale .90 | Change |
| --- | ---: | ---: | ---: |
| TP | 2470 | 2461 | -9 |
| Total FP | 97 | 106 | +9 |
| FN | 151 | 160 | +9 |
| Background FP | 60 | 60 | 0 |
| Localization FP | 34 | 42 | +8 |
| Duplicate FP | 3 | 4 | +1 |
| Precision | 96.2213% | 95.8707% | -0.3506 percentage points |
| Recall | 94.2388% | 93.8955% | -0.3434 percentage points |
| F1 | 95.2197% | 94.8728% | -0.3470 percentage points |
| Tiny FN | 76 | 77 | +1 |

The shrink recovered **8 GT objects but newly missed 17**. Eight of the
32 confirmed alignment FPs were no longer FPs, but regression elsewhere more
than offset that gain. Background distractors were not suppressed; a centered
shrink does not resolve offset errors, and it worsens already tight boxes.
This result rejects a uniform shrink as a useful correction on this split.
Keep the original postprocessing; analyze box/annotation inconsistencies before
considering fine-tuning. Do not launch random follow-up trials based on this result.

Detailed results: `correction.json`, `corrected_false_positives.csv`, and GT IDs
in `correction_object_transitions.json`. `checks.json` verifies that original
checkpoint and all evaluated image/label bytes are unchanged.

## Limits and reproducibility

The prior audit established shared scenes across Train and Validation and left
Test independence unresolved. These are diagnostic Validation results, not
independent generalization estimates. The zero-height GT in `val/00991.txt` was
retained as an unmatchable FN; seven other out-of-image boxes were flagged and
retained. No annotation was repaired during evaluation. AP was not measured by
this correction test; no mAP improvement is claimed.

The embedded model YAML says end2end=true, but the loaded checkpoint's model
and Detect head both report end2end=false in the current runtime. This observed
metadata discrepancy was not overridden; `protocol.json` records actual mode.

```powershell
$env:PYTHONPATH = "$PWD/src"
.venv/Scripts/python.exe -m drone_detection fp-review extract
# Review all FP rows and fill semantic_type, confirmed, reviewer, notes.
.venv/Scripts/python.exe -m drone_detection fp-review correct --box-scale 0.90
```

Completed outputs are protected against reruns. Use a new output root when
reproducing extraction, and re-review the new FP ledger. The workflow supports
other explicitly chosen single corrections but does not run them automatically.
See `docs/yolo26_fp_review.md`. The repository suite passed 34 checks; the added
shrink/GT-transition regression case also passed, for 35 distinct passing checks.
