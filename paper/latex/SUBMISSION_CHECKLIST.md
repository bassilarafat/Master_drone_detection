# Submission checklist for `main.tex`

Status on 2026-12-06. The automated consistency audit passes (144/144, `AUDIT_REPORT.md`).

## Must be completed by the author before submission

| # | Item | Where in `main.tex` |
|---|---|---|
| 1 | Corresponding e-mail address and any further author fields (department, co-authors, ORCID) | `\thanks{...}` in the author block |
| 2 | Public repository URL for split lists, code and audit files | Data and Code Availability |
| 3 | Compile the manuscript. No LaTeX distribution is installed on this machine, so it has not been compiled yet. Use Overleaf or TeX Live with `IEEEtran.cls`, run `pdflatex → bibtex → pdflatex ×2`, and fix any overfull boxes | whole file |
| 4 | Verify the Clopper–Pearson reference (Biometrika 26(4):404–413, 1934). Crossref rate-limited the online check | `references.bib` |
| 5 | Confirm both reviewers agree to be acknowledged (anonymously or by name) | Acknowledgment |
| 6 | Funding statement, or "no funding" | Acknowledgment |
| 7 | Target journal: add its template, page limits and any required sections (e.g., author biographies and photos for IEEE journals, conflict-of-interest statement) | — |

## Decisions applied (from the author, 2026-12-06)

- Test: one hash-verified campaign, 3 arms × 3 seeds. All original Test metrics preserved. No 140-image subset analysis.
- Historical 2×2 matrix: provenance diagnostic only (Section VI-E).
- Title as approved.
- Author: Basel Mamdouh Morsi Arafat, Mansoura University. The honorific "Eng." is omitted because IEEE author lines do not use titles. Add it back if the target venue allows it.
- Terminology: "scene-grouped split with measured residual overlap". "Scene-disjoint" and "leakage-free" appear only in negated form.
- Human audit: 0.02% primary and 5.6% conservative estimates, 30 unresolved pairs, and 0.3% / 10.6% Test-group impact reported as sample-based.

## Recommended (not required)

- ~~Pipeline figure~~ Done: `fig_pipeline.tex` (TikZ, Fig. 1). Check its layout after the first compile.
- Example image pairs from the audit (one confirmed, one unresolved, one positive control). This is allowed only if the image licence permits reproduction; the images' licence terms are not stated.
- Related work currently cites 14 verified sources. Reviewers may expect more (e.g., YOLO lineage, small-object detection surveys, near-duplicate and split-design studies). Add only references you have checked.
