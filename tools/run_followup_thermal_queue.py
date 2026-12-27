"""Thermal-supervised queue for the sealed follow-up runner (author request 2026-12-27). Orchestration only.

Reuses tools/run_followup_queue.py (cell plan, cell state, decide(), prune, logging) and the sealed
runner's own modes (start / resume / pause / prune). It never edits the runner, protocol, locks,
training settings or the injection plan, and it never reads Test. Hardware settings are never
changed (no clocks, voltages, fans, power limits, BIOS or protections) and the system is never
shut down: the only actions are "pause at the next epoch boundary" and "stop the runner process".

Policy (src/drone_detection/thermal_guard.Policy; every value is printed at start):
  schedule   after 2 h of training: pause at the next epoch boundary, rest >= 15 min;
             between completed seeds: rest >= 30 min; before any start/resume: cool first.
             Only one rest at a time: reasons that coincide are merged, the longest minimum applies,
             and the 2-h training clock restarts after every rest.
  sampling   GPU every 10 s (nvidia-smi: temperature, T.Limit margin, utilization, power, memory,
             thermal/power throttle reasons); CPU package only from a running Libre/OpenHardwareMonitor.
  pause      GPU >= 80 C (or <= 7 C below the GPU's max operating temperature) for 60 s, CPU >= 90 C
             for 60 s, or hardware thermal slowdown active: pause at the next epoch boundary.
  stop       GPU >= 85 C, <= 2 C below max operating, or CPU >= 95 C: the runner process tree is
             terminated at once (Windows Job Object); it resumes later from its last epoch checkpoint.
  resume     only after GPU < 65 C (and CPU < 75 C when measured) for 3 min without interruption and
             the minimum rest; the rest is extended as needed, up to 2 h, then the queue halts.
  fail-safe  no GPU reading for 30 s: stop and halt. GPU not released after a pause/stop: halt.
             Pause not effective in 20 min: stop. > 6 thermal pauses or > 2 emergency stops per seed,
             or > 3 emergency stops in total: halt. If this queue process dies, Windows terminates the
             runner (kill-on-close Job Object), so training never runs unsupervised.

Logs: 04_experiments/followup_20261215_logs/thermal/<cell>__<session>.csv (one row per sample) and
<cell>__<session>_summary.json; events also go to queue_events.jsonl.

Usage (repo root):
  python tools/run_followup_thermal_queue.py --part L40 --probe     # read sensors once, start nothing
  python tools/run_followup_thermal_queue.py --part L40             # run
"""
from __future__ import annotations

import argparse
import csv
from dataclasses import asdict
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from drone_detection.thermal_guard import (CoolingGate, Policy, Reading, SeedStats, Sensors,  # noqa: E402
                                           ThermalWatch, released)

_spec = importlib.util.spec_from_file_location("run_followup_queue", ROOT / "tools/run_followup_queue.py")
q = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(q)

THERMAL_LOGS = q.LOGS / "thermal"
HALT = "halt"


# ---------------------------------------------------------------- Windows process lifetime
class Job:
    """Windows Job Object with KILL_ON_JOB_CLOSE: the runner and its data-loader workers die with
    this queue process, and terminate() stops the whole tree at once."""

    def __init__(self):
        import ctypes
        from ctypes import wintypes
        self.ctypes, self.wintypes = ctypes, wintypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateJobObjectW.restype = wintypes.HANDLE
        k.CreateJobObjectW.argtypes = (ctypes.c_void_p, wintypes.LPCWSTR)
        k.SetInformationJobObject.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD)
        k.AssignProcessToJobObject.argtypes = (wintypes.HANDLE, wintypes.HANDLE)
        k.TerminateJobObject.argtypes = (wintypes.HANDLE, wintypes.UINT)
        k.CloseHandle.argtypes = (wintypes.HANDLE,)

        class Basic(ctypes.Structure):
            _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                        ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                        ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                        ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                        ("SchedulingClass", wintypes.DWORD)]

        class IoCounters(ctypes.Structure):
            _fields_ = [(n, ctypes.c_uint64) for n in ("ReadOperationCount", "WriteOperationCount",
                                                       "OtherOperationCount", "ReadTransferCount",
                                                       "WriteTransferCount", "OtherTransferCount")]

        class Extended(ctypes.Structure):
            _fields_ = [("BasicLimitInformation", Basic), ("IoInfo", IoCounters),
                        ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                        ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]

        self.k = k
        self.handle = k.CreateJobObjectW(None, None)
        if not self.handle:
            raise OSError("CreateJobObject failed")
        info = Extended()
        info.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not k.SetInformationJobObject(self.handle, 9, ctypes.byref(info), ctypes.sizeof(info)):
            raise OSError("SetInformationJobObject failed")

    def assign(self, proc: subprocess.Popen) -> None:
        if not self.k.AssignProcessToJobObject(self.handle, self.wintypes.HANDLE(int(proc._handle))):
            raise OSError(f"AssignProcessToJobObject failed ({self.ctypes.get_last_error()})")

    def terminate(self) -> None:
        self.k.TerminateJobObject(self.handle, 1)


# ---------------------------------------------------------------- real environment
class RealEnv:
    def __init__(self, config: dict, policy: Policy):
        self.config, self.policy = config, policy
        self.clock, self.sleep = time.monotonic, time.sleep
        self.sensors = Sensors(self.clock)
        self.job = Job()

    def launch(self, mode, cell):
        proc = q.launch_runner(mode, *cell)
        try:
            self.job.assign(proc)
        except OSError:
            proc.kill()
            raise
        return proc

    def kill(self, proc):
        self.job.terminate()
        try:
            proc.wait(timeout=60)
        except subprocess.TimeoutExpired:
            proc.kill()

    def pause(self, cell):
        return q.run_runner("pause", *cell)

    def prune(self, cell):
        return q.run_runner("prune", *cell)

    def state(self, cell):
        return q.read_json(q.cell_dir(self.config, *cell) / "state.json")

    def evaluation(self, cell):
        return q.read_json(q.cell_dir(self.config, *cell) / "evaluation/val/evaluation.json")

    def pruned(self, cell):
        return (q.cell_dir(self.config, *cell) / "pruned_checkpoints.json").is_file()

    def runner_alive(self, cell):
        return q.runner_alive(*cell)

    def stop_requested(self):
        return q.STOP_FILE.exists()

    def free_gb(self):
        return shutil.disk_usage(ROOT).free / 1024 ** 3

    def log(self, **payload):
        q.log_event(**payload)


# ---------------------------------------------------------------- orchestration
class ThermalQueue:
    def __init__(self, env, cells, policy: Policy, min_free_gb: float = 15.0, log_dir: Path | None = THERMAL_LOGS):
        self.env, self.cells, self.p, self.min_free_gb, self.log_dir = env, cells, policy, min_free_gb, log_dir
        self.session = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self.train_clock = 0.0          # training seconds since the last rest (any kind)
        self.need_seed_rest = False     # a seed completed in this session; rest before the next start
        self.emergency_total = 0
        self.baseline_mem = None
        self.writer = None
        self.summaries = []
        self.last_t = None

    # -- sampling
    def sample(self, stats: SeedStats, phase: str, action: str = "") -> Reading:
        r = self.env.sensors()
        dt = 0.0 if self.last_t is None else max(0.0, r.t - self.last_t)
        self.last_t = r.t
        stats.add(r, phase, dt)
        if phase == "training":
            self.train_clock += dt
        if self.writer is not None:
            self.writer.writerow(dict(r.row(), phase=phase, action=action,
                                      wall_utc=datetime.now(timezone.utc).isoformat(timespec="seconds")))
            self.handle.flush()  # every sample on disk at once: readable live, nothing lost on a hard kill
        return r

    def open_log(self, cell):
        if self.log_dir is None:
            return None
        self.log_dir.mkdir(parents=True, exist_ok=True)
        name = f"{cell[0]}_L{cell[1]}_seed{cell[2]}__{self.session}"
        handle = self.handle = (self.log_dir / f"{name}.csv").open("a", newline="", encoding="utf-8")
        fields = list(Reading(t=0, gpu_c=None).row()) + ["phase", "action", "wall_utc"]
        self.writer = csv.DictWriter(handle, fieldnames=fields)
        if handle.tell() == 0:
            self.writer.writeheader()
        return handle, self.log_dir / f"{name}_summary.json"

    # -- rest / cooling
    def rest(self, cell, stats, minimum_s: float, reasons: list[str]) -> bool:
        self.env.log(event="rest_begin", minimum_min=round(minimum_s / 60, 1), reasons=reasons, cell=list(cell))
        stats.event("rest:" + "+".join(sorted(set(r.split(":")[0] for r in reasons))))
        start = self.env.clock()
        gate = CoolingGate(self.p, start, minimum_s)
        while True:
            r = self.sample(stats, "cooling")
            decision, why = gate.update(r)
            if decision == "go":
                self.env.log(event="rest_end", minutes=round((r.t - start) / 60, 1), gpu_c=r.gpu_c, cpu_c=r.cpu_c,
                             extended=r.t - start > minimum_s + self.p.resume_stable_s + self.p.sample_s, cell=list(cell))
                self.train_clock = 0.0
                return True
            if decision == "halt":
                self.env.log(event="queue_halted", reason=why, cell=list(cell))
                stats.event("halt:" + why)
                return False
            if self.env.stop_requested():
                self.env.log(event="queue_stopped", reason="QUEUE_STOP file present", cell=list(cell))
                return False
            self.env.sleep(self.p.sample_s)

    def verify_released(self, cell, stats) -> bool:
        start = self.env.clock()
        while True:
            r = self.sample(stats, "release_check")
            if released(r, self.baseline_mem, self.p) and not self.env.runner_alive(cell):
                self.env.log(event="gpu_released", seconds=round(r.t - start), util_pct=r.util_pct, mem_mib=r.mem_mib,
                             cell=list(cell))
                return True
            if r.t - start >= self.p.release_timeout_s:
                self.env.log(event="queue_halted", reason="gpu_not_released", util_pct=r.util_pct, mem_mib=r.mem_mib,
                             cell=list(cell))
                stats.event("halt:gpu_not_released")
                return False
            self.env.sleep(self.p.sample_s)

    # -- one training session of one cell (until completion, pause or stop)
    def train(self, cell, mode, stats, counters) -> tuple[str, list[str]]:
        proc = self.env.launch(mode, cell)
        self.env.log(event=f"{mode}_launched", cell=list(cell))
        watch = ThermalWatch(self.p)
        reasons: list[str] = []
        requested_at = None
        while True:
            self.env.sleep(self.p.sample_s)
            r = self.sample(stats, "training")
            code = proc.poll()
            if code is not None:
                state = self.env.state(cell) or {}
                self.env.log(event="runner_exited", exit_code=code, status=state.get("status"),
                             epoch=state.get("last_completed_epoch"), cell=list(cell))
                if not self.verify_released(cell, stats):
                    return HALT, ["gpu_not_released"]
                if code == 0 and state.get("status") == "COMPLETED":
                    return "completed", reasons
                if code == 0 and state.get("status") == "PAUSED" and requested_at is not None:
                    stats.event("pause_effective")
                    return "paused", reasons
                return HALT, [f"runner_exit_{code}_status_{state.get('status')}"]
            action, why = watch.update(r)
            if action == "stop":
                self.env.kill(proc)
                self.emergency_total += 1
                counters["emergency"] += 1
                stats.event("emergency_stop")
                self.env.log(event="emergency_stop", reason=why, gpu_c=r.gpu_c, cpu_c=r.cpu_c, cell=list(cell))
                if not self.verify_released(cell, stats):
                    return HALT, ["gpu_not_released"]
                if why == "gpu_sensor_unavailable":
                    return HALT, [why]
                if counters["emergency"] > self.p.max_emergency_stops_per_seed or \
                        self.emergency_total > self.p.max_emergency_stops_total:
                    return HALT, ["too_many_emergency_stops"]
                return "stopped", reasons + ["thermal_stop:" + why]
            new = []
            if action == "pause":
                new.append("thermal:" + why)
            if self.train_clock >= self.p.train_block_s:
                new.append("scheduled:2h_training_block")
            for reason in new:
                if reason.split(":")[0] not in {x.split(":")[0] for x in reasons}:
                    reasons.append(reason)
            if new and requested_at is None:
                code = self.env.pause(cell)
                requested_at = r.t
                self.env.log(event="pause_requested", reasons=reasons, exit_code=code, gpu_c=r.gpu_c, cell=list(cell))
                stats.event("pause_requested")
                if code != 0:
                    self.env.kill(proc)
                    return HALT, ["pause_request_failed"]
            if requested_at is not None and r.t - requested_at >= self.p.pause_grace_s:
                self.env.kill(proc)
                stats.event("pause_not_effective_stop")
                self.env.log(event="emergency_stop", reason="pause_not_effective", cell=list(cell))
                if not self.verify_released(cell, stats):
                    return HALT, ["gpu_not_released"]
                return "stopped", reasons + ["pause_not_effective"]

    # -- one cell
    def run_cell(self, cell) -> str:
        stats = SeedStats(cell=f"{cell[0]}_L{cell[1]}_seed{cell[2]}", started_t=self.env.clock())
        opened = self.open_log(cell)
        counters = dict(emergency=0, thermal=0, stale_resume=0)
        outcome = "skip"
        try:
            mode, next_rest = None, None
            while True:
                if mode is None:
                    state = self.env.state(cell)
                    alive = bool(state and state.get("status") in q.ACTIVE and self.env.runner_alive(cell))
                    action = q.decide(state, self.env.evaluation(cell), self.env.pruned(cell), alive)
                    if action == "skip":
                        return outcome
                    if action == "prune":
                        code = self.env.prune(cell)
                        self.env.log(event="pruned" if code == 0 else "prune_failed", exit_code=code, cell=list(cell))
                        outcome = "completed" if code == 0 else HALT
                        return outcome
                    if action == "wait":
                        self.env.log(event="queue_halted", reason="runner already running outside this queue", cell=list(cell))
                        outcome = HALT
                        return outcome
                    if action.startswith("stop:"):
                        self.env.log(event="queue_halted", reason=action[5:], cell=list(cell))
                        outcome = HALT
                        return outcome
                    if action == "resume":
                        counters["stale_resume"] += 1
                        if counters["stale_resume"] > 1:
                            outcome = HALT
                            return outcome
                    mode = action
                    if self.need_seed_rest:
                        next_rest = (self.p.seed_rest_s, ["between_seeds"])
                        self.need_seed_rest = False
                    else:
                        next_rest = (0.0, ["pre_start_cooling"])
                minimum, reasons = next_rest
                if not self.rest(cell, stats, minimum, reasons):
                    outcome = HALT
                    return outcome
                if self.env.stop_requested():
                    self.env.log(event="queue_stopped", reason="QUEUE_STOP file present", cell=list(cell))
                    outcome = HALT
                    return outcome
                free = self.env.free_gb()
                if free < self.min_free_gb:
                    self.env.log(event="queue_halted", reason=f"free disk {free:.1f} GB", cell=list(cell))
                    outcome = HALT
                    return outcome
                result, why = self.train(cell, mode, stats, counters)
                if result == HALT:
                    self.env.log(event="queue_halted", reason=why, cell=list(cell))
                    stats.event("halt")
                    outcome = HALT
                    return outcome
                if result == "completed":
                    self.need_seed_rest = True
                    self.train_clock = 0.0
                    mode = None          # back to decide(): prune, then the next cell
                    continue
                thermal = any(r.startswith(("thermal", "thermal_stop", "pause_not")) for r in why)
                if thermal:
                    counters["thermal"] += 1
                    if counters["thermal"] > self.p.max_thermal_pauses_per_seed:
                        self.env.log(event="queue_halted", reason="too_many_thermal_pauses", cell=list(cell))
                        outcome = HALT
                        return outcome
                minimum = max(self.p.thermal_rest_s if thermal else 0.0,
                              self.p.block_rest_s if any(r.startswith("scheduled") for r in why) else 0.0)
                next_rest, mode = (minimum, why), "resume"
        finally:
            self.summaries.append(stats.summary(self.env.clock(), outcome))
            if opened:
                handle, summary_path = opened
                handle.close()
                summary_path.write_text(json.dumps(dict(self.summaries[-1], session=self.session,
                                                        policy=asdict(self.p)), indent=2) + "\n", encoding="utf-8")
            self.writer = None

    def run(self) -> int:
        first = self.env.sensors()
        if first.gpu_c is None:
            self.env.log(event="queue_halted", reason="gpu_sensor_unavailable_at_start")
            return 5
        self.baseline_mem = first.mem_mib
        self.env.log(event="thermal_queue_started", session=self.session, cells=[list(c) for c in self.cells],
                     policy=asdict(self.p), cpu_source=first.cpu_source, baseline_mem_mib=first.mem_mib)
        for cell in self.cells:
            outcome = self.run_cell(cell)
            if outcome == HALT:
                return 3
        self.env.log(event="thermal_queue_finished", session=self.session)
        return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--part", choices=["L40"], required=True)
    parser.add_argument("--probe", action="store_true", help="read the sensors once and print the policy; start nothing")
    parser.add_argument("--min-free-gb", type=float, default=15.0)
    args = parser.parse_args()
    config = json.loads(q.CONFIG.read_text(encoding="utf-8"))
    policy = Policy()
    cells = [tuple(c) for c in q.planned_cells(config, args.part)]
    if args.probe:
        sensors = Sensors(time.monotonic)
        print(json.dumps(dict(reading=sensors().row(), cpu_sensor=sensors.cpu_enabled, policy=asdict(policy),
                              cells=cells, plan=q.status(config, args.part)), indent=2, default=str))
        return 0
    env = RealEnv(config, policy)
    queue = ThermalQueue(env, cells, policy, args.min_free_gb)
    try:
        return queue.run()
    except BaseException as exc:  # never leave training running unsupervised
        env.job.terminate()
        env.log(event="queue_crashed_runner_terminated", error=f"{type(exc).__name__}: {exc}")
        raise


if __name__ == "__main__":
    raise SystemExit(main())
