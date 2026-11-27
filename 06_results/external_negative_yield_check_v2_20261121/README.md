# Exploratory candidate yield, version 2

The [version-2 plan](../../configs/paper/external_negative_yield_check_v2.json) was frozen after observing version 1 and before version-2 predictions. Only confidence changes from 0.50 to the existing official operating threshold 0.25. The source cohort, existing model checkpoint and crop rules are unchanged.

All 2,398 frames were processed. Four detections generated four 256-by-256 crop proposals. All four remain UNCERTAIN after assistant inspection of crops and full context. Frames 659/660 are adjacent observations of the same blue feature; the others show a red point and a bright streak. They cannot be counted as four independent verified negative events. The source is insufficient for the 512-hard-crop requirement at both tested thresholds.

`predictions.jsonl` covers every source frame. `candidate_catalog.csv` retains initial immutable proposal metadata. `review.csv` records assistant-only inspection; independent UAV-free review remains pending. `context_review_sheet.png` shows the full contexts with proposed crop bounds. `progress.json` binds source audit, plan, model and execution times. No training was performed and no operational false-positive rate is claimed.

Reproduce with `python tools/check_external_negative_yield.py --plan configs/paper/external_negative_yield_check_v2.json --output 06_results/<new-directory>`. [Design review and next dependencies](../../docs/NEGATIVE_MINING_DESIGN_REVIEW.md).
