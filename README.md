# ⚡ Autonomous AI Lead-to-Sales & Project Builder Engine

[![Python Version](https://img.shields.io/badge/python-3.11+-blue.svg)](https://python.org)
[![Tests](https://img.shields.io/badge/pytest-100%25%20passing-success.svg)](./run_tests.bat)
[![Local LLM](https://img.shields.io/badge/local%20gpu-NVIDIA%20RTX%203050-green.svg)](https://ollama.ai)
[![Dots](https://img.shields.io/badge/architecture-35%20Autonomous%20Dots-purple.svg)](./backend/app/services/dots_engine.py)
[![Computer Use](https://img.shields.io/badge/computer__use-L1--L4%20%2B%20Goal%20A%2FB-cyan.svg)](./computer_use/)
[![Browser Bridge](https://img.shields.io/badge/chrome-MV3%20Bridge%20v2-orange.svg)](./faltu_browser_bridge/README.md)
[![Telegram](https://img.shields.io/badge/telegram-@Preetikaa__bot-blue.svg)](https://t.me/Preetikaa_bot)

An enterprise-grade autonomous platform designed by **Mohd Ashfaq**. It spans **5 integrated zones**: the Lead-to-Cash autonomous backend (35 Dots), the React/Three.js SPA, the **FALTU Chibi Desktop Companion** (with **Computer Use L1–L4**, **FALTU Browser Bridge v2 MV3**, **Goal A Form Automation**, and **Goal B Browser Operator**), the **GATE 2027 War Room**, and the **Luffy 3D Character Pipeline**.

> 📚 Full documentation → **[docs/](./docs/README.md)**  
> 🗺️ System architecture → **[docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md)**  
> 🧬 Portable Soul / Nervous System → **[PROJECT_SOUL.md](./PROJECT_SOUL.md)**  
> 🔍 Latest Scan Report → **[PROJECT_SCAN_REPORT.md](./PROJECT_SCAN_REPORT.md)**

---

## 🌟 Key Highlights

- **🧠 Multi-Model LLM Gateway:** Local **Ollama (`qwen3:4b`)** with RTX 3050 → Groq Cloud → DeepSeek → NVIDIA NIM. Full `<think>` tag stripping, auto-fallback cascades.
- **🐝 35 Specialized Autonomous Dots** (registry in `backend/app/services/dots_engine.py`):
  - Engineering & Ops: `SelfImprovingDot`, `GitDevDot`, `InvestigatorDot`, `TestingDot`, `DevOpsDot`, `OpenCodeDot`, `PlannerDot`, `ReviewerDot`, `CleanerDot`, `DeslopDot`, `CSODot`, `QALeadDot`, `DocEngineerDot`, `ArchitectDot`, `ReverseEngDot`.
  - Agency & Growth: `LeadDot`, `BuildDot`, `SalesDot`, `OpsDot`, `InstagramDot`, `GrowthDot`, `SearchDot`, `CareerDot`, `ResearcherDot`.
  - Design, 3D & Media: `FrontendDot`, `WebDesignDot`, `DesignCriticDot`, `UnslopDot`, `SpatialDot`, `ClipDot`.
  - Strategy & Nexus: `IntelligenceDot`, `LeadershipDot`, `OfficeHoursDot`, `GrillDot`, `FindSkillsDot`.
- **🖥️ FALTU Chibi Desktop Companion (`desktop_dongle/chibi/`):** Always-on-top PyQt6 + QWebChannel widget with **Chat / Today / GATE / Dots** tabs, hover-triggered glassmorphic **AI Command Assistant**, Pre-Submission Review Modal, Floating Error Card, **👁️ Eyes** toggle (OFF by default), and live **`Chrome ✓`** pairing badge.
- **🤖 Hardened Computer Use (`computer_use/`, Levels 1–4):** HMAC-SHA256 single-use action-bound approval tokens, `StopSignal` (`ctrl+alt+s`, fails closed if hotkey registration fails), PID-only window ownership, shared hash-chained audit ledger (`contracts/audit_chain.py`), default-OFF feature flags (`flags.py`), privacy-aware perception, Groq Cloud Vision (explicitly opt-in), and a Level 3 planner with local Ollama `qwen3:4b` cascade.
- **🌐 FALTU Browser Bridge v2 (`faltu_browser_bridge/`):** Chrome Manifest V3 extension communicating over localhost WebSocket `ws://127.0.0.1:8765` (paired via `~/.faltu/bridge_pair.json`). Port `9222` CDP is intentionally disabled.
- **📝 Goal A — Autonomous Form Automation (`computer_use/form_automation/`):** Dynamic `Scan → Fill → Review` on the active authorized tab. **Hard invariant: job-application Submit is never auto-clicked.** Profile stored outside the repo (`~/.gemini/secrets/cu_user_profile.json`) with restricted permissions (`icacls` / `0o600`).
- **🎬 Goal B — Semantic Browser Operator (`computer_use/operator.py`):** Multi-step validated JSON plans (Pydantic `extra="forbid"`), deterministic `ClickTier` 1/2/3 safety classifier, `SiteTrustManager`, media playback actions (`navigate`, `click_element`, `media`, `scroll`, `go_back`, `new_tab`, `switch_tab`), and `25 steps / 180s` budget guard.
- **🎓 GATE 2027 War Room (`GATE_2027/`):** Verified syllabus tracker, `gate_kb.py` crawler/indexer (`682` chunks), deterministic Diagnostic Round 1 grading, and live `GATE` tab inside Chibi.
- **🏴‍☠️ Luffy 3D Pipeline (`LUFFY_3D_PROJECT/`, `LUFFY_FINAL/`):** 23-bone `Luffy_Rig`, 20 animations, 9 facial shape keys, 4K PBR normal maps, and `/luffy` React Three Fiber studio.
- **🛡️ ReAct Safety:** Prompt-injection defenses (Observation token isolation), untrusted page text isolation, and numeric fallback disabled on state-mutating operations.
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

### 4. Launch Chibi Desktop Companion + Browser Bridge
```cmd
start_chibi.bat
```
Pair the Chrome MV3 extension once (load unpacked from `faltu_browser_bridge/extension/` in `chrome://extensions`, then run):
```powershell
backend\.venv\Scripts\python.exe faltu_browser_bridge\bridge\browser_bridge.py --pair chrome-extension://<YOUR_EXT_ID>
```
When connected, Chibi's AI Command Assistant displays a green **`Chrome ✓`** badge.

### 5. Environment Setup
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
├── PROJECT_SOUL.md            ← Portable nervous-system specification (no local paths)
├── PROJECT_SCAN_REPORT.md     ← Verified repository scan & gap report
├── pytest.ini                 ← Pytest configuration & markers (gui / not gui)
├── run_system.bat             ← 🚀 1-click system launcher
├── run_tests.bat              ← 🧪 1-click test runner
├── run_local.bat              ← Minimal local backend
├── start_chibi.bat            ← 🖥️ Launch Chibi companion (enables form automation flag)
├── vibe_team.bat / .py        ← Local CLI agent runner
├── .env.example               ← Environment template
├── index.html                 ← Vite SPA entry shell
├── vite.config.ts             ← Vite + React + Tailwind v4 + /api proxy
├── tsconfig.json              ← TypeScript strict configuration
├── vercel.json                ← Vercel SPA rewrite + /api/* headers
│
├── contracts/                 ← Shared cross-zone schemas & HMAC hash-chained audit helper
│   ├── events.py              ← AuditEvent & ErrorCode contracts
│   └── audit_chain.py         ← Shared SHA-256 / HMAC chaining + external head anchor
│
├── computer_use/              ← 🤖 Hardened Computer Use (Levels 1–4) + Goal A & B
│   ├── policy.py / auth.py    ← Deterministic policy gate & HMAC single-use tokens
│   ├── stop_signal.py         ← Win32 RegisterHotKey (ctrl+alt+s, fail-closed)
│   ├── flags.py / jobs.py     ← Default-OFF feature flags & JobStore recovery
│   ├── perception.py          ← Privacy-aware screen/clipboard/window helpers
│   ├── vision.py              ← Groq-only Cloud Vision (explicit opt-in)
│   ├── approval_gate.py       ← Human approval gate & job_runner.py worker
│   ├── router.py              ← Multi-step command parser (Pydantic extra="forbid")
│   ├── operator.py            ← Goal B semantic operator (ClickTier 1/2/3, SiteTrustManager)
│   ├── form_automation/       ← Goal A Form Filler (models, profile, parser, detector, engine)
│   ├── tools/                 ← Registered tools (browser_tool.py, etc.)
│   └── evals/                 ← 11 eval suites (92 hermetic + 2 GUI tests)
│
├── faltu_browser_bridge/      ← 🌐 Chrome MV3 Extension + Local WebSocket Bridge (127.0.0.1:8765)
│   ├── extension/             ← manifest.json, background.js (semantic actions, port 9222 disabled)
│   ├── bridge/                ← browser_bridge.py & adapter.py (execute_operator_plan)
│   └── README.md              ← Pairing & security guide
│
├── src/                       ← ⚛️ React 18 + TypeScript + Tailwind v4 Frontend
│   ├── App.tsx                ← Lazy-loaded React Router (/, /command-center, /brain, /studio, /orbital, /luffy)
│   ├── main.tsx
│   ├── pages/                 ← Portfolio, CommandCenter, BrainHub, DesignStudio, OrbitalSwarm, LuffyStudio
│   ├── features/
│   │   ├── orbital/           ← Three.js 3D Cybernetic Orbital Swarm (OrbitalCanvas.tsx)
│   │   ├── luffy/             ← React Three Fiber LuffyModel.tsx viewer
│   │   └── portfolio/         ← WorkflowDemo.tsx & HermesModal.tsx
│   ├── components/            ← ApiKeyModal.tsx, StateViews.tsx
│   ├── services/              ← apiClient.ts (sessionStorage X-Api-Key + fetch helpers)
│   ├── styles/                ← tokens.css (@theme), portfolio.css, orbitalSwarm.css
│   └── types/                 ← api.ts (strict TypeScript API contracts)
│
├── dist/                      ← Built production SPA (served by FastAPI & Vercel)
│
├── docs/                      ← 📚 All documentation
│   ├── README.md              ← Documentation index & project map
│   ├── ARCHITECTURE.md        ← 5-zone architecture, DAG topology, security invariants
│   ├── STATUS.md              ← Implementation phases ledger (Phases 0–10 + 9A–9E)
│   ├── DEPLOYMENT.md          ← Setup, credentials, NSSM, VPS, Podman
│   ├── COMMERCIAL.md          ← TOS, SOW, billing, IP, licenses, SBOM
│   ├── INTEGRATIONS.md        ← OSS tools, design skills, anti-bloat decisions
│   └── decisions/             ← ADRs (ADR-001 through ADR-006)
│
├── backend/                   ← ⚙️ Core FastAPI + Autonomous Engine
│   ├── main.py                ← App lifespan, Telegram ingress & dist/ SPA serving
│   ├── requirements.txt
│   ├── app/
│   │   ├── blocks/            ← 17 typed ReAct block modules
│   │   ├── graph/             ← DAG engine, nodes, state machine
│   │   ├── routers/           ← 15 REST API routers
│   │   ├── services/          ← 35-Dot engines & providers
│   │   ├── config.py
│   │   ├── database.py        ← SQLite WAL + Async SQLAlchemy
│   │   ├── models.py
│   │   └── schemas.py
│   ├── scripts/               ← Demo runners, supervisors
│   └── tests/                 ← 67 pytest test files (test_*.py)
│
├── desktop_dongle/            ← 🖥️ FALTU Chibi Desktop Companion (PyQt6 + QWebChannel, Chat/Today/GATE/Dots)
├── tests/fixtures/forms/      ← Local HTML fixtures (normal_application, success_page, youtube_search)
├── GATE_2027/                 ← 🎓 GATE 2027 War Room (syllabus, KB index, error DB, diagnostics)
├── LUFFY_3D_PROJECT/          ← 🏴‍☠️ Luffy rigged Blender assets & checkpoints
├── LUFFY_FINAL/               ← Repaired 4K PBR Blender master & GLB output
├── logs/dev/                  ← Runtime diagnostic logs (e.g., bridge_boot.log)
├── api/                       ← Vercel serverless API (contact.js)
├── hermes/                    ← External reference framework (read-only)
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

## 🧪 Test Health (Verified Latest Baselines)

| Suite | Result | Coverage |
|---|---|---|
| `computer_use/evals -m "not gui"` | **92 passed, 2 deselected** (4.92s) | L1–L4 safety, policy, HMAC tokens, flags, perception, vision, gate/runner, router, Goal A & Goal B |
| `computer_use/evals/test_goal_b_operator.py` | **14 passed** (0.35s) | Multi-step plans, `ClickTier` 1/2/3, site trust, injection resistance, media actions (`next`/`another one`) |
| `computer_use/evals -m gui` | **2 passed** (0.92s) | Live GUI verification markers |
| `backend/tests/test_phase9_legal_audit.py` | **4 passed** (1.26s) | Shared hash-chained audit ledger regression |
| Live Chrome (`channel='chrome'`, headless) | **Verified** | `Scan → Fill → Review` on `normal_application.html`; `SUBMISSION BLOCKED: True` |
| Backend `test_*.py` inventory | **67 test files** | Core dots, DAG, payments, security, design, Instagram, desktop dongle |

---

## ⚠️ Known Gaps / Not Yet Wired

Being explicit about what **works today** vs. what **is not wired yet**:

1. **Search-result text extraction (`page_text`):** `BrowserBridge` `scan()` returns `fields`, `interactives`, `media`, `errors`, and `captcha` — it does **not** yet extract structured search-result / AI Overview body text (e.g., walk-in drive listings & descriptions from Google Search).
2. **Chibi → Telegram / WhatsApp forwarding:** No `telegram_send` or `whatsapp_send` tool exists inside `computer_use/` or `faltu_browser_bridge/` yet, so Chibi can open a search URL in Chrome but cannot yet scrape the results and send them to `@Preetikaa_bot` or WhatsApp.
3. **Groq Cloud Vision:** `GROQ_API_KEY` in `backend/.env` is currently empty, so `computer_use/vision.py` returns `VISION_UNAVAILABLE` until a key is configured (no silent fallback).
4. **Win11 Store Notepad stub-PID handoff:** `notepad_gui_write` passes `10/10` × 3 sessions in a clean sandbox, but can fail when another user Notepad window is already open on the desktop.
5. **Playwright bundled Chromium:** Not installed (`playwright install` not run); live fixture tests used installed Chrome via `channel='chrome'`.
6. **External audit anchor in `BridgeRuntime`:** `contracts/audit_chain.py` supports HMAC + external head-hash anchor, while `BridgeRuntime` currently uses plain SHA-256 `HashChainedAudit` without an external anchor path configured.
7. **Goal B Phase 2 (Desktop UIA):** Arbitrary Windows app automation (UI Automation tree actions, volume/media keys) is not built yet.
8. **Advanced DOM widgets:** Custom React-Select dropdowns, same-origin iframes, and open shadow DOM are not yet supported in `background.js`.

---

## 🌐 Frontend (React + TypeScript + Tailwind + Vite)

### Run in Development
Start the FastAPI backend on port `8000`, then launch the Vite dev server (proxies `/api` and `/ws` to `http://localhost:8000`):
```bash
npm install
npm run dev
```

### Routes
- `/` — Public Portfolio & FALTU Lead Modal (`/api/contact`)
- `/command-center` — Operations & Deal Console
- `/brain` — FALTU Control Nexus (Command Terminal, Voice, Cluster Registry, Live WS)
- `/studio` — Simulator, Deal Pipeline, Deliverables & Design Studio
- `/orbital` & `/3d` — Three.js 3D Cybernetic Orbital Swarm Cockpit

### Build & Deploy
```bash
npm run typecheck
npm run build
```
- **Output directory:** `dist/`
- **Vercel:** Configured via `vercel.json` (`buildCommand: npm run build`, `outputDirectory: dist`, SPA rewrite excluding `/api/*`).
- **Environment Variables:** No `VITE_*` secrets are used or required. Operator API keys (`X-Api-Key`) are entered at runtime via the **API Key** modal and stored only in browser `sessionStorage`.

---

## 👨‍💻 Executive Maintainer

**Mohd Ashfaq** — [GitHub @ASHFAQ415](https://github.com/ASHFAQ415)  
Telegram: [@Preetikaa_bot](https://t.me/Preetikaa_bot) | Hyderabad, India
