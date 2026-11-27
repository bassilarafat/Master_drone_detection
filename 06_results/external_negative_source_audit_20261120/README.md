# External negative-source inventory

This audit reads local RGPT Train labels and eligible Train video payloads. Validation/Test directory names reserve filename families; their video payloads are not decoded. The first-two-token family heuristic is an engineering reservation policy and does not establish recording identities.

- `source_audit.json`: 160 Train clips, 149,528 label entries, 7,336 absence flags; chosen reservation leaves eight clips and 2,398 candidates.
- `annotation_absent_candidates.csv`: frozen candidate IDs, before detector inference.
- `train_sequence_inventory.csv`, `source_family_options.csv/json`: all Train sequences and 27 filename families, including excluded candidates.
- `screen_sample.csv`, `source_screen.png`: 18-frame first/middle/last sample; nighttime, limited diversity.
- `sample_similarity.json`, `sample_geometry/`: partial sample checks, superseded in coverage by the separate full-pool audit.
- `upstream_provenance_review.json`: public project reference; local release binding and use-license identity are unverified.

Absence flags are unverified labels. They do not establish UAV-free negatives. See the [design review](../../docs/NEGATIVE_MINING_DESIGN_REVIEW.md) for source limitations and [full-pool evidence](../external_discovery_pool_audit_20261121/README.md).

Tools: `inspect_external_negative_sources.py --output <new-results-directory>`, `screen_negative_source_similarity.py --audit <audit-directory>`, and `check_external_sample_geometry.py --audit <audit-directory>` in `tools/`. Preserve published outputs and use a fresh audit directory for reproduction.
