# Gate 3 readiness report

**PASS. Clean_v2 was not modified; no model training or final Test inference.**

| Split | Images/labels | Objects | Empty labels | Tiny | Small | Medium | Large |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| train | 6299 | 6317 | 1 | 3344 | 2082 | 671 | 220 |
| val | 1827 | 1867 | 0 | 715 | 765 | 289 | 98 |
| test | 1325 | 1377 | 0 | 577 | 544 | 192 | 64 |

All pairing, annotation, boundary, scene/allocation, SHA and source-write checks are zero.
All 9,451 images were decoded; all release payload hashes were verified before/after the audit and again after preparation.
JPEG end markers, EXIF orientation and loader-compatible minimum dimensions passed the runtime preflight.
All release files remain read-only. NPY descriptor provenance at the release root is not an image-loader cache.

[Full report](gate3_report.json), [runtime safety](runtime_preflight.json), [distribution](split_distribution.csv).

51 preparation/regression tests passed, including the separately executed real-loader cache test.
E0/E1 dry-runs are READY_FOR_APPROVED_TRAINING. E2/E3 are blocked pending verified matched negatives.
Background-only FPR on Val/Test is undefined; no background benchmark was invented.

[Paper protocol](../../../docs/paper_protocol.md).

The one empty Train frame was also visually inspected by Codex: no recognizable UAV was observed. This is not independent human negative certification and does not approve an E2/E3 crop pool. See existing_empty_label_visual_review.json.
