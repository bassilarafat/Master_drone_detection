# Word master manuscript: revision notes

Date: 2026-12-07. File: `paper/word/MASTER_MANUSCRIPT.docx` (A4, 2.54 cm margins, Times New Roman 12 pt, 1.5 line spacing, single column, 20 pages).

Source: `paper/latex/main.tex`. It is byte-identical in commits d7a4ebf0 and a87ec14d and in the working tree. Other inputs: `fig_pipeline.tex` (figure content and caption) and `references.bib`.

How the file is built: `make_fig_pipeline.py` draws Fig. 1, then `build_master_docx.py` builds the document with python-docx. `audit_word_manuscript.py` writes `WORD_AUDIT_REPORT.md`; the result is 33/33 passed, including the LaTeX audit against the evidence files at 191/191.

No experiment, training, human review or result file was touched. Clean_v2, the sealed Test artifacts, the checkpoints and the reviewer files are unchanged.

## 1. Changes from the LaTeX source

Each change is listed as `EDITS`/`INSERTS` in `build_master_docx.py`. No number changed.

| # | Location (Word) | Change | Reason |
|---|---|---|---|
| 1 | Abstract | "upper bound 11.3% **under stratified random sampling of scene-group pairs**" | The bound depends on the sampling design |
| 2 | §4.2 | Added Eq. (1), the zero-event exact bound 1 − α^(1/n_h). It reproduces the 5.0% and 9.5% already in the text | Makes the bound's derivation explicit |
| 3 | §4.4 | Added Eqs. (2)–(5): weighted rate, Clopper–Pearson definition, simultaneous Bonferroni bound, Cohen's κ. Each restates a procedure the text already describes, in the form `tools/audit_weighted_bounds.py` implements | The requirement for editable equations; precise definitions |
| 4 | §4.4 | New paragraph **"Sampling assumptions"**: (i) simple random sampling within strata, binomial model with no finite-population correction (conservative); (ii) approximate inclusion probabilities because of the 164 skips; (iii) the estimand is a rate over scene-group pairs, each represented by one image pair, not a rate over all 282,293 image pairs; (iv) labels taken as the outcome, with no reviewer-error model; (v) census strata treated as fixed; (vi) population limited to retrieved pairs | Qualify every bound by its actual sampling assumptions |
| 5 | §5.4 | One sentence: the bootstrap treats the Test scene groups as independent, exchangeable units and does not model seed variation or dependence between groups | Same, for the bootstrap intervals |
| 6 | §6.4 | "Under the sampling assumptions of Section 4, their simultaneous 95% upper bounds are …" | Same |
| 7 | Table 7 caption | UB "assuming simple random sampling of units within the stratum" | Same |
| 8 | §8 Limitations (audit design) | One sentence restating the assumptions | Same |
| 9 | §9 Conclusion | "0.02% of boundary **scene-group** pairs" plus "These bounds hold under the sampling assumptions stated in Section 4." | The weighted estimate is per scene-group pair. Wording corrected; value unchanged |
| 10 | Data and Code Availability | Reviewer decision files are released only if both reviewers consent. Review packages with dataset images are never released | Follows the release decision in commit a87ec14d ("hold reviewer data"). The LaTeX text promised to release the decision files |
| 11 | Author block, Acknowledgment, Funding | Yellow-highlighted `[PLACEHOLDER: …]` fields for co-authors, department, e-mail, ORCID, repository URL, reviewer consent, further acknowledgments and funding. Added a Funding section | Unconfirmed details are not invented |
| 12 | Author line | "Eng. Basel Mamdouh Morsi Arafat". The LaTeX omitted "Eng." for IEEE style | Author-approved form. Remove it if the chosen journal disallows honorifics |
| 13 | References | Anti-UAV [13]: DOI 10.1109/TMM.2021.3128047 added (author-verified). Clopper–Pearson [20]: canonical DOI 10.1093/biomet/26.4.404, checked on Crossref on 2026-12-07 (10.2307/2331986 is an alias). Both also updated in `references.bib` | User request; verification |
| 14 | Layout | IEEE roman section numbers became 1–9; tables became 1–7; Table 4's size-stratified recall became three rows (same values); Fig. 1 boxes are re-wrapped for the single-column width | Journal-neutral single-column format |

**Divergence:** `main.tex` does not contain changes 1–12. If the LaTeX version is revived after journal selection, port these edits first.

## 2. Title check

"Leakage-Aware Re-Benchmarking of Small-UAV Detection: Scene-Grouped Dataset Reconstruction and Blinded Boundary Audit"

- "Leakage-aware" matches the evidence. The paper measures residual overlap and does not claim to remove leakage.
- "Scene-grouped" matches the permitted wording; the title does not say "scene-disjoint".
- "Re-benchmarking" is supported by the controlled three-arm Test comparison.
- The title does not name the P2-head vs. resolution comparison. That is accurate, not wrong. **Supervisor decision (optional):** whether the comparison should appear in the title.
- Verdict: the title matches the evidence and makes no forbidden claim. It is unchanged.

## 3. Internal-review comments: status

The internal review was handled in commit d7a4ebf0. No standalone comment file exists in the repository, so this register is rebuilt from that commit's message and from `paper/latex/SUBMISSION_CHECKLIST.md`.

| Comment (as recorded) | Status | Where |
|---|---|---|
| Report uncertainty for the weighted audit rates | Addressed: simultaneous 95% upper bounds 11.3% / 20.2%, now also qualified by their sampling assumptions | Abstract, §4.4, §6.4, §9 |
| Effect of residual overlap on the Test conclusions | Addressed: pre-registered, analysis-only sensitivity analysis removing 2 or 15 linked Test groups | §5.4, §6.2, §7.3 |
| Multiplicity and statistical language | Addressed: intervals described as unadjusted and descriptive; no significance language | §5.4, §8 |
| Validation intervals for the P2 claim | Addressed: Validation scene-bootstrap intervals | §6.1 |
| FP16 latency used for a speed conclusion | Addressed: no FP16 speed conclusion; model-only FP16 latency reported | §6.3, §7.1 |
| CUDA synchronization in latency timing | Addressed | §5.5 |
| Backbone-only initialization not visible enough | Addressed: stated in the abstract and §5.2 | Abstract, §5.2 |
| Why the leakage effect size is not estimated | Addressed: explained; listed as a limitation | §1, §8 |
| Related-work coverage | Addressed: 21 references (SAHI, TPH-YOLOv5, VisDrone, Anti-UAV, CIFAR near-duplicates, ImageNetV2 added) | §2 |
| Anti-UAV DOI unverified | Addressed in this revision | Ref. [13] |
| Clopper–Pearson reference unverified | Addressed in this revision (Crossref) | Ref. [20] |
| Example image pairs from the audit (recommended) | **Documented, not done.** The image licence terms are not stated by the dataset source, so reproducing images needs a licence decision first | — |
| Optional 140-image Test subset analysis | **Documented, not done**, as the author decided. Original Test metrics are preserved | — |
| Grouped cross-validation, external test set, verified negatives | **Documented as limitations.** They need new experiments, which are out of scope | §8 |

## 4. Open items for the author or supervisor

1. Fill every yellow placeholder: co-authors, department, e-mail, ORCID, repository URL, reviewer consent, acknowledgments, funding.
2. Decide whether the P2-vs-resolution comparison belongs in the title (optional).
3. Choose the journal. Its template, word limits and required statements (for example conflict of interest, author contributions, abstract length) apply after that. The abstract has 261 words; some journals limit it to 250.
4. Keep the "Eng." honorific or remove it, according to the journal.

---

## 5. Second review round (2026-12-07)

The revision was first written to `MASTER_MANUSCRIPT_rev2.docx` while the original was open in Word. After the author closed it, the revision was rebuilt as `MASTER_MANUSCRIPT.docx` (identical content) and the rev2 copy was removed. The file is now saved in Word 2013+ format, so it no longer opens in "Compatibility Mode". Audit result: 35/35 (`WORD_AUDIT_REPORT.md`). New facts were derived from saved evidence only: `tools/summarize_manuscript_facts.py` writes `06_results/manuscript_facts_20261207/`.

| Comment | Action | Where |
|---|---|---|
| 1. Sample 150–200 more pairs in the cos < 0.70 stratum | **Not done.** It would be a new human-review stage, which the author's standing instruction rules out unless the author decides otherwise. Planning arithmetic only, not a result: if 150 / 200 more pairs in that stratum contained no confirmed pair, the simultaneous bound would fall from 11.3% to 4.2% / 3.8%. Adding 100 more low-texture pairs on top would bring it to 2.6% | Author decision |
| 2. "Re-Benchmarking" vs. evidence | **Not changed.** The title was approved by the author. The suggested alternative ("Leakage-Aware Reconstruction and Benchmarking of Small-UAV Detection") is offered for decision | Author decision |
| 3. Native resolution not stated | Added: 1920×1080 for 7,397 images (78.3%), 1280×720 for 1,782 (18.9%), 272 others (197 sizes); long side ≥ 1,280 px for 97.6%. Downsampling factors at 960 / 1280 px. One sentence in the Discussion | §3.6, §7.1 |
| 4. Reviewer independence | Added a "Reviewers" paragraph with the documented facts: Reviewer A is a friend of the author and worked on the author's computer; both reviewers got the same written guide, a 20–30 s per pair target and a no-discussion instruction. Undocumented facts are placeholders: Reviewer B's identity, training, payment, knowledge of the hypothesis, the author's absence during Reviewer A's session | §4.3 |
| 5. Reviewer A dominates the unresolved cases | Added the per-reviewer weighted rates: A 5.6% (bound 20.2%), B 0.02% (bound 11.3%). They coincide with the conservative and primary definitions because all 30 unresolved pairs are A-only. Described as consistent with a threshold difference | §6.4 |
| Minor: 2.48 vs 2.49, 2.84 vs 2.85 | **No error.** The unrounded differences are 2.4841 and 2.8438 pp; the reviewer subtracted rounded means. Added a sentence that differences are computed from unrounded values | §6 intro |
| Minor: drop "Eng." | **Kept.** The manuscript is journal-neutral and the author approved "Eng.". Remove it when an IEEE venue is chosen | Open item 4 |
| Minor: verify refs [6], [7] | Verified on arXiv on 2026-12-07: 2603.25218 (SDD-YOLO, submitted 26 Mar 2026) and 2607.12681 (MambaPSA, submitted 14 Jul 2026). Titles and author lists match | References |
| Minor: qualitative figure | **Not done.** The image licence is not stated by the dataset source (documented earlier) | — |
| Minor: placeholders | Still open. Now also covers reviewer background, training, payment and hypothesis awareness | Author |

### Author decisions on the second round (2026-12-07)

- **Title:** keep the approved title, "Leakage-Aware Re-Benchmarking of Small-UAV Detection: Scene-Grouped Dataset Reconstruction and Blinded Boundary Audit".
- **Extra sampling of the cos < 0.70 stratum:** declined. There will be no further human review. The bounds stay at 11.3% (primary) and 20.2% (conservative), and the manuscript explains them as driven by the sparsely sampled low-risk stratum (§6.4, §8).

## 6. Arabic version (2026-12-07)

`MASTER_MANUSCRIPT_AR.docx` (built by `build_master_docx_ar.py`, preview `MASTER_MANUSCRIPT_AR_preview.pdf`) is a faithful Arabic translation of `MASTER_MANUSCRIPT.docx` for the author and supervisor. It is not a submission file.

- The text is right to left. Technical names, metric names, the figure labels and the reference list stay in English. The 5 equations, the 7 data tables and the figure are reused unchanged.
- Numeric parity with the English docx: the same 608 decimal or thousands-separated numbers, as an identical multiset. The table, equation and figure counts are also identical.
- The same 16 author-detail placeholders remain, marked "[يُستكمل: …]" ("to be completed") and highlighted.
- No new analysis, data or evidence was used.

## 7. Third round: Introduction and contributions (2026-12-09)

Reason: a mock review flagged that the paper motivates the reconstruction by leakage but does not measure its effect (Major 1). The response is framing only. No new experiment, analysis, number or Test access was involved. The changes are `EDITS` 19–20 in `build_master_docx.py`; `main.tex` is unchanged. Audit: 35/35.

| Where | Change |
|---|---|
| §1, paragraph 2 | The two benchmark issues are separated. Leakage calls for a scene-grouped split. Single-split, single-run selection calls for several seeds and a separate confirmation split |
| §1, paragraph 3 | Results preview: the P2 head's Validation mAP50 gain (3/3 seeds, interval excludes 0) did not hold on Test (mean lower, interval includes 0); 1280 px improved mAP50 and Tiny recall over 960 px on both splits (intervals exclude 0). Values as in Tables T4 and T6 |
| §1, paragraph 4 | The reconstruction does not depend on an inflation estimate: shared scenes alone stop test accuracy from being read as accuracy in unseen scenes. The Validation–Test non-transfer happened within Clean_v2, so it is stated as evidence about design selection, **not** about leakage |
| Contributions | The audit is merged into contribution 1 as the estimate of residual overlap. Contribution 2 states the head-vs-pixels result. New contribution 3: the documented Validation–Test non-transfer, with the practice recommendations (§7.4, new label `sec:practice`) |
| Abstract (`EDITS` 21) | Same framing. Design changes are "selected on one held-out split"; the original test set "cannot be read as accuracy in unseen scenes"; the audit "measured the residual overlap"; the P2 Validation mAP50 gain "did not transfer" to Test (baseline 81.04%, P2 80.30%), and its Tiny-recall interval included zero; the 1280 px gains excluded zero "on Validation and Test"; closing sentence: a selected design should be confirmed on a separate split. No new number. Then cut to **248 words** (`EDITS` 22, whole-abstract replacement after EDITS 1 and 21). Dropped from the abstract only (still in the body): the 282,293-pair gate count and the 3 confirmed / 30 disputed pair counts. The 89 positive controls stay, because the audit requires every `main.tex` number in the Word text. "Under stratified random sampling of scene-group pairs" is shortened to "under stratified sampling". No number changed. Audit 35/35 |
| Arabic version | `build_master_docx_ar.py` updated with the same Introduction, contributions and the 248-word abstract, and `MASTER_MANUSCRIPT_AR.docx` rebuilt. Numeric parity with the English docx holds (same multiset, counted per paragraph). Tables 12/12 elements, equations 5/5, figure 1/1, placeholders 16. `MASTER_MANUSCRIPT_AR_preview.pdf` was not regenerated |

Not changed: the title (author-approved) and `main.tex`.

## 8. Fourth round: historical-overlap diagnostic and source sync (2026-12-10)

| Item | Change |
|---|---|
| `main.tex` sync | `main.tex` is the single source again. Former Word `EDITS` 1–9 and 15–22 now live in `main.tex`; the builder keeps only the Table 4 layout edit. Word-only content (Reviewers paragraph, 5 displayed equations, Sampling-assumptions paragraph) sits in `%<word-skip>` blocks that LaTeX ignores and `prepare_source()` removes. Placeholders are written `[PLACEHOLDER: …]` in `main.tex` and become highlighted fields in Word. Building from the synced source reproduced the previous Word text in all 397 paragraphs |
| New §6.5.1 and Table 8 | "Performance Association with Historical Training-Scene Overlap": one historical original-split checkpoint (seed 0), no retraining, 1,398 original-Test images that sit in Clean_v2 Train/Validation; three pre-specified strata, 988 train-linked + 372 no known Train/Validation overlap + 38 Validation-only linked = 1,398. Table 8 gives per-stratum metrics, contrasts, 95% scene-group bootstrap intervals, image and group counts and size mix. Wording: no clear positive advantage associated with known training-scene overlap was detected in mAP50 or size-standardized recall; mAP50-95 was lower on train-linked images (−7.29 pp [−10.99, −3.88], interval excludes 0), consistent with the size imbalance, cause not isolable; COCO initialization and mosaic only as possible explanations; standardization applies to Recall only; direction of exposure-misclassification bias unknown (336/372 no-known images have an unresolved candidate pair) |
| Contributions | Reduced to two: (1) scene-grouped reconstruction with measured residual overlap and supporting diagnostics; (2) controlled multi-seed benchmarking, which now carries the Validation–Test non-transfer and the practice recommendations |
| Introduction, Discussion, Limitations, Conclusion | One Introduction sentence; new Discussion §7.4 "What the Historical Diagnostic Adds" (Practice Recommendations is now §7.5); "Leakage effect size" and "Test exposure" limitation bullets extended; one Conclusion sentence. The diagnostic is presented as supporting, not as an inflation estimate |
| Figure 1 | Separate dashed "Historical diagnostic" branch fed from the split, labelled "no Test access", in `fig_pipeline.tex` and `make_fig_pipeline.py` |
| Abstract | Unchanged (248 words); it does not mention the diagnostic |
| Evidence | `06_results/leakage_stratified_eval_20261210/` (run) and `06_results/leakage_stratified_eval_verification_20261210/` (17/17 read-only checks, `INTERPRETATION_ADDENDUM.md`). The addendum withdraws the "bias toward zero" sentence in the protocol and run README, and discloses that the protocol was hash-recorded at execution start but not committed before the run |
| Audits | LaTeX 211/211; Word 35/35 (8 tables); Arabic numeric parity holds, 13 table elements, 5 equations, 1 figure, 16 placeholders |
| Test lock | The diagnostic read no Clean_v2 Test image or prediction. Verified from pool membership, execution-state flags and unchanged git history of the protected folders |

## 9. Major-revision response matrix (as of 2026-12-11)

This matrix collects the major concerns from the mock review (2026-12-09) and the concern about the missing factorial arm and unequal compute raised on 2026-12-11. "Addressed" means the manuscript's claims now match the evidence. It does not mean that new data were collected, unless the row says so.

| # | Concern | Response | Status | Where |
|---|---|---|---|---|
| M1 | The paper does not show that leakage matters; inflation is not measured | Reframed: the motivation rests on the documented overlap and on the Validation–Test non-transfer (2026-12-09). Supporting within-model diagnostic added (2026-12-10). Its negative and inconclusive results are reported as found. No inflation estimate is claimed | Addressed by framing and a supporting diagnostic. **The effect size is still unmeasured** and is listed as a limitation | §1, §6.5.1, §7.4, §8 |
| M2 | The human audit is weak but is listed as a headline contribution | The audit is merged into contribution 1 as the measurement of residual overlap. κ, speed, no adjudication and the bounds are disclosed. Extra sampling was declined by the author (2026-12-07) | Addressed by disclosure. Not strengthened by new review | §4, §6.4, §8 |
| M3 | Limited scope: one dataset, one detector family, backbone-only initialization | Limitations stated; no transfer claim | Documented as a limitation. Not addressed experimentally | §7.1, §8 |
| M4 | n = 3 seeds | Seed SDs and scene-bootstrap intervals; no significance language | Documented as a limitation | §5.4, §8 |
| M5 | Missing factorial arm (P2@1280) and unequal computational budgets: "more pixels beat P2" is not supported at equal cost | **Addressed through claim restriction and explicit limitation reporting, not through completion of the missing experiment.** P2@1280 was not trained (author decision, 2026-12-11) and is recorded as optional future work, with a compute-matched E0@1024 control, in `docs/OPTIONAL_FUTURE_EXPERIMENTS.md`. Superiority wording was replaced by budget-qualified wording in the Abstract, Introduction, Contribution 2, §7.1 and the Conclusion. A verbatim limitation and a future-work sentence were added. Six claims are explicitly forbidden in `docs/SCIENTIFIC_CLAIMS_STATUS.md` | Addressed (claims and limitations). **The interaction and equal-cost questions remain unanswered** | Abstract, §1, §7.1, §8, §9 |

## 10. Fifth round: design coverage and unequal compute (2026-12-11)

No training, inference or Test access took place. Clean_v2, the sealed protocols and all nine-run results are unchanged. All edits are in `main.tex`, and the Word builder takes them from there. The Arabic builder has matching hand-written edits.

| Section | Change |
|---|---|
| Abstract | "Among the three tested configurations, whose computational costs differ, the 1280 px input gave the highest mean mAP50 (84.39%) and Tiny recall (71.87%) …". To stay within 250 words, "We re-examine both on DUT-Anti-UAV." was folded into the next sentence ("the original DUT-Anti-UAV splits"), and "that included" became "including". The abstract now has 249 words. No number changed |
| Introduction | Added: the comparison is neither fully factorial nor compute-matched. P2 was evaluated only at 960 px. Cost is 1.81× (1280 px input) and 1.17× (P2) the operations of the 960 px baseline |
| Contribution 2 | "the larger input improved accuracy more than the P2 head" was replaced by the evidence-aligned sentence ("Under the shared training recipe and the evaluated computational budgets, E0@1280 … achieved the highest observed mean mAP50 and Tiny-object recall among the three tested configurations"), followed by the not-factorial and not-compute-matched clause |
| §7.1 | Renamed from "Head or Pixels" to "Detection Head and Input Resolution". It opens with the evidence-aligned sentence. It adds that an interval including zero does not establish that P2 is ineffective or equivalent, and it adds two structural limits (unequal cost; P2 only at 960 px, so interaction or complementarity was not tested) |
| §8 Limitations | New bullet, "Design coverage and computational cost", containing the author-supplied limitation verbatim |
| §9 Conclusion | The superiority sentence was replaced by the budget-qualified wording plus "this does not rank a larger input against the P2 head at equal cost". The future-work direction was added verbatim as a second paragraph |
| Registers | `SCIENTIFIC_CLAIMS_STATUS.md`: a new row with the six forbidden claims, and the E0@1280 row extended. `OPTIONAL_FUTURE_EXPERIMENTS.md` is new. `EVIDENCE_MAP.md` has a new row and now records 228 checks |
| Audits | `audit_manuscript.py` §7c (17 new checks) re-derives the 1.81/1.17 ratios from `complexity.json`, requires the verbatim limitation and future-work sentences, requires the qualified wording in the Contribution, Discussion and Conclusion and the compute clause in the abstract, and rejects 10 unqualified superiority phrases. LaTeX audit 228/228, Word audit 35/35. Arabic parity: the multiset of the 595 decimal and thousands-separated numbers is identical, with 13/13 table elements, 5/5 equations, 1/1 figure and 16 placeholders |
| Arabic builder | `build_master_docx_ar.py` now accepts an optional output path, as the English builder does. The repository copy of `MASTER_MANUSCRIPT_AR.docx` could not be overwritten because the file is open in Word. The preview PDF was made from the identical scratch build |
