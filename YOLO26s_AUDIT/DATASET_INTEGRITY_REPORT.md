# YOLO26s Dataset Integrity Report

## Scope and method

The audit read the current `02_datasets/DUT_Anti_UAV` directory without changing images or labels. It independently counted JPG files and paired YOLO labels, decoded every image with Pillow verification, checked normalized box validity, computed SHA-256 hashes, and computed 64-bit DCT perceptual hashes. Perceptual matches are similarity candidates, not proof of duplicate frames.

## Current counts

| Split | Images | Label files | Paired GT objects | Empty labels | Missing labels | Orphan labels | Corrupt images | Invalid boxes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Train | 5,199 | 5,200 | 5,244 | 1 | 0 | 1 | 0 | 0 |
| Validation | 2,600 | 2,600 | 2,621 | 0 | 0 | 0 | 0 | 1 |
| Test | 2,200 | 2,200 | 2,245 | 0 | 0 | 0 | 0 | 0 |

The train orphan is `00579_backup_old.txt`; it is not paired to an image. The single empty train label is an annotation-defined negative. The one invalid validation box is degenerate; it is retained in the current dataset and is not in the test split.

## Exact duplicates

| Split | Unique SHA-256 contents | Duplicate pairs |
|---|---:|---:|
| Train | 5,196 | 3 |
| Validation | 2,599 | 1 |
| Test | 1,661 | 539 |

There are **zero cross-split SHA-256 matches** in the current disk state. The test split nevertheless contains 539 exact duplicate pairs (1,078 files belonging to duplicate pairs), so test observations are not independent at the image-file level.

## Perceptual duplicate and leakage findings

The audit generated `dataset_phash_near_matches.csv` using 32x32 grayscale DCT hashes. At Hamming distance <=8 it found 10,775 cross-split candidate pairs; the count is high because the flat exports contain visually repetitive scenes and the hash is intentionally a candidate generator. These candidates require image-level adjudication and are not counted as confirmed duplicates.

More important, the repository contains a separate scene/sequence audit in `06_results/Gate2_scene_sequence_audit_v1_20261109/`. It documents reviewed shared scenes across train/validation and train/test boundaries, with different SHA-256 values, and concludes that scene independence fails. The source-to-sequence crosswalk is unresolved, so the exact leakage fraction cannot be estimated from the available files.

## Reproducibility limitations

The dataset source release, immutable archive checksum, and per-run dataset snapshot are not available. Current files therefore establish the present counts, not necessarily the exact dataset state used during every historical run.
