"""Unattended, sequential continuation of the already sealed resolution study."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from drone_detection.yolo26_recovery import atomic_bytes, digest

STUDY = ROOT / "04_experiments/controlled_yolo26_resolution_v1"
SEEDS = (17, 42, 123)
PYTHON = ROOT / ".venv/Scripts/python.exe"
RUNNER = ROOT / "tools/run_e0_resolution_control.py"


def now():
    return datetime.now(timezone.utc).isoformat()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path, value):
    atomic_bytes(path, (json.dumps(value, indent=2, ensure_ascii=False)+"\n").encode("utf-8"))


def resolution_module():
    spec = importlib.util.spec_from_file_location("sealed_resolution_runner", RUNNER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@contextmanager
def exclusive_lock(path):
    import msvcrt
    with Path(path).open("a+b") as handle:
        if handle.tell() == 0:
            handle.write(b"0")
            handle.flush()
        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        yield


def worker_busy(base):
    """The worker owns this lock through training, evaluation and integrity checks."""
    import msvcrt
    path = Path(base) / "process.lock"
    if not path.exists():
        return False
    with path.open("r+b") as handle:
        try:
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            return True
        msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
    return False


def next_action(exists, busy, state, stop_requested=False):
    """Never overlap jobs, restart a finished run, or continue past an explicit pause/error."""
    if busy:
        return "wait"
    if stop_requested:
        return "stop"
    if not exists:
        return "start"
    if not state:
        raise ValueError("Existing orphaned run has no readable state; refusing a fresh overwrite")
    status = state.get("status")
    if status == "COMPLETED":
        if state.get("last_completed_epoch") != 100 or not state.get("dataset_verified_after") or "summary" not in state:
            raise ValueError("Completion lacks fixed endpoint, evaluation or dataset verification")
        return "verify_completed"
    if status == "PAUSED":
        return "stop"
    if status in ("TRAINING", "STARTING") and state.get("last_completed_epoch", 0) < 100:
        return "resume_orphan"
    raise ValueError("Run failed or has unresolved evaluation/integrity state: "+str(status))


def endpoint(base, expected_identity):
    """Validate an exported endpoint only after its exclusive worker lock is released."""
    base = Path(base)
    state = read_json(base / "state.json")
    if next_action(True, False, state) != "verify_completed":
        raise ValueError("No completed endpoint")
    if state["identity"] != expected_identity or state["test_evaluated"] is not False:
        raise ValueError("Completed run identity/scope mismatch")
    evaluation = read_json(base / "evaluation/val/evaluation.json")
    summary = read_json(base / "evaluation/val/summary.json")
    if evaluation["status"] != "COMPLETED" or evaluation["dataset_verified_after"] is not True:
        raise ValueError("Unified Validation export not complete")
    if evaluation["test_evaluated"] is not False or evaluation["execution_only"] is not False:
        raise ValueError("Invalid evaluation scope")
    if evaluation["settings"]["imgsz"] != 1280 or evaluation["prediction_records"] != 1827:
        raise ValueError("Wrong resolution/population")
    if summary["images"] != 1827 or summary["GT"] != 1867 or summary["seed"] != expected_identity["seed"]:
        raise ValueError("Endpoint population/seed differs")
    checkpoint = base / "run/weights/last.pt"
    if digest(checkpoint) != summary["checkpoint_sha256"] or summary["checkpoint_sha256"] != evaluation["checkpoint_sha256"]:
        raise ValueError("Endpoint checkpoint identity differs")
    if digest(base / "evaluation/val/predictions.jsonl") != evaluation["raw_sha256"]:
        raise ValueError("Raw predictions changed")
    if state["summary"] != summary:
        raise ValueError("Worker and export summaries disagree")
    return summary


@contextmanager
def keep_system_awake():
    """Prevent idle system sleep for this process lifetime; allow screen-off."""
    import ctypes
    request = ctypes.windll.kernel32.SetThreadExecutionState
    request.argtypes = [ctypes.c_uint]
    request.restype = ctypes.c_uint
    if not request(0x80000001):
        raise OSError("Windows sleep-prevention request failed")
    try:
        yield
    finally:
        request(0x80000000)


def launch(seed, mode, queue_directory):
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
    stem = f"seed{seed}_{mode}_{stamp}"
    stdout = queue_directory / (stem+".stdout.log")
    stderr = queue_directory / (stem+".stderr.log")
    with stdout.open("wb") as out, stderr.open("wb") as err:
        child = subprocess.Popen([str(PYTHON), "-u", str(RUNNER), "--mode", mode, "--seed", str(seed)],
                                 cwd=ROOT, stdout=out, stderr=err,
                                 creationflags=subprocess.CREATE_NO_WINDOW)
    return child, dict(seed=seed, mode=mode, pid=child.pid, launched_at_utc=now(),
                       stdout=stdout.relative_to(ROOT).as_posix(), stderr=stderr.relative_to(ROOT).as_posix())


def run(plan_path):
    plan = read_json(plan_path)
    queue = plan_path.parent
    if plan["seeds"] != list(SEEDS) or plan["max_abrupt_exit_resumes_per_seed"] != 1:
        raise ValueError("Unexpected queue selection/retry policy")
    for name, value in plan["sha256"].items():
        if digest(ROOT / name) != value:
            raise ValueError("Queue input changed: "+name)
    runner = resolution_module()
    config, controls, _ = runner.load(17)
    status = dict(status="STARTING", queue_started_at_utc=now(), plan_sha256=digest(plan_path),
                  seeds=list(SEEDS), completed_seeds=[], launches=[], abrupt_exit_resumes={},
                  idle_sleep_prevention=False, evaluation_split="val", test_inference=False)

    def publish(**values):
        status.update(values, heartbeat_at_utc=now())
        write_json(queue / "state.json", status)

    publish()
    try:
        with keep_system_awake():
            publish(idle_sleep_prevention=True)
            for seed in SEEDS:
                _, controls, identity = runner.load(seed)
                base = ROOT / controls["output_root"] / f"seed_{seed}"
                child = None
                while True:
                    alive = child is not None and child.poll() is None
                    busy = alive or worker_busy(base)
                    state = read_json(base / "state.json") if (base / "state.json").exists() else None
                    action = next_action(base.exists(), busy, state, (STUDY / "STOP_AFTER_CURRENT").exists())
                    publish(status="WAITING_FOR_ACTIVE_RUN" if busy else "CHECKING", current_seed=seed,
                            worker_state=state.get("status") if state else None,
                            last_completed_epoch=state.get("last_completed_epoch", 0) if state else 0)
                    if action == "wait":
                        time.sleep(plan["poll_seconds"])
                        continue
                    if action == "stop":
                        publish(status="STOPPED_BY_REQUEST", current_seed=seed)
                        return
                    if action == "verify_completed":
                        runner.load(seed)
                        result = endpoint(base, identity)
                        status["completed_seeds"].append(seed)
                        write_json(queue / f"seed_{seed}_verified_endpoint.json", dict(verified_at_utc=now(), summary=result))
                        publish(status="ENDPOINT_VERIFIED")
                        break
                    if child is not None and child.poll() is not None and child.returncode != 0:
                        raise RuntimeError(f"Owned worker seed{seed} exited {child.returncode}; no automatic retry of explicit failures")
                    if action == "resume_orphan":
                        count = status["abrupt_exit_resumes"].get(str(seed), 0)
                        if count >= plan["max_abrupt_exit_resumes_per_seed"]:
                            raise RuntimeError("Abrupt-exit resume allowance exhausted")
                        from drone_detection.yolo26_recovery import latest, validate_resume
                        cp, saved, errors = latest(base, identity)
                        validate_resume(saved, controls["train"])
                        status["abrupt_exit_resumes"][str(seed)] = count+1
                        mode = "resume"
                    else:
                        mode = "start"
                    runner.load(seed)
                    child, record = launch(seed, mode, queue)
                    status["launches"].append(record)
                    publish(status="WORKER_LAUNCHED")
                    time.sleep(plan["poll_seconds"])
            publish(status="ALL_ENDPOINTS_VERIFIED")
            audit = ROOT / "tools/summarize_resolution_endpoints.py"
            result = subprocess.run([str(PYTHON), str(audit), "--output", str(queue / "verified_results")],
                                    cwd=ROOT, capture_output=True, text=True)
            (queue / "summary.stdout.log").write_text(result.stdout, encoding="utf-8")
            (queue / "summary.stderr.log").write_text(result.stderr, encoding="utf-8")
            if result.returncode:
                raise RuntimeError("Endpoint replay/statistical summary failed; see summary.stderr.log")
            publish(status="COMPLETED", finished_at_utc=now())
    except BaseException as exc:
        publish(status="STOPPED_ERROR", error=f"{type(exc).__name__}: {exc}")
        raise
    finally:
        publish(idle_sleep_prevention=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True, type=Path)
    args = parser.parse_args()
    plan = args.plan.resolve()
    if not plan.is_relative_to(STUDY):
        raise ValueError("Queue must live in this study output root")
    with exclusive_lock(STUDY / "unattended_queue.lock"):
        if (plan.parent / "state.json").exists():
            raise FileExistsError("Queue already ran; create a new operational plan instead of overwriting its state")
        run(plan)


if __name__ == "__main__":
    main()
