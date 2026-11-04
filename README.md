# ⚡ Autonomous AI Lead-to-Sales & Project Builder Engine

[![Python Version](https://img.shields.io/badge/python-3.11+-blue.svg)](https://python.org)
[![Tests](https://img.shields.io/badge/pytest-100%25%20passing-success.svg)](./run_tests.bat)
[![Local LLM](https://img.shields.io/badge/local%20gpu-NVIDIA%20RTX%203050-green.svg)](https://ollama.ai)
[![Dots](https://img.shields.io/badge/architecture-10%2B%20Autonomous%20Dots-purple.svg)](./backend/app/services/dots_engine.py)
[![Telegram](https://img.shields.io/badge/telegram-@Preetikaa__bot-blue.svg)](https://t.me/Preetikaa_bot)

An enterprise-grade autonomous platform designed by **Mohd Ashfaq**. It captures inbound leads, qualifies scope, builds full-stack production software with deterministic verification, and manages quoting and invoicing — all via autonomous multi-agent swarms and Telegram command ingress.

> 📚 Full documentation → **[docs/](./docs/README.md)**  
> 🗺️ System architecture → **[docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md)**

---

## 🌟 Key Highlights

- **🧠 Multi-Model LLM Gateway:** Local **Ollama (`qwen3:4b`)** with RTX 3050 → Groq Cloud → DeepSeek → NVIDIA NIM. Full `<think>` tag stripping, auto-fallback cascades.
- **🐝 10 Specialized Autonomous Dots:**
  - **`SelfImprovingDot`** — Closed-loop autonomous engineer: hypothesizes bugs, generates patches, verifies with test runs, writes permanent lessons learned.
  - **`GitDevDot`** — Autonomous GitHub developer: branches, commits, pull requests.
  - **`InvestigatorDot`** — Deep codebase exploration, AST analysis, bug root-cause isolation.
  - **`TestingDot`** — Autonomous QA agent: pytest suites, zero-mock behavior, coverage analysis.
  - **`DevOpsDot`** — CI/CD inspector, Dockerfile generation, Semgrep/Trivy SAST gates.
  - **`LeadDot`** — CRM qualification, requirement analysis, timeline estimation.
  - **`BuildDot`** — Code synthesis, sandbox isolation, 13-point static verification gates.
  - **`SalesDot`** — Structured quotes, INR invoices, commercial reconciliation.
  - **`OpsDot`** — System telemetry, GPU monitoring, daily executive briefings.
  - **`InstagramDot`** — Autonomous Instagram growth specialist (26 hook formulas, 165 wpm script timing, 125-char caption linter, 12-factor profile rubric).
  - **`WebDesignDot`** — High-craft UI/UX generator powered by Emil Kowalski motion, Impeccable design, Taste-Skill, Figma MCP, and Playwright testing.
- **🛡️ ReAct Safety:** Prompt-injection defenses (Observation token isolation), numeric fallback disabled on state-mutating operations.
- **📱 1-Tap Telegram Command Center:** `@Preetikaa_bot` — secure mobile approvals, notifications, and natural-language queries.
- **⚡ Reusable Skills Scheduler:** AutoPilot natural-language-to-block compiler saving parameterizable workflows into `AgentSkill` instances, orchestrated by idempotent cron scheduler.

---

## 🚀 Quick Start

### 1. Launch Everything
```cmd
run_system.bat
```
*Boots Ollama, starts FastAPI on `http://localhost:8000`, activates Telegram bot, opens Brain Hub.*

### 2. Run Test Suite
```cmd
run_tests.bat
```

### 3. Manual Backend Start
```powershell
backend\.venv\Scripts\python.exe backend\main.py
```

### 4. Environment Setup
```bash
cp backend/.env.example backend/.env
# Fill in: TELEGRAM_BOT_TOKEN, GROQ_API_KEY, RAZORPAY_KEY_ID, etc.
```

---

## 📂 Project Structure

```
ai automation/
├── README.md                  ← You are here
├── AGENTS.md                  ← Agent instruction manifest
├── run_system.bat             ← 🚀 1-click system launcher
├── run_tests.bat              ← 🧪 1-click test runner
├── run_local.bat              ← Minimal local backend
├── .env.example               ← Environment template
├── index.html                 ← Public web showcase
│
├── docs/                      ← 📚 All documentation
│   ├── README.md              ← Documentation index & project map
│   ├── ARCHITECTURE.md        ← DAG topology, state machine, verification gates
│   ├── STATUS.md              ← Implementation phases ledger (Phase 0–10)
│   ├── DEPLOYMENT.md          ← Setup, credentials, NSSM, VPS, Podman
│   ├── COMMERCIAL.md          ← TOS, SOW, billing, IP, licenses, SBOM
│   └── INTEGRATIONS.md        ← OSS tools, design skills, anti-bloat decisions
│
├── backend/                   ← ⚙️ Core FastAPI + Autonomous Engine
│   ├── main.py                ← App lifespan & Telegram ingress
│   ├── requirements.txt
│   ├── app/
│   │   ├── blocks/            ← Typed ReAct blocks (web design, DB, dev, Instagram, MCP)
│   │   ├── graph/             ← DAG engine, nodes, state machine
│   │   ├── routers/           ← REST API (13 routers)
│   │   ├── services/          ← All agent engines & providers
│   │   │   ├── web_design/    ← WebDesignDot + 3 design skills + Playwright
│   │   │   └── instagram/     ← InstagramDot engine
│   │   ├── config.py
│   │   ├── database.py        ← SQLite WAL + Async SQLAlchemy
│   │   ├── models.py
│   │   └── schemas.py
│   ├── scripts/               ← Demo runners, supervisors
│   └── tests/                 ← 33+ pytest test suites
│
├── frontend/                  ← Brain Hub Dashboard
│   ├── brain_hub.html         ← Live agent operator console
│   ├── command_center.html
│   ├── app.js
│   └── styles.css
│
├── api/                       ← Vercel serverless API
│   └── contact.js
│
├── hermes/                    ← External reference framework (read-only)
│
└── projects/                  ← Generated client deliverables (auto-created)
```

---

## 🤖 Multi-Model LLM Configuration

In `backend/.env`:
```ini
# Local GPU (Default — RTX 3050)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3:4b

# Cloud Fast Fallback
GROQ_API_KEY=gsk_...
GROQ_MODEL=qwen/qwen3.8-27b

# Extended Cloud Providers (Optional)
DEEPSEEK_API_KEY=sk-...
NVIDIA_API_KEY=nvapi-...
```

---

## 🧪 Test Health

All 100+ tests across 33 suites pass. Key suites:

| Suite | Tests | Coverage |
|---|---|---|
| `test_web_design_dot.py` | 13 | Emil motion, Impeccable, Taste, Figma, Playwright |
| `test_instagram_dot.py` | 15+ | Hook formulas, caption linter, profile rubric |
| `test_dag_execution.py` | 10+ | DAG state machine + parallel branches |
| `test_blocks_registry.py` | 5 | All typed blocks smoke test |
| `test_dots_engine.py` | 6 | Intent classifier + fast-path routing |
| `test_payments.py` | 12+ | Razorpay/Stripe webhooks, idempotency |
| `test_phase1_verification.py` | 7 | 13-point build verification gates |

---

## 👨‍💻 Executive Maintainer

**Mohd Ashfaq** — [GitHub @ASHFAQ415](https://github.com/ASHFAQ415)  
Telegram: [@Preetikaa_bot](https://t.me/Preetikaa_bot) | Hyderabad, India
