# Step 1 — Story, contributions and evidence-mapped outline

Target: **IEEE Access** (IEEEtran `access` template, LaTeX, double column).
Status: working draft for author/supervisor agreement, 2026-12-03.
Every number below comes from `paper/evidence_table.md` (section letter in brackets).
Wording follows `docs/SCIENTIFIC_CLAIMS_STATUS.md`. If a sentence is not supported there, it does not go in the paper.

---

## 1. Working title (pick one)

1. **Pixels or Heads? A Leakage-Aware Re-Benchmark of Small-UAV Detection with P2 Heads and Input Resolution** *(recommended)*
2. Leakage-Aware Re-Benchmarking of Small-UAV Detection: A Controlled Study of P2 Heads versus Input Resolution
3. Re-evaluating Small-UAV Detectors under Scene-Group-Aware Splits: When Higher Resolution Beats an Extra Detection Head

Avoid in the title: "long-range" (no distance metadata, C13), "leakage-free", "real-time", "novel architecture".

## 2. One-sentence claim

> On a scene-group-aware re-split of DUT-Anti-UAV, evaluated once on a sealed Test set under a controlled three-seed protocol, raising YOLO26-s input resolution from 960 to 1280 px improved every headline accuracy metric more than adding a P2 detection head. The P2 head's Validation gains in mAP did not carry over to Test, though its gain in Tiny-object recall did.

## 3. Contributions (as they will appear at the end of the Introduction)

1. **Clean_v2: a scene-group-aware re-split of DUT-Anti-UAV, with its audit trail.**
   The audit found shared scene content across the original splits: 322 scene groups crossing splits, affecting 8,177 images [A5]. It also found 539 redundant exact duplicates in the original Test [A2, A3]. Clean_v2 is built from DINOv2 retrieval plus background-masked RootSIFT/RANSAC verification. Its final boundary gate passed on 282,293 directly checked pairs [A6–A12]. A blinded two-reviewer human audit of 245 sampled boundary pairs then quantified residual overlap: both reviewers labelled 3 pairs as the same scene, and 30 more were labelled same by one reviewer only (unresolved). Agreement was κ = 0.50 on `same` vs other [A22]. We release file lists, construction code, gate reports and the audit protocol.
   *Allowed wording:* "scene-group-aware", "with residual cross-split scene overlap quantified by a blinded human audit". *Not:* "sequence-/video-disjoint", "leakage-free", "scene-disjoint".

2. **A controlled, single-use evaluation protocol.**
   It covers 3 arms × 3 fixed seeds, identical training settings apart from the variable under study [B5], one unified one-to-one evaluator that was independently re-implemented [B11–B18], and a Test set sealed by hash and opened exactly once, for epoch-100 checkpoints only [E, test protocol].

3. **An accuracy–cost comparison of two common small-object remedies.**
   - P2 head @960 vs baseline @960 on Test: Tiny recall +2.48 ± 1.70 pp, but mAP50 −0.74 ± 1.55 pp and mAP50-95 −0.55 ± 0.50 pp [E]. On Validation the mAP changes were positive (+1.74 / +1.11 pp) [C]. The disagreement is a finding in itself (C2).
   - Baseline @1280 vs P2 @960 on Test: mAP50 84.39 vs 80.30 %, mAP50-95 55.83 vs 52.15 %, Tiny recall 71.87 vs 69.38 % [E].
   - Cost: 93.9 vs 60.6 GFLOPs. FP32 end-to-end latency 53.3 vs 35.9 ms. **FP16 end-to-end 23.7 vs 25.5 ms**, a difference within repeat noise on our laptop GPU [B3, F].

Diagnostic material (scene redundancy, false-positive sites) goes in the **Discussion** and is not listed as a contribution.

## 4. Draft abstract (≈210 words; IEEE Access limit: one paragraph, ≤250 words)

> Small-UAV detectors are often compared on public splits whose training and test images share scenes, and architectural changes are frequently judged from a single training run. We re-examine both issues on DUT-Anti-UAV. An audit of the original splits found 322 scene groups crossing split boundaries, affecting 8,177 images, plus 539 redundant duplicates in the test set. We construct Clean_v2, a scene-group-aware re-split built from self-supervised retrieval and background-masked geometric verification, whose final boundary gate passed on 282,293 checked image pairs. A blinded two-reviewer audit of 245 sampled boundary pairs confirmed 3 residual same-scene pairs, all in the highest-risk strata. On Clean_v2 we compare YOLO26-s at 960 px, the same model with an added stride-4 (P2) head, and the unmodified model at 1280 px. All arms share identical training settings, three fixed seeds and a unified evaluator, and are evaluated once on a sealed test set. The P2 head raised Tiny-object recall (66.9 to 69.4 %) but did not raise mAP50 (81.0 vs 80.3 %), reversing its Validation gain. Increasing resolution to 1280 px gave the best mAP50 (84.4 %), mAP50-95 (55.8 %) and Tiny recall (71.9 %), at higher FP32 cost but similar FP16 latency to the P2 model on a laptop GPU. We release split lists, code and the full evidence trail.

(Mean over three seeds. Numbers are re-checked against source files in Step 4.)

---

## 5. Section outline with evidence map

Target length: about 12–14 pages including references (IEEE Access has no hard limit; reviewers expect substance, not padding).

| § | Section | Content | Evidence | Pages |
|---|---|---|---|---|
| I | **Introduction** | Why small UAVs are hard (few pixels). Two common remedies: P2 head vs higher resolution. Leakage problem in vision benchmarks (Kapoor & Narayanan 2023). Our 3 contributions. | G5 motivation only; `09_papers/` | 1.5 |
| II | **Related Work** | A. Vision anti-UAV detection (Zhao 2022 DUT-Anti-UAV; Vision-based anti-UAV survey). B. Small-object YOLO variants (HierLight-YOLO, SDD-YOLO, LERFNet, MambaPSA, YOLOv11 lightweight). C. Leakage, near-duplicates and split design. D. Seed variance and evaluation rigor. | `09_papers/*.pdf`; **more citations needed** (see §7) | 1.5 |
| III | **Clean_v2 construction** | A. Original DUT audit: duplicates, cross-split scenes. B. Retrieval (DINOv2 + pHash). C. Background-masked geometric verification. D. Conservative grouping policy and allocation blocks. E. Boundary gate and failed iterations. F. Final splits and size distribution. G. Limits: no native sequence IDs, Train = one block, size shift. H. **Independent human boundary audit** (334 pairs, two blinded reviewers; draft text in `paper/draft_human_scene_review.md`). | A1–A22, C8, C12 | 3.5 |
| IV | **Experimental protocol** | A. Arms E0@960, E1-P2@960, E0@1280. B. Initialization (backbone-only COCO). C. Training settings (Table). D. Seeds and checkpoint rule. E. Evaluator: matching, AP, area size bins, geometric FP taxonomy. F. Single-use Test procedure. G. Latency protocol. Disclose: E0@1280 added as follow-up control (C4), standard NMS rather than NMS-free head (C9), unequal resumes (C11), prior descriptive Test exposure (C3). | B1–B18, F, C3, C4, C9, C11 | 2 |
| V | **Results** | A. Validation: E0 vs E1 (paired per seed). B. Validation: resolution control. C. **Sealed Test: all three arms**, size-stratified recall. D. Accuracy vs cost (GFLOPs, FP32/FP16 latency). E. Error breakdown (FP subtypes, FN by size). F. Human boundary audit: agreement, per-stratum confirmed vs unresolved, conservative sensitivity, scene-group impact (Table VI). | C, D, E, F, A22 | 3 |
| VI | **Discussion** | Why P2's Val mAP gain vanished on Test. Resolution vs head: what the FP16 result means and doesn't. Diagnostic: Train scene redundancy (top 10 % of groups hold 83.2 % of Train), FP-site persistence. Lessons for benchmark practice. | C2, Phase 0 report (`06_results/scene_redundancy_phase0_20261203/report.md`) | 1.5 |
| VII | **Limitations** | One dataset, no external test. n = 3 seeds. No verified negatives → no false-alarm rate. Laptop GPU only. Prior Test exposure. Residual cross-split scene overlap (3 confirmed, 30 unresolved sampled pairs; 4 to 140 Test images in linked groups), moderate reviewer agreement, fast reviews, no adjudication. No distance metadata. | C3, C12–C15, A22 | 0.75 |
| VIII | **Conclusion** + Data/Code availability | — | — | 0.5 |

### Planned tables and figures

| ID | What | Source |
|---|---|---|
| Fig. 1 | Pipeline: original DUT → audit → Clean_v2 → controlled training → sealed Test | new diagram |
| Fig. 2 | Example cross-split scene pairs in the original DUT (with GT boxes masked) | `06_results/Gate2_scene_sequence_audit_v1_20261109/` |
| Table I | Original vs Clean_v1 vs Clean_v2 split counts + size distribution | A1–A4, A14–A16 |
| Table II | Training and evaluation settings (shared across arms) | B5, B12–B15 |
| Table III | Validation results, three arms, mean ± SD + paired Δ | C, D |
| Table IV | **Sealed Test results**, three arms, per-size recall | E |
| Fig. 3 | Accuracy vs latency/GFLOPs (FP32 and FP16), per-seed points | F, B3 |
| Fig. 4 | Per-seed paired Δ, Val vs Test (shows the P2 reversal) | C, E |
| Table V | FP subtypes and FN by size on Test | E, `test_fp_subtypes.csv` |
| Fig. 5 | Qualitative: Tiny objects recovered/missed by each arm | `test_predictions/` |
| Table VI | Blinded two-reviewer boundary audit: confirmed / unresolved / either-same rate per stratum + positive controls | A22, `paper/draft_human_scene_review.md` |

---

## 6. Claim guard: phrases that must not appear

| Don't write | Write instead |
|---|---|
| significantly better / outperforms | had higher mean … across three seeds on this Test |
| leakage-free, video-disjoint, scene-disjoint | scene-group-aware, with residual overlap quantified by a blinded human audit |
| long-range detection | detection of objects with small apparent size |
| real-time | X ms end-to-end on an RTX 5050 Laptop GPU (FP16, batch 1) |
| reduces false alarms | had fewer FP per image on positive-only Test images |
| generalizes | on the Clean_v2 Test split |
| leakage inflates AP by N points | historical overlap can bias evaluation; its size was not measured |

## 7. Gaps to close before/while drafting (Step 2)

| # | Gap | Blocks | Action | Who |
|---|---|---|---|---|
| G1 | Seed-only uncertainty (C15) | §V claims | Paired scene-group bootstrap CIs from saved Test `predictions` | Claude (≈2 h, no retraining) |
| G2 | ~~Boundary review was AI-only (C12)~~ **Closed 2026-12-06** | Contribution 1 | Done: blinded two-reviewer scene audit (`06_results/clean_v2_human_scene_review_20261204/analysis/final/REPORT.md`). No adjudication; 30 pairs unresolved and handled by sensitivity analysis | — |
| G3 | DUT-Anti-UAV licence, URL, citation (A21) | Data availability | Check the official repo/paper; decide: release file lists only vs images | **You** |
| G4 | Related-work coverage | §II | ~30–45 refs expected. Add the DUT-Anti-UAV paper, YOLO/P2 origins, DINOv2, RootSIFT, leakage/near-duplicate works | Claude drafts list, **you verify every reference** |
| G5 | Reproducibility | Code release | Remove hardcoded `D:/master/...` paths, pin dependencies | Claude |
| G6 | Stale `contribution_audit.md` (C6) | none | Note that latency now exists | Claude |

Optional, raises acceptance odds: external UAV test set for the 9 frozen checkpoints (generalization), verified negative images (false-alarm rate).

## 8. Decisions needed from you

1. **Sealed Test run (C1):** confirm the 2026-11-28 run was authorised by you and is the paper's final Test result.
2. **Historical 2×2 split matrix (G4 in evidence table):** recommend using it **only** as motivation in §I with its confounds stated, or dropping it. Your choice.
3. **Title:** option 1, 2 or 3?
4. **Authors and affiliations**, and whether your supervisor is corresponding author.
