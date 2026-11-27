# EXP004 preparation and data audit — 2026-10-09

**Fine-tuning was not started. The data audit fails.** Original images, labels,
EXP003 checkpoint and historical result files were not changed.

Historical baseline retained with file hashes in `historical_baseline/`:
TP 2440, FP 176, FN 181, Tiny FN 82; Background FP 124. These are the saved
full-validation results, not metrics inferred from the dry-run samples.

## Completed work

- Train-only mining: 5199 images, 39 candidate crops at confidence >=.50,
  zero overlap with every annotated UAV expanded by a 16-pixel safety margin.
  The full train object ledger is `mining_train/objects.csv`. Train TP/FP/FN
  5109/286/135 are diagnostic training counts; do not compare them to validation.
- Visual sample: random seed 0, 12 of 39 candidates, 4 provisionally accepted,
  8 uncertain and held out. Other candidates remain unreviewed. Decisions and
  reasons are in `mining_train/visual_review.json`; reviewer was Codex image
  inspection, not human ground truth. Enlarged grid: `mining_train/review_sample_enlarged.png`.
  The four accepted crops need human confirmation before use in thesis training.
- Inference smoke checks: 64 Train images and 32 Validation images, exported
  under `dry_run_train/` and `dry_run_val/`. These are not full evaluations.
- Real Ultralytics data dry run: 8 original images plus 4 candidate negatives,
  successful collation and inference at 960, zero optimizer steps. Original
  checkpoint hash remained unchanged. `dry_run_data/report.json` records the check.
- Full training input preparation: 5199 original Train images plus 4 reviewed
  crops. No Validation or Test image is in the training list. Data and settings
  are local under `prepared_data/`; no training was invoked.
- Runtime: NVIDIA GeForce RTX 5050 Laptop GPU, Torch 2.11.0+cu128,
  Ultralytics 8.4.157. See `runtime.json`.

## Blocking evidence

Audit covered all 9999 current images and current companion labels. Dataset
fingerprint stayed unchanged during the audit and matches the data dry run.

| Check | Finding |
| --- | ---: |
| Exact cross-split matches, file and decoded RGB hashes | 0 |
| Within-split byte-identical image pairs | 543 |
| Annotation review findings | 33 (Train 16 / Val 8 / Test 9) |
| Train–Val similarity candidates | 43520 |
| Train–Test similarity candidates | 26063 |
| Val–Test similarity candidates | 13117 |
| Complete verified source-video mapping | Missing |

Similarity screening uses 63-bit pHash distance <=8 followed by grayscale
SSIM >=.95 at 256x256. Counts are **candidate pairs, not verified leakage counts**.
Simple sky backgrounds can produce high similarity without identifying a shared
video. This screen also cannot rule out leakage under camera motion.

Visual inspection of six pairs with textured backgrounds shows nearly identical
building scenes across Train and Validation. Example: `train/01858.jpg` and
`val/00930.jpg`, resized-image SSIM 0.9975646992. See
`audit/train_val_visual_sample.png` and its JSON. This is evidence of shared
scene content; a definitive video ID still needs source provenance.

The annotation findings include zero height in `val/00991.txt`; the remaining
32 have boxes extending outside the image. These need a documented handling
policy (partly visible objects may be intentional), not automatic deletion.
Historical summaries include the zero-height GT; silently removing it changes
the denominator and invalidates a direct before/after comparison.

## Next step before the one experiment

Recover verified source-video identities and document disjoint scene/video
groups. Adjudicate annotation handling in a separately versioned dataset. Keep
historical baseline results intact and rerun the original checkpoint on the same
frozen Validation as the future fine-tuned model. Existing Test cannot currently
be claimed independent. A new split does not undo possible exposure during the
original checkpoint's training; distinguish an exploratory historical-model
fine-tune from a strict independent evaluation, and use genuinely unseen Test
videos for the latter.

Confirm the candidate reviews and predefine numeric Recall/mAP50–95 degradation
tolerances. Then rerun audit and dry runs under a new output root. The workflow
blocks training if audit/provenance checks fail or data change. It runs one
documented fine-tune and exports comparison deltas; it does not launch repeated
trials if the objectives fail. See `docs/targeted_finetuning.md` for commands.
