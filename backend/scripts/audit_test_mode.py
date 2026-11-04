"""TEST_MODE and bypass audit gate.

  python backend/scripts/audit_test_mode.py --list   # print every hit as table rows to classify
  python backend/scripts/audit_test_mode.py          # check; exit 0 only if the audit doc matches the code

Rules enforced:
  1. Every hit (file:line) in backend/app and backend/scripts has a row in
     docs/decisions/test-mode-audit.md with class A, B, or C.
  2. No stale rows: every row points at a current hit.
  3. Gated files read TEST_MODE only through bypass_allowed().
  4. config.py defines under_pytest() and bypass_allowed().
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCAN_DIRS = [ROOT / "backend" / "app", ROOT / "backend" / "scripts"]
SELF = Path(__file__).resolve()
AUDIT_DOC = ROOT / "docs" / "decisions" / "test-mode-audit.md"
HIT = re.compile(r"TEST_MODE|test_mode|is_test_env|bypass_allowed")
DIRECT_READ = re.compile(r'settings\.TEST_MODE|getattr\(\s*settings\s*,\s*["\']TEST_MODE["\']')
GATED_FILES = [
    "backend/app/dependencies.py",
    "backend/app/routers/payments.py",
    "backend/app/services/payment_service.py",
    "backend/app/services/build_verifier.py",
]
ROW = re.compile(r"^\|\s*(backend/[^\s|]+?):(\d+)\s*\|\s*([ABC])\s*\|", re.M)


def current_hits():
    hits = []
    for base in SCAN_DIRS:
        for path in sorted(base.rglob("*.py")):
            if "__pycache__" in path.parts or path.resolve() == SELF:
                continue
            rel = path.relative_to(ROOT).as_posix()
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
            for number, text in enumerate(lines, 1):
                if HIT.search(text):
                    hits.append((rel, number, text.strip()))
    return hits


def main(argv):
    hits = current_hits()
    if "--list" in argv:
        print("| file:line | class | reason |")
        print("|---|---|---|")
        for rel, number, text in hits:
            print(f"| {rel}:{number} | ? | {text[:110]} |")
        print(f"# {len(hits)} hits")
        return 0

    problems = []
    if AUDIT_DOC.exists():
        doc = AUDIT_DOC.read_text(encoding="utf-8")
        rows = {(m.group(1), int(m.group(2))): m.group(3) for m in ROW.finditer(doc)}
    else:
        rows = {}
        problems.append("docs/decisions/test-mode-audit.md is missing")

    current = {(rel, number) for rel, number, _ in hits}
    missing = sorted(current - set(rows))
    stale = sorted(set(rows) - current)
    if missing:
        problems.append(f"{len(missing)} hit(s) have no audit row, e.g. {missing[:3]}")
    if stale:
        problems.append(f"{len(stale)} audit row(s) point at no current hit, e.g. {stale[:3]}")

    for rel in GATED_FILES:
        path = ROOT / rel
        if not path.exists():
            problems.append(f"{rel} is missing")
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        direct = [n for n, line in enumerate(text.splitlines(), 1) if DIRECT_READ.search(line)]
        if direct:
            problems.append(f"{rel}: direct TEST_MODE read at lines {direct}")
        if "bypass_allowed(" not in text:
            problems.append(f"{rel}: bypass_allowed() is not used")

    config_text = (ROOT / "backend" / "app" / "config.py").read_text(encoding="utf-8", errors="replace")
    for name in ("def under_pytest", "def bypass_allowed"):
        if name not in config_text:
            problems.append(f"config.py is missing `{name}`")

    counts = {c: sum(1 for v in rows.values() if v == c) for c in "ABC"}
    print(f"hits={len(hits)} rows={len(rows)} A={counts['A']} B={counts['B']} C={counts['C']}")
    for problem in problems:
        print("FAIL", problem)
    if not problems:
        print("PASS audit matches code")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
