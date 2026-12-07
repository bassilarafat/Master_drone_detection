# Manuscript facts (2026-12-07)

Facts requested by the 2026-12-07 manuscript review, derived from saved evidence only.

1. Native image resolution of Clean_v2, from the frozen split_assignment.csv (width/height columns;
   no image is opened).
2. Per-reviewer boundary-wide same-scene rates, from the existing two-reviewer audit register
   (same stratum weights and simultaneous Bonferroni bound as tools/audit_weighted_bounds.py).
   Only aggregates are written; the private pair-level register is read, not copied.
3. Rounding check: paired differences printed in the manuscript are computed from unrounded means.

No model is run, no review is collected, and no frozen file is modified.
Writes 06_results/manuscript_facts_20261207/{facts.json, README.md}.

## Native image resolution (Clean_v2, all 9,451 images)

| Size (w x h) | Images |
|---|---|
| 1920x1080 | 7,397 |
| 1280x720 | 1,782 |
| 197 other sizes | 272 |

Long side: 240-5616 px; share with long side >= 1280 px: 97.6%; <= 960 px: 1.9%.

## Per-reviewer boundary-wide same-scene rate (unit-weighted)

| Reviewer | Point | Simultaneous 95% UB | `same_scene` among 245 boundary pairs |
|---|---|---|---|
| Reviewer_A | 5.595% | 20.2% | 33 |
| Reviewer_B | 0.018% | 11.3% | 3 |

## Rounding

Test Tiny recall, E0@1280 - E1-P2@960: 2.4841 pp (difference of rounded means: 2.49).
Validation Tiny recall, same contrast: 2.8438 pp.
