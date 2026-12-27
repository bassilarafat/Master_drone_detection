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

    def test_part_a_keeps_only_level_zero_cells(self):
        config = {"plan": [["A", 0], ["B", 0], ["A", 40]]}
        cells = queue.planned_cells(config, "A")
        self.assertEqual([c[:2] for c in cells], [("A", 0)] * 3 + [("B", 0)] * 3)

    def test_part_l40_keeps_only_reduced_cell(self):
        import json
        config = json.loads((ROOT / "configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215.json").read_text(encoding="utf-8"))
        cells = queue.planned_cells(config, "L40")
        self.assertEqual(cells, [("E0_960", 40, 17), ("E0_960", 40, 42), ("E0_960", 40, 123)])

    def test_sealed_plan_part_a_has_6_runs(self):
        import json
        config = json.loads((ROOT / "configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215.json").read_text(encoding="utf-8"))
        self.assertEqual(len(queue.planned_cells(config, "A")), 6)

    def test_sealed_plan_has_36_runs(self):
        import json
        config = json.loads((ROOT / "configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215.json").read_text(encoding="utf-8"))
        self.assertEqual(len(queue.planned_cells(config)), 36)


class FakeProc:
    def __init__(self, world):
        self.world, self.returncode = world, None

    def poll(self):
        return self.returncode


class FakeWorld:
    """One cell; training runs 7 h in total; the queue rests every 5 h for 30 min."""

    def __init__(self):
        self.clock = 0.0
        self.status = "TRAINING"   # adopted run, started by an earlier queue
        self.trained = 0.0
        self.alive = True
        self.pause_requested = False
        self.pause_at = None
        self.proc = None
        self.events = []
        self.resumes = 0

    def sleep(self, seconds):
        for _ in range(int(seconds // 60) or 1):
            self.clock += 60
            if self.alive:
                self.trained += 60
                if self.pause_requested and self.pause_at is None:
                    self.pause_at = self.clock + 300  # next epoch boundary
                if self.pause_at is not None and self.clock >= self.pause_at:
                    self.status, self.alive, self.pause_requested, self.pause_at = "PAUSED", False, False, None
                    if self.proc:
                        self.proc.returncode = 0
                elif self.trained >= 7 * 3600:
                    self.status, self.alive = "COMPLETED", False
                    if self.proc:
                        self.proc.returncode = 0

    def read_json(self, path):
        name = Path(path).name
        if name == "state.json":
            return {"status": self.status}
        if name == "evaluation.json":
            return {"status": "COMPLETED"} if self.status == "COMPLETED" else None
        return None

    def run_runner(self, mode, *cell):
        self.events.append(("runner", mode))
        if mode == "pause":
            self.pause_requested = True
        if mode == "prune":
            self.pruned = True
        return 0

    def launch_runner(self, mode, *cell):
        self.events.append(("launch", mode))
        self.resumes += mode == "resume"
        self.status, self.alive = "TRAINING", True
        self.proc = FakeProc(self)
        return self.proc


class RestCycleTests(unittest.TestCase):
    def test_rest_pause_then_resume_then_prune(self):
        from unittest import mock
        world = FakeWorld()
        logged = []
        config = {"plan": [["E0_1024", 0]], "output_root": "x"}
        pruned_flag = {"v": False}

        def run_runner(mode, *cell):
            if mode == "prune":
                pruned_flag["v"] = True
            return world.run_runner(mode, *cell)

        with mock.patch.object(queue, "read_json", world.read_json), \
             mock.patch.object(queue, "runner_alive", lambda *a: world.alive), \
             mock.patch.object(queue, "run_runner", run_runner), \
             mock.patch.object(queue, "launch_runner", world.launch_runner), \
             mock.patch.object(queue, "log_event", lambda **e: logged.append(e)), \
             mock.patch.object(queue.time, "sleep", world.sleep), \
             mock.patch.object(queue.time, "monotonic", lambda: world.clock), \
             mock.patch.object(queue, "planned_cells", lambda c, p="all": [("E0_1024", 0, 17)]), \
             mock.patch.object(queue, "STOP_FILE", Path("__no_such_stop_file__")), \
             mock.patch.object(queue.Path, "is_file", lambda self: pruned_flag["v"] and self.name == "pruned_checkpoints.json"):
            code = queue.run_queue(config, 0.0, 300, "A", rest_every_h=5, rest_min=30)
        kinds = [e["event"] for e in logged]
        self.assertEqual(code, 0)
        self.assertIn("rest_requested", kinds)
        self.assertIn("rest_begin", kinds)
        rest = next(e for e in logged if e["event"] == "rest_begin")
        self.assertEqual(rest["status"], "PAUSED")
        self.assertEqual(world.events.count(("runner", "pause")), 1)   # 7 h of training: one rest
        self.assertEqual(world.events.count(("launch", "resume")), 1)
        self.assertEqual(world.status, "COMPLETED")
        self.assertEqual(kinds[-2:], ["pruned", "queue_finished"])
        idx = kinds.index("rest_end")
        self.assertEqual(kinds[idx + 1], "resume_after_rest_begin")


if __name__ == "__main__":
    unittest.main()
