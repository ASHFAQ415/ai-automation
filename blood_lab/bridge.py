"""Narrowly scoped subprocess bridge for optional Blood binaries (blood_lab only).

Enforces: shell=False, explicit executable path, strict JSON stdin/stdout,
timeout, and typed errors (never silent fallback).
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any


class BloodUnavailableError(FileNotFoundError):
    """Raised when the configured Blood binary does not exist."""


class BloodExecutionError(RuntimeError):
    """Raised on timeout, non-zero exit, or invalid JSON output from a Blood binary."""


def run_blood_json(
    executable: Path,
    payload: dict[str, Any],
    *,
    timeout_s: float = 10.0,
) -> dict[str, Any]:
    """Invoke a compiled Blood binary with strict JSON stdin/stdout and shell=False."""
    exe = Path(executable)
    if not exe.is_file():
        raise BloodUnavailableError(f"Blood binary not found: {exe}")

    raw_in = json.dumps(payload, ensure_ascii=False)
    try:
        proc = subprocess.run(
            [str(exe)],
            input=raw_in,
            capture_output=True,
            text=True,
            timeout=float(timeout_s),
            shell=False,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise BloodExecutionError(f"Blood binary timed out after {timeout_s}s.") from exc
    except OSError as exc:
        raise BloodExecutionError(f"Failed to execute Blood binary: {exc}") from exc

    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip()[:240]
        raise BloodExecutionError(f"Blood binary exited with code {proc.returncode}: {err}")

    try:
        parsed = json.loads(proc.stdout or "")
    except json.JSONDecodeError as exc:
        raise BloodExecutionError(f"Blood binary emitted invalid JSON: {exc}") from exc

    if not isinstance(parsed, dict):
        raise BloodExecutionError("Blood binary JSON output must be an object.")
    return parsed
