"""Add the resolution-extension snapshot to the editable research board once."""
from collections import Counter
import csv
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
CONFIG = "configs/paper/E0_1280_RESOLUTION_CONTROL_V2.json"
LOCK = "configs/paper/E0_1280_RESOLUTION_CONTROL_V2_LOCK.json"
PREFLIGHT = "06_results/e0_1280_optimizer_preflight_20261121_attempt2/preflight.json"
REVIEW = "docs/E0_1280_RESOLUTION_CONTROL.md"
BASE = "04_experiments/controlled_yolo26_resolution_v1/E0_Y26_1280"


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def main():
    import os
    os.chdir(ROOT)
    rows = read_csv("docs/experiment_registry.csv")
    if any(row["id"].startswith("C-RES1280-") for row in rows):
        raise ValueError("Resolution snapshot already published; update existing rows for later progress")
    original_count = len(rows)
    original_counts = Counter(row["evidence_level"] for row in rows)
    report = json.loads(Path(PREFLIGHT).read_text())
    assert report["status"] == "PASS"
    state_path = f"{BASE}/seed_17/state.json"
    state = json.loads(Path(state_path).read_text())
    runtime_events = [json.loads(p.read_text()) for p in Path(f"{BASE}/seed_17/events").glob("*.json")]
    assert any(e["event"] == "runtime_verified" for e in runtime_events)
    assert not state["test_evaluated"]
    fields, new = list(rows[0]), []

    def append(identifier, title, level, status, source, finding, limitation, supporting=(), **extra):
        row = dict.fromkeys(fields, "")
        row.update(id=identifier, branch="C", research_question="RQ2", title=title,
                   evidence_level=level, status=status, kind="Resolution-control extension",
                   dataset="Clean_v2", split="Validation", training_split="Train", test_used_for_development="No",
                   arm="E0@1280", model="YOLO26s P3/P4/P5", protocol=CONFIG,
                   finding=finding, limitations=limitation, source_artifact=source,
                   supporting_artifacts=" | ".join([REVIEW, *supporting]), **extra)
        rows.append(row)
        new.append(row)

    append("C-RES1280-OLD-PREFLIGHT", "Archived float32 backward-only resolution preflight", "DIAGNOSTIC", "Complete / insufficient execution scope",
           "06_results/e0_1280_preflight_20261121/preflight.json",
           "Batch4 float32 backward completed. args.amp was assigned without an autocast context; no optimizer/EMA state was exercised.",
           "The 50,215,424-byte allocated-memory margin does not qualify actual AMP optimizer-state training.",
           ["tools/preflight_e0_1280.py"])
    append("C-RES1280-PREFLIGHT-FAILED", "Optimizer preflight attempt1 / process permission failure", "DIAGNOSTIC", "Failed / before optimizer updates",
           "06_results/e0_1280_optimizer_preflight_20261121/preflight.json",
           "Windows sandbox denied multiprocessing pipes before optimizer updates. Full dataset integrity check passed.",
           "An execution-environment failure; no E0@1280 efficacy conclusion.")
    append("C-RES1280-PREFLIGHT", "Actual AMP optimizer and resume resolution preflight", "DIAGNOSTIC", "Complete",
           PREFLIGHT,
           "Fixed 128 Train / 4 Val execution subset. Observed autocast/FP16; actual optimizer steps 1 then 9 after resume. Minimum reserved headroom 2.313049 GiB.",
           "Subset execution only. Native subset AP is not an official endpoint; headroom is an engineering screen.",
           ["06_results/e0_1280_optimizer_preflight_20261121_attempt2/state_restore_witness.json", LOCK],
           gpu_memory="Fresh/resumed peak allocated 4.607991 / 4.682499 GiB; maximum reserved 5.646484 GiB",
           configuration="imgsz1280, physical batch4, accumulation4, AMP, MuSGD, pinned environment", optimizer_steps="1 / 9 cumulative diagnostic", resume_count="1 diagnostic")
    for seed in (17, 42, 123):
        active = seed == 17
        completed = state.get("last_completed_epoch", 0) if active else 0
        append(f"C-RES1280-SEED{seed}", f"E0 resolution control at 1280 / seed {seed}", "PLANNED",
               "Running / official endpoint pending" if active else "Planned / not started",
               state_path if active else CONFIG,
               "Full fixed-population training launched; official epoch100 endpoint remains unavailable." if active else "Prespecified resolution-only arm; no completed training or endpoint.",
               "PLANNED labels the unmeasured endpoint; status separately records execution. Do not compare partial trainer metrics as the final result.",
               [LOCK, f"{BASE}/seed_17/resolved_training.json"] if active else [LOCK],
               seed=str(seed), epochs=f"{completed}/100" if active else "100 planned",
               evaluator="Pinned v3 unified Validation evaluator at imgsz1280; AP floor .001, operating .25, match .50, NMS .70",
               configuration="Only train/evaluation imgsz changes 960 to1280; batch4, nominal16, accumulation4, AMP, MuSGD retained",
               initialization="Same pinned public backbone modules0..10; donor 646f8bc3fe0a656803d95c294f7852321748cb29d13466a1af8862e2db384a1b",
               start_utc=state["started_at_utc"] if active else "",
               comparable_to=f"E0-{seed} primary; E1-{seed} secondary after fixed epoch100 evaluation",
               next_dependency="Complete epoch100 and unified Validation evaluation; retain all three prespecified seeds.",
               optimizer_steps=str(state.get("optimizer_steps", "")) if active else "", resume_count="0" if active else "")
    rows.sort(key=lambda r: (r["branch"], r["id"]))
    with Path("docs/experiment_registry.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    counts = Counter(row["evidence_level"] for row in rows)
    dashboard_path = Path("docs/RESEARCH_PROGRESS_DASHBOARD.md")
    dashboard = dashboard_path.read_text(encoding="utf-8")
    dashboard = re.sub(r'^> \*\*Next executable study\*\*.*$', '> **Resolution extension** · Actual AMP/optimizer/resume preflight passed. E0@1280 seed 17 is running; seeds 42/123 remain planned. Fixed epoch100 results are pending. [Protocol and execution review](E0_1280_RESOLUTION_CONTROL.md)', dashboard, flags=re.M)
    dashboard = re.sub(r'^\| C2 · E0 resolution control.*$', '| C2 · E0 resolution control | Can E0@1280 account for the observed P2@960 difference? | 🟡 Seed17 running · 42/123 planned | Same sealed v3 settings except train/eval resolution. No official endpoint yet. [Execution review](E0_1280_RESOLUTION_CONTROL.md) |', dashboard, flags=re.M)
    dashboard = dashboard.replace(f"**{original_count} records**", f"**{len(rows)} records**").replace("**97** with execution or audit evidence", "**101** with execution or audit evidence")
    for level, count in original_counts.items():
        dashboard = dashboard.replace(f"| {level} | {count} |", f"| {level} | {counts[level]} |")
    match = re.search(r'(<summary><b>C · Controlled P2 study</b>.*?</summary>)(.*?)(</details>)', dashboard, re.S)
    assert match
    cards = ""
    for row in new:
        support = [row["source_artifact"], *row["supporting_artifacts"].split(" | ")]
        links = " · ".join(f"[{Path(p).name}]({'../'+p if not p.startswith('docs/') else p[5:]})" for p in support)
        cards += f"\n#### {row['id']} · {row['title']}\n\n**{row['status']}** · {row['evidence_level']} · RQ2\n\n- **Finding** — {row['finding']}\n- **Limit** — {row['limitations']}\n- **Evidence** — {links}\n\n"
    header = re.sub(r'\d+ records', f"{sum(r['branch']=='C' for r in rows)} records", match[1])
    dashboard = dashboard[:match.start()]+header+match[2]+cards+match[3]+dashboard[match.end():]
    dashboard += "\n## Resolution-control launch · 21 November 2026\n\nE0@1280 seed17 is running under a new lock and isolated output directory. The actual AMP/optimizer-state preflight passed; the old backward-only memory diagnostic is explicitly qualified. Seeds42/123 remain planned. The original six official results are unchanged. Endpoint evidence remains PLANNED until the fixed epoch100 export exists, even while execution status is Running. [Execution review](E0_1280_RESOLUTION_CONTROL.md)\n"
    dashboard_path.write_text(dashboard, encoding="utf-8")
    html_path = Path("docs/research_progress_dashboard.html")
    html = html_path.read_text(encoding="utf-8")
    snapshot = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    html = re.sub(r'(<script id="snapshot" type="application/json">).*?(</script>)', lambda m: m[1]+snapshot+m[2], html, flags=re.S)
    old = "  $('nextRun').textContent=next?next.replace('-',' · seed '):'Prepare verified E2/E3 data';"
    replacement = "  const resolution=data.find(r=>r.id.startsWith('C-RES1280-SEED')&&/Running|Starting/.test(r.status));\n  $('nextRun').textContent=next?next.replace('-',' · seed '):resolution?'E0@1280 seed '+resolution.seed+' running':'Prepare verified E2/E3 data';"
    assert old in html
    html = html.replace(old, replacement)
    panel = '<section><h2>Resolution-control extension</h2><div class="panel"><p><strong>E0@1280 seed 17 is running.</strong> Seeds 42 and 123 remain planned. Actual AMP, optimizer-state and checkpoint-resume checks passed; minimum reserved-memory headroom was 2.31 GiB. The six completed official P2-study results remain the current endpoint evidence.</p><p><a href="E0_1280_RESOLUTION_CONTROL.md">Protocol, corrected old-preflight interpretation and execution status</a></p></div></section>'
    html = html.replace('<section id="register">', panel+'<section id="register">')
    html_path.write_text(html, encoding="utf-8")
    with Path("docs/RESULTS_MASTER_TABLE.md").open("a", encoding="utf-8") as handle:
        handle.write("\n## Resolution extension: execution evidence, no official endpoint yet\n\n[Protocol and execution review](E0_1280_RESOLUTION_CONTROL.md). Native subset preflight metrics are excluded from efficacy tables.\n\n| ID | Evidence level | Status | Finding | Source |\n| --- | --- | --- | --- | --- |\n")
        for row in new:
            handle.write(f"| {row['id']} | {row['evidence_level']} | {row['status']} | {row['finding']} | [Source](../{row['source_artifact']}) |\n")
    with Path("docs/research_questions_and_evidence.md").open("a", encoding="utf-8") as handle:
        handle.write("\n## RQ2 extension: resolution control\n\nE0@1280 uses the same v3 settings as E0@960 except input resolution at train and unified evaluation. Seed17 is running; seeds42/123 remain prespecified. The actual-AMP optimizer/resume preflight is DIAGNOSTIC. No resolution efficacy result exists yet. Primary paired contrast: E0@1280 minus E0@960; secondary: E0@1280 versus E1-P2@960. [Prospective protocol and limits](E0_1280_RESOLUTION_CONTROL.md)\n")
    with Path("docs/SCIENTIFIC_CLAIMS_STATUS.md").open("a", encoding="utf-8") as handle:
        handle.write("| Raising E0 input resolution explains the P2 difference | DIAGNOSTIC actual-AMP preflight passed; seed17 running, 42/123 planned | Efficacy unmeasured | A prospectively controlled resolution extension is underway. | E0@1280 matches/exceeds P2 or has measured latency/FPS. | All three fixed-epoch endpoints, paired contrasts and separately controlled timing. | [Resolution review](E0_1280_RESOLUTION_CONTROL.md) |\n")
    with Path("docs/RESEARCH_PROGRESS_FLOWCHART.md").open("a", encoding="utf-8") as handle:
        handle.write('\n```mermaid\nflowchart TD\n    Base["Completed v3 E0/E1 study at 960 · six verified endpoints"]\n    Base --> Resolution["Resolution-only E0@1280 · preserve v3 batch4 / AMP / accumulation4"]\n    Resolution --> Gate["Actual AMP + MuSGD state + resume preflight passed"]\n    Gate --> Lock["New version2 executable lock"]\n    Lock --> S17["Seed17 running · no endpoint yet"]\n    Lock --> S42["Seed42 planned"]\n    Lock --> S123["Seed123 planned"]\n    S17 --> Endpoint["Every seed: fixed epoch100 last.pt + unified Validation"]\n    S42 --> Endpoint\n    S123 --> Endpoint\n    Endpoint --> Contrast["Paired resolution and P2 contrasts · mean + sample SD"]\n    classDef done fill:#dcf2e9,stroke:#257253,color:#14392b\n    classDef ongoing fill:#fff4c8,stroke:#967412,color:#493900\n    classDef pending fill:#e9effb,stroke:#3a5f99,color:#193050\n    class Base,Resolution,Gate,Lock done\n    class S17 ongoing\n    class S42,S123,Endpoint,Contrast pending\n```\n')
    print(json.dumps(dict(records=len(rows), evidence_levels=counts), indent=2))


if __name__ == "__main__":
    main()
