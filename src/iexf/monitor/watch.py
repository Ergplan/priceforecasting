"""Continuous checks: lint, format, types, tests. Writes var/watch-status.json."""

from __future__ import annotations

import json
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
STATUS = ROOT / "var" / "watch-status.json"
WATCHED = ("src", "tests", "config", "pyproject.toml")
CHECKS: dict[str, list[str]] = {
    "ruff": ["ruff", "check", "."],
    "format": ["ruff", "format", "--check", "."],
    "pyright": ["pyright"],
    "pytest": ["pytest", "-q"],
}


def run_checks() -> dict:
    results = {}
    for name, cmd in CHECKS.items():
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        tail = (proc.stdout + proc.stderr).strip().splitlines()[-15:]
        results[name] = {"ok": proc.returncode == 0, "tail": tail}
    status = {
        "checked_at": datetime.now(UTC).isoformat(),
        "green": all(r["ok"] for r in results.values()),
        "checks": results,
    }
    STATUS.parent.mkdir(exist_ok=True)
    STATUS.write_text(json.dumps(status, indent=2))
    return status


def _fingerprint() -> float:
    latest = 0.0
    for entry in WATCHED:
        path = ROOT / entry
        files = [path] if path.is_file() else path.rglob("*")
        for f in files:
            if f.is_file() and "__pycache__" not in f.parts:
                latest = max(latest, f.stat().st_mtime)
    return latest


def run(once: bool = False) -> int:
    seen = -1.0
    while True:
        current = _fingerprint()
        if current != seen:
            seen = current
            status = run_checks()
            print("green" if status["green"] else "RED", status["checked_at"], flush=True)
            if once:
                return 0 if status["green"] else 1
        time.sleep(2)
