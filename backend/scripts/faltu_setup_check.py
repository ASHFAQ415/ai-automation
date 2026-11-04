"""FALTU Phase-0 Setup Doctor.

Checks each capability in states: source / install / config / enabled.
Exit 0 if all critical items pass, exit 1 if any critical item is missing.
Run with --quiet to suppress table output.
"""
from __future__ import annotations
import argparse, os, shutil, socket, subprocess, sys
from pathlib import Path
from typing import Optional

BACKEND_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR    = BACKEND_DIR.parent
ENV_FILE    = BACKEND_DIR / ".env"
HERMES_ENV  = ROOT_DIR / "hermes" / ".env"


def _env(key: str) -> Optional[str]:
    val = os.environ.get(key)
    if val:
        return val
    for ef in (ENV_FILE, HERMES_ENV):
        if ef.exists():
            for line in ef.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip()
                if line.startswith("#") or "=" not in line:
                    continue
                k, _, v = line.partition("=")
                if k.strip() == key:
                    v = v.strip().strip('"').strip("'")
                    if v:
                        return v
    return None


def _port_open(host: str, port: int, timeout: float = 1.5) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _cmd_exists(cmd: str) -> bool:
    return shutil.which(cmd) is not None


def _run_silent(*args: str) -> int:
    try:
        return subprocess.run(list(args), capture_output=True, timeout=5).returncode
    except Exception:
        return 1


CAPABILITIES: list[dict] = [
    {
        "category": "Core Runtime",
        "name": "Backend Python venv", "critical": True,
        "source":  (BACKEND_DIR / ".venv" / "Scripts" / "python.exe").exists(),
        "install": (BACKEND_DIR / ".venv" / "Scripts" / "python.exe").exists(),
        "config":  True, "enabled": True,
        "note": "cd backend && python -m venv .venv && .venv\\Scripts\\pip install -r requirements.txt",
    },
    {
        "category": "Core Runtime",
        "name": "Hermes Assistant venv", "critical": False,
        "source":  (ROOT_DIR / "hermes" / "cli.py").exists(),
        "install": (ROOT_DIR / "hermes" / ".venv" / "Scripts" / "python.exe").exists(),
        "config":  True,
        "enabled": (ROOT_DIR / "hermes" / ".venv" / "Scripts" / "python.exe").exists(),
        "note": "Run: cd hermes && python -m venv .venv && .venv\\Scripts\\pip install -e .",
    },
    {
        "category": "Core Runtime",
        "name": "Ollama (local LLM)", "critical": False,
        "source":  True,
        "install": _cmd_exists("ollama") or Path(os.environ.get("LOCALAPPDATA", "") + "/Programs/Ollama/ollama.exe").exists(),
        "config":  True,
        "enabled": _port_open("127.0.0.1", 11434),
        "note": "Download from https://ollama.com then: ollama pull qwen3:4b",
    },
    {
        "category": "Verification Gates",
        "name": "Docker daemon", "critical": False,
        "source":  True, "install": _cmd_exists("docker"), "config": True,
        "enabled": _run_silent("docker", "info") == 0,
        "note": "Required for production build sandbox. Start Docker Desktop.",
    },
    {
        "category": "Verification Gates",
        "name": "Trivy security scanner", "critical": False,
        "source":  True, "install": _cmd_exists("trivy"), "config": True,
        "enabled": _cmd_exists("trivy"),
        "note": "Download from https://aquasecurity.github.io/trivy",
    },
    {
        "category": "Security & Auth",
        "name": "FALTU_AGENT_API_KEY", "critical": True,
        "source":  True, "install": True,
        "config":  bool(_env("FALTU_AGENT_API_KEY")),
        "enabled": bool(_env("FALTU_AGENT_API_KEY")),
        "note": "Set FALTU_AGENT_API_KEY in backend/.env",
    },
    {
        "category": "Security & Auth",
        "name": "API_SECRET_KEY", "critical": True,
        "source":  True, "install": True,
        "config":  bool(_env("API_SECRET_KEY")) and _env("API_SECRET_KEY") != "hermes-dev-key-change-me",
        "enabled": bool(_env("API_SECRET_KEY")) and _env("API_SECRET_KEY") != "hermes-dev-key-change-me",
        "note": "Set a strong API_SECRET_KEY in backend/.env",
    },
    {
        "category": "Assistant Capabilities",
        "name": "Browser automation", "critical": False,
        "source":  (ROOT_DIR / "hermes" / "tools" / "browser_tool.py").exists(),
        "install": _cmd_exists("chrome") or _cmd_exists("msedge") or Path(os.environ.get("LOCALAPPDATA", "") + "/ms-playwright").exists(),
        "config":  True,
        "enabled": _cmd_exists("chrome") or _cmd_exists("msedge"),
        "note": "Installed browser detected. Isolated browser profile will be used.",
    },
    {
        "category": "Assistant Capabilities",
        "name": "Desktop control (CUA)", "critical": False,
        "source":  (ROOT_DIR / "hermes" / "tools" / "computer_use_tool.py").exists(),
        "install": _cmd_exists("cua-driver"),
        "config":  bool(_env("ENABLE_COMPUTER_USE") == "true"),
        "enabled": _cmd_exists("cua-driver") and _env("ENABLE_COMPUTER_USE") == "true",
        "note": "Requires cua-driver on PATH + ENABLE_COMPUTER_USE=true in backend/.env.",
    },
    {
        "category": "Assistant Capabilities",
        "name": "Voice STT/TTS", "critical": False,
        "source":  (ROOT_DIR / "hermes" / "tools" / "tts_tool.py").exists(),
        "install": True,
        "config":  True,
        "enabled": True,
        "note": "Browser speech API available on Brain Hub; Edge-TTS / ElevenLabs configurable in Hermes.",
    },
    {
        "category": "Assistant Capabilities",
        "name": "Home Assistant (Smart Home)", "critical": False,
        "source":  (ROOT_DIR / "hermes" / "tools" / "homeassistant_tool.py").exists(),
        "install": True,
        "config":  bool(_env("HASS_TOKEN")),
        "enabled": bool(_env("HASS_TOKEN") and _env("HASS_URL")),
        "note": "Configure HASS_URL and HASS_TOKEN in backend/.env to control authorized devices.",
    },
    {
        "category": "Jarvis Reality Check",
        "name": "Hands-free Wake-Word", "critical": False,
        "source":  (ROOT_DIR / "hermes" / "tools" / "wake_word.py").exists(),
        "install": True,
        "config":  _env("WAKE_WORD_ENABLED") == "true",
        "enabled": _env("WAKE_WORD_ENABLED") == "true",
        "note": "Default is Push-to-Talk (safe). Set WAKE_WORD_ENABLED=true for always-listening hotword.",
    },
    {
        "category": "Jarvis Reality Check",
        "name": "Continuous Sensing", "critical": False,
        "source":  False, "install": False, "config": False, "enabled": False,
        "note": "PROHIBITED BY DESIGN: Always-on ambient mic/camera disabled for privacy. On-demand only.",
    },
    {
        "category": "Jarvis Reality Check",
        "name": "Unconstrained Autonomy", "critical": False,
        "source":  False, "install": False, "config": False, "enabled": False,
        "note": "PROHIBITED BY DESIGN: A4 financial transfers, payments, & deletions require explicit owner approval.",
    },
    {
        "category": "External Integrations",
        "name": "Telegram bot token", "critical": False,
        "source":  True, "install": True,
        "config":  bool(_env("TELEGRAM_BOT_TOKEN")),
        "enabled": bool(_env("TELEGRAM_BOT_TOKEN")),
        "note": "Set TELEGRAM_BOT_TOKEN in backend/.env",
    },
    {
        "category": "External Integrations",
        "name": "Groq Cloud API key", "critical": False,
        "source":  True, "install": True,
        "config":  bool(_env("GROQ_API_KEY")),
        "enabled": bool(_env("GROQ_API_KEY")),
        "note": "Set GROQ_API_KEY in backend/.env for LLM cloud fallback",
    },
    {
        "category": "External Integrations",
        "name": "Email (SMTP)", "critical": False,
        "source":  True, "install": True,
        "config":  bool(_env("EMAIL_ADDRESS") and _env("EMAIL_PASSWORD")),
        "enabled": bool(_env("EMAIL_ADDRESS") and _env("EMAIL_PASSWORD")),
        "note": "Set EMAIL_ADDRESS + EMAIL_PASSWORD in backend/.env",
    },
    {
        "category": "External Integrations",
        "name": "Razorpay credentials", "critical": False,
        "source":  True, "install": True,
        "config":  bool(_env("RAZORPAY_KEY_ID") and _env("RAZORPAY_KEY_SECRET")),
        "enabled": bool(_env("RAZORPAY_KEY_ID") and _env("RAZORPAY_KEY_SECRET")),
        "note": "Set RAZORPAY_KEY_ID + RAZORPAY_KEY_SECRET in backend/.env",
    },
]


def _state(v: bool) -> str:
    return "OK " if v else "NO "


def main() -> int:
    parser = argparse.ArgumentParser(description="FALTU Phase-0 Setup Doctor")
    parser.add_argument("--quiet", action="store_true", help="Only print critical failures")
    args = parser.parse_args()
    caps = CAPABILITIES
    critical_fail = sum(1 for c in caps if c["critical"] and not (c["install"] and c["config"] and c["enabled"]))
    total_warn    = sum(1 for c in caps if not c["critical"] and not (c["install"] and c["config"] and c["enabled"]))
    if not args.quiet:
        print()
        print("=" * 76)
        print("   FALTU SETUP DOCTOR - Capability Matrix & Reality Verification")
        print("=" * 76)
        print(f"  {'Capability':<42} SRC INS CFG ENA")
        print("-" * 76)
        current_cat = None
        for c in caps:
            cat = c.get("category", "General")
            if cat != current_cat:
                current_cat = cat
                print(f"\n  -- {cat} " + "-" * (70 - len(cat)))
            flag = "[CRITICAL]" if c["critical"] else "          "
            row = f"  {flag} {c['name']:<32} {_state(c['source'])} {_state(c['install'])} {_state(c['config'])} {_state(c['enabled'])}"
            print(row)
            if not (c["install"] and c["config"] and c["enabled"]) and c.get("note"):
                print(f"           -> {c['note']}")
        print("-" * 76)
        if critical_fail == 0:
            print(f"  RESULT: OK - {total_warn} optional item(s) not configured.")
        else:
            print(f"  RESULT: {critical_fail} CRITICAL item(s) missing - fix before starting FALTU.")
        print("=" * 72)
        print()
    else:
        for c in caps:
            if c["critical"] and not (c["install"] and c["config"] and c["enabled"]):
                print(f"  [CRITICAL] {c['name']}: {c.get('note','')}")
    return 1 if critical_fail > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
