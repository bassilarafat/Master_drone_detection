# Exploratory candidate yield, version 1

The prospectively frozen [version-1 plan](../../configs/paper/external_negative_yield_check_v1.json) uses the existing E1 seed-17 epoch-100 `last.pt`, confidence 0.50, input 960 and NMS IoU 0.70. The 2,398 predeclared external Train frames produced one detection and one 256-by-256 crop proposal. This is below 512, before verification.

The blue edge feature remains UNCERTAIN after assistant inspection. Independent UAV-free adjudication is pending. No negative-only false-positive rate, verified-negative count or E2/E3 efficacy is established.

`predictions.jsonl` covers every source frame, including empty predictions. `candidate_catalog.csv` preserves the initial proposal metadata; `review.csv` separately records editable review. `progress.json` records plan/checkpoint/source hashes and timestamps. Version 2 is a separate amendment at confidence 0.25, with prior exposure declared; it does not replace this outcome.

Reproduce with `python tools/check_external_negative_yield.py --plan configs/paper/external_negative_yield_check_v1.json --output 06_results/<new-directory>`. [Design review](../../docs/NEGATIVE_MINING_DESIGN_REVIEW.md).
