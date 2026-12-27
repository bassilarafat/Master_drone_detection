# Thermal-supervised execution of the reduced Part B runs (2026-12-27)

**Status:** execution note. It is not a protocol change. The sealed runner, recipe, seeds, data,
locks and analysis are unchanged. This note documents how the three runs E0_960 @ L40
(seeds 17, 42, 123) are scheduled to protect the laptop.

| Item | Path |
|---|---|
| Orchestrator | `tools/run_followup_thermal_queue.py` |
| Policy | `src/drone_detection/thermal_guard.py` |
| Tests | `tests/test_followup_thermal_queue.py` (simulated clock, temperatures and runner, plus a real Job Object test) |

## Hardware and sensors (probed 2026-12-27)

**Machine:** ASUS V16 (V3607VH) with an NVIDIA GeForce RTX 5050 Laptop GPU, driver 610.71.

**Manufacturer limits reported by the driver:**
- target and max operating temperature: 87 °C;
- slowdown: about 89 °C (T.Limit −2);
- shutdown: about 92 °C (T.Limit −5).

The policy thresholds (80 °C pause, 85 °C stop) are stricter. As an extra manufacturer-relative
guard, the GPU also pauses when it comes within 7 °C of the max operating temperature and stops
within 2 °C. On this GPU these margins correspond to 80 °C and 85 °C as well.

**Prior thermal slowdown:** the driver counter showed about 50 min of accumulated software
thermal slowdown since it loaded. Thermal and power throttle flags are logged at every sample.

**CPU package temperature:** no reliable sensor is available without administrator rights. The
ACPI thermal zone is access-denied (and is not a package sensor), and no LibreHardwareMonitor or
OpenHardwareMonitor provider is running. Nothing is downloaded or installed automatically.
- The CPU is logged as `unavailable`, and the CPU rules are inactive.
- If the author starts LibreHardwareMonitor before the queue, its "CPU Package" sensor is used
  automatically: pause at ≥ 90 °C sustained, stop at ≥ 95 °C, resume below 75 °C.

## Policy

| Rule | Value |
|---|---|
| Sampling | every 10 s |
| Training block | 2 h of training, then pause at the next epoch boundary |
| Scheduled rest | ≥ 15 min |
| Rest between completed seeds | ≥ 30 min |
| Pause, sustained 60 s | GPU ≥ 80 °C (or ≤ 7 °C below max operating), CPU ≥ 90 °C |
| Pause, immediate | hardware thermal slowdown active |
| Immediate stop | GPU ≥ 85 °C (or ≤ 2 °C below max operating), CPU ≥ 95 °C |
| Thermal rest | ≥ 15 min |
| Resume or start | GPU < 65 °C (and CPU < 75 °C when measured) for 3 min without interruption, after the minimum rest |
| Rest extension | automatic, up to 2 h; then the queue halts |
| Sensor loss | no GPU reading for 30 s: stop the workload and halt |
| GPU release check | after each pause or stop, utilization ≤ 10 % and memory within 300 MiB of the pre-run baseline, within 120 s; otherwise halt |
| Loop limits | > 6 thermal pauses or > 2 emergency stops per seed, or > 3 emergency stops in total: halt |
| Ineffective pause | a pause not effective within 20 min is enforced by a stop |

**Non-overlap:**
- Only one rest exists at a time.
- Reasons that coincide (for example the 2-h block and a thermal trigger) are merged, and the
  longest minimum applies.
- The training clock restarts after every rest.
- A seed that ends during a pending scheduled rest takes only the 30-min seed rest.

**Supervision:** the runner runs inside a Windows Job Object with kill-on-close. If the queue
process ends for any reason (crash, closed terminal, Ctrl+C), Windows terminates the runner and
its data-loader workers, so training never runs unmonitored. An emergency stop terminates the
same job.

**Prohibited actions:** the policy never changes clocks, voltages, power limits, fans, BIOS or
thermal protections, and it never shuts the system down.

## Training integrity and reproducibility

**Scheduled and thermal pauses** use the sealed runner's own pause and resume:
- The pause takes effect at an epoch boundary.
- The run then resumes from its own checkpoint, which holds the model, EMA, optimizer, scheduler,
  AMP scaler, optimizer-step counter and training history. `yolo26_recovery.latest()` validates
  the checkpoint and falls back past a corrupt one.
- Hyperparameters and the number of epochs and optimizer steps are unchanged.

**Emergency stops** terminate mid-epoch. The partial epoch is discarded and repeated from the
last epoch checkpoint, so no optimizer step is counted twice and none is skipped.

**Not bitwise identical.** The checkpoint records its own semantics: "Native epoch-boundary
continuation; not bitwise equivalence". After a resume, data order and augmentation randomness
differ from an uninterrupted run with the same seed, so a resumed run is not bit-identical to an
uninterrupted one. Its training recipe is the same.

**Expected interruptions:**
- Leaky (L40) runs: about 3 scheduled pauses each, plus any thermal pauses.
- Clean (L0) runs: resumed 1, 1 and 0 times (seeds 17, 42, 123).
- Part A of this study ran with 4 scheduled rests (rest cycle approved 2026-12-20).

The effect of resumes is expected to fall within ordinary seed-to-seed variation, but it is not
measured. Each L40 run's pause, resume and emergency-stop counts are reported from the thermal
logs next to the reduced Part B results.

**Test:** the locked Clean_v2 Test is never read. The orchestrator only reads sensors and the
runner's state files.

## Runtime

The estimate comes from simulating the policy with the logged 279–322 s epochs:
- about 27–31 h of wall time for the three runs;
- of which 23–27 h is training and 3–4 h is rest;
- plus a few minutes of start-up per resume.

Rests last longer if the GPU cools more slowly than simulated.

## Logs and reports

| Output | Path |
|---|---|
| Per sample | `04_experiments/followup_20261215_logs/thermal/<cell>__<session>.csv` |
| Per seed and session | `<cell>__<session>_summary.json` |
| Events | `04_experiments/followup_20261215_logs/queue_events.jsonl` |

The per-sample CSV records GPU temperature, T.Limit, utilization, power, memory, thermal/power
throttle flags, CPU temperature and source, and the phase.

The per-seed summary gives max and mean GPU (and CPU) temperature during training, the throttle
sample counts, cooling events by reason, and training, cooling and wall time.
