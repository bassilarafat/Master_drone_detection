# Independent blinded adjudication package, version 2

## Reviewers

Give `reviewer_A/` and `reviewer_B/` to different reviewers. Each directory
contains its own independent blank CSV templates and a complete copy of the
same anonymous images. Reviewers must not see each other's labels before both
annotation files are returned.

Each package has:

- `candidate_annotations.csv`: 60 preserved candidate cases.
- `marked_object_annotations.csv`: 16 supplementary marked-object review cases
  (four per size band).
- `images/original/`: byte-for-byte copies of original full-resolution
  Validation images, renamed `CASE-NNN.jpg`.
- `images/overlay/`: full-resolution box overlays with the ground-truth and
  candidate-box legend.

See `reviewer_instructions.md` for definitions and decision rules.

## Custodian materials

`custodian/` is not reviewer-facing. It contains the case key, source sampling
distribution, validation report, and a JSON summary of the sampling design.
Keep it separate from reviewer folders until both reviewers finish.
It also contains a blank `disagreement_adjudication_template.csv` with separate
adjudication and rationale fields.

The original 60 cases and original V1 assets are preserved unchanged in
`archive_v1/`. V2 retains those same images/scenes, anonymizes their case IDs,
and adds a separately documented 16-case FN supplement. The supplemental
cases do not alter the original 60-case sampling decisions.

## Sampling limitations

The original 60 are a purposive, scene-stratified candidate sample selected
from two source pools, with one candidate per unique scene and source-specific
geometric prioritization. The additional 16 are a deterministic, size-balanced
supplement of Validation false negatives. Neither selection is a probability
sample. The 60 or 76 reviewed cases must not be used to estimate full-dataset
error prevalence.

The planned five supplementary cases per size band was infeasible while
excluding the original 60 scenes: only four distinct Tiny-FN scenes were
available. The supplement was therefore set to four cases in each band,
documented in `validation_report.md`, rather than reusing a scene or making
the size bands unbalanced. Full-resolution originals retain native image
dimensions; model input resolution and experiment metadata are not provided.

Only the existing frozen Validation prediction exports and files under
`02_datasets/DUT_Anti_UAV_Clean_v2/images/val/` were used. The locked Test
directory was not read, no model was trained, and Clean_v2 was not modified.

## Summarization

After both reviewers return their separate CSVs, run:

```powershell
& ".\.venv\Scripts\python.exe" "tools\summarize_independent_adjudication.py" `
  --package "06_results\independent_adjudication_v2_20261124"
```

The script reports reviewer-specific counts/percentages, paired raw agreement,
Cohen's kappa, a confusion matrix, disagreement rows for separate adjudication,
and the official Validation FN distribution by size for each source seed.
It does not assign or infer any human case label.
