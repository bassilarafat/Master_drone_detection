# Submission checklist for `main.tex`

Status on 2026-12-07. The automated consistency audit passes (191/191, `AUDIT_REPORT.md`).

## Must be completed by the author before submission

| # | Item | Where in `main.tex` |
|---|---|---|
| 1 | Corresponding e-mail address and any further author fields (department, co-authors, ORCID) | `\thanks{...}` in the author block |
| 2 | Public repository URL for split lists, code and audit files | Data and Code Availability |
| 3 | Compile the manuscript. No LaTeX distribution is installed on this machine, so it has not been compiled yet. Use Overleaf or TeX Live with `IEEEtran.cls`, run `pdflatex → bibtex → pdflatex ×2`, and fix any overfull boxes | whole file |
| 4 | ~~Verify the Clopper–Pearson reference~~ Done 2026-12-07 on Crossref (canonical DOI 10.1093/biomet/26.4.404); Anti-UAV DOI added | `references.bib` |
| 5 | Confirm both reviewers agree to be acknowledged (anonymously or by name) | Acknowledgment |
| 6 | Funding statement, or "no funding" | Acknowledgment |
| 7 | Target journal: add its template, page limits and any required sections (e.g., author biographies and photos for IEEE journals, conflict-of-interest statement) | — |

## Decisions applied (from the author, 2026-12-06)

- Test: one hash-verified campaign, 3 arms × 3 seeds. All original Test metrics preserved.
- 2026-12-07 (author approved, superseding the 2026-12-06 decision): a pre-registered, analysis-only overlap sensitivity analysis removes the 2 / 15 linked Test scene groups (4 / 140 images); reported in VI-B and disclosed as a third analysis-only Test access.
- 2026-12-07: weighted audit rates are reported with simultaneous 95% upper bounds (11.3% / 20.2%); FP16 latency is no longer used for a speed conclusion; no controlled leakage-effect experiment (stated as a limitation with its reason).
- Historical 2×2 matrix: provenance diagnostic only (Section VI-E).
- Title as approved.
- Author: Basel Mamdouh Morsi Arafat, Mansoura University. The honorific "Eng." is omitted because IEEE author lines do not use titles. Add it back if the target venue allows it.
- Terminology: "scene-grouped split with measured residual overlap". "Scene-disjoint" and "leakage-free" appear only in negated form.
- Human audit: 0.02% primary and 5.6% conservative estimates, 30 unresolved pairs, and 0.3% / 10.6% Test-group impact reported as sample-based.

## Recommended (not required)

- ~~Pipeline figure~~ Done: `fig_pipeline.tex` (TikZ, Fig. 1). Check its layout after the first compile.
- Example image pairs from the audit (one confirmed, one unresolved, one positive control). This is allowed only if the image licence permits reproduction; the images' licence terms are not stated.
- Related work now cites 21 sources (SAHI, TPH-YOLOv5, VisDrone, Anti-UAV, CIFAR near-duplicates, ImageNetV2 added 2026-12-07). Verify the Anti-UAV DOI on IEEE Xplore if you want to add it.
