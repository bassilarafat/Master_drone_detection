# Optional future experiments

Status on 2026-12-11: **none of these experiments has been started.** The experimental-development stage closed on 2026-12-10. The experiments below are recorded so that a reviewer request or a follow-up study can begin from a defined design. They are not needed for the current manuscript, which reports the missing design cells as limitations (`paper/latex/main.tex`: Introduction, Contribution 2, §7.1, Limitations, Conclusion, future work).

Every experiment here needs a new, versioned and dated protocol file. Do not change the sealed protocols, the locks, or Clean_v2.

## FE-1. P2@1280: the missing factorial cell

| Item | Detail |
|---|---|
| Classification | Optional. Future work. Not trained. Author decision of 2026-12-11 |
| Missing cell | The study is a 2 × 2 design with one empty cell. Present: E0@960, E1-P2@960, E0@1280. Missing: **E1-P2@1280**, the P2 head at 1280 px |
| Scientific purpose | To test whether the P2 head and a larger input interact. The questions are whether P2 adds to, duplicates, or works against the gain from 1280 px. The current design cannot answer this, and the manuscript does not claim an answer (see the forbidden wording in `SCIENTIFIC_CLAIMS_STATUS.md`) |
| Contrasts it would enable | (E1-P2@1280 − E0@1280) − (E1-P2@960 − E0@960): the head × resolution interaction. Also E1-P2@1280 − E0@1280: the P2 effect at 1280 px |
| Design to keep fixed | The sealed v3 recipe, as inherited by `configs/paper/E0_1280_RESOLUTION_CONTROL_V2.json`. That recipe covers YOLO26-s with the official P2 derivative (`configs/paper/yolo26s-p2-paper.yaml`), public backbone-only initialization, Clean_v2 Train/Val, AMP, physical batch 4, nominal batch 16, MuSGD, the same schedule and augmentations, seeds 17, 42 and 123, and fixed epoch-100 `last.pt`. Load the model through `drone_detection.models.load_model()`. Ultralytics stays pinned at 8.4.157 |
| Estimated compute (operations) | About 98 GFLOPs: 55.4 GFLOPs × (1280/960)², which is about 2.1× E0@960 and about 1.15× E0@1280. This is a projection and has not been measured. Measure it with `tools/model_complexity.py` before training |
| Estimated compute (time) | About 10–17 h per seed on the study laptop GPU, so about 30–50 h for three seeds. This is projected from recorded 100-epoch training times in `run/results.csv`: E0@960 6.9–8.6 h, E1-P2@960 6.4–11.6 h, E0@1280 8.0–14.0 h per seed. The P2 / E0 time ratio at 960 px is about 1.23 by means. Resume histories differ, so these times are approximate |
| Memory | The stride-4 maps at 1280 px are 320 × 320. Batch 4 with AMP may not fit. Run the AMP memory-headroom test (`docs/E0_1280_RESOLUTION_CONTROL.md`) before the protocol is sealed. If batch 4 does not fit, the run changes the recipe and is no longer a clean factorial cell. Disclose that |
| Evaluation constraints | Clean_v2 Test is locked and **must not be used**. `paper evaluate` accepts only `--split train\|val`. On Clean_v2, P2@1280 can therefore be compared on **Validation only**. That comparison is exploratory, because this study already shows a Validation gain for P2 that did not transfer to Test. A confirmatory claim needs an independently defined evaluation protocol on data not used for selection, for example a new external or newly held-out set with its own sealed protocol. Report intervals without significance language |
| What it cannot show | Anything about Clean_v2 Test. Anything about other detectors, datasets or hardware |

## FE-2. Compute-matched resolution control (E0 at about 1024 px)

| Item | Detail |
|---|---|
| Classification | Optional. Future work. Not trained |
| Scientific purpose | To compare the P2 head with a larger input at a matched operation count. Today E1-P2@960 uses 1.17× and E0@1280 uses 1.81× the GFLOPs of E0@960, so no claim about effectiveness at equal cost is possible |
| Design | E0 at the input size that matches E1-P2@960's cost. That size is 960 × √1.17 ≈ 1,038 px. The nearest multiple of 32 is **1024 px**, at about 54 GFLOPs (projected, ×1.14). Keep the same recipe, seeds and checkpoint rule as FE-1 |
| Estimated compute | About 8–10 h per seed, so about 25–30 h for three seeds. This is projected between the E0@960 and E0@1280 times and has not been measured |
| Evaluation constraints | Same as FE-1: Validation only on Clean_v2, and an independent evaluation protocol for any confirmatory claim |

## Other recorded directions

These are taken from the manuscript's future-work sentence:

- Run a full factorial design with standard and P2 heads at several input resolutions.
- Add more training seeds beyond three.
- Define an independent evaluation protocol.

External generalization was inventoried separately in a local folder, `06_results/external_generalization_phase0_20261207/`. That folder is not committed and is not part of the manuscript. It found that the Anti-UAV RGB-T Test had prior exposure.
