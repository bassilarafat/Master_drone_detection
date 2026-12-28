# Word manuscript audit

File: `paper/word/MASTER_MANUSCRIPT.docx`. Source: `paper/latex/main.tex` (identical to commit d7a4ebf0).

Checks: 35 · passed: 35 · failed: 0

| Result | Check | Detail |
|---|---|---|
| PASS | A. LaTeX source matches evidence files (audit_manuscript.py) | 228/228 passed |
| PASS | B1. Every numeric token of main.tex occurs at least as often in the Word text | 1014 tokens, 443 distinct |
| PASS | B2. Fig. 1 caption numbers present | none missing |
| PASS | B3. Every number in the TikZ figure is drawn in the Word figure | 33 tokens |
| PASS | B4. Every source paragraph, heading and list item is present verbatim (after documented edits) | 109 units |
| PASS | B5. Every table caption, cell and table note is present | 298 items |
| PASS | B6. Fig. 1 caption present verbatim |  |
| PASS | C1. Eight numbered data tables (Table 1-8) | 8 captions |
| PASS | C2. Eight editable Word tables (plus equation layout tables) | 13 tables in total, 5 hold equations |
| PASS | C3. Five editable OMML equations | 5 found |
| PASS | C4. Equations numbered (1)-(5) in order | ['1', '2', '3', '4', '5'] |
| PASS | C5. Figure caption 'Fig. 1.' present once |  |
| PASS | C6. Figure embedded at publication resolution | 3038x1513 px at 15.92 cm = 485 dpi |
| PASS | C7. 21 numbered references | 21 found |
| PASS | C8. Every reference is cited and every citation resolves | cited 21 distinct |
| PASS | C9. References numbered in order of first citation |  |
| PASS | C10. Every DOI in references.bib appears (Clopper-Pearson as canonical DOI) | 18 DOIs |
| PASS | C11. Anti-UAV DOI 10.1109/TMM.2021.3128047 added |  |
| PASS | C12. Numbered sections 1-9 in order | [1, 2, 3, 4, 5, 6, 7, 8, 9] |
| PASS | C13. Resolution and per-reviewer values match 06_results/manuscript_facts_20261207/facts.json | 9 values |
| PASS | C14. Printed Tiny-recall differences 2.48 (Test) and 2.84 (Validation) equal the unrounded differences | 2.4841 / 2.8438 |
| PASS | D1. Title identical to the approved title | Leakage-Aware Re-Benchmarking of Small-UAV Detection: Scene-Grouped Dataset Reconstruction and Blinded Boundary Audit |
| PASS | D2. 'scene-disjoint' only in negated form | 1 occurrence(s); unnegated: [] |
| PASS | D2. 'leakage-free' only in negated form | 1 occurrence(s); unnegated: [] |
| PASS | D3. Forbidden wording absent: 'sequence-disjoint' |  |
| PASS | D3. Forbidden wording absent: 'video-disjoint' |  |
| PASS | D3. Forbidden wording absent: 'outperform' |  |
| PASS | D3. Forbidden wording absent: 'statistically significant' |  |
| PASS | D3. Forbidden wording absent: 'significantly' |  |
| PASS | D4. 'significance' only in negated form | ['ntrasts). we therefore use no significance languag', 'mber of contrasts. we make no significance claims.'] |
| PASS | D5. 'real-time' absent from body (only in a cited title) | 0 |
| PASS | D6. No leftover LaTeX commands or unresolved references |  |
| PASS | D7. Unconfirmed items marked as placeholders | co-authors, if any, and their order; faculty / department; corresponding e-mail address; ORCID iD; Reviewer A background, e.g., field and experience; relationship to the author and background; confirm; confirm; confirm that the author did not observe or influence the decisions; state any training that took place; confirm whether they knew the study hypothesis or the purpose of the split; repository URL; consent status; confirm that both reviewers agree to be acknowledged, anonymously or by name; further acknowledgments; funding statement, or “This research received no external funding.” |
| PASS | D8. Sampling-assumptions paragraph present in the audit analysis section |  |
| PASS | D9. Every sentence giving the 11.3%/20.2% bounds names its sampling basis or strata (same or next sentence) | 5 sentences; unqualified: [] |
