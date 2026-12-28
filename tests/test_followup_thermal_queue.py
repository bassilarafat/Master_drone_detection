"""Thermal-supervised queue: simulated clock, temperatures and runner (no GPU, no training, no Test)."""
import importlib.util
import math
from pathlib import Path
import subprocess
import sys
import time
import unittest

from drone_detection.thermal_guard import CoolingGate, Policy, Reading, ThermalWatch, parse_nvidia_smi, released

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("run_followup_thermal_queue", ROOT / "tools/run_followup_thermal_queue.py")
tq = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tq)

CELLS = [("E0_960", 40, 17), ("E0_960", 40, 42), ("E0_960", 40, 123)]


class Proc:
    def __init__(self):
        self.code = None

    def poll(self):
        return self.code


class Sim:
    """Simulated runner + sensors. Epochs take epoch_s; a pause request takes effect at the next epoch
    boundary (status PAUSED, exit 0); a kill loses the partial epoch (status stays TRAINING)."""

    def __init__(self, gpu=None, cpu=None, tlimit=None, epochs=100, epoch_s=300.0, util_after_exit=2.0,
                 ignore_pause=False, sensor_ok=None):
        self.t, self.epochs, self.epoch_s = 0.0, epochs, epoch_s
        self.gpu_fn, self.cpu_fn, self.tlimit_fn = gpu, cpu, tlimit
        self.util_after_exit, self.ignore_pause, self.sensor_ok = util_after_exit, ignore_pause, sensor_ok
        self.states, self.evals, self.pruned_cells = {}, {}, set()
        self.proc, self.cell, self.pause_at, self.stopped_at = None, None, None, -1e9
        self.events, self.running_intervals, self.modes = [], [], []

    # env API
    def clock(self):
        return self.t

    def sleep(self, s):
        end = self.t + s
        while self.t < end:
            self.t = min(end, self.t + 1.0)
            self.advance()

    def running(self):
        return self.proc is not None and self.proc.code is None

    def gpu_temp(self):
        if self.gpu_fn:
            return self.gpu_fn(self)
        return 72.0 if self.running() else max(45.0, 72.0 - (self.t - self.stopped_at) / 10.0)

    def sensors(self):
        if self.sensor_ok and not self.sensor_ok(self):
            return Reading(t=self.t, gpu_c=None)
        run = self.running()
        return Reading(t=self.t, gpu_c=self.gpu_temp(), cpu_c=self.cpu_fn(self) if self.cpu_fn else None,
                       util_pct=97.0 if run else self.util_after_exit, power_w=50.0 if run else 4.0,
                       tlimit_c=self.tlimit_fn(self) if self.tlimit_fn else 87.0 - self.gpu_temp(),
                       mem_mib=4000.0 if run else 400.0)

    def launch(self, mode, cell):
        assert not self.running()
        st = self.states.setdefault(cell, dict(status="TRAINING", last_completed_epoch=0))
        if mode == "start":
            assert st["last_completed_epoch"] == 0
        st["status"] = "TRAINING"
        self.proc, self.cell, self.pause_at = Proc(), cell, None
        self.start_t, self.start_epoch = self.t, st["last_completed_epoch"]
        self.modes.append((cell, mode, self.start_epoch))
        return self.proc

    def advance(self):
        if not self.running():
            return
        st = self.states[self.cell]
        done = self.start_epoch + int((self.t - self.start_t) // self.epoch_s)
        st["last_completed_epoch"] = min(done, self.epochs)
        if st["last_completed_epoch"] >= self.epochs:
            st["status"] = "COMPLETED"
            self.evals[self.cell] = dict(status="COMPLETED")
            self.exit(0)
        elif self.pause_at is not None and not self.ignore_pause:
            boundary = self.start_t + (math.floor((self.pause_at - self.start_t) / self.epoch_s) + 1) * self.epoch_s
            if self.t >= boundary:
                st["status"] = "PAUSED"
                self.exit(0)

    def exit(self, code):
        self.proc.code = code
        self.running_intervals.append((self.start_t, self.t))
        self.stopped_at = self.t

    def kill(self, proc):
        if self.running():
            self.exit(1)

    def pause(self, cell):
        self.pause_at = self.t
        return 0

    def prune(self, cell):
        self.pruned_cells.add(cell)
        return 0

    def pruned(self, cell):
        return cell in self.pruned_cells

    def state(self, cell):
        return self.states.get(cell)

    def evaluation(self, cell):
        return self.evals.get(cell)

    def runner_alive(self, cell):
        return self.running()

    def stop_requested(self):
        return False

    def free_gb(self):
        return 99.0

    def log(self, **payload):
        self.events.append(dict(payload, t=self.t))

    def named(self, name):
        return [e for e in self.events if e["event"] == name]


def run(sim, cells=CELLS, policy=Policy()):
    queue = tq.ThermalQueue(sim, cells, policy, log_dir=None)
    return queue.run(), queue


class PolicyUnitTests(unittest.TestCase):
    def test_sustained_pause_needs_60s_and_spike_stops_at_once(self):
        w = ThermalWatch(Policy())
        self.assertEqual(w.update(Reading(t=0, gpu_c=81))[0], "ok")
        self.assertEqual(w.update(Reading(t=50, gpu_c=81))[0], "ok")
        self.assertEqual(w.update(Reading(t=60, gpu_c=81))[0], "pause")
        w = ThermalWatch(Policy())
        w.update(Reading(t=0, gpu_c=81))
        w.update(Reading(t=40, gpu_c=79))  # interruption resets the window
        self.assertEqual(w.update(Reading(t=70, gpu_c=81))[0], "ok")
        self.assertEqual(ThermalWatch(Policy()).update(Reading(t=0, gpu_c=85))[0], "stop")
        self.assertEqual(ThermalWatch(Policy()).update(Reading(t=0, gpu_c=70, cpu_c=95))[0], "stop")
        self.assertEqual(ThermalWatch(Policy()).update(Reading(t=0, gpu_c=70, tlimit_c=2))[0], "stop")
        self.assertEqual(ThermalWatch(Policy()).update(Reading(t=0, gpu_c=70, hw_thermal_slowdown=True))[0], "pause")

    def test_manufacturer_margin_and_cpu_rules(self):
        w = ThermalWatch(Policy())
        w.update(Reading(t=0, gpu_c=78, tlimit_c=6))  # lower manufacturer limit than 80 C
        self.assertEqual(w.update(Reading(t=60, gpu_c=78, tlimit_c=6))[0], "pause")
        w = ThermalWatch(Policy())
        w.update(Reading(t=0, gpu_c=60, cpu_c=91))
        self.assertEqual(w.update(Reading(t=60, gpu_c=60, cpu_c=91))[0], "pause")
        w = ThermalWatch(Policy())
        w.update(Reading(t=0, gpu_c=60, cpu_c=None))
        self.assertEqual(w.update(Reading(t=600, gpu_c=60, cpu_c=None))[0], "ok")

    def test_sensor_loss_stops_after_timeout(self):
        w = ThermalWatch(Policy())
        self.assertEqual(w.update(Reading(t=0, gpu_c=None))[0], "ok")
        self.assertEqual(w.update(Reading(t=30, gpu_c=None)), ("stop", "gpu_sensor_unavailable"))

    def test_cooling_gate_minimum_stability_extension_and_timeout(self):
        g = CoolingGate(Policy(), start=0, minimum_s=900)
        for t in range(0, 900, 10):
            self.assertEqual(g.update(Reading(t=t, gpu_c=50))[0], "wait")
        self.assertEqual(g.update(Reading(t=900, gpu_c=50))[0], "go")
        g = CoolingGate(Policy(), start=0, minimum_s=0)
        g.update(Reading(t=0, gpu_c=60, cpu_c=80))  # CPU too warm
        self.assertEqual(g.update(Reading(t=200, gpu_c=60, cpu_c=80))[0], "wait")
        g.update(Reading(t=210, gpu_c=60, cpu_c=70))
        self.assertEqual(g.update(Reading(t=380, gpu_c=60, cpu_c=70))[0], "wait")
        self.assertEqual(g.update(Reading(t=390, gpu_c=60, cpu_c=70))[0], "go")
        g = CoolingGate(Policy(), start=0, minimum_s=900)
        self.assertEqual(g.update(Reading(t=7199, gpu_c=70)), ("wait", "extended"))
        self.assertEqual(g.update(Reading(t=7200, gpu_c=70)), ("halt", "cooling_timeout"))

    def test_release_and_nvidia_smi_parsing(self):
        p = Policy()
        self.assertTrue(released(Reading(t=0, gpu_c=50, util_pct=3, mem_mib=500), 400, p))
        self.assertFalse(released(Reading(t=0, gpu_c=50, util_pct=60, mem_mib=500), 400, p))
        self.assertFalse(released(Reading(t=0, gpu_c=50, util_pct=3, mem_mib=4000), 400, p))
        d = parse_nvidia_smi("48, 0, 3.35, 38, 369, Not Active, Active, Not Active, Not Active")
        self.assertEqual((d["gpu_c"], d["tlimit_c"], d["sw_thermal_slowdown"], d["hw_thermal_slowdown"]), (48, 38, True, False))
        self.assertIsNone(parse_nvidia_smi("48, [N/A], 3.35, [N/A], 369, Not Active, Not Active, Not Active, Not Active")["util_pct"])


class SimulatedQueueTests(unittest.TestCase):
    def test_normal_schedule_three_seeds(self):
        sim = Sim()
        code, queue = run(sim)
        self.assertEqual(code, 0)
        self.assertEqual({c: s["status"] for c, s in sim.states.items()}, {c: "COMPLETED" for c in CELLS})
        self.assertEqual(sim.pruned_cells, set(CELLS))
        rests = list(zip(sim.named("rest_begin"), sim.named("rest_end")))
        self.assertEqual(len(sim.named("rest_begin")), len(sim.named("rest_end")))
        # every training interval lies outside every rest; at most ~2 h + one epoch + grace between rests
        for begin, end in rests:
            for a, b in sim.running_intervals:
                self.assertTrue(b <= begin["t"] or a >= end["t"])
        for a, b in sim.running_intervals:
            self.assertLessEqual(b - a, 2 * 3600 + 300 + 20)
        scheduled = [(b, e) for b, e in rests if b["reasons"] == ["scheduled:2h_training_block"]]
        seeds = [(b, e) for b, e in rests if b["reasons"] == ["between_seeds"]]
        self.assertEqual(len(seeds), 2)
        self.assertEqual(len(scheduled), 9)  # 100 x 300 s per seed = 4 blocks of 25 epochs -> 3 rests, the 4th block ends the seed
        for b, e in scheduled:
            self.assertGreaterEqual(e["t"] - b["t"], 15 * 60)
        for b, e in seeds:
            self.assertGreaterEqual(e["t"] - b["t"], 30 * 60)
        # rests never overlap or chain: each rest is followed by a launch before the next rest
        kinds = [e["event"] for e in sim.events if e["event"] in ("rest_begin", "rest_end", "start_launched", "resume_launched")]
        for x, y in zip(kinds, kinds[1:]):
            self.assertFalse(x == "rest_end" and y == "rest_begin")
        self.assertEqual(len(sim.named("gpu_released")), len(sim.running_intervals))
        self.assertTrue(all(m == "resume" for _, m, e0 in sim.modes if e0 > 0))
        self.assertEqual(len(queue.summaries), 3)
        self.assertGreater(queue.summaries[0]["training_s"], 100 * 300 - 1)

    def test_sustained_heat_pauses_at_epoch_boundary_and_cools_below_65(self):
        hot = lambda s: 81.0 if s.running() and 1000 <= s.t - s.start_t <= 1300 else (
            70.0 if s.running() else max(45.0, 81.0 - (s.t - s.stopped_at) / 20.0))
        sim = Sim(gpu=hot, epochs=10)
        code, _ = run(sim, cells=CELLS[:1])
        self.assertEqual(code, 0)
        pause = sim.named("pause_requested")[0]
        self.assertTrue(pause["reasons"][0].startswith("thermal:gpu_ge_80C"))
        first_hot = 1000 + sim.running_intervals[0][0]
        self.assertGreaterEqual(pause["t"] - first_hot, 60)
        end = [e for e in sim.named("rest_end") if e["t"] > pause["t"]][0]
        self.assertLess(end["gpu_c"], 65)
        self.assertGreaterEqual(end["t"] - [e for e in sim.named("rest_begin") if e["t"] > pause["t"]][0]["t"], 15 * 60)

    def test_short_heat_below_60s_does_not_pause(self):
        warm = lambda s: (82.0 if 1000 <= s.t - s.start_t < 1040 else 70.0) if s.running() else 50.0
        sim = Sim(gpu=warm, epochs=10)
        self.assertEqual(run(sim, cells=CELLS[:1])[0], 0)
        self.assertEqual(sim.named("pause_requested"), [])

    def test_spike_stops_promptly_and_resumes_from_checkpoint(self):
        spiked = {"done": False}

        def gpu(s):
            if s.running() and not spiked["done"] and s.t - s.start_t >= 1150:
                spiked["done"] = True
                return 86.0
            return 70.0 if s.running() else 50.0
        sim = Sim(gpu=gpu, epochs=10)
        code, _ = run(sim, cells=CELLS[:1])
        self.assertEqual(code, 0)
        stop = sim.named("emergency_stop")[0]
        self.assertTrue(stop["reason"].startswith("gpu_86C"))
        self.assertLessEqual(stop["t"] - (sim.running_intervals[0][0] + 1150), 10)  # within one sample
        self.assertEqual(sim.running_intervals[0][1], stop["t"])                     # no waiting for the epoch
        self.assertEqual(sim.modes[1][1:], ("resume", 3))  # 1150 s / 300 s -> 3 epochs kept, partial lost
        self.assertEqual(sim.states[CELLS[0]]["status"], "COMPLETED")

    def test_repeated_spikes_halt_instead_of_looping(self):
        sim = Sim(gpu=lambda s: 86.0 if s.running() and s.t - s.start_t > 100 else 50.0, epochs=10)
        code, _ = run(sim, cells=CELLS[:1])
        self.assertEqual(code, 3)
        self.assertEqual(len(sim.named("emergency_stop")), 3)  # max 2 per seed, the third halts
        self.assertFalse(sim.running())

    def test_sensor_loss_during_training_stops_and_halts(self):
        sim = Sim(sensor_ok=lambda s: not (s.running() and s.t - s.start_t > 500), epochs=10)
        code, _ = run(sim, cells=CELLS[:1])
        self.assertEqual(code, 3)
        self.assertFalse(sim.running())
        self.assertEqual(sim.named("emergency_stop")[0]["reason"], "gpu_sensor_unavailable")

    def test_cooling_that_never_reaches_65_halts(self):
        sim = Sim(gpu=lambda s: 70.0 if s.running() else 68.0, epochs=100)
        code, _ = run(sim, cells=CELLS[:1])
        self.assertEqual(code, 3)
        halted = sim.named("queue_halted")[0]
        self.assertEqual(halted["reason"], "cooling_timeout")
        self.assertFalse(sim.running())

    def test_cpu_rules_apply_only_with_a_sensor(self):
        sim = Sim(cpu=lambda s: 91.0 if s.running() and s.t - s.start_t > 600 else 60.0, epochs=10)
        run(sim, cells=CELLS[:1])
        self.assertTrue(sim.named("pause_requested")[0]["reasons"][0].startswith("thermal:cpu_ge_90C"))
        sim = Sim(epochs=10)
        run(sim, cells=CELLS[:1])
        self.assertEqual(sim.named("pause_requested"), [])

    def test_gpu_not_released_halts(self):
        sim = Sim(util_after_exit=60.0, epochs=2)
        code, _ = run(sim, cells=CELLS[:1])
        self.assertEqual(code, 3)
        self.assertEqual(sim.named("queue_halted")[0]["reason"], "gpu_not_released")

    def test_ineffective_pause_is_enforced(self):
        sim = Sim(ignore_pause=True, epochs=100)
        policy = Policy(train_block_s=1200)
        code, _ = run(sim, cells=CELLS[:1], policy=policy)
        stops = [e for e in sim.named("emergency_stop") if e["reason"] == "pause_not_effective"]
        self.assertTrue(stops)
        self.assertLessEqual(stops[0]["t"] - sim.named("pause_requested")[0]["t"], 20 * 60 + 10)


@unittest.skipUnless(sys.platform == "win32", "Windows Job Object")
class JobObjectTests(unittest.TestCase):
    def test_terminate_kills_child(self):
        job = tq.Job()
        proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        job.assign(proc)
        job.terminate()
        self.assertIsNotNone(proc.wait(timeout=10))

    def test_child_dies_when_supervisor_dies(self):
        code = ("import subprocess, sys, importlib.util; "
                f"s = importlib.util.spec_from_file_location('t', r'{ROOT / 'tools/run_followup_thermal_queue.py'}'); "
                "m = importlib.util.module_from_spec(s); s.loader.exec_module(m); j = m.Job(); "
                "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']); j.assign(p); "
                "print(p.pid, flush=True); import os; os._exit(0)")
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60,
                             env=dict(__import__("os").environ, PYTHONPATH=str(ROOT / "src")))
        pid = int(out.stdout.strip().splitlines()[-1])
        time.sleep(2)
        alive = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True).stdout
        self.assertNotIn(str(pid), alive)


if __name__ == "__main__":
    unittest.main()
