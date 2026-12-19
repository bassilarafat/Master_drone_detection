import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("run_followup_queue", ROOT / "tools/run_followup_queue.py")
queue = importlib.util.module_from_spec(spec)
spec.loader.exec_module(queue)

DONE = {"status": "COMPLETED"}


class DecideTests(unittest.TestCase):
    def test_new_cell_starts(self):
        self.assertEqual(queue.decide(None, None, False, False), "start")

    def test_completed_and_evaluated_is_pruned_then_skipped(self):
        self.assertEqual(queue.decide(DONE, DONE, False, False), "prune")
        self.assertEqual(queue.decide(DONE, DONE, True, False), "skip")

    def test_completed_without_evaluation_stops(self):
        self.assertTrue(queue.decide(DONE, None, False, False).startswith("stop:"))
        self.assertTrue(queue.decide(DONE, {"status": "FAILED"}, False, False).startswith("stop:"))

    def test_active_cell_waits_or_resumes_when_stale(self):
        for status in ("STARTING", "TRAINING"):
            self.assertEqual(queue.decide({"status": status}, None, False, True), "wait")
            self.assertEqual(queue.decide({"status": status}, None, False, False), "resume")

    def test_every_other_status_stops(self):
        for status in ("PAUSED", "INTERRUPTED_OR_FAILED", "STOPPED_BY_PROTOCOL_RULE", "FAILED_DATASET_INTEGRITY"):
            self.assertEqual(queue.decide({"status": status}, None, False, False), f"stop:{status}")

    def test_plan_order_is_cells_then_seeds(self):
        config = {"plan": [["A", 0], ["B", 40]]}
        self.assertEqual(queue.planned_cells(config),
                         [("A", 0, 17), ("A", 0, 42), ("A", 0, 123), ("B", 40, 17), ("B", 40, 42), ("B", 40, 123)])

    def test_sealed_plan_has_36_runs(self):
        import json
        config = json.loads((ROOT / "configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215.json").read_text(encoding="utf-8"))
        self.assertEqual(len(queue.planned_cells(config)), 36)


if __name__ == "__main__":
    unittest.main()
