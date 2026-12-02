import json
import random
import tempfile
import unittest
from pathlib import Path

import numpy as np

from drone_detection import scene_redundancy_analysis as sra
from drone_detection.paper_metrics import average_precision


def synthetic_records(n_images=30, seed=0):
    rng = random.Random(seed)
    records = []
    for i in range(n_images):
        targets, predictions = [], []
        for _ in range(rng.randint(0, 2)):
            x, y, s = rng.uniform(0, 500), rng.uniform(0, 500), rng.uniform(5, 80)
            targets.append(dict(box=[x, y, x + s, y + s], class_=0))
            if rng.random() < 0.7:
                d = rng.uniform(-8, 8)
                predictions.append(dict(box=[x + d, y + d, x + s + d, y + s + d], confidence=rng.uniform(0.01, 1)))
        for _ in range(rng.randint(0, 2)):
            x, y = rng.uniform(0, 500), rng.uniform(0, 500)
            predictions.append(dict(box=[x, y, x + 20, y + 20], confidence=rng.uniform(0.01, 1)))
        records.append(dict(image=f"img_{i:03d}.jpg", split="val", width=600, height=600,
                            targets=[dict(box=t["box"], **{"class": 0}) for t in targets],
                            predictions=[dict(box=p["box"], confidence=p["confidence"], **{"class": 0}) for p in predictions]))
    return records


class SceneRedundancyAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.records = synthetic_records()
        self.index = {r["image"]: i for i, r in enumerate(self.records)}
        self.run = sra.build_run("E0_960", 17, self.records, self.index)

    def test_unit_weights_reproduce_project_ap_at_every_iou(self):
        gt = float(self.run.gt.sum())
        for iou, (idx, hit) in zip(sra.IOUS, self.run.ap_tables):
            mine = sra.weighted_ap(idx, hit, np.ones(len(self.records)), gt)
            self.assertAlmostEqual(mine, average_precision(self.records, iou), places=12)

    def test_integer_weights_equal_duplicated_records(self):
        weights = np.array([i % 3 for i in range(len(self.records))], dtype=float)
        duplicated = []
        for r, w in zip(self.records, weights):
            for copy in range(int(w)):
                duplicated.append(dict(r, image=f"{r['image']}#{copy}"))
        metrics = sra.weighted_metrics(self.run, weights)
        self.assertAlmostEqual(metrics["mAP50"], average_precision(duplicated, 0.5), places=9)

    def test_operating_metrics_match_evaluator(self):
        metrics = sra.weighted_metrics(self.run, np.ones(len(self.records)))
        self.assertAlmostEqual(metrics["recall"], self.run.summary["recall"], places=12)
        self.assertAlmostEqual(metrics["precision"], self.run.summary["precision"], places=12)
        self.assertEqual(int(self.run.fp_bg.sum()), self.run.summary["fp_subtype_counts"]["Background"])

    def test_test_split_records_are_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "predictions.jsonl"
            record = dict(self.records[0], split="test")
            path.write_text(json.dumps(record) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Validation-only"):
                sra.load_val_records(path)

    def test_bootstrap_weights_resample_whole_scenes(self):
        scene_of_image = np.array([0, 0, 0, 1, 2, 2])
        w = sra.scene_bootstrap_weights(scene_of_image, 3, np.random.default_rng(1))
        self.assertEqual(w[0], w[1])
        self.assertEqual(w[1], w[2])
        self.assertEqual(w[4], w[5])
        self.assertEqual(sum(w[[0, 3, 4]]), 3)


    def test_static_distractor_across_frames_is_one_site(self):
        static = [100, 100, 140, 130]
        drifting = [[[100 + 3 * k, 100, 140 + 3 * k, 130]] for k in range(10)]
        self.assertEqual(sra.cluster_sites([[static]] * 6), [6])
        self.assertEqual(sra.cluster_sites(drifting), [10])
        frames = [[static, [400, 400, 420, 420]], [static], [], [[700, 50, 720, 70]]]
        self.assertEqual(sra.cluster_sites(frames), [2, 1, 1])

    def test_two_boxes_in_one_image_never_share_a_site(self):
        box = [10, 10, 50, 50]
        self.assertEqual(sra.cluster_sites([[box, [12, 12, 52, 52]]]), [1, 1])


if __name__ == "__main__":
    unittest.main()
