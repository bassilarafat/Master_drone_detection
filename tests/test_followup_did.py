"""Follow-up DiD analysis: synthetic records only (no dataset, no model, no Test)."""
import unittest

import numpy as np

from drone_detection import followup_did as fd
from drone_detection import scene_redundancy_analysis as sra


def manifest():
    rows = []
    spec = [("G1", "E", ""), ("G1", "D", "20"), ("G2", "E", ""), ("G2", "D", "40"), ("G3", "E", ""), ("G4", "E", "")]
    for i, (group, role, level) in enumerate(spec):
        rows.append(dict(new_relative_image=f"images/val/v{i}.jpg", new_split="val", scene_group_id=group,
                         role=role, donor_from_level=level, removed_from_level="", image_sha256=f"h{i}"))
    rows.append(dict(new_relative_image="images/train/t0.jpg", new_split="train", scene_group_id="T",
                     role="train", donor_from_level="", removed_from_level="", image_sha256="t"))
    return rows


def records(frame, hit_images):
    out = []
    for name in frame["names"]:
        box = [100.0, 100.0, 110.0, 110.0]  # 10 x 10 px: Tiny
        preds = [dict(box=box, confidence=0.9, **{"class": 0})] if name in hit_images else []
        out.append(dict(image=name, split="val", width=640, height=480, negative_verified=False,
                        targets=[dict(box=box, size="Tiny", **{"class": 0})], predictions=preds))
    return out


class DiDTests(unittest.TestCase):
    def setUp(self):
        self.rows = manifest()
        self.frame = fd.image_frame(self.rows)
        self.masks = fd.masks_for(self.frame, self.rows, (0, 20, 40))
        self.config = dict(plan=[["X", 20], ["X", 40], ["Y", 40]])
        runs = {}
        for s in fd.SEEDS:
            runs[("X", 0, s)] = sra.build_run("X", s, records(self.frame, {"v4.jpg"}), self.frame["index"])
            runs[("X", 20, s)] = sra.build_run("X", s, records(self.frame, {"v0.jpg", "v4.jpg"}), self.frame["index"])
            runs[("X", 40, s)] = sra.build_run("X", s, records(self.frame, {"v0.jpg", "v2.jpg"}), self.frame["index"])
            runs[("Y", 0, s)] = sra.build_run("Y", s, records(self.frame, {"v0.jpg", "v2.jpg", "v4.jpg"}), self.frame["index"])
            runs[("Y", 40, s)] = sra.build_run("Y", s, records(self.frame, {"v0.jpg"}), self.frame["index"])
        self.runs = runs

    def test_masks_exclude_donors_and_split_E(self):
        e = self.masks["E"]
        self.assertEqual(e.sum(), 4)
        self.assertTrue(np.array_equal(self.masks["E_exp_20"] + self.masks["E_unexp_20"], e))
        donors = self.frame["role"] == "D"
        for name, m in self.masks.items():
            if name != "VAL":
                self.assertEqual(m[donors].sum(), 0, name)
        self.assertEqual(self.masks["E_exp_40"].sum(), 2)  # G1 and G2 evaluation images

    def test_point_did_matches_hand_computation(self):
        needed, est = fd.b_needed(self.config), fd.b_estimands(self.config, ["tiny_recall"])
        rows = fd.bootstrap_rows(self.runs, needed, self.masks, est, self.frame, draws=0, seed=1, ap="none")
        get = {(r["estimand"], r["quantity"], r["level"], r["subset"]): r["estimate"] for r in rows}
        # X@20: exposed (v0) 0 -> 1; unexposed (v2, v4, v5) 1/3 -> 1/3.  DiD = 1.
        self.assertAlmostEqual(get[("B-primary DiD", "X", 20, "E_exp vs E_unexp")], 1.0)
        # X@40: exposed (v0, v2) 0 -> 1; unexposed (v4, v5) 1/2 -> 0.  DiD = 1 - (-0.5) = 1.5.
        self.assertAlmostEqual(get[("B-primary DiD", "X", 40, "E_exp vs E_unexp")], 1.5)
        self.assertAlmostEqual(get[("B-secondary-1 inflation", "X", 40, "E")], 0.5 - 0.25)
        self.assertAlmostEqual(get[("B-secondary-2 gap", "X - Y", 0, "E")], 0.25 - 0.75)

    def test_bootstrap_deterministic_and_paired(self):
        needed, est = fd.b_needed(self.config), fd.b_estimands(self.config, ["tiny_recall", "mAP50"])
        a = fd.bootstrap_rows(self.runs, needed, self.masks, est, self.frame, draws=25, seed=7)
        b = fd.bootstrap_rows(self.runs, needed, self.masks, est, self.frame, draws=25, seed=7)
        self.assertEqual(a, b)
        for r in a:
            if r["valid_draws"]:
                self.assertLessEqual(r["ci95_low"], r["ci95_high"])

    def test_part_a_contrasts_are_preregistered(self):
        labels = {(r["estimand"], r["quantity"]) for r, _ in fd.a_estimands(["mAP50"])}
        self.assertIn(("A.5 primary", "E4_P2T_960 - E1_P2_960"), labels)
        self.assertIn(("A.5 primary", "E4_P2T_960 - E0_960"), labels)
        self.assertIn(("A.6", "E0_1024 - E1_P2_960"), labels)

    def test_rank_reversal_rule(self):
        def gap(level, est, lo, hi):
            return dict(estimand="B-secondary-2 gap", subset="E", quantity="A - B", level=level, metric="mAP50",
                        estimate=est, ci95_low=lo, ci95_high=hi)
        flagged = fd.rank_reversals([gap(0, 0.02, 0.01, 0.03), gap(40, -0.02, -0.03, -0.01)])
        self.assertTrue(flagged[0]["rank_reversal"])
        unclear = fd.rank_reversals([gap(0, 0.02, 0.01, 0.03), gap(40, -0.02, -0.05, 0.01)])
        self.assertFalse(unclear[0]["rank_reversal"])

    def test_kendall_tau(self):
        self.assertEqual(fd.kendall_tau(["a", "b", "c"], ["a", "b", "c"]), 1.0)
        self.assertEqual(fd.kendall_tau(["c", "b", "a"], ["a", "b", "c"]), -1.0)

    def test_cells_for_part_b_include_level0_references(self):
        config = dict(plan=[["E4_P2T_960", 0], ["E0_1024", 0], ["E0_960", 40], ["E1_P2_960", 40]])
        self.assertEqual(fd.cells_for(config, "B"), [("E0_960", 0), ("E1_P2_960", 0), ("E0_960", 40), ("E1_P2_960", 40)])


if __name__ == "__main__":
    unittest.main()
