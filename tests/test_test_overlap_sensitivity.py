import unittest

import numpy as np

from drone_detection import scene_redundancy_analysis as sra
from drone_detection import test_overlap_sensitivity as tos
from drone_detection.paper_metrics import average_precision

from test_scene_redundancy_analysis import synthetic_records


class OverlapSensitivityTests(unittest.TestCase):
    """Synthetic data only: these tests never read the real Test predictions."""

    def test_exclusion_takes_only_test_side_groups(self):
        register = [dict(case="confirmed_same", split_a="train", grp_a="G1", split_b="test", grp_b="G2"),
                    dict(case="disputed_same", split_a="test", grp_a="G3", split_b="val", grp_b="G4"),
                    dict(case="disputed_same", split_a="test", grp_a="G2", split_b="train", grp_b="G5")]
        self.assertEqual(tos.exclusion_groups(register, {"confirmed_same"}), {"G2"})
        self.assertEqual(tos.exclusion_groups(register, {"confirmed_same", "disputed_same"}), {"G2", "G3"})

    def test_subset_metrics_equal_evaluator_on_kept_records(self):
        records = [dict(r, split="test", scene_group_id=f"S{i % 4}") for i, r in enumerate(synthetic_records(32, seed=5))]
        kept = tos.subset(records, {"S1"})
        self.assertTrue(all(r["scene_group_id"] != "S1" for r in kept))
        index = {r["image"]: i for i, r in enumerate(kept)}
        run = sra.build_run("E0_960", 17, kept, index)
        metrics = sra.weighted_metrics(run, np.ones(len(kept)))
        self.assertAlmostEqual(metrics["mAP50"], average_precision(kept, 0.5), places=12)


if __name__ == "__main__":
    unittest.main()
