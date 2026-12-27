"""Follow-up study (2026-12-15): injection-plan invariants and runner guards. Synthetic, CPU only."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from drone_detection.leakage_injection import build_plan, exposed_groups, level_lists, verify_plan

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("followup_runner", ROOT / "tools/run_followup_p2t_leakage.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


def row(split, i, group, tiny=0, sha=None):
    return dict(new_relative_image=f"images/{split}/{split}_{i:05d}.jpg", image_sha256=sha or f"{split}{i:060d}",
                scene_group_id=group, new_split=split, objects="1", tiny=str(tiny))


def synthetic(n_train=200):
    rows = [row("train", i, f"T{i % 50}", tiny=int(i % 3 == 0)) for i in range(n_train)]
    i = 0
    for g, size in enumerate([1, 1, 1, 2, 3, 4, 5, 6, 8, 10, 12, 20]):
        for _ in range(size):
            rows.append(row("val", i, f"V{g}", tiny=i % 2))
            i += 1
    test = [row("test", j, f"X{j}") for j in range(5)]
    return rows, test


class InjectionPlanTests(unittest.TestCase):
    def plan(self, seed=20261215):
        rows, test = synthetic()
        return build_plan(rows, test_hashes={t["image_sha256"] for t in test}, partition_seed=seed)

    def test_test_rows_rejected(self):
        rows, test = synthetic()
        with self.assertRaisesRegex(ValueError, "Test"):
            build_plan(rows + test, test_hashes=set(), partition_seed=1)
        leaked = rows + [dict(row("val", 999, "V0"), image_sha256=test[0]["image_sha256"])]
        with self.assertRaisesRegex(ValueError, "Test"):
            build_plan(leaked, test_hashes={t["image_sha256"] for t in test}, partition_seed=1)

    def test_constant_size_fixed_E_and_nesting(self):
        records, meta = self.plan()
        sizes = {p: len(level_lists(records, p)[0]) for p in meta["levels"]}
        self.assertEqual(set(sizes.values()), {200})
        evals = {tuple(level_lists(records, p)[1]) for p in meta["levels"]}
        self.assertEqual(len(evals), 1)
        previous = set()
        for p in meta["levels"]:
            exposed = set(exposed_groups(records, p))
            self.assertTrue(previous <= exposed)
            previous = exposed
            train = set(level_lists(records, p)[0])
            self.assertFalse(train & set(level_lists(records, p)[1]))
        self.assertEqual(exposed_groups(records, 0), [])
        donors = [s["donor_images"] for s in meta["levels_summary"]]
        self.assertEqual(donors, sorted(donors))
        self.assertGreaterEqual(donors[-1], 0.8 * meta["donor_pool_images"])
        self.assertLess(donors[-1], meta["donor_pool_images"])  # some unexposed groups remain

    def test_every_group_keeps_eval_images_and_split_is_half(self):
        records, meta = self.plan()
        by = {}
        for r in records:
            if r["new_split"] == "val":
                by.setdefault(r["scene_group_id"], []).append(r["role"])
        for roles in by.values():
            n = len(roles)
            self.assertEqual(roles.count("E"), (n + 1) // 2 if n > 1 else 1)
        self.assertEqual(meta["test_rows_read"], 0)

    def test_deterministic_and_seed_dependent(self):
        a, _ = self.plan(7)
        b, _ = self.plan(7)
        c, _ = self.plan(8)
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)

    def test_exact_duplicate_donor_excluded(self):
        rows, test = synthetic()
        group = [r for r in rows if r["scene_group_id"] == "V11"]
        for r in group:
            r["image_sha256"] = "dup" + "0" * 61
        records, meta = build_plan(rows, test_hashes={t["image_sha256"] for t in test}, partition_seed=3)
        self.assertTrue(meta["excluded_exact_duplicate_donors"])
        for p in meta["levels"]:
            train = set(level_lists(records, p)[0])
            self.assertFalse(train & {r["new_relative_image"] for r in group})

    def test_levels_above_80_rejected(self):
        rows, test = synthetic()
        with self.assertRaisesRegex(ValueError, "80"):
            build_plan(rows, test_hashes=set(), partition_seed=1, levels=(0, 50, 100))

    def test_verify_detects_tampering(self):
        records, meta = self.plan()
        tampered = deepcopy(records)
        e = next(r for r in tampered if r["role"] == "E")
        e["donor_from_level"] = 20
        with self.assertRaisesRegex(ValueError, "evaluation"):
            verify_plan(tampered, meta, test_hashes=set())

    def test_csv_round_trip_keeps_invariants(self):
        from drone_detection.paper_common import read_csv, write_csv
        records, meta = self.plan()
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "m.csv"
            write_csv(path, records, list(records[0]))
            loaded = read_csv(path)
        self.assertTrue(verify_plan(loaded, meta, test_hashes=set()))
        self.assertEqual(level_lists(loaded, 40), level_lists(records, 40))


class RunnerGuardTests(unittest.TestCase):
    def config(self):
        return json.loads(runner.CONFIG.read_text(encoding="utf-8"))

    def test_test_guard_precedes_any_read(self):
        with patch.object(runner.Path, "read_text") as read:
            with self.assertRaisesRegex(ValueError, "Test"):
                runner.load("E4_P2T_960", 0, 17, split="test")
            read.assert_not_called()

    def test_plan_is_36_runs_and_excludes_existing_level0(self):
        config = self.config()
        self.assertEqual(len(config["plan"]) * len(config["seeds"]), 36)
        for arm in ("E0_960", "E1_P2_960", "E0_1280"):
            with self.assertRaisesRegex(ValueError, "pre-registered"):
                runner.planned(config, arm, 0)
        with self.assertRaisesRegex(ValueError, "pre-registered"):
            runner.planned(config, "E0_1024", 40)
        runner.planned(config, "E4_P2T_960", 0)

    def test_only_imgsz_differs_from_sealed_recipe(self):
        config = self.config()
        base_train = dict(imgsz=960, batch=4, amp=True, nbs=16, save_period=1, patience=0, mosaic=0.0)
        base_eval = dict(imgsz=960, nms=True)
        for arm, size in (("E4_P2T_960", 960), ("E0_1024", 1024), ("E0_1280", 1280)):
            train, evaluation = runner.validate_settings(config, base_train, base_eval, arm)
            self.assertEqual(train, dict(base_train, imgsz=size))
            self.assertEqual(evaluation, dict(base_eval, imgsz=size))
        changed = deepcopy(config)
        changed["seeds"] = [17]
        with self.assertRaisesRegex(ValueError, "Seed"):
            runner.validate_settings(changed, base_train, base_eval, "E0_960")

    def test_prune_keeps_epoch99_and_last(self):
        with tempfile.TemporaryDirectory() as d:
            for n in (0, 1, 50, 98, 99):
                (Path(d) / f"epoch{n}.pt").write_bytes(b"x")
            (Path(d) / "last.pt").write_bytes(b"x")
            names = {p.name for p in runner.prune_candidates(d)}
        self.assertEqual(names, {"epoch0.pt", "epoch1.pt", "epoch50.pt", "epoch98.pt"})

    def test_e4_topology_cpu(self):
        from drone_detection.paper_common import bootstrap
        bootstrap()
        from ultralytics.nn.tasks import DetectionModel
        model = DetectionModel(str(ROOT / "configs/paper/yolo26s-p2tconv-paper.yaml"), ch=3, nc=1, verbose=False)
        self.assertEqual([int(s) for s in model.stride.tolist()], [4, 8, 16, 32])
        params = sum(p.numel() for p in model.parameters())
        self.assertTrue(9.6e6 < params < 9.8e6, params)  # unfused; 9.43 M after Conv+BN fusion
        layer2_consumers = [m.i for m in model.model if isinstance(m.f, list) and 2 in m.f]
        self.assertEqual(layer2_consumers, [])  # no stride-4 backbone skip


if __name__ == "__main__":
    unittest.main()
