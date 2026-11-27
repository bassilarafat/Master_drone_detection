# E0/E1 pre-training review — 2026-11-10

**Status: checks PASS; training awaits user review of the three requested files.**

- Gate 3 remains PASS; Clean_v2 release and all SHA references are unchanged.
- E0/E1 training, initialization, evaluation and seed controls match exactly; only architecture, experiment identity and output directory differ.
- Physical batch=1, accumulation=16, nominal effective batch=16. BatchNorm still sees one image.
- SGD/Nesterov, lr0=0.01, cosine lrf=0.01, momentum=0.937, decay=0.0005, 100 epochs, no warmup, FP32, input960.
- Shared official COCO-pretrained backbone only (modules0–9); neck/head use seeded initialization. `pretrained:false` disables implicit framework loading; the custom loader performs the declared backbone transfer.
- The P2 architecture also changes neck/head widths; E1–E0 is the whole architecture contrast, not the isolated causal effect of stride4.
- Requested seeds17/42/123 are sealed in revision2; the earlier unstarted seed2026 controls/plans are archived.

| Model | Forward/backward | Peak allocated GiB | Peak reserved GiB | Parameters unchanged |
| --- | --- | ---: | ---: | --- |
| E0 | PASS, 1 batch | 0.914 | 1.027 | True |
| E1 | PASS, 1 batch | 2.222 | 2.379 | True |

GPU: RTX5050 Laptop, approximately8GiB. Models ran sequentially using the same actual augmented positive Train tensor (five targets), seed17, batch1, 960x960, FP32, no TF32. Gradients and loss were finite. No optimizer was instantiated, no optimizer update or checkpoint was made. The successful run contains one forward/backward per architecture.

The first attempt completed E0 backward but failed in diagnostic report serialization; it also misclassified existing frozen embedding payloads in a cache check. The corrected diagnostic was rerun. Original failed records/script and explanation are preserved in `diagnostic_attempt1/`. No data or training recipe changed.

These are PyTorch allocated/reserved peaks for one batch, not total process VRAM or proof of full-run optimizer/EMA memory feasibility. Diagnostic timings are not paper latency. Full snapshot SHA verification passed before/after; no new files/caches appeared inside the frozen dataset.

Regression checks: 50 tests rerun and passed. The prior separately executed real-loader cache-guard fixture also passed (51 in the existing combined report). All four dry-run plans validate revision2: E0/E1 ready only for approved training; E2/E3 blocked by missing verified negatives.

No Validation/Test inference, final Test unlock, mining, runtime training view, paper run directory or optimization occurred. Background-only FPR remains N/A on current Validation/Test; independently sourced and verified Background Validation/Test releases are still required before E2/E3 approval. Geometric zero-IoU FP still require visual adjudication.

After reviewing the attached files and approving training, execute E0 seed17 first; review completion and unified Validation outputs, then execute E1 seed17. Do not launch them together. No E1 improvement is assumed. The comparison CSV is deliberately blank until real training/evaluation and a separate latency benchmark.

Requested review files are copied byte-for-byte into `review_files/`; `review_manifest.json` binds their hashes. The ZIP contains full files, controls, parity/evaluation reports, the GPU report/script, and the blank comparison table.
