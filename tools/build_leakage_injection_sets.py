"""Build the pre-registered leakage-injection plan for the 2026-12-15 follow-up study.

Reads only ``dataset_manifest.csv`` of the frozen Clean_v2 release (no images, labels or
predictions). Test rows are used for exactly one purpose: collecting their SHA-256 values
so that the plan can be checked to contain none of them. No Test file is opened.

Writes (once; refuses to overwrite):
  configs/paper/followup_20261215/injection_manifest.csv   one row per Train/Validation image
  configs/paper/followup_20261215/injection_plan.json      per-level counts and invariants

Usage:  python tools/build_leakage_injection_sets.py [--check]
  --check  rebuild in memory and compare with the written files (determinism check).
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from drone_detection.data_audit import digest  # noqa: E402
from drone_detection.leakage_injection import build_plan  # noqa: E402
from drone_detection.paper_common import pin_release, read_csv, write_csv  # noqa: E402

CONFIG = ROOT / "configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215.json"
OUT = ROOT / "configs/paper/followup_20261215"
FIELDS = ["new_relative_image", "image_sha256", "scene_group_id", "new_split", "role", "objects", "tiny",
          "donor_group_rank", "donor_from_level", "removed_from_level"]


def build():
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    dataset = ROOT / config["dataset_release"]["path"]
    pin_release(dataset, config["dataset_release"], full=False)
    rows = read_csv(dataset / "dataset_manifest.csv")
    test_hashes = {r["image_sha256"] for r in rows if r["new_split"] == "test"}
    kept = [r for r in rows if r["new_split"] in ("train", "val")]
    records, meta = build_plan(kept, test_hashes=test_hashes, partition_seed=config["partition_seed"],
                               levels=config["levels"])
    meta.update(source_manifest_sha256=digest(dataset / "dataset_manifest.csv"),
                configuration_sha256=digest(CONFIG), test_hashes_checked=len(test_hashes))
    return records, meta


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    records, meta = build()
    manifest, plan = OUT / "injection_manifest.csv", OUT / "injection_plan.json"
    if args.check:
        tmp = OUT / "_check_manifest.csv"
        write_csv(tmp, records, FIELDS)
        same = digest(tmp) == digest(manifest) and json.loads(plan.read_text(encoding="utf-8")) == meta
        tmp.unlink()
        print(json.dumps(dict(deterministic_rebuild_identical=same), indent=2))
        sys.exit(0 if same else 1)
    OUT.mkdir(parents=True, exist_ok=True)
    if manifest.exists() or plan.exists():
        raise FileExistsError("Injection plan already written; never overwrite a pre-registered plan")
    write_csv(manifest, records, FIELDS)
    with plan.open("x", encoding="utf-8") as handle:
        json.dump(meta, handle, indent=2)
        handle.write("\n")
    print(json.dumps({k: v for k, v in meta.items() if k not in ("levels_summary", "excluded_exact_duplicate_donors")}
                     | dict(levels=[{k: v for k, v in s.items() if k != "exposed_group_ids"} for s in meta["levels_summary"]]),
                     indent=2))


if __name__ == "__main__":
    main()
