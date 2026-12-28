# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repository is

A research workspace for small-UAV detection on DUT Anti-UAV (Ultralytics YOLOv8s / YOLO26s, P2-head variant). The current goal is a paper: *Leakage-Aware Re-Benchmarking of Small-UAV Detection, with a Controlled P2-Head*. Most of the work is protocol-locked evaluation and evidence handling, not model development. Paper drafts are in `paper/`, and frozen tables are in `06_results/paper_tables_20261204/`.

## Environment and commands

Windows, Python 3.11, local `.venv`. Ultralytics is pinned to 8.4.157 (`requirements.txt`). Do not upgrade it, because custom-layer registration and saved runs depend on this version.

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install --no-deps -e .         # or set $env:PYTHONPATH = "$PWD/src"
python -m drone_detection environment

# Tests (stdlib unittest; temp fixtures + synthetic CPU inputs, no dataset training)
python -m unittest discover -s tests -v
python -m unittest tests.test_paper_metrics -v                       # one module
python -m unittest tests.test_paper_metrics.SomeTestCase.test_name   # one test

# General CLI (relative paths resolve from repo root, not CWD)
python -m drone_detection train --config configs/experiments/<x>.yaml --dry-run
python -m drone_detection paper <gate3|dry-run|train|evaluate|...> ...
python -m drone_detection dataset-verify ...
```

`tools/*.py` and `scripts/*.py` are standalone analysis and orchestration entry points, for example `tools/build_paper_tables.py`, `tools/run_test_scene_bootstrap.py` and `tools/model_complexity.py`. Each one reads saved evidence and writes a dated folder under `06_results/`. Read a tool's module docstring before you run it.

## Architecture

- `src/drone_detection/` is the only reusable package. `cli.py` dispatches subcommands and imports models lazily, so help and dry runs stay light. `paper` routes to `paper_cli.py`. The modules fall into these families:
  - `paper_*`: the E0–E3 controlled-study protocol, including sealing, weights provenance, the unified evaluator (`paper_metrics`) and negatives.
  - `yolo26_*`: the YOLO26 controlled v2/v3 runs, crash-safe resume and validation.
  - `scene_*`, `sequence_audit`, `dataset_snapshot`, `data_audit`: the scene-leakage audit and the construction and verification of the frozen Clean_v1/Clean_v2 releases.
  - `clean_v2_test`, `test_scene_bootstrap`: the one-shot locked Test evaluation and the scene-level bootstrap.
- `src/drone_detection/models/loader.py`: always build or load models through `drone_detection.models.load_model()`. It registers the custom GAM layer and its historical import alias in-process. Never edit Ultralytics sources.
- `paths.py`: repo-root resolution. Set `DRONE_DETECTION_ROOT` to override it.
- `configs/experiments/*.yaml` holds general experiments. `configs/paper/` holds the paper protocol JSONs, the arm YAMLs (`E0*.yaml`, `E1*`, ...) and `*_LOCK.json` files. `configs/datasets/*.release.json` holds the frozen dataset identities (SHA-256).
- `03_code/` contains legacy compatibility entry points. The numbered dirs (`01_`–`09_`) stay in place because notebooks and saved run args reference their paths.
- `02_datasets/`, `05_models/`, `*.pt` and `runs/` are gitignored local assets. Datasets and weights are never downloaded automatically, and the loader rejects missing files.

See `docs/architecture.md` (module boundaries, GAM caveats) and `docs/paper_protocol.md` (E0–E3 design, dataset identity).

## Research-integrity rules (enforced in code and docs)

- **Clean_v2 Test is locked.** The one-shot Test evaluation (2026-11-28) and one pre-specified analysis-only re-access (the scene bootstrap) have already been done. Never use Test for training, model selection or new ad-hoc evaluation. `paper evaluate` only accepts `--split train|val`.
- **Frozen releases are immutable.** `02_datasets/DUT_Anti_UAV_Clean_v2` is hash-verified, and training refuses in-place label caches. Clean_v1 is blocked for new training because it failed the scene-independence gate. Use Clean_v2's own `data.yaml` explicitly.
- **Do not edit sealed protocols or locks** (`configs/paper/*LOCK*.json`, sealed `protocol*.json`). `paper_seal.py` refuses to re-seal after runs start. Changes require a new, versioned, dated protocol file.
- **Results are append-only.** New analyses go into a new dated folder (`06_results/<name>_YYYYMMDD/`) with a manifest or hashes. Do not overwrite existing evidence.
- **Claim wording** must match `docs/SCIENTIFIC_CLAIMS_STATUS.md` (allowed vs forbidden wording). Examples: say "scene-group-disjoint under the declared audit", never "sequence/video-disjoint". Do not call the P2 gains significant, because the E1−E0 Test intervals include 0.
- The legacy GAM config (`configs/models/legacy/`) bypasses its attention output. Mamba and HEPAN are incomplete drafts. See `configs/models/README.md`.

## Conventions

- Commit messages use the style `research: <what was added>`.
- Registries (`EXPERIMENT_REGISTRY.md`, `NOTEBOOK_REGISTRY.md`, `MASTER_PROJECT_SUMMARY.md`) and their `.docx` twins are dated snapshots, not live sources of truth.
