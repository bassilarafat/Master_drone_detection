# Follow-up study: deviation 1 — Part B deferred (2026-12-20)

| | |
|---|---|
| Study | `followup_p2t_leakage_20261215` |
| Protocol | [FOLLOWUP_P2T_LEAKAGE_INJECTION_PROTOCOL_20261215.md](FOLLOWUP_P2T_LEAKAGE_INJECTION_PROTOCOL_20261215.md) (sealed; not edited) |
| Lock | `configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215_LOCK.json` (sealed; not edited) |
| Analysis addendum | [FOLLOWUP_P2T_LEAKAGE_ANALYSIS_ADDENDUM_20261215.md](FOLLOWUP_P2T_LEAKAGE_ANALYSIS_ADDENDUM_20261215.md) (sealed; not edited) |
| Decided by | The author, 2026-12-20 |

## Decision

1. **Part A is completed as sealed.** E4-P2T@960 (3 seeds, done) and E0@1024 (3 seeds) at level 0, with the same recipe, seeds, Validation-only evaluation and the sealed analysis (`tools/analyze_followup_did.py --part A`).
2. **Part B (scene-group leakage injection, 30 runs) is deferred.** No Part B run is started under this study. Part B is recorded as future work. If it is run later, it runs as planned in the sealed protocol, or under a new, dated protocol version. It is not reported as part of this study.

## Reason

Compute time only. The remaining Part B plan needs about 15 days of continuous laptop GPU time. The author's priority is completing the current manuscript. §D of the protocol already places this follow-up study outside the current manuscript.

## State when this deviation was written

- Part B: **no run had started**. No Part B training set, prediction or metric exists, so this decision cannot depend on any Part B outcome.
- Part A: the three E4-P2T@960 runs were COMPLETED and evaluated on Validation, and their per-run summaries had been viewed. E0@1024 seed 17 was PAUSED after epoch 1 of 100. No E0@1024 metric had been viewed.
- Test: unchanged and not accessed. The full Clean_v2 release verification passed on 2026-12-18.

## Consequences

- The sealed Part B estimands (B-primary DiD, B-secondary inflation and ranking stability) are **not estimated**. No claim about the size of leakage inflation may cite this study.
- The `SCIENTIFIC_CLAIMS_STATUS.md` row "Leakage inflates AP by a known amount" stays at its current status: effect size unmeasured.
- Part A results are reported with the sealed Part A wording rules (§A.5 and §C.5). They are descriptive at three seeds and not causal.
- The execution queue (`tools/run_followup_queue.py`) is run with `--part A`, so it stops after the level-0 cells.
