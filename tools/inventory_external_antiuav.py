"""Phase 0 inventory of the local Anti-UAV RGB-T copy (02_datasets/antiuav_rgpt), visible channel only.

Read-only. No model, no training, no Clean_v2 access. Reads each sequence's visible.mp4 header
(OpenCV) and visible.json annotations (exist, gt_rect = [x, y, w, h] in pixels), and writes:
  sequences.csv    one row per sequence
  summary.json     per-split totals, resolutions, annotation and size-bin counts, input hashes
Size bins are the project's original-pixel area bins: Tiny<32^2, Small<96^2, Medium<256^2, else Large.

Usage: python tools/inventory_external_antiuav.py --output 06_results/external_generalization_phase0_<date>
"""
import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "02_datasets/antiuav_rgpt"
BINS = (("Tiny", 32 ** 2), ("Small", 96 ** 2), ("Medium", 256 ** 2), ("Large", float("inf")))


def size_bin(area):
    return next(name for name, upper in BINS if area < upper)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inspect(split, seq):
    video, ann = seq / "visible.mp4", seq / "visible.json"
    row = dict(split=split, sequence=seq.name, video_exists=video.exists(), json_exists=ann.exists())
    cap = cv2.VideoCapture(str(video))
    row.update(width=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), height=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
               video_frames_header=int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), fps=round(cap.get(cv2.CAP_PROP_FPS), 3))
    cap.release()
    j = json.loads(ann.read_text())
    exist, rects = j["exist"], j["gt_rect"]
    bins, invalid, exist_no_box = Counter(), 0, 0
    for e, r in zip(exist, rects):
        if not e:
            continue
        if not r or len(r) != 4:
            exist_no_box += 1
            continue
        w, h = r[2], r[3]
        if w <= 0 or h <= 0:
            invalid += 1
            continue
        bins[size_bin(w * h)] += 1
    row.update(json_frames=len(exist), rect_entries=len(rects), exist_frames=sum(1 for e in exist if e),
               absent_frames=sum(1 for e in exist if not e), exist_but_missing_box=exist_no_box,
               nonpositive_box=invalid, **{f"n_{b}": bins[b] for b, _ in BINS},
               json_sha256=sha256(ann), video_bytes=video.stat().st_size)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    out = args.output if args.output.is_absolute() else ROOT / args.output
    out.mkdir(parents=True, exist_ok=False)
    rows = [inspect(split, seq) for split in ("train", "val", "test")
            for seq in sorted((SOURCE / split).iterdir()) if seq.is_dir()]
    with (out / "sequences.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary = dict(created_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                   script="tools/inventory_external_antiuav.py", source=SOURCE.relative_to(ROOT).as_posix(),
                   channel="visible", size_bins="Tiny<1024, Small<9216, Medium<65536, Large>=65536 px^2 (box area)",
                   python=sys.version.split()[0], opencv=cv2.__version__, splits={})
    for split in ("train", "val", "test", "all"):
        r = [x for x in rows if split == "all" or x["split"] == split]
        summary["splits"][split] = dict(
            sequences=len(r),
            prefix_groups_first_two_tokens=len({"_".join(x["sequence"].split("_")[:2]) for x in r}),
            resolutions=dict(Counter(f'{x["width"]}x{x["height"]}' for x in r)),
            fps=dict(Counter(str(x["fps"]) for x in r)),
            json_frames=sum(x["json_frames"] for x in r),
            video_frames_header=sum(x["video_frames_header"] for x in r),
            sequences_frame_count_mismatch=sum(x["json_frames"] != x["video_frames_header"] for x in r),
            exist_frames=sum(x["exist_frames"] for x in r), absent_frames=sum(x["absent_frames"] for x in r),
            exist_but_missing_box=sum(x["exist_but_missing_box"] for x in r),
            nonpositive_box=sum(x["nonpositive_box"] for x in r),
            boxes_by_size={b: sum(x[f"n_{b}"] for x in r) for b, _ in BINS},
            missing_video=sum(not x["video_exists"] for x in r), missing_json=sum(not x["json_exists"] for x in r))
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary["splits"], indent=1))


if __name__ == "__main__":
    main()
