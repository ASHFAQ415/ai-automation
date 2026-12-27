"""Root entrypoint for Hermes / Faltu Virtual Engineering Team & Vibe Coder CLI."""
import sys
from pathlib import Path

# Add repo root and backend directory to sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = ROOT_DIR / "backend"

# Auto-switch to backend virtual environment if invoked via global/external Python
VENV_PYTHON = BACKEND_DIR / ".venv" / "Scripts" / "python.exe"
if VENV_PYTHON.exists() and Path(sys.executable).resolve() != VENV_PYTHON.resolve():
    import subprocess
    cmd = [str(VENV_PYTHON), str(Path(__file__).resolve())] + sys.argv[1:]
    try:
        proc = subprocess.run(cmd)
        sys.exit(proc.returncode)
    except KeyboardInterrupt:
        sys.exit(0)

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Ensure UTF-8 stdout and stderr encoding on Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from app.cli.vibe_team import main

def run_cli_do(task_text: str):
    """Route a CLI --do <task> request through the canonical F.A.L.T.U pipeline."""
    from computer_use.auth import get_or_create_secret, issue_approval_token
    from computer_use.memory import LocalMemoryStore
    from computer_use.pipeline import PipelineRequest, run_pipeline
    from computer_use.stop_signal import StopSignal

    stop = StopSignal(flag_file=ROOT_DIR / "logs" / "dev" / "STOP.flag")
    mem_store = LocalMemoryStore(ROOT_DIR / "logs" / "dev" / "cu_memory.sqlite")

    def _cli_approval(act, preview_text: str) -> str | None:
        print("\n=== APPROVAL REQUIRED ===")
        print(f"Tool: {getattr(act, 'action_type', '')}")
        print(f"Target: {getattr(act, 'target_app', '')}")
        print(str(preview_text))
        try:
            ans = input("Approve this action? [y/N]: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            return None
        if ans not in ("y", "yes"):
            return None
        secret = get_or_create_secret()
        return issue_approval_token(act, secret=secret, ttl_seconds=120)

    req = PipelineRequest(
        source="cli",
        text=task_text,
        allowed_roots=[ROOT_DIR],
        db_path=ROOT_DIR / "logs" / "dev" / "cu_cli_state.sqlite",
    )
    return run_pipeline(req, stop_signal=stop, approval_callback=_cli_approval, memory_store=mem_store)


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--do":
        _res = run_cli_do(" ".join(sys.argv[2:]).strip())
        print(f"{_res.status}: {_res.summary}")
        if _res.did:
            print("Did:", ", ".join(_res.did))
        if _res.cant_do:
            print("Can't do / blocked:", "; ".join(_res.cant_do))
        sys.exit(0 if _res.status == "SUCCEEDED" else 1)
    main()
