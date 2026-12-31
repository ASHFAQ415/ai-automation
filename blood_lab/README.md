# Blood Lab — Isolated Experimental Sidecar Track

> **Status:** Scaffolded — **NOT compiled or verified yet** (`blood` compiler is not installed on this machine).  
> **Rule:** Zero production dependencies. Python remains the canonical baseline for F.A.L.T.U.

## Setup (WSL Ubuntu — Recommended)

```bash
curl -fsSL https://blood-lang.org/install.sh | sh
blood --version
```

Optional native Windows setup is experimental and requires LLVM 16+ (`clang`, `lld-link`) and VS 2022 Build Tools (C++ workload + Windows SDK). See [anomalyco/blood](https://github.com/anomalyco/blood).

## Subprocess Bridge Contract (`blood_lab/bridge.py`)

Any optional Python → Blood call uses `run_blood_json(exe_path, payload, timeout_s=...)`:
- `shell=False` strictly enforced.
- Explicit executable path (no PATH guessing).
- Strict JSON on `stdin` and validated JSON `dict` on `stdout`.
- Explicit timeout and typed errors (`BloodUnavailableError`, `BloodExecutionError`) — never silent fallback.

## Planned First Benchmark

1. **CI Static Scanners** (`scripts/ci/check_unicode_safety.py`, `scripts/ci/check_no_personal_paths.py`) — compare exact findings and wall-clock runtime against the Python baseline.
2. **Audit Chain Verifier** (`contracts/audit_chain.py`).
3. **WASI Policy/DAG Validator** prototype.
