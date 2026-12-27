#!/usr/bin/env python3
"""Prevent shipping user-specific absolute paths in portable docs and code.

Adapted from affaan-m/ECC scripts/ci/validate-no-personal-paths.js (MIT License).
Copyright (c) Affaan Mustafa (https://github.com/affaan-m/ECC)
See ecc/LICENSE for full MIT license terms.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

IGNORED_DIRS = {
    ".git", "ecc", "node_modules", ".next", ".venv", "venv",
    "__pycache__", ".pytest_cache", ".ruff_cache", "out", "dist", "RAW_SNAPSHOTS",
}
TEXT_EXTS = {".md", ".json", ".js", ".ts", ".sh", ".toml", ".yml", ".yaml", ".py"}
DEFAULT_TARGETS = ["PROJECT_SOUL.md", "computer_use", "contracts"]
EXEMPT_PREFIXES = ("computer_use/evals/",)
PLACEHOLDER_USERNAMES = {
    "example", "me", "user", "username", "you", "yourname", "yourusername", "your-username",
}
POSIX_USER_RE = re.compile(r"/Users/([a-zA-Z][a-zA-Z0-9._-]*)")
WIN_USER_RE = re.compile(r"C:\\Users\\([a-zA-Z][a-zA-Z0-9._-]*)", re.IGNORECASE)
FILE_URI_RE = re.compile(r"file:///[^\s)\"'>]+", re.IGNORECASE)


def find_leaks(content: str) -> list[str]:
    leaks: list[str] = []
    for pat in (POSIX_USER_RE, WIN_USER_RE):
        for m in pat.finditer(content):
            if m.group(1).lower() not in PLACEHOLDER_USERNAMES:
                leaks.append(m.group(0))
    for m in FILE_URI_RE.finditer(content):
        leaks.append(m.group(0))
    return leaks


def iter_files(root: Path, targets: list[str]) -> list[Path]:
    out: list[Path] = []
    for t in targets:
        p = root / t
        if not p.exists():
            continue
        if p.is_file():
            out.append(p)
            continue
        for dirpath, dirnames, filenames in os.walk(p):
            dirnames[:] = [d for d in dirnames if d not in IGNORED_DIRS]
            dp = Path(dirpath)
            for fn in filenames:
                fp = dp / fn
                if fp.suffix.lower() in TEXT_EXTS:
                    out.append(fp)
    return sorted(out)


def main(argv: list[str] | None = None) -> int:
    root = Path(os.environ.get("PERSONAL_PATH_SCAN_ROOT", Path(__file__).resolve().parents[2]))
    targets = argv if argv else (DEFAULT_TARGETS if "PERSONAL_PATH_SCAN_ROOT" not in os.environ else ["."])
    failures = 0
    for fp in iter_files(root, targets):
        rel = fp.relative_to(root).as_posix()
        if any(rel.startswith(p) for p in EXEMPT_PREFIXES):
            continue
        try:
            text = fp.read_text(encoding="utf-8")
        except Exception:
            continue
        for leak in find_leaks(text):
            print(f'ERROR: personal path "{leak}" detected in {rel}', file=sys.stderr)
            failures += 1
    if failures:
        print(f"FAILED: {failures} personal path leak(s) found.", file=sys.stderr)
        return 1
    print("Validated: no personal absolute paths found.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
