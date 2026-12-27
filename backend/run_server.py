"""Server launcher."""
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

# Ensure stdout and stderr exist even under pythonw.exe (where they default to None on Windows)
# Uvicorn and Click raise AttributeError: 'NoneType' object has no attribute 'isatty' if stdout is None.
if sys.stdout is None:
    try:
        log_file = BASE_DIR / "server.log"
        sys.stdout = open(log_file, "a", encoding="utf-8", buffering=1)
    except Exception:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")

if sys.stderr is None:
    try:
        sys.stderr = sys.stdout
    except Exception:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")

# Configure UTF-8 encoding for Windows console if supported
if sys.platform == "win32":
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

import uvicorn


def ensure_ollama_running():
    """Ensure Ollama daemon is active if installed on local system."""
    import socket
    import subprocess
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1.0)
        res = sock.connect_ex(("127.0.0.1", 11434))
        sock.close()
        if res == 0:
            print(">> Local Ollama daemon is active on port 11434.")
            return

        ollama_path = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe"
        if not ollama_path.exists():
            import shutil
            found = shutil.which("ollama")
            if found:
                ollama_path = Path(found)

        if ollama_path.exists():
            print(f">> Launching Ollama daemon in background ({ollama_path})...")
            flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            subprocess.Popen(
                [str(ollama_path), "serve"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=flags,
                close_fds=True,
            )
        else:
            print(">> Local Ollama not found. Operating via Groq Cloud fallback.")
    except Exception as e:
        print(f">> Ollama check notice: {e}. Operating via Groq Cloud fallback.")


def _is_port_in_use(port: int = 8000) -> bool:
    import socket
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.4)
            return s.connect_ex(("127.0.0.1", port)) == 0
    except Exception:
        return False


if __name__ == "__main__":
    if _is_port_in_use(8000):
        print(">> Port 8000 already active; exiting duplicate backend launcher.")
        sys.exit(0)
    ensure_ollama_running()
    print("==================================================")
    print(">> 🧠 FALTU BRAIN AI AUTOMATION ENGINE ACTIVE")
    print("   Brain Hub:   http://localhost:8000/brain")
    print("   Orbital 3D:  http://localhost:8000/orbital")
    print("   Pitch Demo:  http://localhost:8000")
    print("   Search:      http://localhost:8000/search")
    print("   API Docs:    http://localhost:8000/docs")
    print("==================================================")
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)
