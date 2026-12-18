# Clean_v2 Test: replay of the saved predictions (numeric reproducibility check)

Generated 2026-12-18T19:22:04.784008+00:00. Status: **MATCH**.

No model was loaded, no inference was run and no Test image or label file was opened. The nine hash-verified `predictions.jsonl` files of the 2026-11-28 one-shot evaluation (ground truth embedded) were re-scored with the pinned evaluator `paper_metrics.evaluate_records` (conf 0.25, matching IoU 0.5). This is a re-scoring of saved outputs, not a new Test access with a model.

- Inputs: 18 files (predictions + summaries), all equal to `execution_state.json` hashes.
- Evaluator SHA-256 `9041288b53f7b7a2d2a54bfd7f6ac15ab9594f1b58833f06b6a721f7d0e08ca9`, equal to the one pinned in `test_manifest.json`.
- summary.json: 531 numeric fields compared across nine runs; max |difference| = 0 (tolerance 1e-09).
- test_per_seed.csv: 0 mismatches (tolerance 1e-6).
- test_validation_report.md table (mean ± sample SD, rounded as printed): 0 mismatches of 30 cells.

Rebuilt table (same columns as the report):

| Arm | Precision % | Recall % | mAP50 % | mAP50–95 % | Tiny % | Small % | Medium % | Large % | FP | FN |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E0_960 | 84.79 ± 2.50 | 76.81 ± 0.89 | 81.04 ± 0.73 | 52.70 ± 0.45 | 66.90 ± 0.87 | 83.27 ± 0.66 | 85.42 ± 1.38 | 85.42 ± 3.25 | 190.7 ± 39.3 | 319.3 ± 12.2 |
| E1_P2_960 | 83.79 ± 2.93 | 77.63 ± 0.91 | 80.30 ± 1.41 | 52.15 ± 0.75 | 69.38 ± 1.91 | 83.76 ± 1.53 | 82.99 ± 2.87 | 83.85 ± 3.25 | 208.0 ± 45.7 | 308.0 ± 12.5 |
| E0_1280 | 87.39 ± 4.38 | 79.45 ± 1.83 | 84.39 ± 2.42 | 55.83 ± 1.72 | 71.87 ± 2.26 | 85.78 ± 1.67 | 83.16 ± 3.39 | 82.81 ± 4.69 | 159.3 ± 60.0 | 283.0 ± 25.2 |

Scope: this shows the reported numbers follow exactly from the saved predictions under the pinned evaluator. It does not re-test inference determinism (that would require running the checkpoints on Test again, which the Test protocol forbids).
