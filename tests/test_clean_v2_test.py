import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from drone_detection import clean_v2_test
from drone_detection.paper_common import read_csv, write_csv


class CleanV2TestProtocolTests(unittest.TestCase):
    def test_test_execution_requires_a_sealed_manifest_before_any_dataset_read(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            with patch.object(clean_v2_test, "OUTPUT", output), \
                    patch.object(clean_v2_test, "MANIFEST_PATH", output / "test_manifest.json"), \
                    patch.object(clean_v2_test, "pin_release") as pin_release:
                with self.assertRaisesRegex(FileNotFoundError, "seal step"):
                    clean_v2_test.evaluate_once()
            pin_release.assert_not_called()
            self.assertFalse((output / "execution_state.json").exists())

    def test_validation_controls_are_rejected_if_they_differ_from_locked_protocol(self):
        evaluation = {
            "status": "COMPLETED",
            "split": "val",
            "dataset_verified_after": True,
            "test_evaluated": False,
            "settings": {
                "imgsz": 960,
                "prediction_conf": 0.001,
                "operating_conf": 0.25,
                "matching_iou": 0.5,
                "nms_iou": 0.6,
                "max_det": 300,
                "batch": 1,
                "rect": False,
                "augment": False,
                "agnostic_nms": False,
                "nms": True,
                "quantize": 32,
                "device": "0",
                "evaluator": "drone_detection.paper_metrics.export_metrics",
            },
        }
        with self.assertRaisesRegex(ValueError, "nms_iou"):
            clean_v2_test._validation_settings(evaluation, 960)

    def test_relative_paths_cannot_escape_dataset(self):
        with self.assertRaisesRegex(ValueError, "unsafe relative path"):
            clean_v2_test._safe_relative("../images/test/a.jpg")
        self.assertEqual(clean_v2_test._safe_relative("images/test/a.jpg"), "images/test/a.jpg")

    def test_seed_aggregation_keeps_all_three_seeds_and_exports_zero_detection_images(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            per_seed = []
            for arm in ("E0_960", "E1_P2_960", "E0_1280"):
                for seed in clean_v2_test.SEEDS:
                    summary = {
                        "arm": arm, "seed": seed, "images": 1325, "GT": 1377,
                        "TP": seed, "FP": 4, "FN": 1377 - seed,
                        "FP_per_image": 4 / 1325, "precision": 0.5,
                        "recall": 0.1, "mAP50": 0.2, "mAP50_95": 0.15,
                        "fp_subtype_counts": {"Background": 4},
                        "recall_by_size": {
                            size: {"GT": 1, "TP": seed, "FN": 1 - seed, "recall": 0.5}
                            for size in ("Tiny", "Small", "Medium", "Large")
                        },
                    }
                    per_seed.append(summary)
                    prediction_dir = output / "test_predictions" / f"{arm}_seed_{seed}"
                    prediction_dir.mkdir(parents=True)
                    write_csv(prediction_dir / "images.csv", [{
                        "image": "test_00001.jpg", "GT": 1, "raw_predictions": 0,
                        "TP": 0, "FP": 0, "FN": 1, "annotation_empty": False,
                        "negative_verified": False,
                    }], ["image", "GT", "raw_predictions", "TP", "FP", "FN", "annotation_empty", "negative_verified"])
            clean_v2_test._aggregate(per_seed, output)
            arm_rows = read_csv(output / "test_per_arm.csv")
            e0 = next(row for row in arm_rows if row["arm"] == "E0_960")
            self.assertEqual(int(e0["n_seeds"]), 3)
            self.assertAlmostEqual(float(e0["TP_mean"]), 182 / 3)
            self.assertEqual(float(e0["precision_mean_pct"]), 50.0)
            no_detections = read_csv(output / "test_no_detection_images.csv")
            self.assertEqual(len(no_detections), 9)


if __name__ == "__main__":
    unittest.main()
