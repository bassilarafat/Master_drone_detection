# Locked DUT Clean_v2 Test evaluation

- Protocol lock SHA-256: `932c44c3ba1cb591d6dad0ff423561d52a1db94ee8f663ed2139a6ad53f803b2`
- Dataset release: `DUT_Anti_UAV_Clean_v2@ad46c518a7953ca3bafeeaa6d475cebe8fb196706cc078aa70b10d7e67a1a1d5`
- Test population: 1325 images, 1377 annotated UAVs.
- Checkpoints: all nine frozen epoch-100 `last.pt` files; no seed was selected using Test.
- Evaluator and settings are fixed in `test_manifest.json`; raw per-image predictions and hashes are retained.
- Each arm reports mean and sample SD across three training seeds. Repeated seeds share the same Test images; this SD describes seed variability, not image-population uncertainty or statistical significance.
- Test is a held-out Clean_v2 evaluation for these controlled runs, not an external benchmark and not a claim of independence from every historical project evaluation.
- No Test images are identified as independently verified negative-only examples; FP/image is descriptive for this labeled population, not an operational false-alarm rate.
- Semantic false-positive labels were not assigned by this evaluator.

| Arm | Precision % | Recall % | mAP50 % | mAP50–95 % | Tiny recall % | Small recall % | Medium recall % | Large recall % | FP | FN |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E0_960 | 84.79 ± 2.50 | 76.81 ± 0.89 | 81.04 ± 0.73 | 52.70 ± 0.45 | 66.90 ± 0.87 | 83.27 ± 0.66 | 85.42 ± 1.38 | 85.42 ± 3.25 | 190.7 ± 39.3 | 319.3 ± 12.2 |
| E1_P2_960 | 83.79 ± 2.93 | 77.63 ± 0.91 | 80.30 ± 1.41 | 52.15 ± 0.75 | 69.38 ± 1.91 | 83.76 ± 1.53 | 82.99 ± 2.87 | 83.85 ± 3.25 | 208.0 ± 45.7 | 308.0 ± 12.5 |
| E0_1280 | 87.39 ± 4.38 | 79.45 ± 1.83 | 84.39 ± 2.42 | 55.83 ± 1.72 | 71.87 ± 2.26 | 85.78 ± 1.67 | 83.16 ± 3.39 | 82.81 ± 4.69 | 159.3 ± 60.0 | 283.0 ± 25.2 |

The table reports mean ± sample SD across the three fixed seeds, not confidence intervals. Use `test_per_seed.csv` for every individual run and `test_no_detection_images.csv` for images without any prediction at the declared confidence floor.
