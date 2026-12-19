"""Sequential queue for the sealed follow-up study (2026-12-15); orchestration only.

Runs the planned cells of configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215.json in the sealed order
(cells as listed, seeds 17, 42, 123 within each cell) by calling the sealed runner
tools/run_followup_p2t_leakage.py as a subprocess. It never imports or edits the runner, the
protocol, the lock or the injection plan, and it never reads Test. It is not one of the lock's
bound inputs; it changes nothing the runner validates.

Per cell, decided from the cell's own state.json / evaluation.json:
  no state                      -> start
  COMPLETED + Validation evaluated, not pruned -> prune (author-approved 2026-12-18), then next
  COMPLETED + evaluated + pruned -> skip
  STARTING/TRAINING, runner process alive  -> wait
  STARTING/TRAINING, no runner process     -> resume once (stale after crash/reboot)
  anything else (PAUSED, INTERRUPTED_OR_FAILED, STOPPED_BY_PROTOCOL_RULE,
  FAILED_DATASET_INTEGRITY, COMPLETED without evaluation) -> stop the queue for a human decision.

The queue also stops when the runner exits non-zero, when the cell is not COMPLETED afterwards,
when free disk space is below --min-free-gb before a start/resume, or when the file
04_experiments/followup_20261215/QUEUE_STOP exists (checked before each new cell; a running cell
is not interrupted; use the runner's --mode pause for that).

Events are appended to 04_experiments/followup_20261215_logs/queue_events.jsonl.
Usage (repo root):
  python tools/run_followup_queue.py --status      # print the plan state, change nothing
  python tools/run_followup_queue.py               # run the queue
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215.json"
RUNNER = ROOT / "tools/run_followup_p2t_leakage.py"
LOGS = ROOT / "04_experiments/followup_20261215_logs"
STOP_FILE = ROOT / "04_experiments/followup_20261215/QUEUE_STOP"
SEEDS = (17, 42, 123)
ACTIVE = {"STARTING", "TRAINING"}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def planned_cells(config: dict) -> list[tuple[str, int, int]]:
    return [(arm, level, seed) for arm, level in config["plan"] for seed in SEEDS]


def cell_dir(config: dict, arm: str, level: int, seed: int) -> Path:
    return ROOT / config["output_root"] / arm / f"L{level}" / f"seed_{seed}"


def read_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def decide(state: dict | None, evaluation: dict | None, pruned: bool, alive: bool) -> str:
    """Pure decision for one cell: start | prune | skip | wait | resume | stop:<reason>."""
    if state is None:
        return "start"
    status = state.get("status")
    if status == "COMPLETED":
        if not evaluation or evaluation.get("status") != "COMPLETED":
            return "stop:completed_without_validation_evaluation"
        return "skip" if pruned else "prune"
    if status in ACTIVE:
        return "wait" if alive else "resume"
    return f"stop:{status}"


def runner_alive(arm: str, level: int, seed: int) -> bool:
    """True if a runner process for this exact cell is running (Windows process table)."""
    cmd = ["powershell", "-NoProfile", "-Command",
           "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | ForEach-Object { $_.CommandLine }"]
    out = subprocess.run(cmd, capture_output=True, text=True).stdout
    for line in out.splitlines():
        if "run_followup_p2t_leakage.py" not in line or ("start" not in line and "resume" not in line):
            continue
        parts = line.split()
        def arg(name):
            return parts[parts.index(name) + 1].strip('"') if name in parts else None
        if arg("--arm") == arm and arg("--level") == str(level) and arg("--seed") == str(seed):
            return True
    return False


def log_event(**payload) -> None:
    LOGS.mkdir(parents=True, exist_ok=True)
    with (LOGS / "queue_events.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(dict(time_utc=now(), **payload)) + "\n")
    print(json.dumps(payload), flush=True)


def run_runner(mode: str, arm: str, level: int, seed: int) -> int:
    name = f"{arm}_L{level}_seed{seed}"
    if mode != "start" or (LOGS / f"{name}.log").exists():
        name += f".{mode}_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}"
    with (LOGS / f"{name}.log").open("w", encoding="utf-8") as out:
        proc = subprocess.run([sys.executable, str(RUNNER), "--mode", mode, "--arm", arm,
                               "--level", str(level), "--seed", str(seed)],
                              cwd=ROOT, stdout=out, stderr=subprocess.STDOUT)
    return proc.returncode


def status(config: dict) -> list[dict]:
    rows = []
    for arm, level, seed in planned_cells(config):
        base = cell_dir(config, arm, level, seed)
        state = read_json(base / "state.json")
        evaluation = read_json(base / "evaluation/val/evaluation.json")
        rows.append(dict(arm=arm, level=level, seed=seed,
                         status=state.get("status") if state else None,
                         epoch=state.get("last_completed_epoch") if state else None,
                         evaluated=bool(evaluation and evaluation.get("status") == "COMPLETED"),
                         pruned=(base / "pruned_checkpoints.json").is_file()))
    return rows


def run_queue(config: dict, min_free_gb: float, poll_s: int) -> int:
    resumed = set()
    log_event(event="queue_started", cells=len(planned_cells(config)))
    for arm, level, seed in planned_cells(config):
        cell = dict(arm=arm, level=level, seed=seed)
        while True:
            base = cell_dir(config, arm, level, seed)
            state = read_json(base / "state.json")
            alive = bool(state and state.get("status") in ACTIVE and runner_alive(arm, level, seed))
            action = decide(state, read_json(base / "evaluation/val/evaluation.json"),
                            (base / "pruned_checkpoints.json").is_file(), alive)
            if action == "skip":
                break
            if action == "wait":
                time.sleep(poll_s)
                continue
            if action.startswith("stop:"):
                log_event(event="queue_stopped", reason=action[5:], **cell)
                return 2
            if action == "prune":
                code = run_runner("prune", arm, level, seed)
                log_event(event="pruned" if code == 0 else "prune_failed", exit_code=code, **cell)
                if code != 0:
                    return 3
                break
            # start or resume
            if STOP_FILE.exists():
                log_event(event="queue_stopped", reason="QUEUE_STOP file present", **cell)
                return 0
            if action == "resume":
                if (arm, level, seed) in resumed:
                    log_event(event="queue_stopped", reason="second resume needed in one queue session", **cell)
                    return 2
                resumed.add((arm, level, seed))
            free_gb = shutil.disk_usage(ROOT).free / 1024 ** 3
            if free_gb < min_free_gb:
                log_event(event="queue_stopped", reason=f"free disk {free_gb:.1f} GB < {min_free_gb} GB", **cell)
                return 4
            log_event(event=f"{action}_begin", free_gb=round(free_gb, 1), **cell)
            code = run_runner(action, arm, level, seed)
            log_event(event=f"{action}_end", exit_code=code, **cell)
            if code != 0:
                log_event(event="queue_stopped", reason=f"runner exit code {code}", **cell)
                return 3
            # loop again: the cell must now be COMPLETED + evaluated, which leads to prune
    log_event(event="queue_finished")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--status", action="store_true", help="print plan state and exit")
    parser.add_argument("--min-free-gb", type=float, default=15.0)
    parser.add_argument("--poll-seconds", type=int, default=300)
    args = parser.parse_args()
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    if args.status:
        for row in status(config):
            print(row)
        return 0
    return run_queue(config, args.min_free_gb, args.poll_seconds)


if __name__ == "__main__":
    raise SystemExit(main())
