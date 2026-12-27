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

Optional rest cycle (--rest-every-hours H --rest-minutes M, author request 2026-12-20): after H hours
of training the queue asks the runner to pause at the next epoch boundary (the runner's own pause
mode), waits M minutes with the GPU idle, then resumes the same cell from its checkpoint. The
training recipe is unchanged; the training-time counter runs across cells and restarts after
each rest.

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


def planned_cells(config: dict, part: str = "all") -> list[tuple[str, int, int]]:
    """Sealed order; part 'A' keeps only level-0 cells (deviation 1, 2026-12-20: Part B deferred);
    part 'L40' keeps only E0_960 at level 40 (deviation 2, 2026-12-27: reduced Part B)."""
    cells = [(arm, level, seed) for arm, level in config["plan"] for seed in SEEDS]
    if part == "A":
        return [c for c in cells if c[1] == 0]
    if part == "L40":
        return [c for c in cells if (c[0], c[1]) == ("E0_960", 40)]
    return cells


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


def runner_log(mode: str, arm: str, level: int, seed: int) -> Path:
    name = f"{arm}_L{level}_seed{seed}"
    if mode != "start" or (LOGS / f"{name}.log").exists():
        name += f".{mode}_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}"
    return LOGS / f"{name}.log"


def runner_command(mode: str, arm: str, level: int, seed: int) -> list[str]:
    return [sys.executable, str(RUNNER), "--mode", mode, "--arm", arm, "--level", str(level), "--seed", str(seed)]


def run_runner(mode: str, arm: str, level: int, seed: int) -> int:
    """Short runner modes (prune, pause): run to completion and return the exit code."""
    with runner_log(mode, arm, level, seed).open("w", encoding="utf-8") as out:
        return subprocess.run(runner_command(mode, arm, level, seed), cwd=ROOT,
                              stdout=out, stderr=subprocess.STDOUT).returncode


def launch_runner(mode: str, arm: str, level: int, seed: int) -> subprocess.Popen:
    """Training modes (start, resume): launch without waiting; the queue supervises the process."""
    with runner_log(mode, arm, level, seed).open("w", encoding="utf-8") as out:
        return subprocess.Popen(runner_command(mode, arm, level, seed), cwd=ROOT,
                                stdout=out, stderr=subprocess.STDOUT)


def status(config: dict, part: str = "all") -> list[dict]:
    rows = []
    for arm, level, seed in planned_cells(config, part):
        base = cell_dir(config, arm, level, seed)
        state = read_json(base / "state.json")
        evaluation = read_json(base / "evaluation/val/evaluation.json")
        rows.append(dict(arm=arm, level=level, seed=seed,
                         status=state.get("status") if state else None,
                         epoch=state.get("last_completed_epoch") if state else None,
                         evaluated=bool(evaluation and evaluation.get("status") == "COMPLETED"),
                         pruned=(base / "pruned_checkpoints.json").is_file()))
    return rows


def run_queue(config: dict, min_free_gb: float, poll_s: int, part: str = "all",
              rest_every_h: float = 0.0, rest_min: float = 0.0) -> int:
    """Run the planned cells in order. With rest_every_h > 0, after that many hours of training the
    queue requests a pause at the next epoch boundary, waits rest_min minutes, then resumes the cell
    (author request 2026-12-20, laptop rest; the training recipe is unchanged)."""
    resumed = set()
    log_event(event="queue_started", part=part, cells=len(planned_cells(config, part)),
              rest_every_h=rest_every_h, rest_min=rest_min)
    last_rest = time.monotonic()
    for arm, level, seed in planned_cells(config, part):
        cell = dict(arm=arm, level=level, seed=seed)
        proc = None          # runner launched by this queue for this cell
        rest_pending = False  # a rest pause was requested for this cell
        while True:
            base = cell_dir(config, arm, level, seed)
            if proc is not None and proc.poll() is not None:
                code, proc = proc.returncode, None
                log_event(event="runner_exited", exit_code=code, **cell)
                if code != 0:
                    log_event(event="queue_stopped", reason=f"runner exit code {code}", **cell)
                    return 3
            state = read_json(base / "state.json")
            running = proc is not None or bool(state and state.get("status") in ACTIVE
                                               and runner_alive(arm, level, seed))
            if rest_pending and not running:
                status_now = state.get("status") if state else None
                log_event(event="rest_begin", minutes=rest_min, status=status_now,
                          epoch=state.get("last_completed_epoch") if state else None, **cell)
                time.sleep(rest_min * 60)
                rest_pending, last_rest = False, time.monotonic()
                log_event(event="rest_end", **cell)
                if status_now == "PAUSED":
                    action = "resume_after_rest"
                else:
                    continue  # e.g. the cell completed during the pause request: normal handling
            elif running:
                if rest_every_h > 0 and not rest_pending and time.monotonic() - last_rest >= rest_every_h * 3600:
                    code = run_runner("pause", arm, level, seed)
                    log_event(event="rest_requested", exit_code=code, **cell)
                    if code != 0:
                        log_event(event="queue_stopped", reason="pause request failed", **cell)
                        return 3
                    rest_pending = True
                time.sleep(poll_s)
                continue
            else:
                action = decide(state, read_json(base / "evaluation/val/evaluation.json"),
                                (base / "pruned_checkpoints.json").is_file(), False)
            if action == "skip":
                break
            if action.startswith("stop:"):
                log_event(event="queue_stopped", reason=action[5:], **cell)
                return 2
            if action == "prune":
                code = run_runner("prune", arm, level, seed)
                log_event(event="pruned" if code == 0 else "prune_failed", exit_code=code, **cell)
                if code != 0:
                    return 3
                break
            # start, resume (stale run after crash/reboot) or resume_after_rest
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
            mode = "start" if action == "start" else "resume"
            log_event(event=f"{action}_begin", free_gb=round(free_gb, 1), **cell)
            proc = launch_runner(mode, arm, level, seed)
            time.sleep(min(poll_s, 60))
    log_event(event="queue_finished", part=part)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--status", action="store_true", help="print plan state and exit")
    parser.add_argument("--min-free-gb", type=float, default=15.0)
    parser.add_argument("--poll-seconds", type=int, default=300)
    parser.add_argument("--rest-every-hours", type=float, default=0.0,
                        help="pause training at an epoch boundary after this many hours (0 = never)")
    parser.add_argument("--rest-minutes", type=float, default=30.0, help="length of each rest pause")
    parser.add_argument("--part", choices=["all", "A", "L40"], default="all",
                        help="A: level-0 cells only (Part B deferred, docs/FOLLOWUP_P2T_LEAKAGE_DEVIATION_20261220.md); "
                             "L40: E0_960 at level 40 only (reduced Part B, docs/FOLLOWUP_P2T_LEAKAGE_DEVIATION2_20261227.md)")
    args = parser.parse_args()
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    if args.status:
        for row in status(config, args.part):
            print(row)
        return 0
    return run_queue(config, args.min_free_gb, args.poll_seconds, args.part,
                     args.rest_every_hours, args.rest_minutes)


if __name__ == "__main__":
    raise SystemExit(main())
