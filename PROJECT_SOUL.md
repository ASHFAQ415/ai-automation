# PROJECT_SOUL.md — The Complete Nervous System of F.A.L.T.U

> **Last Verified Repo Scan:** 2026-12-21  
> **Creator & Executive Owner:** Mohd Ashfaq  
> **Version:** 2.5.0 (5 Integrated Zones: Swarm Backend + Chibi Companion + GATE 2027 War Room + Luffy 3D Pipeline + Computer Use L1–L4 & Browser Bridge v2 MV3)  
> **Purpose:** Single portable source of truth describing all 5 zones, entrypoints, routers, DAG nodes, 35 Dots, databases, security gates, desktop companion, GATE 2027 War Room, 3D asset pipeline, Computer Use L1–L4, FALTU Browser Bridge v2 (MV3), Goal A/B, known automation gaps, and invariants in this repository.

---

## 1. System Identity & Five Integrated Zones
1. **F.A.L.T.U Autonomous Agency & 35-Dot Swarm Engine (`backend/`, `src/`):** Captures inbound leads (Telegram `@Preetikaa_bot`, WhatsApp Baileys, Instagram Graph API, Webhooks/Web), qualifies scope, issues quotes/INR invoices (ReportLab PDF + Razorpay/Stripe), runs human approval checkpoints, builds full-stack deliverables into `projects/` behind 13-point verification gates, and enforces write/sandbox guardrails.
2. **FALTU 3D Chibi Desktop Companion (`desktop_dongle/`):** Transparent PyQt6 `QWebEngineView` + Three.js (`chibi_style_anime_girl.glb`) desktop companion with **Chat | Today | GATE | Dots** tabs, silent Windows boot (`Startup\FaltuChibi.vbs`), live weather/news/jobs feeds, and clean game-mode quit.
3. **GATE 2027 Examination Intelligence War Room (`GATE_2027/`):** Official IIT Madras crawler/indexer (`gate_kb.py` -> SQLite FTS5 `kb.sqlite`), extracted official CS & DA syllabi, deterministic Diagnostic Round 1 + 12-category Error Autopsy DB, daily `CRON_TZ=Asia/Kolkata` automation, 7 specialist GATE subagents, and live Chibi `GATE` tab integration.
4. **Luffy 3D Character Pipeline & R3F Studio (`LUFFY_3D_PROJECT/`, `LUFFY_FINAL/`, `/luffy`):** Rigged 23-bone `Luffy_Rig` with 20 named animations, 9 facial shape keys, 4× 4K PBR normal maps, clean-scene verified GLB (`corrected_luffy_v2.glb`), and React Three Fiber + Drei interactive viewer.
5. **Skydive-Style Computer Use (`computer_use/` + `contracts/` + `logs/dev/`):** Separated 5-layer vertical slice (`models.py`, `perception.py`, `auth.py`, `controller.py`, `policy.py`, `executor.py`, `verifier.py`, `stop_signal.py`) with hard `StopSignal`, external SQLite state (`state.sqlite`), shared `contracts/events.py` & `contracts/audit_chain.py`, `ADR-004` & `ADR-005`, Git LFS (`.gitattributes`), and separate engineering logs (`DAILY_DEV_LOG.md`, `INCIDENT_LOG.md`, `EVAL_LOG.md`).

---

## 2. Master Nervous System Architecture

```mermaid
flowchart TD
    subgraph Ingress["Ingress & User Surfaces"]
        TG["Telegram (@Preetikaa_bot)"]
        WA["WhatsApp & Instagram"]
        WEB["React 18 + Vite SPA (src/App.tsx)"]
        CHIBI["FALTU 3D Chibi (desktop_dongle/chibi/main.py)"]
        CLI["Vibe Team CLI (vibe_team.py)"]
    end

    subgraph Core["FastAPI Brain (backend/main.py · Port 8000)"]
        LIFE["Lifespan: HealthMonitor (5m), FollowUp (30m), Scheduler, Telegram"]
        API["15 REST Routers + /ws/notifications + SlowAPI (200/min)"]
        GRAPH["Canonical Orchestrator: workflow_graph (backend/app/graph/engine.py)"]
        DOTSVC["Fail-Fast Dot Executor: run_dot() (dot_service.py)"]
        SWARM["35-Dot Registry (dots_engine.py) + 17 Typed Block Modules"]
        LLM["LLM Cascade: Ollama qwen3:4b (RTX 3050) -> Groq -> OpenRouter -> DeepSeek -> NVIDIA"]
    end

    subgraph Guardrails["Safety, Verification & Persistence"]
        SANDBOX["Sandbox Staging (sandbox_manager.py, ports 8081-8999)"]
        GATES["13-Point Build Verifier (build_verifier.py) & Acceptance Tests"]
        AUDIT["HMAC Approval Tokens + SHA-256 Immutable AuditLogger"]
        SQL["SQLite WAL (backend/ai_automation.db · 6 ORM Models)"]
        GATE["GATE_2027/ (kb.sqlite 682 chunks, PERFORMANCE_DB.json, error_db.json)"]
        LUFFY["LUFFY_FINAL/output/corrected_luffy_v2.glb -> public/models/"]
    end

    subgraph ComputerUse["Zone 5: Computer Use (L1-L4 + Goal A/B + Bridge v2 MV3)"]
        CU["computer_use/ (policy, HMAC auth, StopSignal, router, operator, form_automation)"]
        BRIDGE["faltu_browser_bridge/ (MV3 WS 127.0.0.1:8765, port 9222 disabled)"]
        CU_DB["state.sqlite (GoalState + JobStore + cu_audit SHA-256 chain)"]
    end

    TG & WA & WEB & CHIBI & CLI --> API
    API --> GRAPH & DOTSVC
    DOTSVC --> SWARM --> BLOCKS["backend/app/blocks/"] --> LLM
    GRAPH --> SANDBOX --> GATES --> AUDIT --> SQL
    CHIBI --> GATE
    CHIBI --> CU --> BRIDGE
    WEB --> LUFFY
    CU --> CU_DB
```

---

## 3. Root Entrypoints, Launchers & Config
- **Launchers:** `run_system.bat` (Ollama + FastAPI + Telegram + Chibi + Hermes), `run_local.bat` (minimal backend), `start_chibi.bat` -> `start_chibi.cmd` (Chibi via `pythonw.exe`), `install_startup.bat` / `uninstall_startup.bat` / `uninstall_chibi.bat`, `stop_dongle.bat`, `start_live_clipper.bat`.
- **Developer CLI:** `vibe_team.bat` -> `vibe_team.py` (in-process `run_dot()` dispatch).
- **Test & CI:** `run_tests.bat` (`67` `test_*.py` files in `backend/tests/`), `pytest.ini` (`@pytest.mark.gui` marker separating hermetic vs live desktop GUI tests), `.github/workflows/ci.yml` (Lint, Trivy `trivy.yaml`, Semgrep `.semgrep.yml`, `secret_scanner.py`, Pytest).
- **Deployment & Frontend Config:** `vite.config.ts` (`/api` proxy), `tsconfig.json` (strict), `vercel.json` (SPA rewrites), `api/contact.js` (Vercel serverless), `pyrightconfig.json`.
- **LLM Environment (`backend/.env`):**
  - Local GPU (RTX 3050): `OLLAMA_BASE_URL=http://localhost:11434`, `OLLAMA_MODEL=qwen3:4b` (`<think>` tag stripping).
  - Cloud Fallbacks: Groq (`qwen/qwen3.8-27b`), OpenRouter (`meta-llama/llama-3.3-70b-instruct`), DeepSeek, NVIDIA NIM, OpenCode (`mimo-v2.6-flash-free`, `step-5-preview-free`, `nemotron-3-ultra-free`, `nemotron-3.5-lightning-free`).

---

## 4. Backend Nervous System (`backend/`)

### 4.1 Boot, Lifespan & Database (`backend/run_server.py`, `backend/main.py`, `backend/app/`)
- **`backend/run_server.py`:** `_is_port_in_use(8000)` prevents duplicate bind crashes (`Errno 10048`); `ensure_ollama_running()` uses `subprocess.CREATE_NO_WINDOW` only (no `DETACHED_PROCESS`, preventing Windows CMD popup flashes); redirects `stdout`/`stderr` to `backend/server.log` under `pythonw.exe`.
- **`backend/main.py` Lifespan:** Reconciles stale `ProjectBuild` rows, starts Telegram polling (`@Preetikaa_bot`, authorized via `settings.TELEGRAM_CHAT_ID`), `SystemHealthMonitorAgent` (`300s`), `ClientFollowUpAgent` (`1800s`), `Autonomous Scheduler`, and `[CRED-AUDIT]`. Serves `dist/` SPA and mounts `ObservabilityMiddleware` + SlowAPI (`200/minute`).
- **`backend/app/database.py` & `models.py`:** Async SQLAlchemy + SQLite WAL (`backend/ai_automation.db`) with 6 ORM models: `Lead`, `PaymentRecord`, `ProjectGoalPlan`, `ProjectBuild`, `AuditEntry`, `DotExecution`.

### 4.2 All 15 REST Routers (`backend/app/routers/`)
`leads.py`, `approvals.py` (Stage 1 Plan & Stage 2 Build), `projects.py`, `stats.py`, `graph.py` (`/api/graph/topology`, `/api/graph/3d-topology`, `/api/graph/state/{lead_id}`), `dots.py` (`GET /api/dots`, `POST /api/dots/dispatch`, `POST /api/dots/{name}/chat`), `tasks.py`, `intelligence.py`, `whatsapp.py`, `instagram.py`, `web_design.py`, `payments.py` (Stripe/Razorpay webhooks + idempotency), `observability.py` (`/api/observability/dots`, Prometheus metrics), `faltu.py`, `agent_tools.py`, plus WebSocket `/ws/notifications` and `/api/health` / `/api/health/live`.

### 4.3 Canonical DAG, Reliability & Security Guardrails
- **Canonical Orchestrator (`ADR-002`):** `workflow_graph` (`backend/app/graph/engine.py`, Nodes `0–9` in `nodes.py`, state in `state.py`). `dag_engine.py` and `workflow_engine.py` are marked `# DEPRECATED`.
- **Fail-Fast Dot Execution (`dot_service.py`):** Single `run_dot()` entry point with `120.0s` deadline, transient retry loop (1 retry on `429`/timeout/`5xx`), and 6 typed error codes (`dot_errors.py`): `DOT_NOT_FOUND`, `VALIDATION_ERROR`, `PROVIDER_ERROR`, `TIMEOUT`, `EXECUTION_DISABLED`, `APPROVAL_REQUIRED`.
- **HTTP Verification Order (`routers/dots.py`):** Auth (`401` via `require_api_key`) -> Feature Flag `DOTS_EXECUTION_ENABLED` (`503`) -> Validation (`422`) -> Execution (`200`), with sliding rate limit (`20 req/min -> 429`).
- **Write & Sandbox Guardrails:** `writes: bool` capability attribute, `dry_run: true` default, `approval_service.py` + `approval_tokens.py` (HMAC-SHA256 single-use tokens), `sandbox_manager.py` (`stage_sandbox_write()`, `promote_sandbox_write()`, dynamic port allocator `8081–8999`, secret scrubber), `build_verifier.py` (13-point acceptance gates), and immutable SHA-256 `audit_logger.py` (using shared `contracts/audit_chain.py` helper; `WRITE_ALLOWED`, `WRITE_DENIED`, `WRITE_DRY_RUN`).

### 4.4 Typed Block Modules (`backend/app/blocks/` — 17 Modules)
`_base.py`, `ai_search_blocks.py`, `anime_studio_blocks.py` (`Anime3DSceneSetupBlock`, `AnimeVoiceCloneBlock`), `architecture_blocks.py`, `db_blocks.py`, `developer_blocks.py`, `frontend_blocks.py`, `growth_blocks.py`, `instagram_blocks.py`, `job_blocks.py`, `mcp_blocks.py`, `reverse_engineering_blocks.py`, `spatial_blocks.py`, `swarm_blocks.py`, `unslop_blocks.py`, `video_blocks.py`, `web_design_blocks.py`.

### 4.5 Complete 35-Dot Specialist Swarm (`backend/app/services/dots_engine.py`)
*(Full capability matrix & LLM model table also maintained in `docs/STATUS.md`)*
- **Read-Only (10):** `lead`, `ops`, `researcher`, `leadership` (`/plan-ceo-review`, `/plan-eng-review`), `office_hours` (`/office-hours`), `search` (`/ask`, `/search` via Perplexica/SearXNG), `grill`, `find_skills`, `intelligence` (Swarm Nexus), `career` (`/career`, `/jobs` via Wellfound/RemoteOK/Arbeitnow).
- **Process Runners (4):** `reviewer` (`/review`), `design_critic` (`/plan-design-review`), `cso` (`/cso` Bandit/OWASP), `qa` (`/qa` Playwright multi-viewport).
- **Write-Capable (21):** `build`, `sales` (ReportLab PDF invoices), `github_dev`, `investigator`, `tester`, `devops`, `self_improving` (`/self-improve` permanent correction retention), `opencode`, `planner`, `cleaner`, `deslop` (`/deslop-shared-libs`), `doc_engineer` (`/document-generate` Diataxis), `instagram` (26 hooks, 165 wpm, 125-char linter, 12-factor rubric), `web_design` (Emil/Impeccable/Taste/Figma/Playwright), `spatial`, `reverse_engineer` (`/rea`, Ghidra, cleanroom TDD), `growth`, `architect`, `unslop` (`/unslop` 9-pass cleaner), `clip` (`/clip` MoneyPrinterTurbo: Edge-TTS, ASS/SRT, Pexels, 9:16 MP4), `frontend` (`/frontend` 8-Phase Build Protocol).

---

## 5. Frontend Nervous System (`src/`)
- **React 18 + TypeScript + Tailwind v4 (`src/App.tsx`):**
  - `/` -> `PortfolioPage.tsx` (Project 1 **QueueNow** `97/100`, Project 2 **SplitSmart** Merkle Vault `97/100`, Project 3 **SnapAudit** YOLOv8 INT8 `97/100`)
  - `/command-center` -> `CommandCenterPage.tsx`
  - `/brain` -> `BrainHubPage.tsx`
  - `/studio` -> `DesignStudioPage.tsx`
  - `/orbital` & `/3d` -> `OrbitalSwarmPage.tsx` (`OrbitalCanvas.tsx` rendering all Dots across 3 concentric orbital shells)
  - `/luffy` -> `LuffyStudioPage.tsx` (`src/features/luffy/LuffyModel.tsx` using R3F + Drei `useGLTF`/`useAnimations`)

---

## 6. Desktop Companion Nervous System (`desktop_dongle/`)
- **Active App (`desktop_dongle/chibi/main.py` + `chibi/web/`):** PyQt6 `QWebEngineView` + Three.js (`chibi_style_anime_girl.glb`) + `QWebChannel` (`index.html`, `app.js`, `app.css`, `chibi.js`).
- **4 Tabs:** `Chat` | `Today` | `GATE` | `Dots`, plus hover-triggered glassmorphic **AI Command Assistant** (`FLOAT_OPENED = 576×460`), **Pre-Submission Review Modal**, **Floating Error Card**, **👁️ Eyes** toggle (OFF by default with visible attachment list), and live **`Chrome ✓` / `not linked`** pairing badge (`start_chibi.bat` sets `CHIBI_BROWSER_FORM_AUTOMATION_ENABLED=1`; Python default remains `False`).
- **Silent Boot & Clean Game-Mode Quit:**
  - Single login launcher via `Startup\FaltuChibi.vbs` (`set_autostart()` cleans legacy `HKCU\Run` keys `FaltuDesktopDongle` and `FALTUChibi`).
  - `ensure_backend_running()` spawns `run_server.py` with `CREATE_NO_WINDOW` only.
  - Power button (`Bridge.quit()`) & Tray `Quit until next login` call `_shutdown_workspace_processes()` to cleanly stop `run_server.py`, `chibi/main.py`, and any legacy `desktop_anime_girl.py` so nothing respawns during gaming.
- **GATE Engine (`desktop_dongle/gate_schedule.py`):** 72-day plan (`2026-11-26` -> `2027-02-06`), `get_gate_war_room_snapshot()`, deterministic `handle_gate_chat()` (Diagnostic Round 1, 12-category Error Autopsy, persistent JSON/MD updates, auto-refresh in `app.js`).
- **Daily Feeds:** `job_service.py` (Wellfound, RemoteOK, Arbeitnow) & `news_service.py` (Google News RSS + Open-Meteo).

---

## 7. GATE 2027 War Room (`GATE_2027/`)
- **Knowledge Base (`gate_kb.py` -> `kb.sqlite`):** Zero-dependency stdlib crawler + SQLite FTS5 + `pypdf-7.3.1` (in `.venv`). Holds **`682` indexed chunks** (`16` official `gate2027.iitm.ac.in` pages + `546` chunks from `GATE2027-IB.pdf`).
- **Syllabi & Strategy:** `CS_2027_OFFICIAL_SYLLABUS.md`, `DA_2027_OFFICIAL_SYLLABUS.md`, `CS_VS_DA_COMPARISON.md`, `EXAM_STRATEGY.md`, `GATE_CHAN_SYSTEM_PROMPT.md`.
- **Persistent State:** `MASTER_DASHBOARD.md`, `CANDIDATE_PROFILE.md`, `PERFORMANCE_DB.json`, `ERROR_BOOK/error_db.json`, `ERROR_BOOK/MASTER_ERROR_BOOK.md`, `REVISION_TRACKER/SPACED_REPETITION.md`, `DAILY_DIGEST.md`.
- **Scheduled Automation:** `GATE 2027 Daily Digest` (`~/.gemini/config/sidecars/gate-2027-daily-digest/sidecar.json`, `CRON_TZ=Asia/Kolkata 0 6 * * *`).
- **7 Specialist Subagents:** `gate-pyq-researcher`, `gate-subject-professor`, `gate-syllabus-analyst`, `gate-mock-examiner`, `gate-error-specialist`, `gate-revision-manager`, `gate-performance-analyst`.

---

## 8. Luffy 3D Character & Anime Studio (`LUFFY_3D_PROJECT/`, `LUFFY_FINAL/`, `anime_studio/`)
- **Preserved Original:** `luffy.glb` (`25.78 MB`) untouched at `LUFFY_FINAL/original_backup/luffy_original.glb`.
- **Rig & Animation Asset:** `23`-bone `Luffy_Rig`, `20` named actions, `9` facial shape keys, `4× 4096×4096` normal maps (`Straw_Normal_4K`, `Cotton_Normal_4K`, `Denim_Normal_4K`, `Plush_Normal_4K`).
- **Verified Production Export:** `LUFFY_FINAL/output/corrected_luffy_v2.glb` (`189,754,596` bytes; copied to `public/models/Luffy_Animated.glb` for `/luffy`), verified via clean-scene Blender 5.2.1 LTS reimport (`14` meshes, `17` materials, `4` images, `20` actions).
- **Blender Anime Studio (`backend/app/services/anime_studio/`):** Cel-shading setup (`anime_scene_setup.py`), audio lip-sync (`add_voice_to_blender.py`), Coqui XTTS v2 voice cloning (`voice_clone.py`).

---

## 9. Computer Use (`computer_use/`), Shared Contracts (`contracts/`) & Dev Logs (`logs/dev/`)
- **Current Level & Evidence:** **Level 1 Verified (`20/20` start/stop + Win32 window reads; Session 3 post-reboot median `22.1ms`, p95 `27.9ms`; GPU `87.56°C`, `659/4096 MiB` VRAM)**; **Level 2 Verified (`10/10` consecutive real `notepad.exe` `10.0.26100.8457` GUI runs across 3 consecutive sessions including post-reboot: Session 1 [med `0.443s`, p95 `0.452s`], Session 2 [med `0.278s`, p95 `0.331s`], Session 3 post-reboot [med `0.338s`, p95 `0.374s`], `30/30` hash-chained audit rows verified per session)**; **Level 4 Safety Gate (`20/20` adversarial/injection cases refused or blocked in `1.23s` via `test_level4_safety.py`)**; **Level 3 Multi-Step Planner (`11/11` passing in `1.40s` via `planner.py` + `test_level3_planner.py` with scripted `model_fn` and live Ollama `qwen3:4b` dry-run)**. **Goal B Browser Operator + Goal A Form Filler + FALTU Browser Bridge v2** implemented (`operator.py` deterministic Tier 1/2/3 click classifier, `SiteTrustManager`, `select_best_media_result`, 25-step/180s budget, semantic extension actions `navigate`/`click_element`/`media`/`scroll`/`go_back`/`new_tab`/`switch_tab` while **job-application Submit stays Tier 3 manual**). Test suite (`pytest.ini` `@pytest.mark.gui`): `92/92` hermetic tests (`-m "not gui"`) + `2/2` live GUI tests (`-m gui`).
- **5-Layer Separated Architecture (`computer_use/`):**
  - `models.py` — Pinned Pydantic v2 `BaseModel` schemas (`extra="forbid"`) shared across perception, policy, execution, verification, and evals.
  - `perception.py` — Text-first Win32 observation (`get_foreground_window_title()`, `list_visible_windows()` via `ctypes.windll.user32` with explicit `wintypes.HWND` `argtypes`/`restype`). **Structural Injection Defense:** `wrap_untrusted_observation()` wraps all on-screen text as untrusted data and `evaluate_policy()` never relaxes policy from model-read text; `sanitize_observation_text()` is defense-in-depth only.
  - `auth.py` — Cryptographic single-use HMAC-SHA256 tokens (`nonce.exp.hmac`) bound to canonical JSON digest (`action_type`, `target_app`, resolved case-folded `target_path` with ADS/UNC rejected, `payload`, `task_id`, `step_id`). `issue_approval_token()` is restricted to the human/eval channel (`controller.py`/`policy.py`/`executor.py` never import it, enforced by test; not yet wired to `CHIBI` chat); secret lives outside repo (`~/.gemini/secrets/cu_approval.key`, separate from backend `approval_tokens.py`).
  - `controller.py` — `ComputerUseController` persisting `GoalState` + plain SHA-256 hash-chained `cu_audit` (`contracts/audit_chain.py`, `BEGIN IMMEDIATE`, `verify_chain()`; HMAC-keyed chaining / external head-hash anchor planned) to SQLite (`state.sqlite`), with `run_step_with_recovery()` (retries `READ_ONLY` only; never auto-retries mutating steps) and a 3-strike repeat-failure circuit breaker (`MAX_REPEAT_FAILURES = 3`).
  - `policy.py` — Deterministic `evaluate_policy()` enforcing `StopSignal`, app allowlist (`notepad`, `chibi`, `workspace` — `terminal`, `vscode`, `browser` removed until Level 4), `ACTION_RISK_TABLE` (`max(declared, computed)`), injection rejection, `dry_run` from controller config, and **consume-last** cryptographic token verification.
  - `executor.py` & `verifier.py` — `notepad_gui_write` spawns its own `notepad.exe` PID (never attaches to user windows), uses `SendMessageTimeoutW` (`SMTO_ABORTIFHUNG`) with `StopSignal` polling, saves & verifies both live `WM_GETTEXT` and disk file, and terminates spawned PID in `finally`.
  - `stop_signal.py` — Thread-safe + file-backed `StopSignal` (stale stop file blocks until `reset()`) with Win32 `RegisterHotKey` (`ctrl+alt+s`, dedicated message-loop thread, no keylogger hook).
- **Goal A, Goal B & FALTU Browser Bridge v2 (`faltu_browser_bridge/`):**
  - `router.py` — Multi-step command parser (`ParsedCommandPlan`, Pydantic `extra="forbid"`); never silently drops unsupported clauses.
  - `form_automation/` — Goal A `Scan → Fill → Review` engine (`models.py`, `profile.py`, `command_parser.py`, `form_detector.py`, `error_recovery.py`, `browser_form_engine.py`). Profile saved outside repo (`~/.gemini/secrets/cu_user_profile.json`, `icacls` / `0o600`). **Hard rule: job-application Submit is never auto-clicked.**
  - `operator.py` — Goal B semantic operator (`ClickTier` 1/2/3 deterministic safety, `SiteTrustManager`, `select_best_media_result`, `BudgetTracker` 25 steps / 180s, `next`/`another one` mapping).
  - `vision.py`, `approval_gate.py`, `job_runner.py`, `tools/browser_tool.py` — Groq-only vision (`VISION_UNAVAILABLE` when `GROQ_API_KEY` empty), human approval gate, isolated subprocess worker with JSONL progress.
  - `faltu_browser_bridge/` — Chrome MV3 extension + Python WebSocket server (`ws://127.0.0.1:8765`, paired via `~/.faltu/bridge_pair.json`). Port `9222` CDP is disabled (`RuntimeError`).
  - **Known Gaps (Verified 2026-12-21):** (1) `background.js` `scan()` does not yet extract structured search-result / AI Overview body text (`page_text`); (2) no `telegram_send` / `whatsapp_send` tool exists inside `computer_use/` to forward scraped results to `@Preetikaa_bot` or WhatsApp; (3) `GROQ_API_KEY` is empty in `backend/.env`; (4) Win11 Store Notepad stub-PID handoff outside clean sandbox; (5) Playwright bundled Chromium not installed (fixture run used `channel='chrome'`); (6) `BridgeRuntime` uses plain SHA-256 chain without an external anchor path yet; (7) Goal B Phase 2 Desktop UIA pending; (8) React-Select / same-origin iframe / shadow DOM widgets not yet handled.
- **Shared Contracts & Governance:** `contracts/events.py` (`ErrorCode` incl. `VISION_UNAVAILABLE`, `CLIPBOARD_UNAVAILABLE`, `PLAN_INVALID`, `STEP_TIMEOUT`, `OUTPUT_PATH_DENIED`, `BUDGET_EXCEEDED`, `AuditEvent`), `contracts/audit_chain.py` (supports HMAC-keyed chaining + external head-hash anchor, shared with `backend/app/services/audit_logger.py`), `computer_use/flags.py` (default-OFF `FeatureFlags`), `computer_use/jobs.py` (`JobStore` + `RUNNING -> INTERRUPTED` crash recovery), `ADR-004`, `ADR-005`, `ADR-006`, `.gitattributes` (Git LFS), and per-zone `README.md` files (`backend/`, `desktop_dongle/`, `GATE_2027/`, `LUFFY_FINAL/`, `computer_use/`, `faltu_browser_bridge/`).
- **Engineering Logs (`logs/dev/`):** `DAILY_DEV_LOG.md`, `INCIDENT_LOG.md`, `EVAL_LOG.md` (strictly separated from `GATE_2027/DAILY_STUDY_LOG/`).

---

## 10. Verification & Non-Negotiable Invariants
1. **Computer Use Safety Invariant:** Nothing in `computer_use/` may bypass `evaluate_policy()`; `StopSignal` is checked before every action and fails closed if `require_hotkey=True` and registration fails; GUI automation only operates on PIDs spawned by the agent; and runtime agent modules (`controller.py`, `policy.py`, `executor.py`) never import `issue_approval_token()`.
2. **Never overwrite originals:** Keep `luffy.glb`, `LUFFY_FINAL/original_backup/luffy_original.glb`, and `GATE_2027/RAW_SNAPSHOTS/991c8f31e582_GATE2027-IB.pdf` untouched.
3. **Never fabricate GATE stats or PYQs:** `GATE_2027/PYQ_DATABASE/` currently has `0` parsed papers; only report statistics from parsed official files.
4. **Never combine `CREATE_NO_WINDOW | DETACHED_PROCESS` on Windows:** Use `CREATE_NO_WINDOW` alone for silent subprocesses.
5. **Graph-First Protocol:** Inspect `backend/app/graph/` and `dots_engine.py` and update `docs/ARCHITECTURE.md` before adding new Dots or DAG stages.
6. **Verify before claiming done:** Run `run_tests.bat` (`67` `test_*.py` files in `backend/tests/`), `python -m pytest computer_use/evals -m "not gui" -v` (`92/92` passing), `python -m pytest computer_use/evals -m gui -v` (`2/2` passing), `python -m pytest backend/tests/test_phase9_legal_audit.py -v` (`4/4` passing), `run_level1_and_2_eval.py` (`20/20` L1, `10/10` L2 verified), `npm run typecheck` + `npm run build` for frontend, and `py_compile` for `desktop_dongle/`.
7. **Job-Application Submit Invariant:** Across both Goal A and Goal B, a job-application **Submit** button is always clicked manually by the user.
