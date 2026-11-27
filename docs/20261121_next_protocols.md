# Protocol freeze: 21 November 2026

## Headline

**قياس التضخم** is the next evidence objective. P2 remains a fixed case study
(P2 as a controlled case study), not a universal architecture claim.

## Prospective files

- Leakage dose and reconstruction controls:
  `configs/paper/leakage_protocol_20261121.json`
- E0 rebenchmark at 1280 px:
  `configs/paper/e0_1280_protocol_20261121.json`
- Independent external-validation lock:
  `configs/paper/external_validation_protocol_20261121.json`

## Execution order

1. Write and freeze these protocol files.
2. Run CPU-only scene-group bootstrap, target Jaccard, PR-curve and
   sensitivity analysis with seeds 42 and 123. Do not use seed 17 as an efficacy
   gate.
3. Run the L0 versus L100 pilot once with seed 42, fixed training sample count
   and the identical sealed evaluation population.
4. Run E0 at 1280 px, fixed latency protocol, YOLOv8s and RT-DETR-R18.
5. Lock dataset overlap, checkpoints and evaluator, then execute external
   validation once.

## Deferred

E2 and E3 remain blocked: both require clean discovery folds, independently
verified negatives, matched update budgets and a compatible implementation.
They are future work rather than results.
