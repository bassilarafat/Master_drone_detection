# Follow-up study 2026-12-15: Deviation 2 (2026-12-27) — reduced Part B

**Status:** draft for author review. It becomes binding when it is committed and hash-bound by
`configs/paper/FOLLOWUP_REDUCED_PARTB_20261227_LOCK.json`, before any level-40 run starts.

**Parent protocol (unchanged):**
- `docs/FOLLOWUP_P2T_LEAKAGE_INJECTION_PROTOCOL_20261215.md`
- `configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215.json`
- `configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215_LOCK.json`
- the analysis addendum and its lock
- Deviation 1 (`docs/FOLLOWUP_P2T_LEAKAGE_DEVIATION_20261220.md`)

None of these files has its content edited. For seven of the files bound by these locks, Git
storage was corrected so that the stored bytes equal the sealed bytes (§6).

## 1. What changes

Deviation 1 deferred all of Part B for compute reasons, before any Part B run. No Part B training
view, prediction or metric exists, so nothing about leakage effects had been seen when this
deviation was written. The only Part B information available was the sealed injection plan and
the overlap figures it implies (§4).

This deviation reactivates **one sealed Part B cell** and keeps the rest deferred:

| Item | Value |
|---|---|
| Cell | `E0_960` at injection level **40** (a cell of the sealed plan) |
| Seeds | 17, 42, 123 (the sealed seeds) |
| New training runs | **3** |
| Clean arm (level 0) | existing runs `04_experiments/controlled_yolo26_v3/E0_Y26/seed_{17,42,123}`, reused as the sealed protocol (§B) specifies; not retrained |
| Recipe | sealed v3 at imgsz 960: 100 epochs, fixed epoch-100 `last.pt`, patience 0, batch 4 / nbs 16, AMP, MuSGD, pinned backbone transfer 0–10 |
| Runner | `tools/run_followup_p2t_leakage.py` (sealed, unchanged). It accepts this cell. |
| Hardware | the reference RTX 5050 laptop GPU, so the parity rule of protocol §C.4 does not trigger |
| Evaluation | Clean_v2 Validation only; subsets E / E_exp_40 / E_unexp_40 of the sealed injection plan |

The following stay deferred and may be run only under the sealed protocol or a new dated version:
- levels 20, 60 and 80;
- arms `E1_P2_960`, `E4_P2T_960` and `E0_1280` at levels above 0.

## 2. Why

Compute budget. One cell with three seeds takes 3 × 7.8–8.9 h, from the logged epoch times of the
same arm (§5). The full sealed Part B needs 30 runs.

Level 40 is chosen before any Part B result exists, because:
- it is a sealed level;
- it splits E's Tiny objects most evenly between exposed and unexposed images (146 / 209), which
  gives the DiD its best precision among the sealed levels;
- its runs remain valid cells of the sealed plan if the full Part B is ever run.

## 3. Consequences for the analysis

The sealed analysis (`tools/analyze_followup_did.py --part B`) requires every planned cell and
refuses an incomplete Part B. The reduced Part B is therefore analysed by a new pre-registered
addendum (`docs/FOLLOWUP_P2T_LEAKAGE_REDUCED_ANALYSIS_ADDENDUM_20261227.md`) and a new module
(`src/drone_detection/followup_reduced.py`, tool `tools/analyze_followup_reduced.py`). The new
module:
- imports the sealed `followup_did` and `scene_redundancy_analysis` without editing them;
- keeps their primary metrics, subsets, bootstrap unit, seed and number of draws.

Two secondary sensitivity analyses are added without extra training, and the primary outcomes
are unchanged:
- size-stratified recall;
- a DiD restricted to multi-image scene groups.

A stratified bootstrap is added as a check next to the sealed bootstrap.

Ranking stability (B-secondary-2 gaps, rank reversals, Kendall's τ) cannot be estimated with one
arm and is dropped. No claim about how architectures rank under leakage can be made.

## 4. Overlap at level 40, quantified before training

The source is `06_results/followup_reduced_partB_preflight_20261227/overlap_report.json`, reproduced unchanged in the `_v2` preflight written with the final code. It was
computed from Train/Validation rows only, and no performance metric was computed.

- **Training size:** 6299 at L0 and 6299 at L40. The 330 donor images from shared scenes replace
  330 removed Train images, so donors make up 5.2 % of L40 training.
- **Exposed scene groups:**
  - 29 of the 321 Validation groups (9.0 %);
  - 29 of the 94 multi-image groups (30.9 %).
- **E split:** 343 E images (32.8 %) are in exposed groups (E_exp) and 703 are not (E_unexp).
- **E objects:**
  - E_exp: 146 Tiny, 169 Small, 27 Medium, 6 Large;
  - E_unexp: 209 Tiny, 273 Small, 167 Medium, 78 Large.
- **Exact duplicates:** 0 E images are in L0 or L40 training, and 0 are in the donor pool.
- **Near duplicates** (highest DINOv2 CLS cosine from an E image to any training image):

  | Subset | Training set | Median | % ≥ 0.85 | % ≥ 0.97 |
  |---|---|---|---|---|
  | E_exp | L0 | 0.566 | 0 % | 0 % |
  | E_exp | L40 | 0.992 | 93.0 % | 77.3 % |
  | E_unexp | L0 | 0.611 | 0 % | 0 % |
  | E_unexp | L40 | 0.630 | 0.3 % | 0 % |

  The injected images are therefore different frames of the same scenes, mostly near-identical
  to E frames. They are not E images. The unexposed control is almost untouched, but not entirely:
  156 E_unexp images gain a slightly closer neighbour, and 2 cross 0.85.

**Donor/removal mismatch** (the sealed removal is stratified only by "contains ≥ 1 Tiny" at the
Train share):

| Object size | Donors (+) | Removed (−) | Net change in L40 training | Relative change |
|---|---|---|---|---|
| Tiny | 146 | 175 | **−29** | −0.87 % |
| Small | 155 | 99 | **+56** | +2.69 % |
| Medium | 28 | 46 | −18 | −2.68 % |
| Large | 4 | 11 | −7 | −3.18 % |
| Objects | 333 | 331 | +2 | +0.03 % |

The mismatch is kept, because rebuilding the removal would change the sealed injection plan. It
is reported with every result. The DiD's unexposed control absorbs effects of the mismatch that
are common to all of E. It does not absorb effects that differ between E_exp and E_unexp; see
the addendum's parallel-trends section.

## 5. Runtime and storage

The source is the logged median epoch time of the same arm and recipe
(`04_experiments/controlled_yolo26_v3/E0_Y26/seed_*/run/results.csv`): 279–322 s per epoch, so
7.8–8.9 h per 100-epoch run plus about 1 min of Validation evaluation.

| Item | Estimate |
|---|---|
| 3 runs, back to back | **about 24–27 h** of GPU time |
| Optional rest cycles (`--rest-every-hours`) | add their pause time |
| Disk per run while training | about 9.6 GB (101 epoch checkpoints) |
| Disk per run after the sealed `prune` mode | about 0.3 GB (`last.pt`, `epoch99.pt`, `best.pt`) |

About 99 GB is free on D:, and the queue stops if less than 15 GB is free.

## 6. Reproducibility of sealed bytes (CRLF/LF), resolved 2026-12-27

### Problem

The locks hash on-disk bytes. Seven bound files were sealed as CRLF bytes, but Git stored them
with LF, so their committed blobs did not reproduce the sealed hashes:

- With `-text` already set, but committed as LF:
  - `configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215.json`
  - `configs/paper/followup_20261215/injection_manifest.csv`
  - `configs/paper/followup_20261215/injection_plan.json`
  - `tests/test_followup_p2t_leakage.py`
- With no attribute, so CRLF appeared only through `core.autocrlf=true`:
  - `configs/paper/YOLO26_LAPTOP_V3_LOCK.json`
  - `configs/paper/E0_1280_RESOLUTION_CONTROL_V2.json`
  - `src/drone_detection/scene_redundancy_analysis.py`

The first four went back to LF on a branch switch, and the sealed runner then refused to start.
A fresh clone of the pre-fix HEAD reproduced the problem:
- 4 files failed with `autocrlf=true`;
- 7 files failed with `autocrlf=false`.

The Part A runs were made with the sealed (CRLF) bytes in the working tree.

### Resolution

No sealed file's content and no lock or hash was changed.

1. **Verification tool.** `tools/verify_sealed_bytes.py` checks every file bound by:
   - the v3 lock, which the sealed runner verifies through `verify_seal()`;
   - both follow-up locks;
   - the reduced lock, once it exists.

   It classifies each mismatch as OK, LINE_ENDINGS_ONLY or CONTENT_DIFFERS. Its option
   `--restore-line-endings` writes a line-ending variant **only** if that variant's SHA-256
   equals the sealed hash, so it can never change content. `--fresh-clone` clones HEAD with
   `core.autocrlf=true` and with `false` and verifies the clone.
2. **Verbatim storage.** The three files without an attribute got `-text` in `.gitattributes`, so
   Git stores and checks out bytes verbatim, independent of `core.autocrlf`.
3. **Sealed bytes committed.** For all seven files, the sealed bytes were committed. Before the
   commit, each staged blob was checked against its sealed hash.
   `git diff --ignore-cr-at-eol` shows no content change for any of them.
4. **Required verification.** A fresh clone of the new HEAD must reproduce every bound hash under
   both `autocrlf` settings before the reduced lock is written. The result is recorded in the
   commit that adds the lock.

## 7. Scope of claims

This is a **reduced, exploratory** experiment: one architecture, one injection level, three
seeds, on Validation. It is outside the current manuscript. Wording follows
`docs/SCIENTIFIC_CLAIMS_STATUS.md`:
- say "scene-group overlap under the declared audit";
- never "video-level" or "sequence-level";
- never "significant";
- intervals are descriptive.

The locked Clean_v2 Test is not read by any step.

## 8. Pre-existing test failure (unrelated)

`tests/test_paper_safety.py::test_experiment_cannot_override_common_protocol_settings` fails at
the pre-deviation HEAD (`0b870ca8`, checked in a separate clean worktree). The test expects the
error "common controlled parameter" from the original E0–E3 (YOLOv8) `configs/paper/protocol.json`.
It gets an earlier and stricter refusal instead, "Paper implementation changed after protocol
sealing", because `paper_cli.py` and `paper_runner.py` changed in commits `504fa9da` and
`d34ffd87`, after that protocol was sealed. The guard therefore refuses more, not less.

The failure concerns neither the follow-up study nor Test isolation. All Test-isolation tests in
the same file pass:
- Test rejected before any read;
- runtime training view without Test;
- mining rejects Validation/Test exports;
- negative sources cannot be Validation/Test.
