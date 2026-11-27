# E0 resolution-control extension

This prospective extension asks whether raising the E0 baseline input from 960 to 1280 can account for the Tiny-recall difference observed with E1-P2 at 960. The original six E0/E1 runs and their source locks remain unchanged.

## Selected controls

[Version 2](../configs/paper/E0_1280_RESOLUTION_CONTROL_V2.json) inherits the sealed v3 E0 architecture, public-backbone-only initialization, dataset release, AMP, physical batch 4, nominal batch 16, accumulation 4, MuSGD, schedule, augmentations, workers and fixed epoch-100 `last.pt` selection. Training and unified-evaluation input size change to 1280. Seeds 17, 42 and 123 remain prespecified; completion of one seed cannot establish the three-seed result. Test inference is prohibited.

The two earlier drafts are preserved. The lower-case `e0_1280_protocol_20261121.json` specifies batch 1 and AMP disabled, whereas `E0_1280_RESOLUTION_CONTROL_V1.json` specifies batch 4 and AMP enabled. Version 2 explicitly follows the actual sealed v3 settings to retain the intended resolution-only contrast. Neither earlier draft has been executed as a full study.

## Corrected interpretation of the old preflight

The old synthetic script assigns `model.args.amp=True`, but never enters an autocast context, uses a GradScaler, executes an optimizer update, or constructs EMA state. Its batch-4 allocated-memory margin of 50,215,424 bytes is a float32-backward diagnostic. It does not measure actual AMP training with optimizer state. The original script and report are retained without alteration.

## Actual optimizer-state preflight

The new preflight uses 128 deterministically chosen Train images: the 32 highest annotation counts, tied by path, then the first 96 remaining Train paths. Four Validation paths check the training lifecycle. Selection uses metadata and paths, without detector scores. Copies live in a new diagnostic output directory. The full 100-epoch schedule is retained while execution stops after epoch 1 and again after resumed epoch 2.

The test observes CUDA autocast inside training forwards and float16 convolution outputs, checks actual MuSGD updates and nonempty optimizer state, saves/reloads the checkpoint, and verifies epoch-2 state restoration. Both fresh and resumed stages must leave at least 512 MiB of allocated and reserved GPU-memory headroom. This is a declared engineering margin, not a guarantee against every possible runtime allocation. The full dataset snapshot is checked before and after; no Test image is decoded for inference.

The first attempt stopped before optimizer updates because the process sandbox denied Windows multiprocessing pipes. That failure is retained in [attempt 1](../06_results/e0_1280_optimizer_preflight_20261121/preflight.json). The same test is repeated with process permission in a separate [attempt-2 plan](../06_results/e0_1280_optimizer_preflight_20261121_attempt2/plan.json).

Attempt 2 **passed**. Fresh/resumed peak allocated memory was **4.607991 / 4.682499 GiB**. Maximum reserved memory was **5.646484 GiB**, leaving a minimum **2.313049 GiB** reserved headroom. CUDA autocast and float16 convolution were observed in all 32 training forwards in each stage. The actual optimizer-update counter increased from **1 to 9** across resume, with **366** optimizer-state entries. The first stage made eight scaler-mediated update attempts; seven were skipped by the scaler. Actual updates and update attempts are different quantities. The saved scaler, scheduler and EMA-update count matched the restored event. [Completed report](../06_results/e0_1280_optimizer_preflight_20261121_attempt2/preflight.json) · [State witness](../06_results/e0_1280_optimizer_preflight_20261121_attempt2/state_restore_witness.json).

The new [executable lock](../configs/paper/E0_1280_RESOLUTION_CONTROL_V2_LOCK.json) was written at **09:19:37 UTC on 21 November 2026**, before the full run started. The isolated seed-17 process launched at **09:20:00 UTC / 11:20 Cairo**. Runtime checks confirmed **6,299 Train and 1,827 Validation** images, AMP, MuSGD and accumulation 4; first full-population training batches were observed. Seeds 42 and 123 are planned and have not started. No official resolution endpoint is available yet. [Launch record](../04_experiments/controlled_yolo26_resolution_v1/logs/E0_1280_seed17.launch.json) · [Epoch-level state](../04_experiments/controlled_yolo26_resolution_v1/E0_Y26_1280/seed_17/state.json) · [Live training log](../04_experiments/controlled_yolo26_resolution_v1/logs/E0_1280_seed17.stdout.log). The state file updates at epoch boundaries; the log supplies batch-level progress during the first epoch.

The lifecycle runner isolates outputs in `04_experiments/controlled_yolo26_resolution_v1/E0_Y26_1280`. A new executable lock must bind the exact config, implementation and successful preflight before any full run. Resume accepts the same seed/configuration identity and committed training state only. It never resumes an original v3 run or selects `best.pt` for the official endpoint.

## Interpretation and reporting

Preflight subset metrics are execution diagnostics and must not enter efficacy tables. The primary contrast is E0@1280 minus E0@960, paired by seed; the secondary contrast compares E0@1280 with E1-P2@960. Report every prespecified seed, paired means and sample SD, actual optimizer updates and resume histories. Latency/FPS remain unmeasured until a separate fixed timing protocol is executed. Negative-data E2/E3 experiments remain blocked by the verified matched-bundle dependency.

## Commands

Use the repository `.venv/Scripts/python.exe`, which has the pinned Ultralytics 8.4.157 environment. The global Python installation has a different Ultralytics version and must not run this controlled extension.

```powershell
.venv/Scripts/python.exe tools/run_e0_resolution_control.py --mode seal
.venv/Scripts/python.exe tools/run_e0_resolution_control.py --mode check --seed 17
.venv/Scripts/python.exe tools/run_e0_resolution_control.py --mode start --seed 17
.venv/Scripts/python.exe tools/run_e0_resolution_control.py --mode pause --seed 17
.venv/Scripts/python.exe tools/run_e0_resolution_control.py --mode resume --seed 17
```

The runner refuses sealing without the actual-AMP memory/resume gates. Start and resume are separate explicit modes. Existing run directories, prospective configs and locks are never overwritten.

## Unattended operational queue

On 21 November the researcher explicitly authorized sequential completion while away. The immutable scientific configuration retains its original `automatic_followup:false`; this new permission is recorded in a separate [operational plan](../04_experiments/controlled_yolo26_resolution_v1/queue_20261121_overnight/plan.json). The plan binds the supervisor, postprocessor, tests, runner and original scientific lock. It does not alter hyperparameters, checkpoint selection or the prespecified seed population.

The supervisor adopts active seed17 without launching a duplicate. It waits for the worker lock to be released, then requires epoch100, a completed official Validation export, matching raw/checkpoint hashes and final dataset verification before launching42; the same gate precedes123. There is one exclusive queue lock and one worker at a time. A single bounded checkpoint resume is allowed for an orphaned training process with a matching committed checkpoint. Known errors, NaN/OOM/integrity failures, unresolved epoch100 evaluation and user pauses stop the queue. A `STOP_AFTER_CURRENT` file in the resolution study root prevents starting the next worker.

The Windows idle-sleep prevention request remains active for the supervisor lifetime and is released at exit; screen-off is allowed. The computer must stay powered and awake; closing a lid configured to sleep or manually shutting down still interrupts execution. No power-plan setting is changed.

After all three fixed endpoints pass, the supervisor runs CPU scoring replay and writes `verified_results/per_seed.csv`, `paired_differences.csv`, `paired_statistics.csv`, `verification.json` and `results.md` inside the queue directory. All three seeds are retained regardless of outcome, with sample SD ddof1 and actual optimizer/resume counts. No latency/FPS or E2/E3 result is generated by the queue. The main board is a timestamped snapshot; [live queue state](../04_experiments/controlled_yolo26_resolution_v1/queue_20261121_overnight/state.json) and per-run artifacts show later progress.
