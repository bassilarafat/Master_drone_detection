# CUSTODIAN ONLY — never send this folder to reviewers

| File | Content |
|---|---|
| `Clean_v2_Scene_Review_v1_PRIVATE_mapping.csv` | Blind pair ID (P000001…) → source pair ID (S0001…) → original image paths. **Unblinds the review.** |
| `selected_pairs_PRIVATE.csv` | Source pair ID → stratum, original image IDs, splits, Clean_v2 paths, SHA-256, sampling unit, inclusion probabilities. |
| `pairs.csv` | Input given to `prepare_package.py` (pair_id, image_a, image_b). |
| `selection_log.json` | Seed, plan, stratum sizes, counts, input-file SHA-256s, `pairs.csv` SHA-256. |
| `skip_log.csv` | Every sampling unit skipped because all its pairs reused an already-selected image (164). |
| `select_sample.py` | Deterministic selection script (seed 20261204). Re-running reproduces `pairs.csv` byte-for-byte. |
| `verify_package.py`, `package_verification.json` | Integrity + blinding checks (PASS). |
| `zip_manifest.json` | ZIP size and SHA-256, and per-file check after extraction. |
| `reviewer_app_source/` | Exact copies of the Clean_v2 Reviewer files used. |

## After both reviewers return their files

1. Save the returned CSV and JSON files unchanged in `../returns/Reviewer_A/` and `../returns/Reviewer_B/`.
2. Run agreement (repo root):
   `.venv/Scripts/python.exe 06_results/clean_v2_human_scene_review_20261204/custodian/reviewer_app_source/compare_reviews.py 06_results/clean_v2_human_scene_review_20261204/package/Clean_v2_Scene_Review_v1/manifest.csv <A.csv> <B.csv> --out 06_results/clean_v2_human_scene_review_20261204/analysis/agreement`
3. Only then join the decisions to `selected_pairs_PRIVATE.csv` through the private mapping, and compute the per-stratum results in `../SAMPLING_PROTOCOL_APPROVED.md` §5.
4. Resolve disagreements by a separate discussion, and record each as a new decision. Never overwrite the raw files.
