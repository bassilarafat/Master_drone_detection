# Master Drone Detection

A New Computer Vision and Deep Learning Approach for Real-Time Drone Detection.

Research code for training and evaluating drone detectors, with an emphasis on
small UAVs and real-time performance. Shared implementation lives in the
`drone_detection` package; model definitions and experiment settings live in
`configs/`.

## Where to find things

| Looking for | Go to |
|---|---|
| Current manuscript | [paper/latex/main.tex](paper/latex/main.tex); the Word edition in [paper/word/](paper/word/) is based on it, with changes listed in its [revision notes](paper/word/REVISION_NOTES.md) |
| Source of each number in the paper | [Evidence map](paper/latex/EVIDENCE_MAP.md) |
| Frozen paper tables | [06_results/paper_tables_20261204/](06_results/paper_tables_20261204/) |
| What each results folder is | [Results index](06_results/README.md) |
| Protocols and claim wording | [Documentation index](docs/README.md) |
| Analysis scripts | [Tools index](tools/README.md) |

Drafts in `08_thesis/` date from November 2026 and are not the current manuscript.

## Layout

```text
src/drone_detection/     Reusable training, evaluation, metrics and custom models
configs/experiments/     Reproducible experiment inputs
configs/models/         Model topology, historical definitions and labelled drafts
configs/paper/          Paper protocols, arm configurations and locks
configs/datasets/       Frozen dataset identities
paper/                  Current manuscript (LaTeX and Word) and its evidence audit
tools/                  Analysis and orchestration scripts for the paper
scripts/                Older launchers, preflights and report builders
tests/                  Workflow regression and CPU model checks
docs/                   Protocols, claim status and guides
03_code/                Compatible entry points for existing commands
notebooks/              Exploration and historical analyses
01_literature/          Research planning and literature notes
02_datasets/            Local datasets and their data.yaml files
04_experiments/         Training runs, checkpoints and existing experiment evidence
05_models/              Local pretrained weights
06_results/             Evaluation CSVs and analysis outputs
07_figures/             Thesis figures
08_thesis/              Earlier manuscript drafts and supervisor updates
09_papers/              Third-party reference papers
```

## Setup

Use Python 3.11 or later and activate the project environment. Install a PyTorch
build appropriate for your machine before installing research dependencies.

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
python -m drone_detection environment
```

If the existing environment already has all research dependencies, use
`python -m pip install --no-deps -e .`. Editable installation also makes package
imports available to notebooks using that environment. Without installation,
set `$env:PYTHONPATH = "$PWD/src"` from the project root for the commands below.

Datasets and weights are local assets and are not downloaded by these workflows.
After relocating the dataset, update `path:` inside its existing `data.yaml`.
Ultralytics is pinned to the version used for this model integration (8.4.157).

## Run experiments

Inspect resolved paths and settings before starting training:

```powershell
python -m drone_detection train --config configs/experiments/exp002_high_resolution.yaml --dry-run
python -m drone_detection train --config configs/experiments/yolo26s_p2.yaml --dry-run
```

Start a run explicitly and export predictions from a chosen checkpoint:

```powershell
python -m drone_detection train --config configs/experiments/exp002_high_resolution.yaml
python -m drone_detection evaluate --model 04_experiments/EXP002_YOLOv8s_high_resolution/YOLOv8s_960/weights/best.pt --output-dir 06_results/EXP002_new_run
```

Use the actual checkpoint path printed by training: repeated run names get an
incremented directory. Relative CLI and YAML paths resolve from the repository
root. `drone-detection` is an equivalent installed command.

The evaluation command exports prediction boxes and their best IoU. Object-level
matching, false-negative analysis and mAP are separate evaluation protocols.
The original commands remain available:

```powershell
python 03_code/environment_check.py
python 03_code/train_exp002_high_resolution.py --help
python 03_code/evaluate_exp002.py --help
```

## Custom models

```python
from drone_detection.models import load_model

model = load_model("configs/models/yolo26s_p2.yaml")
```

Use the shared loader for custom models and historical GAM checkpoints. It
registers project-owned layers in memory without editing installed library files.

The original GAM configuration bypasses the attention output. It is preserved
under `configs/models/legacy/`; the corrected definition has a separate
`YOLO26s_GAM_connected` experiment and has not been trained. Mamba and HEPAN are
incomplete drafts. See [model definitions](configs/models/README.md) before
selecting a model.

## Baseline vs P2 heatmaps

Compare trained checkpoints on the same image with a shared color scale:

```powershell
python -m drone_detection heatmap --source 02_datasets/DUT_Anti_UAV/images/val/00180.jpg --device cpu
```

This exports PNG/PDF comparisons, matched object close-ups, and per-scale UAV
score maps under `06_results/heatmaps/`. See [heatmap usage and interpretation](docs/heatmaps.md).

The [four-image reference report](06_results/heatmaps/baseline_vs_p2/README.md)
includes comparisons for tiny, small, medium and large UAVs, with PNG/PDF figures.

## Checks and documentation

For the dated, immutable `DUT_Anti_UAV_Clean_v1` dataset release, its duplicate
and annotation exclusion policy, and verification commands, see
[clean dataset release](docs/dataset_clean_v1.md). New experiments must explicitly
select the release's own `data.yaml`; existing configurations retain their
historical dataset. The project training command verifies frozen releases and
prevents in-place label caches. This cleanup does not establish scene/video
independence between the existing splits.

[Gate 2 source recovery and scene audit](docs/scene_sequence_audit.md) records
the original Tracking sequences, unresolved Detection provenance and reviewed
scene overlap across Train/Validation/Test without modifying the frozen release.

`Clean_v1` is blocked for new project training because that scene-independence
gate failed. The immutable `DUT_Anti_UAV_Clean_v2` release uses whole confirmed
scene groups and conservative allocation blocks. See the
[v2 methodology and final counts](docs/dataset_clean_v2.md) and
[verified release identity](configs/datasets/DUT_Anti_UAV_Clean_v2.release.json).
It passes the declared scene audit; native sequence identities remain unknown.
No detector training was performed when creating this release.

For Gate 3 readiness, the controlled E0--E3 plan and the unified evaluator, see
[paper protocol](docs/paper_protocol.md). The `paper` commands provide dry-runs,
explicitly opted-in future training, Train-only negative preparation and
Train/Val evaluation and keep Test locked. A separate, dated one-shot final
evaluation for the nine fixed Clean_v2 checkpoints is specified in the
[DUT Clean_v2 Test protocol](docs/DUT_CLEAN_V2_TEST_PROTOCOL_20261128.md); it
was executed once and audited. Test remains locked for training and model
selection.

The controlled YOLO26 runs (E0 and E1-P2 at 960 px, and E0 at 1280 px, with
seeds 17, 42 and 123) are complete; see the [results index](06_results/README.md).
E2/E3 were not run. The design is in the [YOLO26 protocol](docs/paper_protocol_yolo26.md),
and the [November milestone](docs/YOL026_PAPER_MILESTONE_20261111.md) is a dated snapshot.

For visual review of every YOLO26 false positive and a single correction without
training, see [YOLO26 FP review](docs/yolo26_fp_review.md).

Normalize dataset labels safely, using each image's dimensions and preserving
the YOLO `class x_center y_center width height` format:

```powershell
python -m drone_detection dataset-normalize `
  --dataset 02_datasets/DUT_Anti_UAV `
  --output-dir 06_results/dataset_normalization
python -m drone_detection dataset-normalize `
  --dataset 02_datasets/DUT_Anti_UAV `
  --output-dir 06_results/dataset_normalization `
  --write
```

The first command is read-only. The `--write` command backs up changed labels
before replacing them and records all changes in `changes.csv`.

For one YOLOv8s-P2 hard-negative experiment using the existing EXP003 checkpoint,
see [targeted fine-tuning protocol](docs/targeted_finetuning.md). The workflow
includes training-only mining, a 16-pixel GT safety margin, split/source audits,
small data dry runs and fixed-protocol evaluation. Training is blocked until
the data audit passes; historical baseline outputs remain intact.

```powershell
python -m unittest discover -s tests -v
```

Tests use temporary fixtures and synthetic CPU inputs. They do not train on the
dataset. Existing data, notebooks, checkpoints and research results are retained.

[Architecture and migration notes](docs/architecture.md) explain module boundaries,
path handling, experiment configuration and historical compatibility. Existing
[experiment](EXPERIMENT_REGISTRY.md) and [notebook](NOTEBOOK_REGISTRY.md) registries
remain dated research snapshots.
