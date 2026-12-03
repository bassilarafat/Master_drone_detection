# Model complexity of the controlled arms

Parameters and GFLOPs of the three controlled arms (epoch-100 last.pt, every seed).

No data is read; the checkpoints are only loaded on CPU. GFLOPs use Ultralytics' get_flops
(THOP, stride-aware) at each arm's evaluation image size, on the fused inference model.
Writes 06_results/model_complexity_20261204/{complexity.json, complexity.md}.

| Arm | Input | Params (M) | GFLOPs (fused) | GFLOPs vs E0@960 | Strides |
| --- | --- | --- | --- | --- | --- |
| E0_960 | 960 | 9.47 | 47.4 | x1.00 | [8, 16, 32] |
| E1_P2_960 | 960 | 9.41 | 55.4 | x1.17 | [4, 8, 16, 32] |
| E0_1280 | 1280 | 9.47 | 86.0 | x1.81 | [8, 16, 32] |
