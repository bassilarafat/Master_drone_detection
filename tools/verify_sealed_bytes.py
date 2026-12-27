"""Verify that every file bound by the follow-up locks has its sealed bytes. Read-only by default.

Usage (repo root):
  python tools/verify_sealed_bytes.py                       # working tree
  python tools/verify_sealed_bytes.py --fresh-clone         # also: clone HEAD into a temporary folder
                                                            # with core.autocrlf=true and =false, verify there
  python tools/verify_sealed_bytes.py --restore-line-endings
        # for a mismatch that is ONLY a CRLF/LF difference, write the line-ending variant whose
        # SHA-256 equals the sealed hash. Nothing else is ever written; content never changes.

Exit code 0 only if every bound file matches. Test data is never read: the locks bind only
configuration, code, documentation, preflight reports and Train/Validation injection files.
A file that is not tracked by Git (e.g. a gitignored local asset) is reported as MISSING in a clone.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LOCKS = (  # (lock, key of its path -> SHA-256 map); the first is the v3 seal the sealed runner verifies
    ("configs/paper/YOLO26_LAPTOP_V3_LOCK.json", "hashes"),
    ("configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215_LOCK.json", "sha256"),
    ("configs/paper/FOLLOWUP_P2T_LEAKAGE_20261215_ANALYSIS_LOCK.json", "sha256"),
    ("configs/paper/FOLLOWUP_REDUCED_PARTB_20261227_LOCK.json", "sha256"),  # optional until sealed
)


def h(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def variants(data: bytes) -> dict[str, bytes]:
    lf = data.replace(b"\r\n", b"\n")
    return {"as_is": data, "LF": lf, "CRLF": lf.replace(b"\n", b"\r\n")}


def bound_files(root: Path) -> list[tuple[str, str, str]]:
    out = []
    for lock, key in LOCKS:
        path = root / lock
        if not path.is_file():
            continue
        for name, value in json.loads(path.read_text(encoding="utf-8"))[key].items():
            out.append((lock, name, value))
    return out


def check(root: Path, restore: bool = False) -> list[dict]:
    rows = []
    for lock, name, value in bound_files(root):
        path = root / name
        if not path.is_file():
            rows.append(dict(lock=lock, file=name, status="MISSING"))
            continue
        data = path.read_bytes()
        found = next((k for k, v in variants(data).items() if h(v) == value), None)
        status = "OK" if found == "as_is" else (f"LINE_ENDINGS_ONLY (sealed as {found})" if found else "CONTENT_DIFFERS")
        if restore and found and found != "as_is":
            path.write_bytes(variants(data)[found])
            status = f"RESTORED_{found}"
        rows.append(dict(lock=lock, file=name, status=status))
    return rows


def fresh_clone() -> dict:
    """Clone HEAD with each core.autocrlf setting and verify the clone's bytes (no restore)."""
    result = {}
    for autocrlf in ("true", "false"):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "clone"
            subprocess.run(["git", "-c", f"core.autocrlf={autocrlf}", "clone", "--quiet", "--no-hardlinks",
                            str(ROOT), str(target)], check=True)
            subprocess.run(["git", "-C", str(target), "config", "core.autocrlf", autocrlf], check=True)
            rows = check(target)
            result[f"autocrlf={autocrlf}"] = dict(
                files=len(rows), ok=sum(r["status"] == "OK" for r in rows),
                head=subprocess.run(["git", "-C", str(target), "rev-parse", "HEAD"], capture_output=True,
                                    text=True, check=True).stdout.strip(),
                failures=[r for r in rows if r["status"] != "OK"])
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fresh-clone", action="store_true")
    parser.add_argument("--restore-line-endings", action="store_true")
    args = parser.parse_args()
    rows = check(ROOT, restore=args.restore_line_endings)
    report = dict(working_tree=dict(files=len(rows), ok=sum(r["status"] == "OK" or r["status"].startswith("RESTORED")
                                                            for r in rows),
                                    not_ok=[r for r in rows if r["status"] != "OK"]))
    if args.fresh_clone:
        report["fresh_clone"] = fresh_clone()
    print(json.dumps(report, indent=2))
    bad = report["working_tree"]["ok"] != report["working_tree"]["files"] or any(
        v["failures"] for v in report.get("fresh_clone", {}).values())
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
