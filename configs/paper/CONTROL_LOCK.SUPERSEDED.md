# CONTROL_LOCK.json — superseded (status note, 2026-12-18)

This note annotates [`CONTROL_LOCK.json`](CONTROL_LOCK.json) without changing it. The lock file is kept byte-for-byte as committed (`504fa9da`, 2026-11-12); its SHA-256 on 2026-12-18 is `53886a15a1f87ff7ddbb2348162c75ef5f09992b1de8eeaec756281ecac1e6d5`.

## What it locks

The original YOLOv8s E0–E3 paper protocol (`protocol_id` `DUT_Clean_v2_paper_v1`, created 2026-11-10). On 2026-12-18 every hash in it still matched its file:

| Key | File |
|---|---|
| `protocol_sha256` | `configs/paper/protocol.json` |
| `config_sha256.E0` … `E3` | `configs/paper/E0.yaml` … `E3.yaml` |
| `dataset_release.manifest_sha256` | `02_datasets/DUT_Anti_UAV_Clean_v2/MANIFEST.csv` |
| `dataset_release.freeze_sha256` | `02_datasets/DUT_Anti_UAV_Clean_v2/FREEZE.json` |
| `dataset_release.release_record_sha256` | `configs/datasets/DUT_Anti_UAV_Clean_v2.release.json` |

## Status

- **Superseded for the paper.** The reported controlled results come from the YOLO26 line, sealed by [`YOLO26_V2_EXECUTION_LOCK.json`](YOLO26_V2_EXECUTION_LOCK.json) and [`YOLO26_LAPTOP_V3_LOCK.json`](YOLO26_LAPTOP_V3_LOCK.json) (2026-11-16), with the resolution and follow-up studies under their own locks. [`docs/CONTROLLED_STUDY_DECISION_20261116.md`](../../docs/CONTROLLED_STUDY_DECISION_20261116.md) records that this historical YOLOv8 control lock is not repurposed. No paper table or claim relies on the `paper_v1` runs.
- **Still enforced in code.** [`paper_runner.py`](../../src/drone_detection/paper_runner.py) reads this file and refuses to run an E0–E3 `paper_v1` configuration whose protocol or config hash differs. [`paper_seal.py`](../../src/drone_detection/paper_seal.py) refuses to re-seal while it exists. Do not edit, move or delete it: that would remove the guard and break the recorded identity.
- **`training_started: false` is the state at seal time.** One partial `paper_v1` run exists: `04_experiments/paper_v1/E0/seed_17` (YOLOv8s, 8 epochs in `results.csv`, weights last written 2026-11-12 00:18, `EXECUTION.json` still says `RUNNING`). It was abandoned and is not used in any result. This was already noted in `docs/RESEARCH_PROGRESS_DASHBOARD.md` (“Archive labels”).

## Why this is a separate file

JSON has no comments. Adding a field would change the lock's hash, and project rules forbid editing sealed locks. Any future change to the `paper_v1` protocol needs a new, versioned, dated protocol and lock.
