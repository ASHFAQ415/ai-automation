#!/usr/bin/env python3
"""Scan source and documentation files for dangerous invisible/bidi Unicode characters.

Adapted from affaan-m/ECC scripts/ci/check-unicode-safety.js (MIT License).
Copyright (c) Affaan Mustafa (https://github.com/affaan-m/ECC)
See ecc/LICENSE for full MIT license terms.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

IGNORED_DIRS = {
    ".git", "ecc", "node_modules", ".next", ".venv", "venv",
    "__pycache__", ".pytest_cache", ".ruff_cache", "out", "dist", "RAW_SNAPSHOTS",
}
TEXT_EXTS = {
    ".md", ".mdx", ".txt", ".py", ".js", ".cjs", ".mjs",
    ".ts", ".tsx", ".jsx", ".json", ".toml", ".yml", ".yaml",
}
DEFAULT_TARGETS = ["computer_use", "contracts", "backend/app", "desktop_dongle/chibi", "PROJECT_SOUL.md", "AGENTS.md"]


def is_dangerous_invisible(cp: int) -> bool:
    """Detect zero-width, bidi Trojan Source overrides, and non-BOM format controls."""
    return (
        (0x200B <= cp <= 0x200D)   # zero-width space / joiners
        or cp == 0x2060            # word joiner
        or (0x202A <= cp <= 0x202E)  # bidi embedding/override (Trojan Source)
        or (0x2066 <= cp <= 0x2069)  # bidi isolate
    )


def scan_text(text: str) -> list[tuple[int, int, str]]:
    """Return list of (line, col, 'U+XXXX') for dangerous characters."""
    findings: list[tuple[int, int, str]] = []
    line = 1
    col = 0
    for idx, ch in enumerate(text):
        if ch == "\n":
            line += 1
            col = 0
            continue
        col += 1
        cp = ord(ch)
        if cp == 0xFEFF and idx > 0:
            findings.append((line, col, "U+FEFF"))
        elif is_dangerous_invisible(cp):
            findings.append((line, col, f"U+{cp:04X}"))
    return findings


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
    root = Path(os.environ.get("UNICODE_SCAN_ROOT", Path(__file__).resolve().parents[2]))
    targets = argv if argv else (DEFAULT_TARGETS if "UNICODE_SCAN_ROOT" not in os.environ else ["."])
    failures = 0
    for fp in iter_files(root, targets):
        try:
            text = fp.read_text(encoding="utf-8")
        except Exception:
            continue
        for ln, col, code in scan_text(text):
            rel = fp.relative_to(root).as_posix()
            print(f"ERROR: dangerous unicode {code} at {rel}:{ln}:{col}", file=sys.stderr)
            failures += 1
    if failures:
        print(f"FAILED: {failures} dangerous unicode character(s) found.", file=sys.stderr)
        return 1
    print("Validated: no dangerous invisible or bidi Unicode characters found.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
