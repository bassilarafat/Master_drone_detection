"""Safety and isolation checks for the prospective E0 resolution extension."""
from copy import deepcopy
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("resolution_runner", ROOT / "tools/run_e0_resolution_control.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class ResolutionControlTests(unittest.TestCase):
    def settings(self):
        base = dict(train=dict(imgsz=960, batch=4, amp=True, nbs=16), evaluation=dict(imgsz=960, nms=True))
        config = dict(train=dict(base["train"], imgsz=1280), evaluation=dict(base["evaluation"], imgsz=1280),
                      architecture="E0", seeds=[17, 42, 123],
                      output_root="04_experiments/controlled_yolo26_resolution_v1/E0_Y26_1280")
        return base, config

    def test_extra_training_or_evaluation_changes_rejected(self):
        base, config = self.settings()
        runner.validate_settings(config, base)
        for key, value in [("batch", 1), ("amp", False), ("nbs", 8)]:
            changed = deepcopy(config)
            changed["train"][key] = value
            with self.assertRaisesRegex(ValueError, "Only imgsz"):
                runner.validate_settings(changed, base)
        config["evaluation"]["nms"] = False
        with self.assertRaisesRegex(ValueError, "evaluator"):
            runner.validate_settings(config, base)

    def test_old_output_or_selected_seed_plan_rejected(self):
        base, config = self.settings()
        config["output_root"] = "04_experiments/controlled_yolo26_v3/E0_Y26"
        with self.assertRaisesRegex(ValueError, "output root"):
            runner.validate_settings(config, base)
        config["seeds"] = [17]
        with self.assertRaisesRegex(ValueError, "seed plan"):
            runner.validate_settings(config, base)

    def test_test_guard_precedes_config_and_model_reads(self):
        with patch.object(runner.Path, "read_text") as read:
            with self.assertRaisesRegex(ValueError, "Test"):
                runner.load(split="test")
            read.assert_not_called()

    def test_nominal_pass_without_observed_amp_or_memory_is_rejected(self):
        checks = dict.fromkeys(("actual_amp", "optimizer_update", "optimizer_state_restored", "checkpoint_reloaded",
                               "scaler_scheduler_restored", "initialization", "finite_parameters", "headroom",
                               "fixed_train_val_subset", "dataset_unchanged"), True)
        stage = dict(allocated_headroom_bytes=1024**3, reserved_headroom_bytes=1024**3)
        report = dict(status="PASS", checks=checks, test_inference_performed=False, stages=[stage, dict(stage)])
        runner.preflight_passes(report)
        checks["actual_amp"] = False
        with self.assertRaisesRegex(ValueError, "incomplete"):
            runner.preflight_passes(report)
        checks["actual_amp"] = True
        report["stages"][0]["reserved_headroom_bytes"] = 50_000_000
        with self.assertRaisesRegex(ValueError, "memory margin"):
            runner.preflight_passes(report)

    def test_wrong_seed_is_rejected_before_configuration_reads(self):
        with self.assertRaisesRegex(ValueError, "Seed outside"):
            runner.load(0)


if __name__ == "__main__":
    unittest.main()
