"""Conservative thermal policy for long training runs on the RTX 5050 Laptop GPU (author request 2026-12-27).

Pure decision logic (testable with simulated readings) plus read-only sensors. Nothing here changes
hardware settings: no clocks, voltages, fans, power limits or protections are touched, and the
system is never shut down. The only actions the policy can recommend are "pause at the next epoch
boundary" and "stop the training process"; the orchestrator (tools/run_followup_thermal_queue.py)
carries them out with the sealed runner's own pause/resume mechanism.

Sensors
  GPU  nvidia-smi --query-gpu (temperature, T.Limit margin to the GPU's max operating temperature,
       utilization, power, memory, clock-event (throttle) reasons). Required: if it is unavailable
       for sensor_timeout_s while training, the workload is stopped and the queue halts.
  CPU  package temperature only from a reliable sensor: a running LibreHardwareMonitor or
       OpenHardwareMonitor WMI provider ("CPU Package"). Never downloaded or installed automatically.
       Without it the CPU temperature is logged as unavailable and the CPU rules do not apply.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
import subprocess


@dataclass(frozen=True)
class Policy:
    sample_s: float = 10.0
    # pause at the next epoch boundary when sustained for sustain_s
    gpu_pause_c: float = 80.0
    cpu_pause_c: float = 90.0
    sustain_s: float = 60.0
    # stop the training process at once
    gpu_stop_c: float = 85.0
    cpu_stop_c: float = 95.0
    # manufacturer limit, as reported by the driver (T.Limit = degrees below the GPU's max operating
    # temperature, 87 C on this GPU): the stricter of these and the absolute thresholds applies
    tlimit_pause_margin_c: float = 7.0
    tlimit_stop_margin_c: float = 2.0
    # resume / start only when cool and stable
    gpu_resume_c: float = 65.0
    cpu_resume_c: float = 75.0
    resume_stable_s: float = 180.0
    # schedule
    train_block_s: float = 2 * 3600.0
    block_rest_s: float = 15 * 60.0
    seed_rest_s: float = 30 * 60.0
    thermal_rest_s: float = 15 * 60.0
    # fail-safe limits
    max_cooling_s: float = 2 * 3600.0      # still not cool after this: halt for a human
    sensor_timeout_s: float = 30.0         # no GPU reading for this long: stop / halt
    pause_grace_s: float = 20 * 60.0       # a requested pause not effective by then (epoch ~5 min): stop
    release_timeout_s: float = 120.0       # GPU must be released this long after the process exits
    release_util_pct: float = 10.0
    release_mem_margin_mib: float = 300.0
    max_thermal_pauses_per_seed: int = 6
    max_emergency_stops_per_seed: int = 2
    max_emergency_stops_total: int = 3


@dataclass
class Reading:
    t: float
    gpu_c: float | None
    cpu_c: float | None = None
    util_pct: float | None = None
    power_w: float | None = None
    tlimit_c: float | None = None          # margin to max operating temperature (C); None if unsupported
    mem_mib: float | None = None
    hw_thermal_slowdown: bool = False
    sw_thermal_slowdown: bool = False
    hw_slowdown: bool = False
    sw_power_cap: bool = False
    cpu_source: str = "unavailable"

    def row(self) -> dict:
        return asdict(self)


class ThermalWatch:
    """While training: returns ('ok'|'pause'|'stop', reason) for each reading."""

    def __init__(self, policy: Policy):
        self.p = policy
        self.gpu_hot_since: float | None = None
        self.cpu_hot_since: float | None = None
        self.invalid_since: float | None = None

    def update(self, r: Reading) -> tuple[str, str]:
        p = self.p
        if r.gpu_c is None:
            self.invalid_since = r.t if self.invalid_since is None else self.invalid_since
            self.gpu_hot_since = None
            if r.t - self.invalid_since >= p.sensor_timeout_s:
                return "stop", "gpu_sensor_unavailable"
            return "ok", "gpu_sensor_gap"
        self.invalid_since = None
        if r.gpu_c >= p.gpu_stop_c:
            return "stop", f"gpu_{r.gpu_c:.0f}C_ge_{p.gpu_stop_c:.0f}C"
        if r.tlimit_c is not None and r.tlimit_c <= p.tlimit_stop_margin_c:
            return "stop", f"gpu_within_{r.tlimit_c:.0f}C_of_max_operating"
        if r.cpu_c is not None and r.cpu_c >= p.cpu_stop_c:
            return "stop", f"cpu_{r.cpu_c:.0f}C_ge_{p.cpu_stop_c:.0f}C"
        if r.hw_thermal_slowdown:
            return "pause", "gpu_hw_thermal_slowdown_active"
        gpu_hot = r.gpu_c >= p.gpu_pause_c or (r.tlimit_c is not None and r.tlimit_c <= p.tlimit_pause_margin_c)
        self.gpu_hot_since = (self.gpu_hot_since if self.gpu_hot_since is not None else r.t) if gpu_hot else None
        cpu_hot = r.cpu_c is not None and r.cpu_c >= p.cpu_pause_c
        self.cpu_hot_since = (self.cpu_hot_since if self.cpu_hot_since is not None else r.t) if cpu_hot else None
        if self.gpu_hot_since is not None and r.t - self.gpu_hot_since >= p.sustain_s:
            return "pause", f"gpu_ge_{p.gpu_pause_c:.0f}C_for_{p.sustain_s:.0f}s"
        if self.cpu_hot_since is not None and r.t - self.cpu_hot_since >= p.sustain_s:
            return "pause", f"cpu_ge_{p.cpu_pause_c:.0f}C_for_{p.sustain_s:.0f}s"
        return "ok", ""


class CoolingGate:
    """While resting: ('wait'|'go'|'halt', reason). 'go' needs the minimum rest elapsed AND GPU below
    gpu_resume_c (and CPU below cpu_resume_c when a CPU sensor exists) without interruption for
    resume_stable_s. The rest is extended automatically until then, up to max_cooling_s."""

    def __init__(self, policy: Policy, start: float, minimum_s: float):
        self.p, self.start, self.minimum_s = policy, start, minimum_s
        self.cool_since: float | None = None
        self.invalid_since: float | None = None

    def update(self, r: Reading) -> tuple[str, str]:
        p = self.p
        if r.gpu_c is None:
            self.cool_since = None
            self.invalid_since = r.t if self.invalid_since is None else self.invalid_since
            if r.t - self.invalid_since >= p.sensor_timeout_s:
                return "halt", "gpu_sensor_unavailable_while_cooling"
            return "wait", "gpu_sensor_gap"
        self.invalid_since = None
        cool = r.gpu_c < p.gpu_resume_c and (r.cpu_c is None or r.cpu_c < p.cpu_resume_c)
        self.cool_since = (self.cool_since if self.cool_since is not None else r.t) if cool else None
        if r.t - self.start >= self.minimum_s and self.cool_since is not None and r.t - self.cool_since >= p.resume_stable_s:
            return "go", ""
        if r.t - self.start >= max(p.max_cooling_s, self.minimum_s + p.resume_stable_s):
            return "halt", "cooling_timeout"
        return "wait", "extended" if r.t - self.start >= self.minimum_s else ""


def released(r: Reading, baseline_mem_mib: float | None, p: Policy) -> bool:
    """GPU workload released: low utilization and memory back near the pre-training baseline."""
    if r.gpu_c is None or r.util_pct is None:
        return False
    mem_ok = baseline_mem_mib is None or r.mem_mib is None or r.mem_mib <= baseline_mem_mib + p.release_mem_margin_mib
    return r.util_pct <= p.release_util_pct and mem_ok


@dataclass
class SeedStats:
    """Per-seed thermal summary for one queue session."""
    cell: str
    started_t: float
    training_s: float = 0.0
    cooling_s: float = 0.0
    samples: int = 0
    gpu_train: list = field(default_factory=list)
    cpu_train: list = field(default_factory=list)
    throttle: dict = field(default_factory=lambda: dict(hw_thermal_slowdown=0, sw_thermal_slowdown=0,
                                                         hw_slowdown=0, sw_power_cap=0))
    events: dict = field(default_factory=dict)
    gpu_max_all: float | None = None

    def add(self, r: Reading, phase: str, dt: float) -> None:
        self.samples += 1
        if phase == "training":
            self.training_s += dt
            if r.gpu_c is not None:
                self.gpu_train.append(r.gpu_c)
            if r.cpu_c is not None:
                self.cpu_train.append(r.cpu_c)
            for k in self.throttle:
                self.throttle[k] += bool(getattr(r, k))
        elif phase == "cooling":
            self.cooling_s += dt
        if r.gpu_c is not None:
            self.gpu_max_all = r.gpu_c if self.gpu_max_all is None else max(self.gpu_max_all, r.gpu_c)

    def event(self, kind: str) -> None:
        self.events[kind] = self.events.get(kind, 0) + 1

    def summary(self, now_t: float, status: str) -> dict:
        stat = lambda xs: dict(max=max(xs), mean=round(sum(xs) / len(xs), 2), n=len(xs)) if xs else None
        return dict(cell=self.cell, status=status, wall_s=round(now_t - self.started_t), training_s=round(self.training_s),
                    cooling_s=round(self.cooling_s), samples=self.samples, gpu_c_training=stat(self.gpu_train),
                    cpu_c_training=stat(self.cpu_train), gpu_c_max_any_phase=self.gpu_max_all,
                    throttle_samples_training=self.throttle, events=self.events)


# ---------------------------------------------------------------- sensors (read-only)
GPU_FIELDS = ("temperature.gpu", "utilization.gpu", "power.draw", "temperature.gpu.tlimit", "memory.used",
              "clocks_event_reasons.hw_thermal_slowdown", "clocks_event_reasons.sw_thermal_slowdown",
              "clocks_event_reasons.hw_slowdown", "clocks_event_reasons.sw_power_cap")


def _num(x: str) -> float | None:
    try:
        return float(x)
    except ValueError:
        return None


def parse_nvidia_smi(line: str) -> dict:
    parts = [x.strip() for x in line.split(",")]
    if len(parts) != len(GPU_FIELDS):
        raise ValueError("unexpected nvidia-smi output")
    active = lambda x: x.lower() == "active"
    return dict(gpu_c=_num(parts[0]), util_pct=_num(parts[1]), power_w=_num(parts[2]), tlimit_c=_num(parts[3]),
                mem_mib=_num(parts[4]), hw_thermal_slowdown=active(parts[5]), sw_thermal_slowdown=active(parts[6]),
                hw_slowdown=active(parts[7]), sw_power_cap=active(parts[8]))


def read_gpu() -> dict:
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=" + ",".join(GPU_FIELDS), "--format=csv,noheader,nounits",
                              "--id=0"], capture_output=True, text=True, timeout=8)
        if out.returncode != 0:
            return dict(gpu_c=None)
        return parse_nvidia_smi(out.stdout.strip().splitlines()[0])
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return dict(gpu_c=None)


CPU_QUERY = ("foreach ($ns in 'root/LibreHardwareMonitor','root/OpenHardwareMonitor') { try { "
             "$s = Get-CimInstance -Namespace $ns -ClassName Sensor -ErrorAction Stop | Where-Object { "
             "$_.SensorType -eq 'Temperature' -and $_.Name -match 'CPU Package' } | Select-Object -First 1; "
             "if ($s) { Write-Output ($ns + '|' + $s.Value); break } } catch {} }")


def read_cpu() -> tuple[float | None, str]:
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", CPU_QUERY], capture_output=True, text=True, timeout=8)
        line = out.stdout.strip()
        if "|" in line:
            source, value = line.split("|", 1)
            return float(value), source.split("/")[-1] + ":CPU Package"
    except (OSError, subprocess.SubprocessError, ValueError):
        pass
    return None, "unavailable"


class Sensors:
    """Real sensors. The CPU provider is probed once; if absent it is not polled again."""

    def __init__(self, clock):
        self.clock = clock
        self.cpu_enabled = read_cpu()[0] is not None

    def __call__(self) -> Reading:
        gpu = read_gpu()
        cpu, source = read_cpu() if self.cpu_enabled else (None, "unavailable")
        return Reading(t=self.clock(), cpu_c=cpu, cpu_source=source, **gpu)


def to_json(x) -> str:
    return json.dumps(x, default=str)
