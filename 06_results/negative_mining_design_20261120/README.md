# Negative-discovery preparation snapshot

The researcher selected full allocation-block separation. Internal Train OOF is rejected: all 6,299 images occupy one block, leaving zero model-training images when that block is held out. Buffered role manifests remain diagnostic proposals and must not be used for discovery training under this decision.

[Design review](../../docs/NEGATIVE_MINING_DESIGN_REVIEW.md) records the complete investigation, limitations and dependencies. [Researcher decision](../../configs/paper/negative_mining_design_decision_20261121.json) is authoritative for separation policy.

The external source contains 2,398 predeclared Train absence-flag frames from one nighttime filename family. Its finite allocation screen found zero crossing policy links among 10,431 candidate pairs. Native recording independence is unproven. Yield versions 1/2 returned 1/4 unverified crop proposals at confidence 0.50/0.25. All inspected identities remain uncertain. The 512/512 verified matched bundle is unavailable and E2/E3 have not been trained.

Key evidence:

- `design_audit.json`: input hashes, internal feasibility and graph construction.
- `fold_comparison.csv`, role manifests and path lists: rejected diagnostic internal designs.
- `source_eligibility.csv`: geometric crop-space eligibility, without UAV-free verification.
- [External inventory](../external_negative_source_audit_20261120/README.md).
- [Full pool audit](../external_discovery_pool_audit_20261121/README.md).
- [Yield version 1](../external_negative_yield_check_20261121/README.md) and [version 2](../external_negative_yield_check_v2_20261121/README.md).
- `delivery_verification_20261121.json`: saved-evidence validation, without model inference.
- `delivery_manifest_20261121.json`: hashes of derived evidence, tools, configs and living-document snapshots at delivery. Review decisions and dashboards remain editable; later edits invalidate their snapshot hashes and need a new manifest version. The earlier three-seed manifest remains unchanged.

Reproduce the internal feasibility analysis with `python tools/analyze_negative_mining_folds.py --output 06_results/<new-directory>`. Verify saved evidence with `python tools/validate_negative_preparation.py --output 06_results/<new-verification-file>.json`. Run from the repository root. Use fresh output paths and retain previous versions.
