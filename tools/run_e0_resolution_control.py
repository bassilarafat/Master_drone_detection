"""Isolated, sealed E0@1280 lifecycle. Original v3 configs and outputs stay immutable."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from drone_detection.paper_common import allow_split, bootstrap, pin_release, write_json
bootstrap()
from drone_detection.yolo26_recovery import atomic_bytes, digest, event, latest, trainer_class, validate_resume

CONFIG = ROOT / "configs/paper/E0_1280_RESOLUTION_CONTROL_V2.json"
LOCK = ROOT / "configs/paper/E0_1280_RESOLUTION_CONTROL_V2_LOCK.json"
PREFLIGHT = ROOT / "06_results/e0_1280_optimizer_preflight_20261121_attempt2/preflight.json"


def now():
    return datetime.now(timezone.utc).isoformat()


def validate_settings(config, base):
    expected = deepcopy(base["train"])
    expected["imgsz"] = 1280
    if config["train"] != expected:
        raise ValueError("Only imgsz may differ from sealed v3 training settings")
    expected_eval = deepcopy(base["evaluation"])
    expected_eval["imgsz"] = 1280
    if config["evaluation"] != expected_eval:
        raise ValueError("Only imgsz may differ from the v3 evaluator settings")
    if config["seeds"] != [17, 42, 123] or config["architecture"] != "E0":
        raise ValueError("Architecture/seed plan differs")
    if config["output_root"] != "04_experiments/controlled_yolo26_resolution_v1/E0_Y26_1280":
        raise ValueError("Isolated resolution output root differs")


def preflight_passes(report):
    required = ("actual_amp", "optimizer_update", "optimizer_state_restored", "checkpoint_reloaded",
                "scaler_scheduler_restored", "initialization", "finite_parameters", "headroom",
                "fixed_train_val_subset", "dataset_unchanged")
    if report.get("status") != "PASS" or any(report.get("checks", {}).get(key) is not True for key in required):
        raise ValueError("Actual AMP/optimizer/resume/memory preflight is incomplete")
    if report.get("test_inference_performed") is not False or len(report["stages"]) != 2:
        raise ValueError("Invalid preflight scope")
    if any(min(stage["allocated_headroom_bytes"], stage["reserved_headroom_bytes"]) < 512*1024*1024 for stage in report["stages"]):
        raise ValueError("Insufficient allocated/reserved memory margin")


def load(seed=17, *, split="val", locked=True):
    allow_split(split)
    if type(seed) is not int or seed not in (17, 42, 123):
        raise ValueError("Seed outside prospective plan")
    from drone_detection.yolo26_workflow import check, verify_seal
    cfg, base, protocol = check("E0", seed)
    verify_seal()
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    validate_settings(config, base)
    if config["source_lock_sha256"] != digest(ROOT / "configs/paper/YOLO26_LAPTOP_V3_LOCK.json"):
        raise ValueError("Source lock changed")
    c = deepcopy(base)
    c.update(train=config["train"], evaluation=config["evaluation"], output_root=config["output_root"])
    identity = dict(arm="E0_Y26_1280", seed=seed, configuration_sha256=digest(CONFIG),
                    dataset_release=c["dataset"]["release_id"], model_architecture_sha256=c["model"]["sha256"],
                    initialization_donor_sha256=c["initialization"]["sha256"],
                    initialization_policy="pinned_public_backbone_transfer_modules0..10")
    if locked:
        lock = json.loads(LOCK.read_text(encoding="utf-8"))
        if lock["configuration_sha256"] != identity["configuration_sha256"]:
            raise ValueError("Resolution configuration changed after sealing")
        for name, value in lock["sha256"].items():
            if digest(ROOT / name) != value:
                raise ValueError("Sealed resolution input changed: "+name)
        preflight_passes(json.loads(PREFLIGHT.read_text()))
    return config, c, identity


def seal():
    config, c, _ = load(locked=False)
    report = json.loads(PREFLIGHT.read_text())
    preflight_passes(report)
    plan = PREFLIGHT.parent / "plan.json"
    if digest(plan) != report["plan_sha256"]:
        raise ValueError("Preflight plan changed")
    if json.loads(plan.read_text())["training"] != c["train"]:
        raise ValueError("Preflight did not test the exact training settings")
    sources = [CONFIG, PREFLIGHT, plan, PREFLIGHT.parent / "fixture_provenance.json", Path(__file__),
               PREFLIGHT.parent / "state_restore_witness.json",
               ROOT / "tools/preflight_e0_resolution_optimizer.py",
               ROOT / "tests/test_resolution_control.py", ROOT / "06_results/e0_1280_runner_checks_20261121.log",
               ROOT / "configs/paper/YOLO26_LAPTOP_V3_LOCK.json"]
    for relative, value in json.loads(plan.read_text())["implementation_sha256"].items():
        if digest(ROOT / relative) != value:
            raise ValueError("Preflight implementation changed after testing")
    pin_release(ROOT / c["dataset"]["path"], c["dataset"], full=True)
    lock = dict(status="SEALED", sealed_at_utc=now(), configuration_sha256=digest(CONFIG),
                purpose="Prospective resolution-only control; original three-seed v3 evidence preserved",
                sha256={p.relative_to(ROOT).as_posix(): digest(p) for p in sources}, test_locked=True)
    with LOCK.open("x", encoding="utf-8") as handle:
        json.dump(lock, handle, indent=2)
    return lock


def execute(seed, resume=False):
    config, c, ident = load(seed)
    base = ROOT / c["output_root"] / f"seed_{seed}"
    if not resume:
        base.mkdir(parents=True, exist_ok=False)
    if not base.is_dir():
        raise FileNotFoundError("No exact run for resume")
    import msvcrt
    with (base / "process.lock").open("a+b") as handle:
        if handle.tell() == 0:
            handle.write(b"0")
            handle.flush()
        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        return fit(c, ident, base, resume)


def fit(c, ident, base, resume):
    from drone_detection.paper_runner import configure_runtime, training_view
    from drone_detection.training import _without_snapshot_cache_writes
    configure_runtime()
    import torch
    from ultralytics import YOLO
    dataset = ROOT / c["dataset"]["path"]
    before = pin_release(dataset, c["dataset"], full=True)
    cp, saved = None, None
    if resume:
        if json.loads((base / "session_identity.json").read_text()) != ident:
            raise ValueError("Resume identity differs")
        cp, saved, errors = latest(base, ident)
        validate_resume(saved, c["train"])
        event(base, "resume", completed_epoch=saved["epoch"]+1, checkpoint_sha256=digest(cp), invalid_candidates=errors)
        canonical = base / "run/weights/last.pt"
        if cp != canonical:
            atomic_bytes(canonical, cp.read_bytes())
            event(base, "canonical_checkpoint_repaired", source=str(cp))
        if saved.get("train_results"):
            import pandas as pd
            atomic_bytes(base / ("results.before_resume_"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")+".csv"), (base / "run/results.csv").read_bytes())
            atomic_bytes(base / "run/results.csv", pd.DataFrame(saved["train_results"]).to_csv(index=False).encode())
        data = base / "runtime_data/data.yaml"
    else:
        data, _ = training_view(c, ident["seed"])
        write_json(base / "session_identity.json", ident)
        from drone_detection.yolo26_workflow import environment
        event(base, "fresh_start", identity=ident, resolution_control=True, environment=environment())
    request = base / "PAUSE_REQUESTED"
    if request.exists():
        request.unlink()
    record = dict(status="STARTING", identity=ident, started_at_utc=now(), test_evaluated=False,
                  dataset_verified_before=True, dataset_verified_after=False, imgsz=1280,
                  physical_batch=4, gradient_accumulation=4)

    def publish():
        atomic_bytes(base / "state.json", (json.dumps(record, indent=2)+"\n").encode())

    base_trainer = trainer_class(c, base, ident, resume, saved)

    class ResolutionTrainer(base_trainer):
        def _setup_train(self):
            super()._setup_train()
            if len(self.train_loader.dataset) != 6299 or len(self.test_loader.dataset) != 1827:
                raise ValueError("Wrong Train/Validation population")
            if self.args.imgsz != 1280 or self.batch_size != 4:
                raise ValueError("Resolution/batch changed")
            event(base, "runtime_verified", train_images=6299, validation_images=1827, amp=bool(self.amp), accumulation=self.accumulate)

    model = YOLO(str(cp) if resume else str(ROOT / c["model"]["path"]))
    def progress(trainer):
        record.update(status="TRAINING", last_completed_epoch=trainer.epoch+1,
                      optimizer_steps=trainer.controlled_optimizer_steps,
                      updated_at_utc=now(), peak_allocated_bytes=torch.cuda.max_memory_allocated())
        publish()
        if request.exists():
            trainer.stop = True
    model.add_callback("on_fit_epoch_end", progress)
    publish()
    try:
        with _without_snapshot_cache_writes(dataset):
            model.train(trainer=ResolutionTrainer, **dict(c["train"], seed=ident["seed"], data=str(data), project=str(base), name="run", exist_ok=resume, resume=str(cp) if resume else False))
        record["status"] = "COMPLETED" if record.get("last_completed_epoch") == 100 else "PAUSED"
        event(base, record["status"].lower(), last_completed_epoch=record.get("last_completed_epoch"))
        if record["status"] == "COMPLETED":
            from drone_detection.yolo26_validation import evaluate_validation
            record["summary"] = evaluate_validation(c, base / "run/weights/last.pt", base, dict(seed=ident["seed"]))
    except BaseException as exc:
        record.update(status="INTERRUPTED_OR_FAILED", error=f"{type(exc).__name__}: {exc}")
        event(base, "interruption", error=str(exc))
        raise
    finally:
        try:
            if pin_release(dataset, c["dataset"], full=True) != before:
                raise ValueError("Dataset changed")
            record["dataset_verified_after"] = True
        except BaseException:
            record.update(status="FAILED_DATASET_INTEGRITY", dataset_verified_after=False)
            raise
        finally:
            record["updated_at_utc"] = now()
            publish()
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["check", "seal", "start", "resume", "pause"], default="check")
    parser.add_argument("--seed", choices=[17, 42, 123], type=int, default=17)
    parser.add_argument("--split", default="val")
    args = parser.parse_args()
    allow_split(args.split)
    if args.mode == "seal":
        result = seal()
    elif args.mode in ("start", "resume"):
        result = execute(args.seed, args.mode == "resume")
    else:
        config, c, ident = load(args.seed)
        if args.mode == "pause":
            base = ROOT / c["output_root"] / f"seed_{args.seed}"
            if not (base / "state.json").is_file():
                raise ValueError("No active run")
            (base / "PAUSE_REQUESTED").touch()
            result = dict(status="PAUSE_REQUESTED_AT_EPOCH_BOUNDARY")
        else:
            result = dict(status="VALIDATED_DRY_RUN", identity=ident, training_started=False, train=c["train"])
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
