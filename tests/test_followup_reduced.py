"""Reduced Part B analysis (Deviation 2): synthetic records only (no dataset, no model, no Test)."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from drone_detection import followup_did as fd
from drone_detection import followup_reduced as fr
from drone_detection import scene_redundancy_analysis as sra
from drone_detection.leakage_injection import level_lists

TINY = [100.0, 100.0, 110.0, 110.0]  # 10 x 10 px
FAR = [400.0, 300.0, 420.0, 320.0]   # IoU 0 with TINY: a Background FP


def manifest():
    """G1/G2 are exposed at level 40 (donors), G3/G4 are not; T* are Train images."""
    rows = []
    spec = [("G1", "E", "", ""), ("G1", "D", "20", ""), ("G2", "E", "", ""), ("G2", "D", "40", ""),
            ("G3", "E", "", ""), ("G4", "E", "", ""), ("G5", "D", "60", "")]
    for i, (group, role, donor, _) in enumerate(spec):
        rows.append(dict(new_relative_image=f"images/val/v{i}.jpg", new_split="val", scene_group_id=group, role=role,
                         donor_from_level=donor, removed_from_level="", image_sha256=f"h{i}", objects="1",
                         tiny="1", donor_group_rank=""))
    for i, removed in enumerate(["20", "40", "", ""]):
        rows.append(dict(new_relative_image=f"images/train/t{i}.jpg", new_split="train", scene_group_id=f"T{i}",
                         role="train", donor_from_level="", removed_from_level=removed, image_sha256=f"t{i}",
                         objects="1", tiny="1", donor_group_rank=""))
    return rows


def records(frame, hits, background=()):
    out = []
    for name in frame["names"]:
        preds = [dict(box=TINY, confidence=0.9, **{"class": 0})] if name in hits else []
        preds += [dict(box=FAR, confidence=0.8, **{"class": 0})] if name in background else []
        out.append(dict(image=name, split="val", width=640, height=480, negative_verified=False,
                        targets=[dict(box=TINY, size="Tiny", **{"class": 0})], predictions=preds))
    return out


class ReducedAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.rows = manifest()
        self.frame = fd.image_frame(self.rows)
        self.masks = fr.reduced_masks(self.frame, self.rows)
        self.strata = fr.scene_strata(self.frame, self.rows)
        clean = {17: {"v5.jpg"}, 42: {"v5.jpg", "v4.jpg"}, 123: set()}
        leaky = {17: {"v0.jpg", "v2.jpg"}, 42: {"v0.jpg", "v4.jpg"}, 123: {"v0.jpg"}}
        self.runs, self.sizes = {}, {}
        for s in fr.SEEDS:
            for level, hits, bg in ((0, clean[s], {"v4.jpg"}), (40, leaky[s], ())):
                recs = records(self.frame, hits, bg)
                self.runs[(level, s)] = sra.build_run(str(level), s, recs, self.frame["index"])
                self.sizes[(level, s)] = fr.size_arrays(recs, self.frame["index"])

    def test_did_equals_sealed_did(self):
        point = fr.per_run_values(self.runs, self.masks, np.ones(len(self.frame["names"])), "all")
        sealed = {}
        for (level, seed, subset), v in point.items():
            sealed.setdefault((fr.ARM, level, subset), []).append(v["tiny_recall"])
        sealed = {k: {"tiny_recall": float(np.mean(v))} for k, v in sealed.items()}
        mine = fr.contrasts(point, "tiny_recall")[("DiD", "E_exp vs E_unexp")]
        self.assertAlmostEqual(mine, fd.did(sealed, fr.ARM, 40, "tiny_recall"))
        # by hand: exposed (v0, v2): L0 mean 0 -> L40 mean (1 + 0.5 + 0.5)/3; unexposed (v4, v5):
        # L0 (0.5 + 1 + 0)/3 = 0.5 -> L40 (0 + 0.5 + 0)/3
        self.assertAlmostEqual(mine, (2 / 3 - 0) - (1 / 6 - 0.5))

    def test_per_seed_rows_mean_sd_and_no_count_did(self):
        point = fr.per_run_values(self.runs, self.masks, np.ones(len(self.frame["names"])), "all")
        rows = fr.per_seed_rows(point)
        did = next(r for r in rows if r["estimand"] == "DiD" and r["metric"] == "tiny_recall")
        seeds = [did[f"seed_{s}"] for s in fr.SEEDS]
        self.assertEqual(seeds, [1.0 - (-0.5), 0.5 - (-0.5), 0.5 - 0.0])
        self.assertAlmostEqual(did["mean"], np.mean(seeds))
        self.assertAlmostEqual(did["sd"], np.std(seeds, ddof=1))
        self.assertTrue(did["same_sign_all_seeds"])
        self.assertEqual(did["role"], "primary")
        self.assertFalse(any(r["estimand"] == "DiD" and r["metric"] == "bg_fp" for r in rows))
        bg = next(r for r in rows if r["estimand"] == "change_L40_minus_L0" and r["subset"] == "E" and r["metric"] == "bg_fp")
        self.assertEqual([bg[f"seed_{s}"] for s in fr.SEEDS], [-1.0, -1.0, -1.0])  # v4 background FP removed
        fppi = next(r for r in rows if r["estimand"] == "change_L40_minus_L0" and r["subset"] == "E" and r["metric"] == "bg_fppi")
        self.assertAlmostEqual(fppi["mean"], -1 / 4)

    def test_bootstrap_deterministic_complete_and_ordered(self):
        a = fr.bootstrap(self.runs, self.masks, self.frame, draws=30, seed=7, sizes=self.sizes, strata=self.strata)[1]
        b = fr.bootstrap(self.runs, self.masks, self.frame, draws=30, seed=7, sizes=self.sizes, strata=self.strata)[1]
        self.assertEqual(json.dumps(a), json.dumps(b))  # NaN-safe equality
        metrics = {r["metric"] for r in a}
        self.assertEqual(metrics, set(fr.METRICS))
        self.assertEqual({r["role"] for r in a if r["estimand"] == "DiD" and r["metric"] in fr.PRIMARY}, {"primary"})
        for r in a:
            if r["valid_draws"]:
                self.assertLessEqual(r["ci95_low"], r["ci95_high"])
            if r["valid_draws_stratified"]:
                self.assertLessEqual(r["ci95_low_stratified"], r["ci95_high_stratified"])

    def test_bootstrap_is_paired_identical_arms_give_zero(self):
        same = {(level, s): self.runs[(0, s)] for level in (0, 40) for s in fr.SEEDS}
        sizes = {(level, s): self.sizes[(0, s)] for level in (0, 40) for s in fr.SEEDS}
        rows = fr.bootstrap(same, self.masks, self.frame, draws=40, seed=3, sizes=sizes, strata=self.strata)[1]
        for r in rows:
            if r["estimand"].startswith("cell_mean"):
                continue
            for k in ("estimate", "ci95_low", "ci95_high", "ci95_low_stratified", "ci95_high_stratified"):
                if np.isfinite(r[k]):
                    self.assertEqual(r[k], 0.0, (r["estimand"], r["metric"], k))

    def test_exposure_is_constant_within_scene_group(self):
        for name in (fr.EXP, fr.UNEXP, fr.UNEXP_MULTI):
            m = self.masks[name]
            for g in set(self.frame["group_of"]):
                inside = m[(self.frame["group_of"] == g) & (self.masks["E"] > 0)]
                self.assertIn(len(set(inside)), (0, 1), (name, g))

    def test_stratified_weights_keep_stratum_sizes(self):
        rng = np.random.default_rng(5)
        n_groups = len(self.frame["group_ids"])
        for _ in range(50):
            w = fr.stratified_bootstrap_weights(np.arange(n_groups), self.strata, rng)
            for k in np.unique(self.strata):
                self.assertEqual(w[self.strata == k].sum(), (self.strata == k).sum())

    def test_strata_and_multi_image_mask(self):
        # G1, G2 exposed; G5 multi-image (E? no: G5 has only a donor) ; G3, G4 single-image
        strata = dict(zip(self.frame["group_ids"], self.strata))
        self.assertEqual(strata["G1"], 0)
        self.assertEqual(strata["G3"], 2)
        self.assertEqual(self.masks[fr.UNEXP_MULTI].sum(), 0)  # no unexposed multi-image E image here
        sup = fr.support(self.frame, self.masks, self.sizes[(0, 17)])
        self.assertFalse(sup["multi_image_DiD_sufficient"])
        self.assertEqual(sup[fr.EXP]["gt_tiny"], 2)

    def test_size_recall_matches_tiny_recall_and_roles(self):
        point = fr.per_run_values(self.runs, self.masks, np.ones(len(self.frame["names"])), "all", self.sizes)
        for v in point.values():
            a, b = v["tiny_recall"], v["recall_tiny"]
            self.assertTrue((np.isnan(a) and np.isnan(b)) or a == b)
        self.assertEqual(fr.role("DiD", "tiny_recall"), "primary")
        self.assertEqual(fr.role("DiD", "mAP50"), "primary")
        self.assertEqual(fr.role("DiD_multi_image", "tiny_recall"), "sensitivity")
        self.assertEqual(fr.role("DiD", "recall_small"), "sensitivity")
        self.assertEqual(fr.role("DiD", "mAP50_95"), "secondary")

    def test_overlap_report_counts_and_net_change(self):
        dataset = [dict(image_sha256=r["image_sha256"], new_split=r["new_split"], objects="1",
                        tiny="1" if r["image_sha256"] != "h3" else "0", small="0" if r["image_sha256"] != "h3" else "1",
                        medium="0", large="0") for r in self.rows]
        report, groups = fr.overlap_report(self.rows, dataset)
        self.assertEqual(report["injected"], dict(donor_images=2, removed_train_images=2, donor_share_of_training=0.5))
        self.assertEqual(report["train_images"], {"L0": 4, "L40": 4})
        self.assertEqual(report["evaluation_images"]["E_exp"], 2)
        net = report["donor_vs_removed"]["net_change_in_training"]
        self.assertEqual((net["tiny"], net["small"], net["objects"]), (-1, 1, 0))
        self.assertEqual(report["exact_duplicates"], dict(E_in_training_L0=0, E_in_training_Lp=0, E_in_donor_pool=0))
        self.assertEqual([g["scene_group_id"] for g in groups], ["G1", "G2"])

    def test_overlap_refuses_test_rows(self):
        rows = manifest() + [dict(manifest()[0], new_split="test", image_sha256="x")]
        with self.assertRaises(ValueError):
            fr.overlap_report(rows, [])

    def test_near_duplicates_detect_injected_copy(self):
        e = [r for r in self.rows if r["role"] == "E"]
        e_exp = [r for r in e if r["scene_group_id"] in ("G1", "G2")]
        train0 = [r for r in self.rows if r["image_sha256"] in ("t0", "t1", "t2", "t3")]
        trainp = [r for r in self.rows if r["image_sha256"] in ("t2", "t3", "h1", "h3")]
        hashes = [r["image_sha256"] for r in self.rows]
        vectors = np.eye(len(hashes), dtype=np.float32)
        vectors[hashes.index("h1")] = vectors[hashes.index("h0")]  # donor h1 duplicates E image h0
        index = [dict(sha256=h, feature_row=str(i)) for i, h in enumerate(hashes)]
        out = fr.near_duplicates(index, vectors, e, e_exp, train0, trainp)
        self.assertEqual(out["E_exp"]["clean_L0"]["max"], 0.0)
        self.assertEqual(out["E_exp"]["leaky_L40"]["max"], 1.0)
        self.assertEqual(out["E_exp"]["images_whose_max_cosine_increased"], 1)
        self.assertEqual(out["E_unexp"]["images_whose_max_cosine_increased"], 0)

    def test_verify_run_checks_list_checkpoint_and_epoch(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, dataset = Path(tmp) / "run", Path(tmp) / "ds"
            (base / "run/weights").mkdir(parents=True)
            (base / "evaluation/val").mkdir(parents=True)
            (base / "runtime_data").mkdir()
            (base / "run/weights/last.pt").write_bytes(b"weights")
            (base / "evaluation/val/predictions.jsonl").write_text("")
            train = level_lists(self.rows, 40)[0]
            (base / "runtime_data/train.txt").write_text("\n".join(str(dataset / n) for n in train) + "\n")
            (base / "session_identity.json").write_text(json.dumps(dict(seed=17)))
            (base / "state.json").write_text(json.dumps(dict(status="COMPLETED", last_completed_epoch=100)))
            ev = dict(status="COMPLETED", split="val", checkpoint_sha256=hashlib.sha256(b"weights").hexdigest(),
                      settings=dict(imgsz=960, operating_conf=0.25, matching_iou=0.5))
            (base / "evaluation/val/evaluation.json").write_text(json.dumps(ev))
            self.assertTrue(fr.verify_run(base, 40, 17, train, dataset)["compatible"])
            self.assertFalse(fr.verify_run(base, 0, 17, level_lists(self.rows, 0)[0], dataset)["compatible"])
            (base / "state.json").write_text(json.dumps(dict(status="COMPLETED", last_completed_epoch=30)))
            self.assertIn("run not COMPLETED at epoch 100", fr.verify_run(base, 40, 17, train, dataset)["problems"])


if __name__ == "__main__":
    unittest.main()
