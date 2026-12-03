import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from drone_detection import test_scene_bootstrap as tsb
from drone_detection import scene_redundancy_analysis as sra
from drone_detection.data_audit import digest
from drone_detection.paper_metrics import average_precision

from test_scene_redundancy_analysis import synthetic_records


class TestSceneBootstrapGuards(unittest.TestCase):
    """Synthetic data only: these tests never read the real Test predictions."""

    def test_second_execution_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "run"
            tsb.start_execution(out, dict(note="first"))
            self.assertEqual(json.loads((out / "execution_record.json").read_text())["status"], "STARTED")
            with self.assertRaisesRegex(RuntimeError, "second execution"):
                tsb.start_execution(out, dict(note="second"))

    def test_hash_mismatch_aborts(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "a.jsonl").write_text("x\n", encoding="utf-8")
            good = digest(root / "a.jsonl")
            self.assertEqual(tsb.check_hashes({"a.jsonl": good}, root), {"a.jsonl": good})
            with self.assertRaisesRegex(ValueError, "Hash mismatch"):
                tsb.check_hashes({"a.jsonl": "0" * 64}, root)

    def test_only_test_records_are_accepted(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "predictions.jsonl"
            path.write_text(json.dumps(dict(synthetic_records(1)[0], split="val")) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Test records only"):
                tsb.load_test_records(path)
            path.write_text(json.dumps(dict(synthetic_records(1)[0], split="test")) + "\n", encoding="utf-8")
            self.assertEqual(len(tsb.load_test_records(path)), 1)

    def test_unit_weights_replay_evaluator_on_test_records(self):
        records = [dict(r, split="test") for r in synthetic_records(25, seed=3)]
        index = {r["image"]: i for i, r in enumerate(records)}
        run = sra.build_run("E0_960", 17, records, index)
        metrics = sra.weighted_metrics(run, np.ones(len(records)))
        self.assertAlmostEqual(metrics["mAP50"], average_precision(records, 0.5), places=12)
        self.assertAlmostEqual(metrics["recall"], run.summary["recall"], places=12)

    def test_report_metrics_are_produced_by_the_bootstrap(self):
        self.assertTrue(set(tsb.REPORT_METRICS) <= set(sra.OPERATING_METRICS + sra.AP_METRICS))


if __name__ == "__main__":
    unittest.main()
