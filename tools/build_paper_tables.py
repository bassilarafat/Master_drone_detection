"""Freeze the paper's tables and main figure from saved evidence files (no training, no inference).

Sources (hash-recorded in manifest.json):
  * Clean_v2 release metadata: split_assignment.csv, cleaning_report.json
  * Validation: evaluation/val/summary.json of the nine controlled runs (epoch-100 last.pt)
  * Test: summary.json of the nine runs from the 28 Nov 2026 one-shot evaluation, and the
    scene-bootstrap intervals of the pre-specified second, analysis-only access
  * Model complexity: 06_results/model_complexity_20261204/complexity.json
Writes 06_results/paper_tables_20261204/: T1-T7 CSV files, tables.md, F1_test_contrasts.{png,pdf}, manifest.json.
"""
import csv
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from drone_detection.data_audit import digest
from drone_detection.paper_common import PROJECT_ROOT

OUT = PROJECT_ROOT / "06_results" / "paper_tables_20261204"
DATASET = PROJECT_ROOT / "02_datasets" / "DUT_Anti_UAV_Clean_v2"
TEST = PROJECT_ROOT / "06_results" / "DUT_Clean_v2_Test_20261128" / "test_predictions"
TEST_CI = PROJECT_ROOT / "06_results" / "DUT_Clean_v2_Test_redundancy_v1" / "bootstrap_ci.csv"
# Validation scene-bootstrap intervals from the Phase 0 diagnostic (2,000 draws, seed 20261203, 321 Val scenes).
VAL_CI = PROJECT_ROOT / "06_results" / "scene_redundancy_phase0_20261203" / "bootstrap_ci.csv"
COMPLEXITY = PROJECT_ROOT / "06_results" / "model_complexity_20261204" / "complexity.json"
SEEDS = (17, 42, 123)
ARMS = (("E0_960", "E0@960", "04_experiments/controlled_yolo26_v3/E0_Y26"),
        ("E1_P2_960", "E1-P2@960", "04_experiments/controlled_yolo26_v3/E1_Y26_P2"),
        ("E0_1280", "E0@1280", "04_experiments/controlled_yolo26_resolution_v1/E0_Y26_1280"))
LABEL = {a: l for a, l, _ in ARMS}
CONTRASTS = (("E1_P2_960", "E0_960"), ("E0_1280", "E0_960"), ("E0_1280", "E1_P2_960"))
SIZES = ("Tiny", "Small", "Medium", "Large")
# metric key -> (display name, unit); percentages are stored as fractions in summary.json
METRICS = {"mAP50": ("mAP50", "%"), "mAP50_95": ("mAP50-95", "%"), "precision": ("Precision", "%"),
           "recall": ("Recall", "%"), "F1": ("F1", "%"), "tiny_recall": ("Tiny recall", "%"),
           "FP_per_image": ("FP / image", "")}
SOURCES: dict[str, str] = {}


def load(path: Path):
    SOURCES[path.relative_to(PROJECT_ROOT).as_posix()] = digest(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.suffix == ".json" else list(csv.DictReader(path.open(encoding="utf-8")))


def flat(s: dict) -> dict:
    out = {k: s[k] for k in ("mAP50", "mAP50_95", "precision", "recall", "F1", "FP_per_image", "TP", "FP", "FN")}
    out.update({f"{z.lower()}_recall": s["recall_by_size"][z]["recall"] for z in SIZES})
    return out


def runs(split: str) -> dict:
    data = {}
    for arm, _, root in ARMS:
        for seed in SEEDS:
            path = (PROJECT_ROOT / root / f"seed_{seed}" / "evaluation" / "val" / "summary.json" if split == "val"
                    else TEST / f"{arm}_seed_{seed}" / "summary.json")
            s = load(path)
            if split == "test" and (s["arm"], s["seed"], s["split"]) != (arm, seed, "test"):
                raise ValueError(f"{path}: unexpected identity")
            data[(arm, seed)] = flat(s)
    return data


def pm(values, unit="%", digits=2):
    v = np.asarray(values, float) * (100 if unit == "%" else 1)
    return f"{v.mean():.{digits}f} ± {v.std(ddof=1):.{digits}f}"


def write(name: str, rows: list[dict]) -> None:
    with (OUT / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def md_table(rows: list[dict]) -> list[str]:
    keys = list(rows[0])
    return ["| " + " | ".join(keys) + " |", "|" + " --- |" * len(keys)] + ["| " + " | ".join(str(r[k]) for k in keys) + " |" for r in rows]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    md = ["# Paper tables (frozen)", "", f"Generated {datetime.now(timezone.utc).isoformat()} by `tools/build_paper_tables.py`. "
          "Every value is read from a saved evidence file; sources and hashes are in `manifest.json`. "
          "Mean ± sample SD (ddof = 1) over training seeds 17, 42, 123. Brackets: 95% paired scene-group bootstrap "
          "interval over the 186 Test scenes (10,000 draws); scene bootstrap is reported for Test only.", ""]

    # T1: historical -> Clean_v2 split transitions (retained images)
    assignment = load(DATASET / "split_assignment.csv")
    moves = Counter((r["old_split"], r["new_split"]) for r in assignment)
    t1 = [dict(historical_split=o, **{f"to_{n}": moves[(o, n)] for n in ("train", "val", "test")},
               retained=sum(moves[(o, n)] for n in ("train", "val", "test"))) for o in ("train", "val", "test")]
    changed = sum(v for (o, n), v in moves.items() if o != n)
    write("T1_split_transitions.csv", t1)
    md += ["## T1. Historical split -> Clean_v2 split (retained images)", "", *md_table(t1), "",
           f"{changed:,} of {len(assignment):,} retained images ({100 * changed / len(assignment):.2f}%) changed split; "
           f"{moves[('train', 'test')]:,} of {sum(r['new_split'] == 'test' for r in assignment):,} Clean_v2 Test images "
           "were historical Train images.", ""]

    # T2: Clean_v2 composition
    report = load(DATASET / "cleaning_report.json")
    groups = {s: len({r["scene_group_id"] for r in assignment if r["new_split"] == s}) for s in ("train", "val", "test")}
    t2 = []
    for s in ("train", "val", "test"):
        c = report["counts"][s]
        t2.append(dict(split=s, images=c["images"], objects=c["objects"], scene_groups=groups[s],
                       **{z.lower(): c[z.lower()] for z in SIZES},
                       tiny_or_small_pct=f"{100 * (c['tiny'] + c['small']) / c['objects']:.1f}"))
    write("T2_clean_v2_composition.csv", t2)
    md += ["## T2. Clean_v2 composition", "", *md_table(t2), "",
           f"Total {sum(r['images'] for r in t2):,} images, {report['scene_groups']:,} scene groups, "
           f"{report['allocation_blocks']} allocation blocks. Size bins: Tiny < 32², Small < 96², Medium < 256² px (original image).", ""]

    val, test = runs("val"), runs("test")
    test_ci = {(r["quantity"], r["metric"]): r for r in load(TEST_CI)}
    val_ci = {(r["quantity"], r["metric"]): r for r in load(VAL_CI) if r["subset"] == "all"}
    ci = test_ci
    ci_key = {"mAP50": "mAP50", "mAP50_95": "mAP50_95", "precision": "precision", "recall": "recall",
              "tiny_recall": "tiny_recall", "FP_per_image": "fp_per_image"}

    def arm_rows(data: dict, with_ci: bool) -> list[dict]:
        rows = []
        for arm, label, _ in ARMS:
            row = dict(arm=label)
            for key, (name, unit) in METRICS.items():
                row[name] = pm([data[(arm, s)][key] for s in SEEDS], unit, 2 if unit else 3)
                if with_ci and key in ci_key:
                    c = ci[(arm, ci_key[key])]
                    k = 100 if unit else 1
                    row[name] += f" [{k * float(c['ci95_low']):.{2 if unit else 3}f}, {k * float(c['ci95_high']):.{2 if unit else 3}f}]"
            for z in SIZES[1:]:
                row[f"{z} recall"] = pm([data[(arm, s)][f"{z.lower()}_recall"] for s in SEEDS])
            rows.append(row)
        return rows

    def contrast_rows(data: dict, cis) -> list[dict]:
        rows = []
        for a, b in CONTRASTS:
            for key, (name, unit) in METRICS.items():
                if key == "F1":
                    continue
                k = 100 if unit else 1
                d = [k * (data[(a, s)][key] - data[(b, s)][key]) for s in SEEDS]
                row = dict(contrast=f"{LABEL[a]} − {LABEL[b]}", metric=name + (" (pp)" if unit else ""),
                           **{f"seed_{s}": f"{v:+.{2 if unit else 3}f}" for s, v in zip(SEEDS, d)},
                           mean=f"{np.mean(d):+.{2 if unit else 3}f}", seeds_positive=f"{sum(v > 0 for v in d)}/3")
                if cis:
                    c = cis[(f"{a} - {b}", ci_key[key])]
                    row["scene_ci95"] = f"[{k * float(c['ci95_low']):+.{2 if unit else 3}f}, {k * float(c['ci95_high']):+.{2 if unit else 3}f}]"
                    row["ci_excludes_0"] = "yes" if float(c["ci95_low"]) > 0 or float(c["ci95_high"]) < 0 else "no"
                rows.append(row)
        return rows

    t3, t4, t5, t6 = arm_rows(val, False), contrast_rows(val, val_ci), arm_rows(test, True), contrast_rows(test, test_ci)
    for name, rows, title in (("T3_validation_per_arm.csv", t3, "T3. Validation (1,827 images, 1,867 objects), per arm"),
                              ("T4_validation_contrasts.csv", t4, "T4. Validation paired differences and scene-level intervals (321 scenes, 2,000 draws)"),
                              ("T5_test_per_arm.csv", t5, "T5. Locked Test (1,325 images, 1,377 objects), per arm"),
                              ("T6_test_contrasts.csv", t6, "T6. Locked Test paired differences and scene-level intervals")):
        write(name, rows)
        md += [f"## {title}", "", *md_table(rows), ""]

    comp = load(COMPLEXITY)["rows"]
    base = next(r for r in comp if r["arm"] == "E0_960")["gflops_fused"]
    t7 = [dict(arm=LABEL[arm], input=r["imgsz"], params_M=f"{r['params_fused'] / 1e6:.2f}", GFLOPs=f"{r['gflops_fused']:.1f}",
               relative_GFLOPs=f"×{r['gflops_fused'] / base:.2f}", strides=" ".join(map(str, r["strides"])))
          for arm, _, _ in ARMS for r in [next(x for x in comp if x["arm"] == arm)]]
    write("T7_model_complexity.csv", t7)
    md += ["## T7. Model complexity (fused inference model, Ultralytics get_flops)", "", *md_table(t7), "",
           "Latency was not measured under a controlled protocol and is not reported.", ""]

    figure(ci)
    md += ["## F1. Test contrasts with scene-level intervals", "", "![F1](F1_test_contrasts.png)", ""]
    (OUT / "tables.md").write_text("\n".join(md), encoding="utf-8")
    outputs = {p.name: digest(p) for p in sorted(OUT.iterdir()) if p.name != "manifest.json"}
    (OUT / "manifest.json").write_text(json.dumps(dict(created_at_utc=datetime.now(timezone.utc).isoformat(),
                                                       generator="tools/build_paper_tables.py",
                                                       generator_sha256=digest(Path(__file__)),
                                                       sources_sha256=SOURCES, outputs_sha256=outputs), indent=2), encoding="utf-8")
    print(f"Wrote {len(outputs)} files to {OUT}")


def figure(ci: dict) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, muted, mark = "#191919", "#666666", "#257de0"
    metrics = (("mAP50", "mAP50"), ("mAP50_95", "mAP50-95"), ("recall", "Recall"), ("precision", "Precision"),
               ("tiny_recall", "Tiny recall"))
    plt.rcParams.update({"font.size": 8, "font.family": "DejaVu Sans", "axes.edgecolor": muted, "text.color": ink,
                         "axes.labelcolor": ink, "xtick.color": muted, "ytick.color": ink})
    fig, axes = plt.subplots(1, len(CONTRASTS), figsize=(7.2, 2.4), sharey=True, sharex=True)
    for ax, (a, b) in zip(axes, CONTRASTS):
        for i, (key, name) in enumerate(metrics):
            r = ci[(f"{a} - {b}", key)]
            est, lo, hi = (100 * float(r[k]) for k in ("estimate", "ci95_low", "ci95_high"))
            y = len(metrics) - 1 - i
            ax.plot([lo, hi], [y, y], color=mark, lw=2, solid_capstyle="round")
            ax.plot(est, y, "o", ms=6, color=mark, mec="white", mew=1.5)
        ax.axvline(0, color=muted, lw=0.8, ls=(0, (3, 3)))
        ax.set_title(f"{LABEL[a]} − {LABEL[b]}", fontsize=8, color=ink)
        ax.set_yticks(range(len(metrics)), [n for _, n in metrics][::-1])
        ax.grid(axis="x", color="#e6e6e6", lw=0.6)
        ax.set_axisbelow(True)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.tick_params(axis="y", length=0)
    fig.supxlabel("Difference in percentage points (mean of 3 seeds; bar = 95% scene-bootstrap interval, 186 Test scenes)",
                  fontsize=7.5, color=muted)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"F1_test_contrasts.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
