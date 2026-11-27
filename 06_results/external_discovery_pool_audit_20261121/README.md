# Full external candidate-pool allocation screen

`pool_audit.json` reports completion over 2,398 external Train frames and 9,451 released reference images. The joint 11,849-image retrieval index produced 10,431 cross-boundary candidates. All candidates passed through the declared geometric pipeline; zero policy-risk/confirmed links and zero external low-texture frames were found.

This is a finite protocol-qualified allocation result. Native recording independence is unproven. Of the geometric decisions, 9,623 had too few mutual matches and 808 insufficient reference texture. No pair supplied enough support for a RANSAC fit. Do not describe these as 10,431 fitted homographies.

Evidence:

- `frame_index.csv`, `frames/`: exact source identities and lossless decoded candidate frames.
- `cls.npy`, `patch.npy`, `features/`, `geometry_feature_index.csv`: descriptors and keypoint features.
- `cross_candidates.csv`, `cross_geometry.csv`, `crossing_links.csv`: declared candidate population, all decisions and empty crossing set.
- `joint_allocation_witness.csv`, `allocation_separation_witness.json`: retained reference blocks and the screened external component.
- `exact_overlap_check.json`: zero decoded-pixel overlaps. Reference pixel hashes are reused only for matching image-byte identities.
- `frame_provenance_check.json`: declared IDs, absence flags and 18-frame decode parity.
- `cpu_gpu_parity.json`: 128 sampled decision comparisons, zero mismatches.

Reproduce into a fresh directory with `python tools/audit_external_discovery_pool.py --source-audit 06_results/external_negative_source_audit_20261120 --output 06_results/<new-directory>`. This audit performs feature extraction and geometry, without detector training or efficacy evaluation. [Full review](../../docs/NEGATIVE_MINING_DESIGN_REVIEW.md).
