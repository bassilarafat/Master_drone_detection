# Package validation report

- Status: **PASS**
- Preserved original sample: 60 cases / 60 unique scenes.
- Supplementary size-stratified FN review: 16 cases.
- All originals are byte-identical copies from the Validation images directory.
- Reviewer A and B have distinct, structurally matching, blank annotation CSVs; expected case IDs and field names were checked.
- Reviewer-facing sheets contain anonymous case IDs, no confidence-score field/values, source filenames, scene IDs, or actual run identifiers.
- Full-resolution originals and full-resolution overlays are included for every case.
- Reviewer template fields/case IDs were checked; both annotation templates are independent, structurally identical, and blank.
- `custodian/disagreement_adjudication_template.csv` has separate adjudication label and rationale fields.
- Overlay legend identifies ground-truth, candidate boxes, and the marked item without model identity.
- Test directory accessed: **No**.
- Clean_v2 modified: **No**.
- Automatic case classification: **No**.

## Original-60 sampling distribution

| Source pool | Geometric subtype | Count | Percent of original 60 |
| --- | --- | ---: | ---: |
| seed123 | Background | 7 | 11.7% |
| seed123 | Localization | 17 | 28.3% |
| seed42 | Background | 17 | 28.3% |
| seed42 | Localization | 19 | 31.7% |

The 60 original cases remain unchanged in membership. Their scene-stratified, purposive sampling design is not a probability sample and cannot estimate dataset-wide error prevalence. The additional 16 cases are a separate size-stratified FN supplement and also cannot estimate prevalence.

The FN supplement was reduced from the planned five to four cases per size band because only four distinct Tiny-FN scenes were available outside the preserved 60. The same quota was used for every band to keep the supplement balanced without reusing scenes.

## Supplementary marked-object sample by size and source pool

| GT area band | Seed 42 pool | Seed 123 pool | Total |
| --- | ---: | ---: | ---: |
| Tiny | 2 | 2 | 4 |
| Small | 2 | 2 | 4 |
| Medium | 2 | 2 | 4 |
| Large | 2 | 2 | 4 |

The original image files retain native pixel dimensions because full-resolution images are required. No model input-resolution or experiment metadata is included in reviewer materials.

