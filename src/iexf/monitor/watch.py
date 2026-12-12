"""Continuous checks (lint, format, types, tests, web checks); writes var/watch-status.json."""

from __future__ import annotations

import json
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
STATUS = ROOT / "var" / "watch-status.json"
WATCHED = ("src", "tests", "config", "pyproject.toml", "web/app", "web/lib", "web/components")
CHECKS: dict[str, list[str]] = {
    "ruff": ["ruff", "check", "."],
    "format": ["ruff", "format", "--check", "."],
    "pyright": ["pyright"],
    "pytest": ["pytest", "-q"],
}
# Run inside web/ once its dependencies are installed (`npm install`); CI always runs them.
WEB_CHECKS: dict[str, list[str]] = {
    "web-typecheck": ["npm", "run", "--silent", "typecheck"],
    "web-test": ["npm", "run", "--silent", "test"],
}


def run_checks() -> dict:
    results = {}
    jobs = [(name, cmd, ROOT) for name, cmd in CHECKS.items()]
    if (ROOT / "web" / "node_modules").is_dir():
        jobs += [(name, cmd, ROOT / "web") for name, cmd in WEB_CHECKS.items()]
    for name, cmd, cwd in jobs:
        proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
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
