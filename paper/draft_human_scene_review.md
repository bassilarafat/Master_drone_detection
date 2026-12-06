# Draft manuscript text — independent human scene review of Clean_v2

Source of every number: `06_results/clean_v2_human_scene_review_20261204/analysis/final/` (`REPORT.md`, `final_summary.json`).
Protocol: `06_results/clean_v2_human_scene_review_20261204/SAMPLING_PROTOCOL_APPROVED.md` (including §8 amendments).
Placement: Section III-H (method), Section V (results subsection), Section VII (limitations). Text is ready to move into LaTeX.

---

## III-H. Independent human audit of split boundaries (method)

All scene decisions used to build Clean_v2 were automatic or made by an AI assistant. We therefore audited the final split boundaries with two independent human reviewers who had not seen the pipeline outputs.

**Populations.** The boundary population (Q1) contains the 282,293 retrieved image pairs whose images lie in different Clean_v2 splits. All of them had passed the final boundary gate. A positive-control population (Q2) contains the 158,285 cross-split pairs that the pipeline confirmed as the same scene in the original DUT-Anti-UAV splits: 21,944 by direct geometric verification and 136,341 by transitive paths.

**Sampling.** The sampling unit was a pair of scene groups (Q1) or a scene group (Q2), with one image pair per unit and no image reused outside the census strata. We reviewed every boundary pair that geometry had left undecided (21 pairs) and every boundary pair previously judged by the AI assistant (17 further pairs). We drew 59 random pairs from each of three higher-risk boundary strata: insufficient local texture; no geometric support with DINOv2 cosine ≥ 0.80; and cosine 0.70–0.80. We drew 30 pairs from the low-risk stratum (cosine < 0.70), and 59 and 30 positive-control pairs from the direct and transitive historical strata. With n = 59, zero same-scene pairs gives a one-sided 95 % exact upper bound of 5.0 % on a stratum's rate. With n = 30 the bound is 9.5 %. The sample comprised 334 pairs, 660 unique images and 471 scene groups. The seed was fixed (20261204), and the protocol and analysis plan were frozen before any decision was collected.

**Blinding.** Reviewers received byte-identical image copies renamed `P000001_a.jpg` etc., with no embedded metadata. They did not see filenames, splits, strata, similarity scores, geometry results or AI decisions. Pair order and A/B side were randomized, and the reviewer tool re-shuffled them per reviewer. Both reviewers received the same package and worked independently.

**Labels and outcomes.** Each pair was labelled `same scene`, `related scene` (shared location or context, but not the same shot), `different scene` or `uncertain`. The primary outcome is a pair labelled `same scene` by both reviewers. As a conservative sensitivity analysis, a pair counts as potential leakage if either reviewer labelled it `same scene`. As a loose extreme bound, a pair counts if either reviewer labelled it `same` or `related`. We report exact Clopper–Pearson intervals per stratum, percent agreement and unweighted Cohen's κ. Disagreements were not adjudicated and are reported as unresolved.

---

## V-x. Results of the human boundary audit

**Agreement.** Over all 334 pairs, raw agreement was 53.6 % on four labels (κ = 0.29) and 81.4 % on the primary binary outcome, `same` vs other (κ = 0.50).

**Positive controls.** Reviewers recognised pipeline-confirmed historical links: at least one reviewer labelled 93.2 % of direct-link controls and 80.0 % of transitive-link controls as the same scene, and both did so for 57.6 % and 43.3 %. Reviewer B never labelled a control `different scene`.

**Clean_v2 boundaries.** Of 245 sampled boundary pairs, both reviewers labelled 3 as the same scene (Table X). One was a geometry-borderline census pair and two were in the cosine ≥ 0.80 stratum. Two of the three cross Train–Test. In the low-texture, mid-similarity and low-similarity strata, neither pair of judgements jointly confirmed any same-scene pair, giving one-sided 95 % upper bounds of 5.0 %, 5.0 % and 9.5 %. A further 30 boundary pairs were labelled `same scene` by one reviewer only and remain unresolved. Counting them as leakage raises the rate to 22.0 % in the cosine ≥ 0.80 stratum, and to 8.5 %, 11.9 % and 3.3 % in the other three random strata. Weighted by stratum population, the estimated boundary-wide same-scene rate is 0.02 % under the primary definition and 5.6 % under the conservative one.

**Scene-group impact.** The three confirmed pairs link six scene groups, including two Test groups that contain 4 of 1,325 Test images (0.3 %). Under the conservative definition, the 33 pairs link 59 scene groups, including 15 Test groups with 140 Test images (10.6 %). These counts describe the sampled pairs only.

**Table X (LaTeX draft).**

```latex
\begin{table}[t]
\centering
\caption{Blinded two-reviewer audit of Clean\_v2 split boundaries and of historical positive controls. Confirmed: both reviewers labelled \emph{same scene}. Unresolved: exactly one reviewer did. Upper bound: one-sided 95\% exact bound on the confirmed rate.}
\label{tab:human_audit}
\begin{tabular}{lrrrcc}
\hline
Stratum & $n$ & Confirmed & Unresolved & Confirmed rate (UB) & Either-same rate \\
\hline
\multicolumn{6}{l}{\emph{Clean\_v2 boundary pairs}}\\
Geometry borderline (census) & 21 & 1 & 4 & 4.8\% & 23.8\% \\
AI-reviewed (census)         & 17 & 0 & 2 & 0\%   & 11.8\% \\
No geometry, cos $\geq$ 0.80 & 59 & 2 & 11 & 3.4\% ($\leq$10.3\%) & 22.0\% \\
Low local texture            & 59 & 0 & 5 & 0\% ($\leq$5.0\%) & 8.5\% \\
No geometry, cos 0.70--0.80  & 59 & 0 & 7 & 0\% ($\leq$5.0\%) & 11.9\% \\
No geometry, cos $<$ 0.70    & 30 & 0 & 1 & 0\% ($\leq$9.5\%) & 3.3\% \\
\hline
\multicolumn{6}{l}{\emph{Historical cross-split links (positive controls)}}\\
Direct geometry              & 59 & 34 & 21 & 57.6\% & 93.2\% \\
Transitive path              & 30 & 13 & 11 & 43.3\% & 80.0\% \\
\hline
\end{tabular}
\end{table}
```

---

## VII. Limitations (addition)

The human audit is a stratified sample, not a census. It covers only pairs that the retrieval stage proposed, and it cannot judge video or sequence identity. Inter-reviewer agreement was moderate for the primary outcome (κ = 0.50) and fair across four labels (κ = 0.29). Both reviewers worked faster than planned (median about 3.3–3.5 s per pair). Thirty boundary pairs remain unresolved because no adjudication was performed. We therefore report both the confirmed rate and a conservative rate that treats every unresolved pair as leakage. The author saw the first reviewer's results before the second review was completed. The second reviewer was not informed of them. Residual cross-split scene overlap exists: at least 4 Test images (0.3 %) belong to scene groups confirmed by both reviewers to match a Train or Validation group, and up to 140 (10.6 %) under the conservative definition. Clean_v2 was not modified after the audit. Clean_v2 should therefore be described as scene-group-aware with quantified residual overlap, not as leakage-free.
