"""Execution-only E0@1280 AMP, optimizer-state and resume check; never Test inference."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import gc
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from drone_detection.paper_common import bootstrap, pin_release, read_csv, write_json
bootstrap()
from drone_detection.paper_runner import configure_runtime
from drone_detection.yolo26_workflow import check, verify_seal
from drone_detection.yolo26_recovery import checkpoint, digest, latest, trainer_class, validate_resume


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    assert output.is_relative_to(ROOT / "06_results")
    output.mkdir(parents=True, exist_ok=False)
    configure_runtime()
    import torch
    from ultralytics import YOLO
    import yaml

    cfg, original, protocol = check("E0", 17)
    verify_seal()
    c = deepcopy(original)
    c["train"]["imgsz"] = 1280
    c["evaluation"]["imgsz"] = 1280
    dataset = ROOT / c["dataset"]["path"]
    plan = dict(schema_version=1, written_at_utc=datetime.now(timezone.utc).isoformat(),
                purpose="Execution-only fixed-subset memory, actual AMP optimizer and epoch-boundary resume check",
                source_lock="configs/paper/YOLO26_LAPTOP_V3_LOCK.json",
                source_lock_sha256=digest(ROOT / "configs/paper/YOLO26_LAPTOP_V3_LOCK.json"),
                training=c["train"], evaluation=c["evaluation"], seed=17,
                selection="32 highest-object-count Train images (ties by path), plus first 96 remaining Train paths; first 4 Val paths",
                execution_epochs="Epoch 1, then epoch 2 after reload; 100-epoch scheduler retained",
                minimum_allocated_and_reserved_headroom_bytes=512*1024*1024,
                hard_gates=["finite loss and parameters", "observed CUDA autocast and float16 convolution", "actual MuSGD updates and nonempty state", "state restores at epoch 2", "exact shared initialization", "no Test inference", "512MiB allocated and reserved headroom"],
                evidence_level="DIAGNOSTIC", outcome_selection=False, official_training=False,
                implementation_sha256={str(Path(__file__).relative_to(ROOT)).replace("\\", "/"): digest(__file__)})
    write_json(output / "plan.json", plan)
    before = pin_release(dataset, c["dataset"], full=True)
    rows = read_csv(dataset / "dataset_manifest.csv")
    train = [r for r in rows if r["new_split"] == "train"]
    dense = sorted(train, key=lambda r: (-int(r["objects"]), r["new_relative_image"]))[:32]
    used = {r["new_relative_image"] for r in dense}
    selected = dense + sorted([r for r in train if r["new_relative_image"] not in used], key=lambda r: r["new_relative_image"])[:96]
    val = sorted([r for r in rows if r["new_split"] == "val"], key=lambda r: r["new_relative_image"])[:4]
    provenance = dict(train=selected, val=val, test_payload_decoded=False, selection=plan["selection"])
    write_json(output / "fixture_provenance.json", provenance)
    for split, subset in [("train", selected), ("val", val)]:
        images, labels = output / "fixture/images" / split, output / "fixture/labels" / split
        images.mkdir(parents=True)
        labels.mkdir(parents=True)
        for i, row in enumerate(subset):
            source_image, source_label = dataset / row["new_relative_image"], dataset / row["new_relative_label"]
            assert digest(source_image) == row["image_sha256"] and digest(source_label) == row["label_sha256"]
            shutil.copyfile(source_image, images / f"{i:03}.jpg")
            shutil.copyfile(source_label, labels / f"{i:03}.txt")
    data = output / "fixture/data.yaml"
    data.write_text(yaml.safe_dump(dict(path=str(output / "fixture"), train="images/train", val="images/val", nc=1, names={0: "UAV"})), encoding="utf-8")
    ident = dict(arm="E0_1280_EXECUTION_PREFLIGHT", seed=17,
                 configuration_sha256=digest(output / "plan.json"), dataset_release="FIXED_SUBSET_EXECUTION_ONLY",
                 model_architecture_sha256=c["model"]["sha256"], initialization_donor_sha256=c["initialization"]["sha256"])
    report = dict(status="RUNNING", started_at_utc=datetime.now(timezone.utc).isoformat(),
                  plan_sha256=digest(output / "plan.json"), test_inference_performed=False,
                  full_research_training_started=False, stages=[], checks={},
                  old_preflight_interpretation="Old script assigned args.amp but contained no autocast or scaler/optimizer update; its measurements were not actual AMP optimizer-state peaks.")
    props = torch.cuda.get_device_properties(0)
    report.update(gpu=props.name, gpu_vram_bytes=props.total_memory)
    write_json(output / "preflight.json", report)
    state, cp = None, None
    try:
        for stage in (0, 1):
            observations = dict(autocast_train_forwards=0, fp16_conv_outputs=0, finite_losses=0)
            base_trainer = trainer_class(c, output, ident, bool(stage), state)

            class ObservedTrainer(base_trainer):
                def _setup_train(self):
                    super()._setup_train()
                    assert len(self.train_loader.dataset) == 128 and len(self.test_loader.dataset) == 4
                    assert self.batch_size == 4 and self.accumulate == 4 and self.amp
                    def forward_check(model, inputs):
                        if model.training:
                            assert torch.is_autocast_enabled("cuda")
                            observations["autocast_train_forwards"] += 1
                    def convolution_check(module, inputs, result):
                        if module.training:
                            assert result.dtype == torch.float16
                            observations["fp16_conv_outputs"] += 1
                    self.model.register_forward_pre_hook(forward_check)
                    self.model.model[0].conv.register_forward_hook(convolution_check)

                def optimizer_step(self):
                    assert torch.isfinite(self.loss).all()
                    observations["finite_losses"] += 1
                    return super().optimizer_step()

            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()
            model = YOLO(str(cp) if stage else str(ROOT / c["model"]["path"]))
            model.add_callback("on_fit_epoch_end", lambda trainer: setattr(trainer, "stop", True))
            model.train(trainer=ObservedTrainer, **dict(c["train"], seed=17, data=str(data), project=str(output), name="run", exist_ok=bool(stage), resume=str(cp) if stage else False))
            allocated, reserved = torch.cuda.max_memory_allocated(), torch.cuda.max_memory_reserved()
            cp, saved, _ = latest(output, ident)
            assert saved["epoch"] == stage
            assert saved["optimizer"]["state"] and saved["controlled_optimizer_steps"] > 0
            assert saved["scaler"] and saved["controlled_scheduler"]
            assert observations["autocast_train_forwards"] and observations["fp16_conv_outputs"]
            assert all(torch.isfinite(v).all() for v in saved["controlled_live_model_state"].values() if v.is_floating_point())
            if stage:
                assert saved["controlled_optimizer_steps"] > state["controlled_optimizer_steps"]
                events = [json.loads(p.read_text()) for p in (output / "events").glob("*.json")]
                restored = [e for e in events if e["event"] == "training_state_restored"]
                assert len(restored) == 1 and restored[0]["start_epoch"] == 2 and restored[0]["optimizer_state_entries"] > 0
                report["restored_state"] = restored[0]
            assert validate_resume(saved, c["train"]) == stage+1
            stage_report = dict(stage="resumed_epoch_2" if stage else "fresh_epoch_1", completed_epoch=stage+1,
                                optimizer_steps=saved["controlled_optimizer_steps"], optimizer_state_entries=len(saved["optimizer"]["state"]),
                                checkpoint=cp.relative_to(ROOT).as_posix(), checkpoint_sha256=digest(cp),
                                peak_allocated_bytes=allocated, peak_reserved_bytes=reserved,
                                allocated_headroom_bytes=props.total_memory-allocated,
                                reserved_headroom_bytes=props.total_memory-reserved, observations=observations)
            report["stages"].append(stage_report)
            write_json(output / "preflight.json", report)
            del model
            state = saved
            gc.collect()
            torch.cuda.empty_cache()
        initialization = json.loads((output / "run/initialization.json").read_text())
        assert initialization["loaded_tensors"] == 240
        assert initialization["backbone_tensor_sha256"] == cfg["initialization"]["source_backbone_sha256"]
        required = plan["minimum_allocated_and_reserved_headroom_bytes"]
        margin_ok = all(min(s["allocated_headroom_bytes"], s["reserved_headroom_bytes"]) >= required for s in report["stages"])
        report["checks"].update(actual_amp=True, optimizer_update=True, optimizer_state_restored=True,
                                checkpoint_reloaded=True, scaler_scheduler_restored=True, initialization=True,
                                finite_parameters=True, headroom=margin_ok, fixed_train_val_subset=True)
        report["status"] = "PASS" if margin_ok else "INSUFFICIENT_OPERATIONAL_MARGIN"
    except BaseException as exc:
        report.update(status="FAIL", error=f"{type(exc).__name__}: {exc}")
        raise
    finally:
        try:
            assert pin_release(dataset, c["dataset"], full=True) == before
            report["checks"]["dataset_unchanged"] = True
        finally:
            report["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
            write_json(output / "preflight.json", report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
