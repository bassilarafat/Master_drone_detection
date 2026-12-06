# Clean_v2 blinded two-reviewer scene audit

## Published here

- `custodian/`: sampling script and seed, selected pairs, blind-to-source mapping, skip log,
  package checks, reviewer application and analysis scripts. The review is closed, so the
  mapping is no longer blinding anyone. Files named `_PRIVATE` were private during the review.
- `analysis/final/`: aggregate report, summary, per-stratum results and weighted-rate bounds.

## Held until both reviewers consent

Individual decision files, per-reviewer and joint tables, the case register and the approved
protocol with its amendments. Until they are released, these scripts cannot be re-run from a
fresh clone: `custodian/final_analysis.py`, `paper/latex/audit_manuscript.py` and
`src/drone_detection/test_overlap_sensitivity.py`.

## Not redistributed

Review packages and adjudication packages, because they contain DUT-Anti-UAV images.
Obtain the images from the dataset's official source; `custodian/selected_pairs_PRIVATE.csv`
lists each file with its SHA-256.
