# Follow-up study: stride-4 upsampling arm (A) and controlled scene-group leakage injection (B): combined protocol

| Item | Value |
|---|---|
| Status | **APPROVED by the author on 2026-12-15 (decisions in §D). Sealed by [`FOLLOWUP_P2T_LEAKAGE_20261215_LOCK.json`](../configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215_LOCK.json). No training run had started when the lock was written.** |
| Date written | 2026-12-15 |
| Configuration | [`configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215.json`](../configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215.json) |
| Injection plan | [`configs/paper/followup_20261215/`](../configs/paper/followup_20261215/) (`injection_manifest.csv`, `injection_plan.json`) |
| Runner / builder | [`tools/run_followup_p2t_leakage.py`](../tools/run_followup_p2t_leakage.py), [`tools/build_leakage_injection_sets.py`](../tools/build_leakage_injection_sets.py), [`src/drone_detection/leakage_injection.py`](../src/drone_detection/leakage_injection.py); tests in [`tests/test_followup_p2t_leakage.py`](../tests/test_followup_p2t_leakage.py) |
| Supersedes | `docs/P2_TCONV_ARM_PROTOCOL_20261215.md` (unsealed draft of part A only; its content is folded into §A below) |
| Model definition (A) | [`configs/paper/yolo26s-p2tconv-paper.yaml`](../configs/paper/yolo26s-p2tconv-paper.yaml) (draft) |
| Relation to sealed work | New, separate follow-up study. It does not modify the sealed v3 protocol, any `*_LOCK.json`, the nine existing runs, the frozen Clean_v2 release or any reported Test result. Results do not enter the current manuscript. |

---

## 0. Test-set isolation (applies to every part of this study)

**The Clean_v2 Test split (1,325 images, 186 scene groups) is not read, copied, sampled, inferred on, evaluated or plotted by any step of this study.** In particular, the leakage injection of part B moves images only between the Clean_v2 **Train** and **Validation** splits. It never draws from Test, and it never evaluates on Test.

Enforced by:

1. The dataset builder (§B.6) reads `dataset_manifest.csv` and keeps only the rows with `new_split ∈ {train, val}`. It stops with an error if any output list contains a row whose `new_split` is `test`, or whose `image_sha256` matches any Test row.
2. Each generated `data.yaml` contains only `train` and `val` keys and has no `test` key.
3. The runner calls the Test guard (`allow_split`) before reading any file, and its evaluator (`evaluate_validation`) accepts Validation only.
4. The study manifest records the SHA-256 of every image used, and a closing audit re-checks it against the Test hash list. It reports only the count of overlaps, which must be 0, and never Test content or metrics.
5. The full release snapshot is verified (`pin_release(..., full=True)`) before and after every run. The release is never written to (§B.6).

---

## Part A: Arm E4-P2T (stride-4 grid fed only by upsampled features)

### A.1 Question

The P2 arm (E1-P2@960) differs from E0@960 in two ways at once:

1. It adds a stride-4 detection grid.
2. It concatenates stride-4 backbone features (layer 2) into that branch. This is the only path by which stride-4 image detail reaches the head.

E4-P2T keeps (1) and removes (2). The stride-4 branch is built only from stride-8 neck features, upsampled by a learned 2× transposed convolution and refined by a C3k2 block. Input resolution stays at 960 px.

> At 960 px and at approximately the operation count of E1-P2@960, does a stride-4 detection grid fed only by upsampled deeper features change Validation Tiny-object recall and mAP50, compared with E1-P2@960 and E0@960?

This is a **mechanism ablation of the P2 head**. Upsampling features cannot add image information that the stride-8 features do not already contain. The YOLO26 FPN already upsamples the backbone output. The protocol makes no claim that the arm "recovers" detail.

**What this arm does not address.** It does not make the E1-P2@960 versus E0@1280 comparison compute-matched. A new arm that matches P2's compute still leaves 1280 px at 1.55× P2. The arm that addresses that objection is **E0@1024** (54.1 GFLOPs, 0.98× P2), proposed in A.6.

### A.2 Architecture

The definition is identical to [`yolo26s-p2-paper.yaml`](../configs/paper/yolo26s-p2-paper.yaml) except for the stride-4 branch:

| | E1-P2 | E4-P2T |
|---|---|---|
| Upsampling stride 8 → 4 | `nn.Upsample(2, nearest)` | `ConvTranspose(128, k=2, s=2)` |
| Stride-4 backbone skip | `Concat` with layer 2 | **removed** |
| Refinement | `C3k2(128)` | `C3k2(128)` (unchanged) |
| Detect inputs | layers 19, 22, 25, 28 | layers 18, 21, 24, 27 |
| Detection strides | 4, 8, 16, 32 | 4, 8, 16, 32 |

Backbone modules 0–10 are identical to E0: 240 tensors with identical shapes, checked on 2026-12-15. The backbone-only COCO transfer therefore applies unchanged.

**Filename constraint.** Ultralytics infers the model scale from the YAML filename. The filename must contain `yolo26s`; otherwise the "n" scale (2.4 M parameters) is built without warning.

### A.3 Complexity (measured 2026-12-15; CPU, untrained, fused, Ultralytics `get_flops`)

| Arm | Input | Params (M) | GFLOPs | × E1-P2@960 |
|---|---:|---:|---:|---:|
| E0@960 | 960 | 9.47 | 47.4 | 0.86 |
| E1-P2@960 | 960 | 9.41 | 55.4 | 1.00 |
| **E4-P2T@960** | 960 | 9.43 | **54.9** | **0.99** |
| E0@1024 (A.6) | 1024 | 9.47 | 54.1 | 0.98 |
| E0@1280 | 1280 | 9.47 | 86.0 | 1.55 |

The three existing arms match the frozen `06_results/model_complexity_20261204` table.

Candidates measured and rejected:

| Candidate | GFLOPs | Reason |
|---|---:|---|
| Nearest upsample + extra 3×3 conv + C3k2 | 62.5 | 1.13× P2 |
| Transposed conv + extra 3×3 conv + C3k2 | 59.2 | 1.07× P2 |
| Nearest upsample + C3k2 | 54.5 | Matches P2's compute, but has no learned upsampling. Alternative (§D) |
| Whole neck upsampled 2× after the backbone | 180.5 | 3.3× P2 |

### A.4 Runs

E4-P2T at level 0 (unmodified Clean_v2 Train), seeds 17, 42 and 123. These are also the level-0 runs of E4-P2T in part B.

### A.5 Primary contrasts (full Clean_v2 Validation, level-0 models)

1. E4-P2T − E1-P2@960, on Tiny recall and mAP50.
2. E4-P2T − E0@960, on Tiny recall and mAP50.

These are paired within seed and reported as the mean over three seeds. Intervals come from the paired scene-group bootstrap over the 321 Validation groups (§C.2). Reference arms reuse their saved Validation predictions (`04_experiments/controlled_yolo26_v3/*/seed_*/evaluation/val/predictions.*`), so they are not re-run.

Interpretation:
- E4-P2T ≈ E1-P2 on Tiny recall is consistent with the stride-4 grid carrying P2's Validation gain.
- E4-P2T < E1-P2 is consistent with the backbone skip mattering.

Neither reading is causal at three seeds.

### A.6 Companion arm E0@1024 (separate decision, recommended)

This is the stock model at 1024 px with the same recipe, seeds and Validation-only rules. It is the comparison that addresses the compute-matching objection: head versus pixels at approximately equal operations.

---

## Part B: Controlled scene-group leakage injection

### B.1 Question

> When frames from the **same audit scene group** as evaluation frames (but not the same images) are added to training, holding the training-set size fixed, how much do Validation metrics on those evaluation frames rise, and does the ordering of the architecture arms change?

Prior work, as supplied by the author: Babu et al., VEHITS 2025 ("D-LeDe"), injected **exact duplicate** images progressively. This study injects **non-identical frames of the same scene group**, which is the leakage mode our own audit found. The citation details (authors, venue, reported 48.6 → 83.5 mAP) have not been checked against the source here. Verify them before citing.

### B.2 What "same scene" means here (data facts, checked 2026-12-15)

- The release carries a `scene_group_id` for every image (`scene_groups.csv`, `split_assignment.csv`). Groups come from the declared audit: retrieval, geometric verification and visual review.
- **Native video identities, recording IDs and frame counters are unknown** (`DATASET_CARD.md`). "Same scene" therefore means "same audit scene group", **not** "same video" or "same sequence". This study must not use video or sequence wording.
- Clean_v2 Validation has 1,827 images in 321 groups:
  - 227 groups contain a single image.
  - 94 groups contain two or more images (1,600 images; largest group 139).
- 90 of those 94 groups contain frames from two or three different original DUT splits, so filename order is not time order. Contiguous "segments" cannot be defined. The donor/evaluation split is therefore random within each group (B.3).

### B.3 Fixed evaluation set E and donor pool D (both inside Validation)

For each of the 94 Validation groups with two or more images, the images are permuted with the partition seed (§D). The first ⌈n/2⌉ go to **E**, the remaining ⌊n/2⌋ go to **D**. Single-image groups go entirely to E.

Expected sizes:

| Set | Images | Objects | Tiny objects | Groups |
|---|---:|---:|---:|---:|
| **E** (evaluation, fixed) | 1,046 | 1,075 | 359 | 321 |
| **D** (donor pool) | 781 | 792 | 356 | 94 |

These sizes come from a dry tabulation with a deterministic split. Per-group image counts are fixed by ⌈n/2⌉ / ⌊n/2⌋, so image counts are exact. Object and Tiny counts will move slightly with the seeded partition.

Rules for E:
- E is **identical for every level, arm and seed**.
- E is **never trained on in any run**.
- E is not used for model selection: the fixed epoch-100 `last.pt` is used throughout.
- Disclosure: E is a subset of Clean_v2 Validation, whose metrics were already reported in the first study. It is untouched for training and selection, but it is not new to the researchers.

Exact duplicates are excluded: any donor whose `image_sha256` equals that of an E image is dropped before injection. The cosine-similarity distribution between each donor and its nearest E frame in the same group is reported from the existing `embedding_vectors_cls.npy`. This characterises how "near-duplicate" the injected frames are. It does not filter them.

### B.4 Injection levels (nested, training size fixed)

- **Group order.** The 94 donor-capable groups are put in a single random order, fixed by the partition seed.
- **Exposing groups.** At level *p*, groups are exposed in that order until the cumulative donor images reach at least *p* % of the 781 donor images in D. The set of exposed groups is G_exp(p), and all donor images of those groups are added to training. The levels are **nested**: G_exp(20) ⊂ G_exp(40) ⊂ …
- **Holding the training size fixed.** The same number of Clean_v2 Train images is removed, so training size stays at **6,299 at every level**. Removals use one fixed random order of Train images, drawn with the partition seed, stratified by "contains ≥1 Tiny object" versus "does not", and nested across levels.
- **Levels.** *p* ∈ {**0, 20, 40, 60, 80**}.

The maximum is capped at 80 %, so at least about 20 % of the donor images, and the groups they belong to, stay unexposed at every level. This keeps a within-model control subset (B.5).

Approximate dose: at 80 %, about 625 donor images, or about 9.9 % of training images.

Level 0 is the unmodified Clean_v2 Train. The existing nine runs (E0@960, E1-P2@960, E0@1280) are therefore the level-0 runs, subject to the hardware rule in §C.4. E4-P2T level 0 comes from part A.

The realised numbers are recorded in the build manifest: images, objects, Tiny objects, exposed groups, and removed Train images per level.

**Realised plan (built 2026-12-15, partition seed 20261215, deterministic rebuild verified; 0 exact-duplicate donors excluded):**

| Level | Exposed groups | Donor images added = Train images removed | E_exp images (Tiny objects) | E_unexp images (Tiny objects) |
|---:|---:|---:|---:|---:|
| 0 | 0 | 0 | 0 (0) | 1,046 (355) |
| 20 | 12 | 157 | 162 (68) | 884 (287) |
| 40 | 29 | 330 | 343 (146) | 703 (209) |
| 60 | 49 | 484 | 503 (219) | 543 (136) |
| 80 | 73 | 675 | 707 (329) | 339 (26) |

Training size is 6,299 at every level. Because whole groups are exposed, level 80 overshoots its target: 675 donor images, which is 86 % of the 781-image pool, against a target of 625. 21 groups (106 donor images) stay unexposed.

**Known limitation, fixed in advance.** At level 80 the unexposed control holds only 26 Tiny objects, so the Tiny-recall DiD at that level will have wide intervals. It is reported as is. mAP50 is less affected, with 339 unexposed images.

### B.5 Estimands

For arm *a*, level *p* and seed *s*, let M be a metric (mAP50 or Tiny recall) computed with the unified evaluator on an image subset. E is split at each level into E_exp(p), the E images in exposed groups, and E_unexp(p), the rest.

**B-primary: leakage effect (difference-in-differences)**

DiD_a(p) = [M_{a,p}(E_exp(p)) − M_{a,0}(E_exp(p))] − [M_{a,p}(E_unexp(p)) − M_{a,0}(E_unexp(p))]

Seeds are averaged inside each bootstrap draw. The unexposed half absorbs any general effect of swapping training images, so DiD isolates the gain on frames whose scene group was seen in training.

Pre-specified expectation: DiD > 0, increasing with *p*. The result is reported whatever its direction.

**B-secondary 1: apparent benchmark inflation**

M_{a,p}(E) − M_{a,0}(E) on the whole of E. This is what a leaky benchmark would report.

**B-secondary 2: ranking stability**

- For every arm pair (a, b) and level *p*, the gap G_ab(p) = M_{a,p}(E) − M_{b,p}(E) is computed on E, on E_exp(p) and on E_unexp(p).
- A **rank reversal** is declared only if G_ab(0) and G_ab(p) have opposite signs **and** both 95 % intervals exclude 0.
- Otherwise the result is reported as "no reversal detected at this sample size". Stability is not claimed.
- Kendall's τ of the arm ordering against level 0 is reported descriptively.

**B-secondary 3**

mAP50-95, precision, recall, and Small recall per level.

### B.6 Data handling (frozen release is never written to)

- The builder `tools/build_leakage_injection_sets.py` writes one committed, hash-locked plan: `configs/paper/followup_20261215/injection_manifest.csv`, one row per Train/Validation image, plus `injection_plan.json`.
  - Each row records the image's role (`train`, `E`, `D`), its SHA-256, its scene group, the level from which it is injected (donors), and the level from which it is removed (Train).
  - The builder refuses to overwrite either file. `--check` confirms a deterministic rebuild.
- **No images are copied.** As in the existing v3 and E0@1280 runs, each run writes plain-text image lists into its own `runtime_data/` folder, pointing at the frozen release files. The existing guard `_without_snapshot_cache_writes` blocks Ultralytics label-cache writes into the release. The full release snapshot is verified before and after each run.
- **Ultralytics `val` list during training = the full Clean_v2 Validation list (1,827 images),** identical to the reference runs. It is per-epoch monitoring only, and it never affects training: patience 0, fixed epoch-100 `last.pt`.
- End-of-run evaluation saves predictions for all 1,827 Validation images. Metrics on E, E_exp and E_unexp are computed afterwards from those predictions, using the manifest roles.
- Donor images that a run trained on are never counted in any reported metric for that run.

---

## Part C: Shared recipe, evaluation and governance

### C.1 Training recipe (inherited, unchanged)

Inherit every setting from [`E0_1280_RESOLUTION_CONTROL_V2.json`](../configs/paper/E0_1280_RESOLUTION_CONTROL_V2.json), which records the settings the sealed v3 runs actually used. The only changes are the input size of each arm (960 / 1024 / 1280) and the training data of each level.

| Group | Settings |
|---|---|
| Initialisation | Public `yolo26s.pt` transferring backbone modules 0–10 only |
| Precision and batch | AMP on; physical batch 4, nominal batch 16 |
| Optimiser and schedule | MuSGD; lr0 0.01; lrf 0.01; cosine; momentum 0.937; weight decay 5e-4; warm-up 0 |
| Epochs and selection | 100 epochs; patience 0; fixed epoch-100 `last.pt` |
| Augmentation | HSV (0.015, 0.7, 0.4); translate 0.1; scale 0.5; horizontal flip 0.5; mosaic, mixup, copy-paste and erasing **off** |
| Loss weights | 7.5 / 0.5 / 1.5 |
| Seeds | **17, 42, 123** |
| Software | Ultralytics pinned at 8.4.157; models built exactly as in the sealed v3 runner (`yolo26_controlled.shared_model`: `DetectionModel` from the pinned YAML plus backbone transfer, with the 240-tensor backbone hash check) |

`E1_Y26_P2_v2.yaml` lists `batch: 1` and `amp: false`. Those are not the sealed settings, so do not copy them.

### C.2 Evaluation

- **Settings.** Unified evaluator (`paper_metrics`) with the manuscript's settings:

  | Setting | Value |
  |---|---|
  | Prediction floor | 0.001 |
  | Operating confidence | 0.25 |
  | NMS IoU | 0.70 |
  | Detections | 300 |
  | Matching | Greedy one-to-one at IoU ≥ 0.50 |
  | AP | 101-point |

  Subset metrics (E, E_exp, E_unexp) reuse the image-filtering path of the 2026-12-10 leakage-stratified evaluation.
- **Intervals.** Paired scene-group bootstrap: 2,000 draws, bootstrap seed **20261204** (the original study's bootstrap seed), groups resampled, seed means averaged inside each draw. For part B, the groups are the 321 groups of E, and within a draw E_exp and E_unexp use the same resampled groups.
- **Reporting.** Descriptive 95 % percentile intervals, no multiplicity adjustment, and **no significance language**. Every pre-specified contrast is reported.

### C.3 Run plan (approved)

| Block | Arms | Levels | New runs | Laptop estimate* |
|---|---|---|---:|---:|
| A | E4-P2T@960 | 0 | 3 | ~27 h |
| A | E0@1024 | 0 | 3 | ~30 h |
| B-core (ranking) | E0@960, E1-P2@960, E4-P2T@960, E0@1280 | 40, 80 | 24 | ~230 h |
| B-dose | E0@960 | 20, 60 | 6 | ~50 h |
| **Total** | | | **36** | **~340 h** |

\*From the logged durations of the existing runs: 6.4–11.6 h at 960 px and 8.0–14.0 h at 1280 px.

- **Scope of E0@1024.** It is part A only, at level 0. Combined with the approved 33-run plan, that gives 36 runs.
- **Level 0 of E0@960, E1-P2@960 and E0@1280** reuses the existing nine laptop runs and is not re-run.
- **Execution order** is fixed in the configuration: cells in the listed order, seeds 17, 42 and 123 within each cell.
- **Enforcement.** The runner refuses any (arm, level) cell outside this plan.

### C.4 Hardware (approved: laptop)

- **All runs use the reference laptop GPU** (NVIDIA GeForce RTX 5050 Laptop GPU), the same as the level-0 reference runs. The runner refuses to start on any other GPU.
- **If any run must later move to the HPC,** a dated protocol amendment is required first, with a Linux executor. It includes the pre-registered parity run:
  - E0@960, level 0, seed 17, retrained on the HPC, with its E metrics reported next to the laptop run.
  - The laptop level-0 runs are reused only if |ΔmAP50| ≤ 1.0 point and |ΔTiny recall| ≤ 1.5 points.
  - Otherwise level 0 of every arm is retrained on the HPC.
- GPU, CUDA, PyTorch and the git state are recorded for every run in its `fresh_start` event.

### C.4a Storage

- **Problem.** A completed run takes about 9.6 GB, because the sealed recipe keeps every epoch checkpoint (`save_period: 1`). 36 runs would need about 346 GB, and 109 GB was free on 2026-12-15.
- **Rule.** After a run's status and its Validation evaluation are both COMPLETED, the explicit `prune` mode may delete `epoch0.pt`–`epoch98.pt`. It first writes their SHA-256 to `pruned_checkpoints.json`, and it keeps `last.pt`, `epoch99.pt` and `best.pt`.
- **Never automatic.** Pruning does not change any training setting or result.

### C.5 Interpretation and wording rules

- Every result is **exploratory**. Validation was already used in the first study, and P2's Validation gain did not hold on Test.
- Nothing from this study enters the current manuscript's Test tables or conclusions.
- **Allowed:**
  - "scene-group overlap under the declared audit"
  - "audit scene groups"
  - "difference-in-differences on the fixed Validation evaluation subset E"
- **Forbidden:**
  - "video-level" or "sequence-level" leakage
  - "scene-disjoint" or "leakage-free"
  - "recovers small-object detail"
  - "iso-compute with 1280 px" (for E4-P2T)
  - "significant"
  - any statement about Clean_v2 Test

### C.6 Preflight (completed before sealing, 2026-12-15)

1. **Isolated runner** `tools/run_followup_p2t_leakage.py`. It follows the pattern of the sealed E0@1280 control, and the sealed v3 sources (`yolo26_controls.py`, `yolo26_workflow.py`, …) are imported, not edited, because their hashes are bound by existing locks.
2. **Builder** `src/drone_detection/leakage_injection.py` and `tools/build_leakage_injection_sets.py`.
3. **Unit tests** `tests/test_followup_p2t_leakage.py` (13 tests, synthetic, CPU, no dataset training) cover:
   - Test exclusion, including hash leaks
   - constant training size
   - E identical across levels
   - nested exposure and removal
   - half-split per group
   - determinism and seed dependence
   - exact-duplicate exclusion
   - rejection of levels above 80 %
   - tamper detection
   - the Test guard preceding any read
   - the plan of 36 runs, with existing level-0 cells refused
   - only imgsz differing from the sealed recipe
   - prune keeping epoch99 and last
   - E4 topology: strides 4/8/16/32, no consumer of backbone layer 2
4. **Plan build** with a deterministic rebuild check (`--check`).
5. **Memory headroom** is checked at every epoch end inside the run: reserved-memory headroom must stay at least 512 MiB, or the run stops under the stopping rule (C.7). E4-P2T has the same stride-4 map sizes as E1-P2@960, and E0@1024 needs less memory than E0@1280. Both reference arms passed the batch-4/AMP preflight.

### C.7 Deviations and stopping

- A crashed run may resume from its own checkpoint. Resume counts are recorded, and bitwise equivalence is not claimed.
- If batch 4 with AMP does not fit, or the memory-headroom rule triggers, the run stops (`STOPPED_BY_PROTOCOL_RULE`). A recipe change requires a new protocol version.
- No level, arm or seed is added, dropped or re-run after any result is seen, except under a new dated protocol version that states the reason.
- If the materialised donor set differs from §B.3/§B.4 by more than the deterministic counts, stop and record why before any training.

### C.8 Outputs

- Runs: `04_experiments/followup_20261215/{arm}/L{p}/seed_{s}/`
- Analyses: `06_results/followup_p2t_leakage_<YYYYMMDD>/`, with a manifest and hashes. Append-only.

---

## D. Author decisions (2026-12-15)

- [x] **A:** E4-P2T with the transposed convolution (not nearest upsampling).
- [x] **A:** E0@1024 added, at level 0, as the comparison that addresses the P2-vs-1280 compute objection.
- [x] **B:** levels {0, 20, 40, 60, 80}, stopping at 80 % to keep the difference-in-differences control.
- [x] **B:** the recommended run plan (33 runs), plus E0@1024 at level 0: 36 runs in total (§C.3).
- [x] **Hardware:** laptop. Any move to the HPC requires an amendment with the parity run and tolerances of §C.4.
- [x] **Seeds:**
  - Training seeds 17, 42 and 123, as in the original study.
  - Bootstrap seed 20261204, the original study's bootstrap seed.
  - Partition seed 20261215. The original study has no counterpart, so the proposed value was used.
- [x] A separate follow-up study, outside the current manuscript.
- [ ] Verify the D-LeDe citation details against the source. This is needed before any write-up, not before training.

## E. Sealing procedure

1. Implement the runner and the builder, and run their unit tests. Done.
2. Build the injection plan and verify a deterministic rebuild. Done.
3. Commit this protocol, the model YAML, the configuration, the plan, the builder, the runner and the tests (`research: ...`). Do not push until the author asks.
4. Seal with `python tools/run_followup_p2t_leakage.py --mode seal`. This writes `configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215_LOCK.json` with the SHA-256 of every bound input. It runs only after the full release verification and the plan invariants pass, and it refuses to overwrite.
5. Commit the lock. Only then start training, beginning with the first cell: E4-P2T@960, level 0, seed 17.
