"""Count Anti-UAV filename-prefix groups (first two '_' tokens = date_time) shared across splits.

Reads <dir>/sequences.csv from tools/inventory_external_antiuav.py and writes <dir>/prefix_overlap.json.
A shared prefix is a filename heuristic for a shared recording session, not verified native identity.
Usage: python tools/antiuav_prefix_overlap.py --dir 06_results/external_generalization_phase0_<date>
"""
import argparse, csv, json
from collections import Counter
from pathlib import Path
p = argparse.ArgumentParser(); p.add_argument("--dir", type=Path, required=True); d = p.parse_args().dir
rows = list(csv.DictReader((d / "sequences.csv").open()))
g = {s: {"_".join(r["sequence"].split("_")[:2]) for r in rows if r["split"] == s} for s in ("train", "val", "test")}
test_seq_per_prefix = Counter("_".join(r["sequence"].split("_")[:2]) for r in rows if r["split"] == "test")
res = dict(script="tools/antiuav_prefix_overlap.py",
           groups={s: len(v) for s, v in g.items()},
           test_and_train=len(g["test"] & g["train"]), test_and_val=len(g["test"] & g["val"]),
           train_and_val=len(g["train"] & g["val"]),
           test_only=len(g["test"] - g["train"] - g["val"]),
           test_sequences_per_prefix=dict(sorted(test_seq_per_prefix.items())))
(d / "prefix_overlap.json").write_text(json.dumps(res, indent=2)); print(json.dumps(res, indent=1))
