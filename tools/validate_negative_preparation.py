"""Verify saved negative-source evidence without inference or training."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
POOL = ROOT / "06_results/external_discovery_pool_audit_20261121"
DESIGN = ROOT / "06_results/negative_mining_design_20261120"
SOURCE = ROOT / "06_results/external_negative_source_audit_20261120"


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def digest(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def frame_id(row):
    return row["sequence"], int(row["frame_index"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    assert output.is_relative_to(ROOT / "06_results") and not output.exists()
    import os
    os.chdir(ROOT)
    pool = read_json(POOL / "pool_audit.json")
    source = read_json(SOURCE / "source_audit.json")
    design = read_json(DESIGN / "design_audit.json")
    expected_hashes = {}
    for mapping in [source["source_sha256"], design["source_sha256"],
                    design["role_manifest_sha256"], pool["source_input_sha256"],
                    pool["reference_feature_sha256"], pool["rules_source_sha256"]]:
        for name, value in mapping.items():
            assert expected_hashes.setdefault(name, value) == value, name
    for name, value in expected_hashes.items():
        assert digest(ROOT / name) == value, name
    print(f"Verified {len(expected_hashes)} recorded input/cache/code identities", flush=True)
    assert digest(SOURCE / "source_audit.json") == pool["source_audit_sha256"]
    assert pool["risk_or_confirmed_links"] == pool["low_texture_external_frames"] == 0
    geometry = read_csv(POOL / "cross_geometry.csv")
    assert len(geometry) == pool["candidate_pairs"] == pool["evaluated_geometry_pairs"] == 10431
    assert max(int(row["ransac_inliers"]) for row in geometry) == 0
    assert Counter(row["geometry_decision"] for row in geometry) == {"NO_GEOMETRIC_SUPPORT": 9623, "REVIEW": 808}
    assert not read_csv(POOL / "crossing_links.csv")
    assert read_json(POOL / "exact_overlap_check.json")["overlap_count"] == 0
    witness = read_json(POOL / "allocation_separation_witness.json")
    assert not witness["intersecting_block_ids"] and witness["crossing_policy_links"] == 0
    assert witness["native_recording_independence_proven"] is False
    index = read_csv(POOL / "frame_index.csv")
    identities = {frame_id(row): row for row in index}
    declared = read_csv(SOURCE / "annotation_absent_candidates.csv")
    assert len(identities) == len(index) == len(declared) == 2398
    assert set(identities) == {frame_id(row) for row in declared}
    for row in index:
        assert row["source_split"] == "train" and row["annotation_exist"] == "0"
        assert digest(ROOT / row["relative_path"]) == row["sha256"]
    all_predictions, plans, findings = [], [], []
    for version, suffix, expected_count in [(1, "", 1), (2, "_v2", 4)]:
        directory = ROOT / f"06_results/external_negative_yield_check{suffix}_20261121"
        plan_path = ROOT / f"configs/paper/external_negative_yield_check_v{version}.json"
        plan = read_json(plan_path)
        lock = read_json(plan_path.with_suffix(".lock.json"))
        outcome = read_json(directory / "progress.json")
        assert digest(plan_path) == lock["plan_sha256"] == outcome["plan_sha256"]
        assert datetime.fromisoformat(lock["recorded_at_utc"]) < datetime.fromisoformat(outcome["started_at_utc"])
        assert datetime.fromisoformat(pool["generated_at_utc"]) < datetime.fromisoformat(outcome["started_at_utc"])
        assert digest(POOL / "pool_audit.json") == outcome["source_audit_sha256"]
        assert digest(ROOT / plan["model"]["checkpoint"]) == outcome["checkpoint_sha256"] == plan["model"]["sha256"]
        assert outcome["status"] == "COMPLETED" and outcome["frames_processed"] == 2398
        assert outcome["training_performed"] is False and outcome["independently_verified_negatives"] is None
        records = [json.loads(line) for line in (directory / "predictions.jsonl").read_text().splitlines()]
        assert len(records) == len({frame_id(row) for row in records}) == 2398
        assert set(identities) == {frame_id(row) for row in records}
        detected = {}
        for row in records:
            original = identities[frame_id(row)]
            assert row["frame_sha256"] == original["sha256"] and row["frame_file"] == original["relative_path"]
            assert row["source_split"] == "train" and row["annotation_exist"] == 0 and row["negative_verified"] is False
            for prediction in row["predictions"]:
                assert prediction["confidence"] >= plan["inference"]["confidence"]
            if row["predictions"]:
                detected[frame_id(row)] = row["predictions"]
        assert sum(len(r["predictions"]) for r in records) == outcome["detections_at_threshold"] == expected_count
        catalog, review = read_csv(directory / "candidate_catalog.csv"), read_csv(directory / "review.csv")
        assert len(catalog) == len(review) == outcome["proposed_crops"] == expected_count
        assert len({frame_id(row) for row in catalog}) == expected_count
        editable = {"verification", "reviewer", "reviewed_at_utc", "notes"}
        for frozen, inspected in zip(catalog, review):
            assert all(frozen[key] == inspected[key] for key in frozen.keys() - editable)
            assert frozen["verification"] == "PENDING" and inspected["verification"] == "UNCERTAIN"
            assert "independent" in inspected["notes"].lower()
            assert digest(ROOT / frozen["full_context"]) == frozen["source_frame_sha256"]
            assert digest(ROOT / frozen["crop_path"]) == frozen["crop_sha256"]
            with Image.open(ROOT / frozen["full_context"]) as context, Image.open(ROOT / frozen["crop_path"]) as crop:
                expected = context.convert("RGB").crop(json.loads(frozen["crop_xyxy"]))
                assert expected.size == crop.size == (256, 256)
                assert expected.tobytes() == crop.convert("RGB").tobytes()
        plans.append(plan)
        all_predictions.append(detected)
        findings.append({"version": version, "confidence": plan["inference"]["confidence"], "frames": 2398, "detections": expected_count, "uncertain_crop_proposals": expected_count, "independently_verified_negatives": None})
    for key in ("model", "source_index", "required_source_audit", "crop"):
        assert plans[0][key] == plans[1][key]
    assert {k: v for k, v in plans[0]["inference"].items() if k != "confidence"} == {k: v for k, v in plans[1]["inference"].items() if k != "confidence"}
    for key, value in all_predictions[0].items():
        assert value == all_predictions[1][key]
    registry = read_csv(ROOT / "docs/experiment_registry.csv")
    assert len(registry) == len({row["id"] for row in registry}) == 139
    html = (ROOT / "docs/research_progress_dashboard.html").read_text(encoding="utf-8")
    assert registry == json.loads(re.search(r'<script id="snapshot" type="application/json">(.*?)</script>', html, re.S)[1])
    checked_links = 0
    for path in (ROOT / "docs").glob("*.md"):
        if path.name not in {"NEGATIVE_MINING_DESIGN_REVIEW.md", "RESEARCH_PROGRESS_DASHBOARD.md", "SCIENTIFIC_CLAIMS_STATUS.md", "RESULTS_MASTER_TABLE.md", "research_questions_and_evidence.md"}:
            continue
        for target in re.findall(r'\]\(([^)\n]+)\)', path.read_text(encoding="utf-8")):
            if "://" not in target and not target.startswith("#"):
                local = unquote(target.split("#")[0])
                if re.match(r"^/[A-Za-z]:/", local):
                    local = local[1:]
                assert (path.parent / local).is_file(), (path, target)
                checked_links += 1
    output.write_text(json.dumps({"status": "VERIFIED_SAVED_EVIDENCE", "checked_at_utc": datetime.now(timezone.utc).isoformat(), "recorded_input_cache_code_hashes_checked": len(expected_hashes), "external_frame_hashes_checked": len(index), "boundary_pairs_checked": len(geometry), "yield_checks": findings, "version1_predictions_subset_of_version2": True, "candidate_crop_pixels_verified": 5, "registry_records": len(registry), "markdown_links_checked": checked_links, "inference_or_training_performed_by_verifier": False, "native_recording_independence_proven": False}, indent=2)+"\n", encoding="utf-8")
    print(f"Verified saved evidence; wrote {output.relative_to(ROOT)}", flush=True)


if __name__ == "__main__":
    main()
