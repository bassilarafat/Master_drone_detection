"""Follow-up study runner (2026-12-15): arm E4-P2T, E0@1024 and scene-group leakage injection.

Protocol: docs/FOLLOWUP_P2T_LEAKAGE_INJECTION_PROTOCOL_20261215.md
Config:   configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215.json
Lock:     configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215_LOCK.json

Modes:
  check   validate one (arm, level, seed) cell against the lock; never trains.
  seal    write the lock once (refuses to overwrite).
  start   train one planned cell (laptop reference GPU only), then evaluate on Validation.
  resume  continue an interrupted cell from its own checkpoint.
  pause   request a stop at the next epoch boundary.
  prune   after a COMPLETED + evaluated run, hash and delete epoch checkpoints 0..98.

Isolation: sealed v3/E0@1280 sources are imported, never edited. Test is never read:
the Test guard runs before any file access, the injection plan contains no Test rows,
and training/evaluation lists are built only from Train/Validation rows.
"""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from drone_detection.paper_common import allow_split, bootstrap, pin_release, read_csv, write_json  # noqa: E402
bootstrap()
from drone_detection.yolo26_recovery import atomic_bytes, digest, event, latest, trainer_class, validate_resume  # noqa: E402

CONFIG = ROOT / "configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215.json"
LOCK = ROOT / "configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215_LOCK.json"
PROTOCOL = ROOT / "docs/FOLLOWUP_P2T_LEAKAGE_INJECTION_PROTOCOL_20261215.md"
MANIFEST = ROOT / "configs/paper/followup_20261215/injection_manifest.csv"
PLAN_SUMMARY = ROOT / "configs/paper/followup_20261215/injection_plan.json"
SEEDS = (17, 42, 123)
MIB = 1024 * 1024
SEALED_INPUTS = [
    "configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215.json",
    "docs/FOLLOWUP_P2T_LEAKAGE_INJECTION_PROTOCOL_20261215.md",
    "configs/paper/yolo26s-p2tconv-paper.yaml",
    "configs/paper/followup_20261215/injection_manifest.csv",
    "configs/paper/followup_20261215/injection_plan.json",
    "src/drone_detection/leakage_injection.py",
    "tools/build_leakage_injection_sets.py",
    "tools/run_followup_p2t_leakage.py",
    "tests/test_followup_p2t_leakage.py",
    "configs/paper/YOLO26_LAPTOP_V3_LOCK.json",
    "configs/paper/E0_1280_RESOLUTION_CONTROL_V2.json",
]


def now():
    return datetime.now(timezone.utc).isoformat()


def planned(config, arm, level):
    cell = [arm, level]
    if cell not in config["plan"]:
        raise ValueError(f"Cell {arm} @ level {level} is not in the pre-registered run plan")
    return cell


def validate_settings(config, base_train, base_eval, arm):
    """Only imgsz (per arm) and the training list (per level) may differ from sealed v3."""
    spec = config["arms"][arm]
    train = deepcopy(base_train)
    train["imgsz"] = spec["imgsz"]
    evaluation = deepcopy(base_eval)
    evaluation["imgsz"] = spec["imgsz"]
    if config["seeds"] != list(SEEDS):
        raise ValueError("Seed plan differs from 17/42/123")
    if spec["architecture"] not in ("E0", "E1", "E4") or spec["base_arm"] not in ("E0", "E1"):
        raise ValueError("Unknown architecture")
    if not config["output_root"].startswith("04_experiments/followup_20261215"):
        raise ValueError("Follow-up output root differs")
    if base_train.get("save_period") != 1 or base_train.get("patience") != 0 or base_train.get("batch") != 4:
        raise ValueError("Sealed v3 recipe not as expected")
    return train, evaluation


def run_dir(config, arm, level, seed):
    return ROOT / config["output_root"] / arm / f"L{level}" / f"seed_{seed}"


def load(arm, level, seed, *, split="val", locked=True):
    allow_split(split)  # Test guard precedes every file read.
    if type(seed) is not int or seed not in SEEDS:
        raise ValueError("Seed outside prospective plan")
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    if arm not in config["arms"]:
        raise ValueError("Unknown arm")
    planned(config, arm, level)
    from drone_detection.yolo26_workflow import check, verify_seal
    spec = config["arms"][arm]
    _, base, _ = check(spec["base_arm"], seed)
    verify_seal()
    if config["source_lock_sha256"] != digest(ROOT / config["source_lock"]):
        raise ValueError("Source v3 lock changed")
    train, evaluation = validate_settings(config, base["train"], base["evaluation"], arm)
    model = spec["model"]
    if digest(ROOT / model["path"]) != model["sha256"]:
        raise ValueError("Model definition changed: " + model["path"])
    c = deepcopy(base)
    c.update(train=train, evaluation=evaluation, architecture=spec["architecture"], model=model,
             experiment_id=f"followup_20261215_{arm}_L{level}",
             output_root=str(Path(config["output_root"]) / arm / f"L{level}"))
    manifest_sha = digest(MANIFEST)
    identity = dict(study="followup_p2t_leakage_20261215", arm=arm, level=level, seed=seed,
                    configuration_sha256=digest(CONFIG), injection_manifest_sha256=manifest_sha,
                    dataset_release=c["dataset"]["release_id"], model_architecture_sha256=model["sha256"],
                    imgsz=spec["imgsz"], initialization_donor_sha256=c["initialization"]["sha256"],
                    initialization_policy="pinned_public_backbone_transfer_modules0..10")
    if locked:
        lock = json.loads(LOCK.read_text(encoding="utf-8"))
        if lock.get("status") != "SEALED":
            raise ValueError("Follow-up study is not sealed")
        for name, value in lock["sha256"].items():
            if digest(ROOT / name) != value:
                raise ValueError("Sealed follow-up input changed: " + name)
    return config, c, identity


def level_view(c, level, base):
    """Write absolute Train/Validation lists for one level; Test rows are never selected."""
    from drone_detection.leakage_injection import level_lists
    import yaml
    dataset = ROOT / c["dataset"]["path"]
    records = read_csv(MANIFEST)
    test_hashes = {r["image_sha256"] for r in read_csv(dataset / "dataset_manifest.csv") if r["new_split"] == "test"}
    if any(r["image_sha256"] in test_hashes or r["new_split"] not in ("train", "val") for r in records):
        raise ValueError("Injection manifest contains a Test image")
    train, _, validation = level_lists(records, level)
    view = base / "runtime_data"
    if view.exists():
        raise FileExistsError("A training view already exists; never overwrite a run")
    view.mkdir(parents=True)
    for split, names in (("train", train), ("val", validation)):
        (view / f"{split}.txt").write_text("\n".join(str(dataset / n) for n in names) + "\n", encoding="utf-8")
    data = dict(path=str(view), train=str(view / "train.txt"), val=str(view / "val.txt"), nc=1, names={0: "UAV"})
    path = view / "data.yaml"
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    write_json(view / "view_identity.json", dict(level=level, train_images=len(train), validation_images=len(validation),
                                                 train_list_sha256=digest(view / "train.txt"),
                                                 val_list_sha256=digest(view / "val.txt"),
                                                 injection_manifest_sha256=digest(MANIFEST), test_rows=0))
    return path, len(train), len(validation)


def hardware_guard(config):
    import torch
    name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
    if name != config["reference_hardware"]["gpu"]:
        raise ValueError(f"GPU {name!r} differs from the reference laptop GPU; HPC execution needs a protocol "
                         "amendment with the pre-registered parity run (protocol section C.4)")
    return name


def execute(arm, level, seed, resume=False):
    config, c, ident = load(arm, level, seed)
    hardware_guard(config)
    base = run_dir(config, arm, level, seed)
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
        return fit(config, c, ident, base, resume)


def fit(config, c, ident, base, resume):
    from drone_detection.paper_runner import configure_runtime
    from drone_detection.training import _without_snapshot_cache_writes
    configure_runtime()
    import torch
    from ultralytics import YOLO
    dataset = ROOT / c["dataset"]["path"]
    before = pin_release(dataset, c["dataset"], full=True)
    expected_train, expected_val = config["training_images"], config["validation_images"]
    cp, saved = None, None
    if resume:
        if json.loads((base / "session_identity.json").read_text()) != ident:
            raise ValueError("Resume identity differs")
        cp, saved, errors = latest(base, ident)
        validate_resume(saved, c["train"])
        event(base, "resume", completed_epoch=saved["epoch"] + 1, checkpoint_sha256=digest(cp), invalid_candidates=errors)
        canonical = base / "run/weights/last.pt"
        if cp != canonical:
            atomic_bytes(canonical, cp.read_bytes())
            event(base, "canonical_checkpoint_repaired", source=str(cp))
        if saved.get("train_results"):
            import pandas as pd
            atomic_bytes(base / ("results.before_resume_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f") + ".csv"),
                         (base / "run/results.csv").read_bytes())
            atomic_bytes(base / "run/results.csv", pd.DataFrame(saved["train_results"]).to_csv(index=False).encode())
        data = base / "runtime_data/data.yaml"
    else:
        data, n_train, n_val = level_view(c, ident["level"], base)
        if (n_train, n_val) != (expected_train, expected_val):
            raise ValueError("Level view has the wrong Train/Validation population")
        write_json(base / "session_identity.json", ident)
        from drone_detection.yolo26_workflow import environment
        event(base, "fresh_start", identity=ident, followup_study=True, environment=environment())
    request = base / "PAUSE_REQUESTED"
    if request.exists():
        request.unlink()
    record = dict(status="STARTING", identity=ident, started_at_utc=now(), test_evaluated=False,
                  dataset_verified_before=True, dataset_verified_after=False,
                  imgsz=c["train"]["imgsz"], physical_batch=4, gradient_accumulation=4)

    def publish():
        atomic_bytes(base / "state.json", (json.dumps(record, indent=2) + "\n").encode())

    base_trainer = trainer_class(c, base, ident, resume, saved)

    class FollowupTrainer(base_trainer):
        def _setup_train(self):
            super()._setup_train()
            if len(self.train_loader.dataset) != expected_train or len(self.test_loader.dataset) != expected_val:
                raise ValueError("Wrong Train/Validation population")
            if self.args.imgsz != c["train"]["imgsz"] or self.batch_size != 4:
                raise ValueError("Resolution/batch changed")
            event(base, "runtime_verified", train_images=expected_train, validation_images=expected_val,
                  amp=bool(self.amp), accumulation=self.accumulate)

    model = YOLO(str(cp) if resume else str(ROOT / c["model"]["path"]))
    minimum = config["memory_headroom_min_mib"] * MIB

    def progress(trainer):
        total = torch.cuda.get_device_properties(0).total_memory
        peak = torch.cuda.max_memory_reserved()
        record.update(status="TRAINING", last_completed_epoch=trainer.epoch + 1,
                      optimizer_steps=trainer.controlled_optimizer_steps, updated_at_utc=now(),
                      peak_allocated_bytes=torch.cuda.max_memory_allocated(), peak_reserved_bytes=peak,
                      reserved_headroom_bytes=total - peak)
        publish()
        if total - peak < minimum:
            event(base, "stopping_rule_memory_headroom", headroom_bytes=total - peak)
            record["stopping_rule"] = "memory_headroom_below_minimum"
            trainer.stop = True
        if request.exists():
            trainer.stop = True
    model.add_callback("on_fit_epoch_end", progress)
    publish()
    try:
        with _without_snapshot_cache_writes(dataset):
            model.train(trainer=FollowupTrainer, **dict(c["train"], seed=ident["seed"], data=str(data), project=str(base),
                                                       name="run", exist_ok=resume, resume=str(cp) if resume else False))
        record["status"] = "COMPLETED" if record.get("last_completed_epoch") == 100 else "PAUSED"
        if record.get("stopping_rule"):
            record["status"] = "STOPPED_BY_PROTOCOL_RULE"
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


def prune_candidates(weights, last_epoch=99):
    """Epoch checkpoints that may be pruned: epoch0..epoch98 (epoch99 == last.pt is kept)."""
    out = []
    for p in sorted(Path(weights).glob("epoch*.pt")):
        try:
            n = int(p.stem[len("epoch"):])
        except ValueError:
            continue
        if n < last_epoch:
            out.append(p)
    return out


def prune(arm, level, seed):
    config, _, ident = load(arm, level, seed)
    base = run_dir(config, arm, level, seed)
    state = json.loads((base / "state.json").read_text())
    evaluation = json.loads((base / "evaluation/val/evaluation.json").read_text())
    if state.get("status") != "COMPLETED" or evaluation.get("status") != "COMPLETED":
        raise ValueError("Only a completed, evaluated run may be pruned")
    weights = base / "run/weights"
    if not (weights / "last.pt").is_file() or not (weights / "epoch99.pt").is_file():
        raise ValueError("last.pt/epoch99.pt missing; refusing to prune")
    victims = prune_candidates(weights)
    record = dict(pruned_at_utc=now(), identity=ident, kept=["last.pt", "epoch99.pt", "best.pt"],
                  last_sha256=digest(weights / "last.pt"),
                  pruned={p.name: digest(p) for p in victims})
    out = base / "pruned_checkpoints.json"
    with out.open("x", encoding="utf-8") as handle:
        json.dump(record, handle, indent=2)
    for p in victims:
        p.unlink()
    event(base, "pruned_epoch_checkpoints", count=len(victims), record=str(out))
    return dict(status="PRUNED", count=len(victims), record=str(out))


def seal():
    if LOCK.exists():
        raise FileExistsError("Never overwrite the follow-up lock; write a new version")
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    for arm, level in config["plan"]:
        load(arm, level, 17, locked=False)
    from drone_detection.leakage_injection import verify_plan
    dataset = ROOT / config["dataset_release"]["path"]
    pin_release(dataset, config["dataset_release"], full=True)
    test_hashes = {r["image_sha256"] for r in read_csv(dataset / "dataset_manifest.csv") if r["new_split"] == "test"}
    summary = json.loads(PLAN_SUMMARY.read_text(encoding="utf-8"))
    verify_plan(read_csv(MANIFEST), summary, test_hashes=test_hashes)
    lock = dict(status="SEALED", sealed_at_utc=now(), configuration_sha256=digest(CONFIG),
                purpose="Follow-up study: E4-P2T and E0@1024 at level 0; scene-group leakage injection 20/40/60/80%",
                sha256={name: digest(ROOT / name) for name in SEALED_INPUTS},
                runs_started_before_seal=False, test_locked=True, test_inference_allowed=False)
    with LOCK.open("x", encoding="utf-8") as handle:
        json.dump(lock, handle, indent=2)
        handle.write("\n")
    return lock


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mode", choices=["check", "seal", "start", "resume", "pause", "prune"], default="check")
    parser.add_argument("--arm", default="E4_P2T_960")
    parser.add_argument("--level", type=int, default=0)
    parser.add_argument("--seed", choices=SEEDS, type=int, default=17)
    parser.add_argument("--split", default="val")
    args = parser.parse_args()
    allow_split(args.split)
    if args.mode == "seal":
        result = seal()
    elif args.mode in ("start", "resume"):
        result = execute(args.arm, args.level, args.seed, args.mode == "resume")
    elif args.mode == "prune":
        result = prune(args.arm, args.level, args.seed)
    else:
        config, c, ident = load(args.arm, args.level, args.seed)
        if args.mode == "pause":
            base = run_dir(config, args.arm, args.level, args.seed)
            if not (base / "state.json").is_file():
                raise ValueError("No active run")
            (base / "PAUSE_REQUESTED").touch()
            result = dict(status="PAUSE_REQUESTED_AT_EPOCH_BOUNDARY")
        else:
            result = dict(status="VALIDATED_DRY_RUN", identity=ident, training_started=False, train=c["train"])
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
