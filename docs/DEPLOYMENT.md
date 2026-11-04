# Deployment & Prerequisites Guide

> **Platform:** Hermes Autonomous AI Lead-to-Sales & Project Builder Engine  
> **Author:** Mohd Ashfaq  
> **Covers:** Local Windows, VPS Linux, Container Isolation, Health Verification, External Credentials

---

## 1. External Account & Credential Prerequisites

This section establishes the clear boundary between **Code-Implementable** functionality and **Manual Owner Prerequisites**. All integrations include full mock/stub providers for local testing. Production deployment requires owner-provided credentials.

### 1.1 Service Credential Matrix

| Service | Category | Credentials Required | Env Variable | Sandbox Available | Status |
|---|---|---|---|---|---|
| **Local LLM (Ollama)** | Local Runtime | None (port 11434) | `OLLAMA_BASE_URL`, `OLLAMA_MODEL` | ✅ Yes | ACTIVE LOCAL |
| **Groq Cloud API** | Cloud LLM Fallback | `GROQ_API_KEY` | `GROQ_API_KEY` | ✅ Free tier | ACTIVE |
| **Telegram Bot** | Approval & Control | `TELEGRAM_BOT_TOKEN`, Chat ID | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | ✅ Mock | ACTIVE |
| **Discord Bot** | Notifications | `DISCORD_BOT_TOKEN`, Guild ID | `DISCORD_BOT_TOKEN`, `DISCORD_CHANNEL_ID` | ✅ Mock | ACTIVE |
| **WhatsApp Business API** | Customer Ingress | `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_ACCESS_TOKEN` | `WHATSAPP_ACCESS_TOKEN` etc. | ✅ Baileys bridge | SANDBOX ACTIVE |
| **Razorpay** | Payment (INR) | `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET` | `RAZORPAY_KEY_ID` etc. in `backend/.env` | ✅ Test mode | SANDBOX VERIFIED |
| **Stripe** | Payment (USD) | `STRIPE_API_KEY`, `STRIPE_WEBHOOK_SECRET` | `STRIPE_API_KEY` etc. in `backend/.env` | ✅ `sk_test_...` | SANDBOX VERIFIED |
| **YouPI PG V2** | Payment (Alt) | `YOUPI_MERCHANT_ID`, `YOUPI_WEBHOOK_SECRET` | `YOUPI_BASE_URL`, `YOUPI_MERCHANT_ID` | ✅ Local instance | OPTIONAL |
| **Cloudflare Tunnel** | Demo URLs | None for quick tunnels | `CLOUDFLARE_TUNNEL_TOKEN` (named only) | ✅ Quick tunnels | IMPLEMENTED |
| **Email (SMTP)** | Nurture & Invoicing | Gmail App Password (16-char) | `EMAIL_ADDRESS`, `EMAIL_PASSWORD` | ✅ MailHog mock | ACTIVE |

### 1.2 Credential Safety Rules

1. **Never Commit Secrets:** Real API keys must NEVER be committed to Git — use `.env` files which are in `.gitignore`.
2. **Deterministic Mock Strategy (`TEST_MODE=true`):** In CI/testing, production external services are disabled and deterministic mock providers are loaded.
3. **YouPI Payment Provider:** To enable YouPI instead of Razorpay, set `PAYMENT_PROVIDER=YOUPI` in `backend/.env` with `YOUPI_BASE_URL`, `YOUPI_MERCHANT_ID`, `YOUPI_WEBHOOK_SECRET`. The gateway must send `X-Gateway-Signature` and `X-Gateway-Delivery-Id` headers for HMAC verification.

### 1.3 Environment Setup

Copy the template and fill in your credentials:
```bash
cp backend/.env.example backend/.env
# Then edit backend/.env with your actual keys
```

Key variables in `backend/.env`:
```ini
# Local GPU LLM
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3:4b

# Cloud Fallback
GROQ_API_KEY=gsk_...
GROQ_MODEL=qwen/qwen3.8-27b

# Telegram
TELEGRAM_BOT_TOKEN=...
TELEGRAM_CHAT_ID=...

# Payment (choose one)
PAYMENT_PROVIDER=RAZORPAY
RAZORPAY_KEY_ID=rzp_test_...
RAZORPAY_KEY_SECRET=...
```

---

## 2. Stage 1: Local Windows Deployment (NSSM & Python Supervisor)

### 2.1 Quick 1-Click Start

Double-click or run from the project root:
```cmd
run_system.bat
```
This automatically:
- Boots the Ollama local LLM daemon
- Starts the FastAPI backend on `http://localhost:8000`
- Activates the Telegram bot polling ingress
- Opens the Brain Hub dashboard in your browser

### 2.2 Process Supervision Architecture

Two supervision options are provided:

**Option A — NSSM Windows Service (Recommended for 24/7):**
```cmd
REM Download nssm.exe, place in PATH or C:\tools\nssm\

nssm install HermesBackend "D:\New folder (3)\ai automation\backend\.venv\Scripts\python.exe" "D:\New folder (3)\ai automation\backend\scripts\supervise_hermes.py --port 8000"
nssm set HermesBackend AppDirectory "D:\New folder (3)\ai automation\backend"
nssm set HermesBackend AppRestartDelay 3000
nssm set HermesBackend AppStdout "D:\New folder (3)\ai automation\backend\hermes_service.log"
nssm set HermesBackend AppStderr "D:\New folder (3)\ai automation\backend\hermes_service_err.log"
nssm start HermesBackend
```

**Option B — Python Supervisor (Development):**
```cmd
backend\.venv\Scripts\python.exe backend\scripts\supervise_hermes.py --port 8000
```

### 2.3 Ollama Local GPU Setup

```cmd
REM Optional: register Ollama as a Windows service too
nssm install OllamaDaemon "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" "serve"
nssm set OllamaDaemon AppRestartDelay 2000
nssm start OllamaDaemon

REM Verify model is pulled
ollama list
ollama run qwen3:4b "Respond with READY"
```

### 2.4 Multi-Tier LLM Resilience

| Tier | Provider | Timeout | Notes |
|---|---|---|---|
| **Tier 1** | Local Ollama `qwen3:4b` (RTX 3050 VRAM) | 3s connect | Fastest for long completions |
| **Tier 2** | Groq Cloud — `openai/gpt-oss-120b` → `gpt-oss-20b` → `qwen/qwen3.8-27b` | Auto-cascade | Cloud fallback |
| **Tier 3** | Deterministic Heuristic Template | Always | Zero-LLM guaranteed delivery |

### 2.5 Health Probes

```powershell
# Liveness — FastAPI process alive
curl -i http://localhost:8000/api/health/live
# → 200 OK  {"status": "PROCESS_RUNNING"}

# Readiness — SQLite WAL + storage write OK
curl -i http://localhost:8000/api/health/ready
# → 200 OK  {"status": "APPLICATION_HEALTHY"}
```

---

## 3. Stage 2: Hosted Linux VPS Deployment

### 3.1 Infrastructure Stack

| Component | Technology |
|---|---|
| OS | Ubuntu 22.04 / 24.04 LTS |
| Database | PostgreSQL 16 with daily `pg_dump` snapshots |
| Ingress | Cloudflare Named Tunnel (zero open ports) |
| Supervisor | `systemd` |

### 3.2 Systemd Unit File

Create `/etc/systemd/system/hermes.service`:
```ini
[Unit]
Description=Hermes Autonomous Software Agency Platform
After=network.target postgresql.service

[Service]
Type=simple
User=hermes
WorkingDirectory=/opt/hermes/backend
EnvironmentFile=/opt/hermes/backend/.env
# --workers 1 prevents Telegram 409 Conflict in long-polling mode
ExecStart=/opt/hermes/backend/.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1
Restart=always
RestartSec=3s
LimitNOFILE=65536

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable hermes
sudo systemctl start hermes
```

### 3.3 Cloudflare Named Tunnel

```bash
cloudflared tunnel login
cloudflared tunnel create hermes-agency

# /etc/cloudflared/config.yml
tunnel: <TUNNEL_UUID>
credentials-file: /etc/cloudflared/<TUNNEL_UUID>.json
ingress:
  - hostname: agency.yourdomain.com
    service: http://localhost:8000
  - service: http_status:404

cloudflared tunnel route dns hermes-agency agency.yourdomain.com
sudo cloudflared service install
```

### 3.4 Automated Backup

```bash
# Cron at 02:00 UTC daily
0 2 * * * /opt/hermes/backend/scripts/backup.sh > /var/log/hermes_backup.log 2>&1
```

---

## 4. Stage 3: Podman Container Isolation (Windows WSL2)

For rootless container isolation of generated client builds:

```powershell
# Enable WSL2
wsl --install && wsl --set-default-version 2

# Install Podman Desktop
winget install RedHat.Podman-Desktop

# Initialize Podman machine
podman machine init --cpus 2 --memory 4096 --disk-size 20
podman machine start
podman --version  # verify
```

Once `podman` is in `PATH`, the `ContainerManager` in `services/sandbox_manager.py` auto-detects it and enforces:
- CPU cap: 1.5 cores | Memory: 1.5 GB | PIDs: 100
- `tmpfs` scratch `/tmp:rw,noexec,nosuid,size=256m`
- Zero volume mounts to agency `.env` or databases

**Fallback:** If Podman is offline, Hermes uses its deterministic host sandbox (`SecretSanitizer` + `SandboxProcessManager`).

---

## 5. Production Smoke Test Playbook

After deployment, run these checks in order:

```powershell
# 1. Health probes
curl -i http://localhost:8000/api/health/live
curl -i http://localhost:8000/api/health/ready

# 2. Local LLM
curl -i http://127.0.0.1:11434/api/tags

# 3. Telegram Bot — message @Preetikaa_bot → /status → confirm response

# 4. Web dashboard → http://localhost:8000 → Brain Hub loads
#    → Trigger test build → check projects/ directory for generated deliverable
#    → All 13 enterprise verification gates should pass
```
