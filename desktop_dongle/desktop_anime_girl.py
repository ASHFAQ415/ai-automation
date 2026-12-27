"""FALTU Desktop Companion - 3D Chibi Forwarder.

The 2D sticker/sprite has been completely removed in favor of the 3D Chibi companion.
This script seamlessly forwards any legacy invocations to desktop_dongle/chibi/main.py.
"""
import os
import sys
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHIBI_MAIN = HERE / "chibi" / "main.py"


def main():
    if not CHIBI_MAIN.exists():
        print(f"[ERROR] 3D Chibi companion not found at {CHIBI_MAIN}", file=sys.stderr)
        sys.exit(1)

    py = sys.executable
    pyw = Path(py).with_name("pythonw.exe")
    runner = pyw if pyw.exists() else py

    # Forward arguments to 3D chibi
    cmd = [str(runner), str(CHIBI_MAIN)] + sys.argv[1:]
    creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" and "pythonw" in str(runner).lower() else 0
    subprocess.Popen(cmd, cwd=str(HERE.parent), creationflags=creationflags)
    sys.exit(0)


if __name__ == "__main__":
    main()
