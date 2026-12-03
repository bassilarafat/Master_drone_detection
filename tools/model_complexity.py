"""Parameters and GFLOPs of the three controlled arms (epoch-100 last.pt, every seed).

No data is read; the checkpoints are only loaded on CPU. GFLOPs use Ultralytics' get_flops
(THOP, stride-aware) at each arm's evaluation image size, on the fused inference model.
Writes 06_results/model_complexity_20261204/{complexity.json, complexity.md}.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

from ultralytics import YOLO
from ultralytics.utils.torch_utils import get_flops, get_num_params

from drone_detection.data_audit import digest
from drone_detection.paper_common import PROJECT_ROOT

OUTPUT = PROJECT_ROOT / "06_results" / "model_complexity_20261204"
ARMS = (("E0_960", "04_experiments/controlled_yolo26_v3/E0_Y26", 960),
        ("E1_P2_960", "04_experiments/controlled_yolo26_v3/E1_Y26_P2", 960),
        ("E0_1280", "04_experiments/controlled_yolo26_resolution_v1/E0_Y26_1280", 1280))
SEEDS = (17, 42, 123)


def measure(path: Path, imgsz: int) -> dict:
    model = YOLO(str(path)).model.float().eval()
    params = get_num_params(model)
    model = model.fuse()
    return dict(params=params, params_fused=get_num_params(model), gflops_fused=round(get_flops(model, imgsz), 2),
                gflops_fused_at_640=round(get_flops(model, 640), 2), strides=[int(s) for s in model.stride.tolist()])


def main() -> None:
    rows = []
    for arm, root, imgsz in ARMS:
        for seed in SEEDS:
            path = PROJECT_ROOT / root / f"seed_{seed}" / "run" / "weights" / "last.pt"
            rows.append(dict(arm=arm, seed=seed, imgsz=imgsz, checkpoint=str(path.relative_to(PROJECT_ROOT).as_posix()),
                             checkpoint_sha256=digest(path), **measure(path, imgsz)))
    for arm, _, _ in ARMS:
        same = {(r["params"], r["gflops_fused"]) for r in rows if r["arm"] == arm}
        if len(same) != 1:
            raise ValueError(f"{arm}: seeds differ in architecture: {same}")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "complexity.json").write_text(json.dumps(dict(
        created_at_utc=datetime.now(timezone.utc).isoformat(), method=__doc__.strip(), rows=rows), indent=2), encoding="utf-8")
    base = next(r for r in rows if r["arm"] == "E0_960")
    md = ["# Model complexity of the controlled arms", "", __doc__.strip(), "",
          "| Arm | Input | Params (M) | GFLOPs (fused) | GFLOPs vs E0@960 | Strides |", "| --- | --- | --- | --- | --- | --- |"]
    for arm, _, _ in ARMS:
        r = next(x for x in rows if x["arm"] == arm)
        md.append(f"| {arm} | {r['imgsz']} | {r['params_fused'] / 1e6:.2f} | {r['gflops_fused']:.1f} | "
                  f"x{r['gflops_fused'] / base['gflops_fused']:.2f} | {r['strides']} |")
    (OUTPUT / "complexity.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
