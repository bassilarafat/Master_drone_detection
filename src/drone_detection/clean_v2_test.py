"""One-shot final evaluation of the nine frozen Clean_v2 detector checkpoints."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata as metadata
import json
import statistics
from datetime import datetime, timezone
from pathlib import Path

from .data_audit import digest
from .paper_common import PROJECT_ROOT, pin_release, read_csv, write_csv, write_json

DATASET = PROJECT_ROOT / "02_datasets" / "DUT_Anti_UAV_Clean_v2"
OUTPUT = PROJECT_ROOT / "06_results" / "DUT_Clean_v2_Test_20261128"
MANIFEST_PATH = OUTPUT / "test_manifest.json"
SEEDS = (17, 42, 123)
EXPECTED_RELEASE = {
    "release_id": "DUT_Anti_UAV_Clean_v2@ad46c518a7953ca3bafeeaa6d475cebe8fb196706cc078aa70b10d7e67a1a1d5",
    "manifest_sha256": "ad46c518a7953ca3bafeeaa6d475cebe8fb196706cc078aa70b10d7e67a1a1d5",
    "freeze_sha256": "9d26198e83d537b96734c48de3220fc0c46646e15d81525d8036d6eb57c6c058",
}
ARMS = (
    {
        "arm": "E0_960",
        "state_arm": "E0",
        "imgsz": 960,
        "root": "04_experiments/controlled_yolo26_v3/E0_Y26",
    },
    {
        "arm": "E1_P2_960",
        "state_arm": "E1",
        "imgsz": 960,
        "root": "04_experiments/controlled_yolo26_v3/E1_Y26_P2",
    },
    {
        "arm": "E0_1280",
        "state_arm": "E0_Y26_1280",
        "imgsz": 1280,
        "root": "04_experiments/controlled_yolo26_resolution_v1/E0_Y26_1280",
    },
)
SETTINGS = {
    "split": "test",
    "prediction_conf": 0.001,
    "operating_conf": 0.25,
    "matching_iou": 0.5,
    "nms_iou": 0.7,
    "max_det": 300,
    "batch": 1,
    "rect": False,
    "augment": False,
    "agnostic_nms": False,
    "nms": True,
    "quantize": 32,
    "device": "0",
    "evaluator": "drone_detection.paper_metrics.export_metrics",
}
SOURCE_FILES = (
    "tools/run_clean_v2_test.py",
    "src/drone_detection/clean_v2_test.py",
    "src/drone_detection/paper_metrics.py",
    "src/drone_detection/paper_common.py",
    "src/drone_detection/yolo26_validation.py",
    "src/drone_detection/dataset_snapshot.py",
    "src/drone_detection/data_audit.py",
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _canonical_sha(value: object) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _source_hashes() -> dict[str, str]:
    return {name: digest(PROJECT_ROOT / name) for name in SOURCE_FILES}


def _installed_environment() -> dict:
    packages = ("ultralytics", "torch", "Pillow", "numpy")
    versions = {name: metadata.version(name) for name in packages}
    if versions["ultralytics"] != "8.4.157":
        raise ValueError(f"Expected pinned Ultralytics 8.4.157, found {versions['ultralytics']}")
    lock_path = PROJECT_ROOT / "configs/paper/environment.lock.json"
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    package_root = Path(metadata.distribution("ultralytics").locate_file("ultralytics"))
    for relative, expected in lock["implementation_sha256"].items():
        if digest(package_root / relative) != expected:
            raise ValueError(f"Pinned Ultralytics implementation changed: {relative}")
    return {
        "python": __import__("sys").version,
        "packages": versions,
        "ultralytics_environment_lock_sha256": digest(lock_path),
        "ultralytics_implementation_sha256": lock["implementation_sha256"],
    }


def _safe_relative(value: str) -> str:
    path = Path(value)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"Dataset manifest contains an unsafe relative path: {value}")
    return path.as_posix()


def _test_rows() -> list[dict]:
    rows = [r for r in read_csv(DATASET / "dataset_manifest.csv") if r["new_split"] == "test"]
    normalized = []
    for row in rows:
        image = _safe_relative(row["new_relative_image"])
        label = _safe_relative(row["new_relative_label"])
        if not image.startswith("images/test/") or not label.startswith("labels/test/"):
            raise ValueError("Test manifest paths do not point exclusively to the Test split")
        normalized.append({
            "image": image,
            "label": label,
            "filename": row["new_filename"],
            "image_sha256": row["image_sha256"],
            "label_sha256": row["label_sha256"],
            "width": int(row["width"]),
            "height": int(row["height"]),
            "scene_group_id": row["scene_group_id"],
            "allocation_block_id": row["allocation_block_id"],
            "objects": int(row["objects"]),
            "size_counts": {
                name: int(row[name.lower()]) for name in ("Tiny", "Small", "Medium", "Large")
            },
        })
    normalized.sort(key=lambda item: item["image"])
    if len(normalized) != 1325:
        raise ValueError(f"Expected 1325 frozen Test images, found {len(normalized)}")
    if sum(row["objects"] for row in normalized) != 1377:
        raise ValueError("Test GT count differs from the frozen release (expected 1377)")
    return normalized


def _validation_settings(evaluation: dict, imgsz: int) -> dict:
    settings = evaluation.get("settings", {})
    expected = dict(SETTINGS, imgsz=imgsz, split="test")
    for key, value in expected.items():
        if key == "split":
            continue
        if settings.get(key) != value:
            raise ValueError(f"Validation setting {key} differs from the proposed Test protocol")
    if evaluation.get("status") != "COMPLETED" or evaluation.get("split") != "val":
        raise ValueError("Each checkpoint must have a completed Validation export before Test")
    if evaluation.get("dataset_verified_after") is not True or evaluation.get("test_evaluated") is not False:
        raise ValueError("A checkpoint has failed integrity or prior Test-evaluation evidence")
    return expected


def _checkpoint_records() -> list[dict]:
    records = []
    for spec in ARMS:
        for seed in SEEDS:
            base = PROJECT_ROOT / spec["root"] / f"seed_{seed}"
            checkpoint = base / "run/weights/last.pt"
            state_path = base / "state.json"
            validation = base / "evaluation/val/evaluation.json"
            summary_path = base / "evaluation/val/summary.json"
            for path in (checkpoint, state_path, validation, summary_path):
                if not path.is_file():
                    raise FileNotFoundError(f"Required checkpoint evidence is missing: {path}")
            state = json.loads(state_path.read_text(encoding="utf-8"))
            evaluation = json.loads(validation.read_text(encoding="utf-8"))
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
            if state.get("status") != "COMPLETED":
                raise ValueError(f"{spec['arm']} seed {seed} is not a completed run")
            identity = state.get("identity", {})
            if identity.get("arm") != spec["state_arm"] or identity.get("seed") != seed:
                raise ValueError(f"Run identity mismatch for {spec['arm']} seed {seed}")
            checkpoint_sha = digest(checkpoint)
            if evaluation.get("checkpoint_sha256") != checkpoint_sha:
                raise ValueError(f"Validation export is not bound to the current checkpoint: {checkpoint}")
            if summary.get("split") != "val" or summary.get("images") != 1827:
                raise ValueError(f"Validation summary identity mismatch for {spec['arm']} seed {seed}")
            records.append({
                "arm": spec["arm"],
                "seed": seed,
                "imgsz": spec["imgsz"],
                "checkpoint": checkpoint.relative_to(PROJECT_ROOT).as_posix(),
                "checkpoint_sha256": checkpoint_sha,
                "run_state_sha256": digest(state_path),
                "validation_record_sha256": digest(validation),
                "validation_summary_sha256": digest(summary_path),
                "settings": _validation_settings(evaluation, spec["imgsz"]),
            })
    if len(records) != 9:
        raise ValueError("The final protocol must bind exactly nine checkpoints")
    return records


def seal() -> dict:
    if OUTPUT.exists():
        raise FileExistsError(f"Refusing to overwrite an existing final Test output: {OUTPUT}")
    release = pin_release(DATASET, EXPECTED_RELEASE)
    release_record = PROJECT_ROOT / "configs/datasets/DUT_Anti_UAV_Clean_v2.release.json"
    manifest_path = DATASET / "dataset_manifest.csv"
    test_rows = _test_rows()
    payload = {
        "schema_version": 1,
        "status": "SEALED_NOT_EVALUATED",
        "sealed_at_utc": _now(),
        "purpose": "One-shot locked final evaluation of the nine prespecified Clean_v2 detector checkpoints",
        "test_access_started": False,
        "dataset_release": release,
        "release_record_sha256": digest(release_record),
        "dataset_manifest_sha256": digest(manifest_path),
        "test_split": {
            "images": len(test_rows),
            "ground_truth_objects": sum(row["objects"] for row in test_rows),
            "size_counts": {
                size: sum(row["size_counts"][size] for row in test_rows)
                for size in ("Tiny", "Small", "Medium", "Large")
            },
            "test_rows": test_rows,
        },
        "checkpoint_selection": "All three fixed seeds; epoch-100 last.pt for every arm; no Test-based selection",
        "arms": _checkpoint_records(),
        "evaluation": {
            "split": "test",
            "prediction_confidence_floor": 0.001,
            "operating_confidence": 0.25,
            "nms_iou": 0.7,
            "matching_iou": 0.5,
            "max_detections": 300,
            "batch": 1,
            "rect": False,
            "augment": False,
            "agnostic_nms": False,
            "nms_enabled": True,
            "quantize": 32,
            "device": "0",
            "image_size_by_arm": {spec["arm"]: spec["imgsz"] for spec in ARMS},
            "size_bins": {
                "Tiny": "area < 1024 px^2",
                "Small": "1024 <= area < 9216 px^2",
                "Medium": "9216 <= area < 65536 px^2",
                "Large": "area >= 65536 px^2",
                "basis": "ground-truth box area in original image pixels",
            },
            "ap": "101-point precision envelope; IoU 0.50:0.05:0.95; score-ordered one-to-one matching; maxDet 300; not full COCO crowd/area-ignore evaluation",
            "summary": "Per-arm mean and sample SD (ddof=1) across the three fixed training seeds; no significance claim",
        },
        "environment": _installed_environment(),
        "source_sha256": _source_hashes(),
        "historical_exposure_note": (
            "This is the locked Clean_v2 Test holdout for these newly trained controlled runs, "
            "not a claim of independence from every historical project evaluation."
        ),
    }
    payload["lock_sha256"] = _canonical_sha(payload)
    OUTPUT.mkdir(parents=True)
    write_json(MANIFEST_PATH, payload)
    return {
        "status": payload["status"],
        "lock_sha256": payload["lock_sha256"],
        "checkpoints": len(payload["arms"]),
        "test_images": len(test_rows),
        "ground_truth_objects": payload["test_split"]["ground_truth_objects"],
        "test_images_opened": False,
        "manifest": str(MANIFEST_PATH),
    }


def _load_and_verify_lock() -> tuple[dict, list[dict]]:
    if not MANIFEST_PATH.is_file():
        raise FileNotFoundError("Run the seal step first; Test inference stays locked without a protocol manifest")
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    payload = dict(manifest)
    lock_sha = payload.pop("lock_sha256", None)
    if lock_sha != _canonical_sha(payload) or manifest.get("status") != "SEALED_NOT_EVALUATED":
        raise ValueError("Test manifest lock is invalid or has already left the sealed state")
    if manifest.get("source_sha256") != _source_hashes():
        raise ValueError("Evaluation code changed after sealing; do not run Test with altered code")
    if manifest.get("environment") != _installed_environment():
        raise ValueError("Evaluation environment changed after sealing")
    release = pin_release(DATASET, EXPECTED_RELEASE)
    if release != manifest["dataset_release"]:
        raise ValueError("Dataset release changed after the Test protocol was sealed")
    if digest(PROJECT_ROOT / "configs/datasets/DUT_Anti_UAV_Clean_v2.release.json") != manifest["release_record_sha256"]:
        raise ValueError("Dataset release record changed after sealing")
    if digest(DATASET / "dataset_manifest.csv") != manifest["dataset_manifest_sha256"]:
        raise ValueError("Dataset manifest changed after sealing")
    rows = _test_rows()
    if rows != manifest["test_split"]["test_rows"]:
        raise ValueError("Test membership or image/label identities changed after sealing")
    current_arms = _checkpoint_records()
    if current_arms != manifest["arms"]:
        raise ValueError("Checkpoint or Validation evidence changed after sealing")
    return manifest, current_arms


def _aggregate(per_seed: list[dict], output: Path) -> None:
    from .paper_common import SIZES

    rate_fields = ("precision", "recall", "mAP50", "mAP50_95", *(f"{s}_recall" for s in SIZES))
    count_fields = ("images", "GT", "TP", "FP", "FN", "FP_per_image")
    rows = []
    for row in per_seed:
        flat = {key: row[key] for key in ("arm", "seed", "images", "GT", "TP", "FP", "FN")}
        flat["FP_per_image"] = row["FP_per_image"]
        for metric in rate_fields:
            value = row[metric] if metric in row else row["recall_by_size"][metric.removesuffix("_recall")]["recall"]
            flat[f"{metric}_pct"] = None if value is None else value * 100
        rows.append(flat)
    fields = ["arm", "seed", "images", "GT", "TP", "FP", "FN", "FP_per_image"] + [
        f"{metric}_pct" for metric in rate_fields
    ]
    write_csv(output / "test_per_seed.csv", rows, fields)

    arm_rows = []
    for arm in (spec["arm"] for spec in ARMS):
        selected = [row for row in per_seed if row["arm"] == arm]
        if len(selected) != len(SEEDS) or {r["seed"] for r in selected} != set(SEEDS):
            raise ValueError(f"Missing one or more prespecified seeds for {arm}")
        result = {"arm": arm, "n_seeds": len(selected)}
        for metric in (*count_fields, *rate_fields):
            if metric in rate_fields:
                values = [
                    row[metric] if metric in row else row["recall_by_size"][metric.removesuffix("_recall")]["recall"]
                    for row in selected
                ]
                values = [value * 100 for value in values if value is not None]
                suffix = "_pct"
            else:
                values = [float(row[metric]) for row in selected]
                suffix = ""
            result[f"{metric}_mean{suffix}"] = statistics.mean(values)
            result[f"{metric}_sample_sd{suffix}"] = statistics.stdev(values) if len(values) > 1 else 0.0
        arm_rows.append(result)
    write_csv(output / "test_per_arm.csv", arm_rows, list(arm_rows[0]))

    size_rows = []
    subtype_rows = []
    no_detection_rows = []
    for row in per_seed:
        for size in ("Tiny", "Small", "Medium", "Large"):
            size_result = row["recall_by_size"][size]
            size_rows.append({
                "arm": row["arm"], "seed": row["seed"], "size": size,
                "GT": size_result["GT"], "TP": size_result["TP"], "FN": size_result["FN"],
                "recall_pct": None if size_result["recall"] is None else size_result["recall"] * 100,
            })
        for subtype, count in row["fp_subtype_counts"].items():
            subtype_rows.append({
                "arm": row["arm"], "seed": row["seed"], "fp_subtype": subtype, "count": count,
            })
        prediction_dir = output / "test_predictions" / f"{row['arm']}_seed_{row['seed']}"
        for image_row in read_csv(prediction_dir / "images.csv"):
            if int(image_row["raw_predictions"]) == 0:
                no_detection_rows.append({
                    "arm": row["arm"], "seed": row["seed"],
                    **{key: image_row[key] for key in ("image", "GT", "TP", "FP", "FN", "raw_predictions")},
                })
    write_csv(output / "test_recall_by_size.csv", size_rows,
              ["arm", "seed", "size", "GT", "TP", "FN", "recall_pct"])
    write_csv(output / "test_fp_subtypes.csv", subtype_rows,
              ["arm", "seed", "fp_subtype", "count"])
    write_csv(output / "test_no_detection_images.csv", no_detection_rows,
              ["arm", "seed", "image", "GT", "TP", "FP", "FN", "raw_predictions"])


def _write_report(output: Path, test_manifest: dict) -> None:
    arm_rows = read_csv(output / "test_per_arm.csv")
    lines = [
        "# Locked DUT Clean_v2 Test evaluation",
        "",
        f"- Protocol lock SHA-256: `{test_manifest['lock_sha256']}`",
        f"- Dataset release: `{test_manifest['dataset_release']['release_id']}`",
        f"- Test population: {test_manifest['test_split']['images']} images, "
        f"{test_manifest['test_split']['ground_truth_objects']} annotated UAVs.",
        "- Checkpoints: all nine frozen epoch-100 `last.pt` files; no seed was selected using Test.",
        "- Evaluator and settings are fixed in `test_manifest.json`; raw per-image predictions and hashes are retained.",
        "- Each arm reports mean and sample SD across three training seeds. Repeated seeds share the same Test images; "
        "this SD describes seed variability, not image-population uncertainty or statistical significance.",
        "- Test is a held-out Clean_v2 evaluation for these controlled runs, not an external benchmark and not a claim "
        "of independence from every historical project evaluation.",
        "- No Test images are identified as independently verified negative-only examples; FP/image is descriptive "
        "for this labeled population, not an operational false-alarm rate.",
        "- Semantic false-positive labels were not assigned by this evaluator.",
        "",
        "| Arm | Precision % | Recall % | mAP50 % | mAP50–95 % | Tiny recall % | Small recall % | Medium recall % | Large recall % | FP | FN |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    display = (
        ("precision", "precision_mean_pct"), ("recall", "recall_mean_pct"),
        ("mAP50", "mAP50_mean_pct"), ("mAP50_95", "mAP50_95_mean_pct"),
        ("Tiny_recall", "Tiny_recall_mean_pct"), ("Small_recall", "Small_recall_mean_pct"),
        ("Medium_recall", "Medium_recall_mean_pct"), ("Large_recall", "Large_recall_mean_pct"),
    )
    for row in arm_rows:
        cells = [row["arm"]]
        for _, mean_key in display:
            sd_key = mean_key.replace("_mean_", "_sample_sd_")
            cells.append(f"{float(row[mean_key]):.2f} ± {float(row[sd_key]):.2f}")
        cells.extend((f"{float(row['FP_mean']):.1f} ± {float(row['FP_sample_sd']):.1f}",
                      f"{float(row['FN_mean']):.1f} ± {float(row['FN_sample_sd']):.1f}"))
        lines.append("| " + " | ".join(cells) + " |")
    lines.extend([
        "",
        "The table reports mean ± sample SD across the three fixed seeds, not confidence intervals. "
        "Use `test_per_seed.csv` for every individual run and `test_no_detection_images.csv` for images "
        "without any prediction at the declared confidence floor.",
        "",
    ])
    (output / "test_validation_report.md").write_text("\n".join(lines), encoding="utf-8")


def evaluate_once() -> dict:
    manifest, arm_records = _load_and_verify_lock()
    state_path = OUTPUT / "execution_state.json"
    if state_path.exists():
        raise FileExistsError("Test execution was already started; this one-shot evaluation cannot be repeated")
    predictions_root = OUTPUT / "test_predictions"
    if predictions_root.exists():
        raise FileExistsError(f"Unexpected pre-existing prediction output: {predictions_root}")
    state = {
        "status": "RUNNING",
        "test_access_started": True,
        "lock_sha256": manifest["lock_sha256"],
        "started_at_utc": _now(),
        "completed_models": [],
        "dataset_verified_before": False,
        "dataset_verified_after": False,
    }
    write_json(state_path, state)
    try:
        from .paper_runner import configure_runtime
        from .paper_metrics import export_metrics
        from .yolo26_validation import targets_for
        from .dataset_snapshot import _annotations

        dataset_before = pin_release(DATASET, EXPECTED_RELEASE, full=True)
        if dataset_before != manifest["dataset_release"]:
            raise ValueError("Full frozen dataset verification differs from the sealed Test identity")
        state["dataset_verified_before"] = True
        state["dataset_identity_before"] = dataset_before
        write_json(state_path, state)
        configure_runtime()
        from ultralytics import YOLO

        data_rows = manifest["test_split"]["test_rows"]
        per_seed = []
        for spec in arm_records:
            arm = spec["arm"]
            seed = spec["seed"]
            checkpoint = PROJECT_ROOT / spec["checkpoint"]
            output = predictions_root / f"{arm}_seed_{seed}"
            output.mkdir(parents=True, exist_ok=False)
            run = {
                "status": "RUNNING", "arm": arm, "seed": seed, "split": "test",
                "checkpoint_sha256": spec["checkpoint_sha256"],
                "dataset_release": manifest["dataset_release"],
                "settings": spec["settings"], "started_at_utc": _now(),
            }
            write_json(output / "test_evaluation.json", run)
            print(f"Evaluating {arm} seed {seed} at imgsz={spec['imgsz']}", flush=True)
            model = YOLO(str(checkpoint))
            records = []
            for index, row in enumerate(data_rows, start=1):
                image_path = DATASET / row["image"]
                label_path = DATASET / row["label"]
                parsed, issues = _annotations(label_path)
                if issues:
                    raise ValueError(f"Test label audit failed for {row['label']}: {issues}")
                targets = targets_for(parsed, row["width"], row["height"])
                if len(targets) != row["objects"]:
                    raise ValueError(f"Test object count differs from sealed manifest: {row['label']}")
                result = model.predict(
                    str(image_path),
                    imgsz=spec["imgsz"],
                    conf=SETTINGS["prediction_conf"],
                    iou=SETTINGS["nms_iou"],
                    max_det=SETTINGS["max_det"],
                    batch=SETTINGS["batch"],
                    rect=SETTINGS["rect"],
                    augment=SETTINGS["augment"],
                    quantize=SETTINGS["quantize"],
                    agnostic_nms=SETTINGS["agnostic_nms"],
                    nms=SETTINGS["nms"],
                    device=SETTINGS["device"],
                    save=False,
                    save_txt=False,
                    save_crop=False,
                    verbose=False,
                )[0]
                if model.predictor.model.end2end:
                    raise ValueError("Inference resolved to NMS-free path despite the sealed NMS setting")
                boxes = result.boxes
                predictions = [
                    {"box": list(map(float, box)), "confidence": float(score), "class": int(cls)}
                    for box, score, cls in zip(
                        boxes.xyxy.cpu().tolist(), boxes.conf.cpu().tolist(), boxes.cls.cpu().tolist()
                    )
                ]
                records.append({
                    "image": row["filename"],
                    "split": "test",
                    "width": row["width"],
                    "height": row["height"],
                    "targets": targets,
                    "predictions": predictions,
                    "image_sha256": row["image_sha256"],
                    "label_sha256": row["label_sha256"],
                    "scene_group_id": row["scene_group_id"],
                    "negative_verified": False,
                })
                if index % 100 == 0:
                    print(f"  {arm} seed {seed}: {index}/{len(data_rows)} images", flush=True)
            if len(records) != len(data_rows):
                raise ValueError(f"Missing per-image records for {arm} seed {seed}")
            raw_path = output / "predictions.jsonl"
            with raw_path.open("w", encoding="utf-8") as handle:
                for record in records:
                    handle.write(json.dumps(record, allow_nan=False) + "\n")
            summary = export_metrics(
                output, records,
                confidence=SETTINGS["operating_conf"],
                matching_iou=SETTINGS["matching_iou"],
            )
            summary.update(
                arm=arm, seed=seed, split="test",
                dataset_release=manifest["dataset_release"],
                checkpoint_sha256=spec["checkpoint_sha256"],
                protocol_lock_sha256=manifest["lock_sha256"],
                imgsz=spec["imgsz"],
            )
            write_json(output / "summary.json", summary)
            run.update({
                "status": "COMPLETED",
                "images": len(records),
                "GT": summary["GT"],
                "raw_predictions_sha256": digest(raw_path),
                "summary_sha256": digest(output / "summary.json"),
                "finished_at_utc": _now(),
                "dataset_verified_after": None,
                "test_evaluated": True,
            })
            write_json(output / "test_evaluation.json", run)
            per_seed.append(summary)
            state["completed_models"].append({"arm": arm, "seed": seed, "summary_sha256": run["summary_sha256"]})
            state["updated_at_utc"] = _now()
            write_json(state_path, state)
            del model

        dataset_after = pin_release(DATASET, EXPECTED_RELEASE, full=True)
        if dataset_after != dataset_before:
            raise ValueError("Frozen Clean_v2 changed during the Test evaluation")
        state["dataset_verified_after"] = True
        state["dataset_identity_after"] = dataset_after
        _aggregate(per_seed, OUTPUT)
        _write_report(OUTPUT, manifest)
        artifacts = {}
        for path in sorted(OUTPUT.rglob("*")):
            if path.is_file() and path != state_path:
                artifacts[path.relative_to(OUTPUT).as_posix()] = digest(path)
        state.update({
            "status": "COMPLETED",
            "finished_at_utc": _now(),
            "artifacts_sha256": artifacts,
            "test_access_started": True,
        })
        write_json(state_path, state)
        return {
            "status": state["status"],
            "lock_sha256": manifest["lock_sha256"],
            "models_evaluated": len(per_seed),
            "test_images_per_model": len(data_rows),
            "results": str(OUTPUT),
        }
    except BaseException as exc:
        state.update({
            "status": "FAILED_TEST_CONSUMED",
            "finished_at_utc": _now(),
            "error": f"{type(exc).__name__}: {exc}",
            "test_access_started": True,
        })
        write_json(state_path, state)
        raise


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "evaluate"))
    args = parser.parse_args(argv)
    result = seal() if args.action == "seal" else evaluate_once()
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
