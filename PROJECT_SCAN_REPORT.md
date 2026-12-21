# Project Scan Report — FALTU / AI Automation Platform

Date: 2026-12-21 (Updated)  
Owner: Mohd Ashfaq  
Repo: `ai automation`  
Scope: End-to-end repository review, workflow analysis, architecture review, and operational assessment across all 5 zones (35-Dot Backend Swarm, React/R3F SPA, Chibi Desktop Companion + Computer Use L1–L4 + Browser Bridge v2 MV3 + Goal A/B, GATE 2027 War Room, and Luffy 3D Pipeline)  

---

## 1) Executive Summary

This repository is a full-stack autonomous AI lead-generation and project-building platform. It combines:

- FastAPI backend orchestration
- SQLite persistence with WAL mode and async SQLAlchemy
- Multi-model AI routing (Ollama, Groq, OpenRouter, NVIDIA/OpenCode backends)
- Telegram, WhatsApp, Instagram, and web lead ingestion
- DAG-based lead workflow engine and human approval gates
- Autonomous project generation and verification logic
- Public frontend dashboards and 3D Cybernetic Orbital Swarm visualization (`orbital_3d_graph.html`)
- Specialist-dot agent swarm (34 dots across 3 concentric orbital shells) for research, design, QA, ops, growth, video clipping, self-learning, and development workflows
- Continuous Self-Learning & Improving Engine (`SelfImprovingDot`) that ingests user feedback and retains design lessons to eliminate slop and repetitive templates
- Professional Frontend Build Protocol & Scoring Engine (`FrontendDot`) enforcing 6 mandatory design dimensions and authentic domain physics

The platform reflects a high-ambition autonomous orchestration platform with real operational workflow design, state management, risk gates, and automation software patterns.

### Dot Execution Reliability Overhaul — Verified Implementation Status (2026-11-03)

Following the 8-phase execution plan in [docs/EXECUTION_PLAN.md](docs/EXECUTION_PLAN.md) (tracked continuously in [docs/STATUS.md](docs/STATUS.md)), the core specialist dot subsystem underwent an architectural reliability overhaul:

1. **Assumption Verification & Baseline (Phase 0):** Audited 21 caller locations; categorized all 31 dots into 4 capability classes in [`docs/decisions/dot-capabilities.md`](docs/decisions/dot-capabilities.md); recorded baseline test pass rate (189 of 195 passing, 96.9%); accepted [`ADR-001`](docs/decisions/ADR-001-cli-and-flags.md) establishing in-process CLI dispatch and `DOTS_EXECUTION_ENABLED` flag.
2. **Fail-Fast Service Layer (Phase 1):** Built unified execution entry point `run_dot()` in `backend/app/services/dot_service.py`; standardized 6 typed error codes in `backend/app/services/dot_errors.py`; permanently removed line 1206 silent CRM fallback; migrated all callers (`vibe_team.py`, `dots.py`, `self_improving_hub.py`). Verified in `test_dot_service.py` (8/8 passed).
3. **Canonical HTTP Contract & Gate A (Phase 2):** Mounted live `/api/dots` router in `backend/main.py`; enforced strict verification order: Auth (401) ➔ Flag (503) ➔ Validation (422) ➔ Execution (200); generated live OpenAPI 3.1.0 specification (`docs/openapi.json`, 111 KB). Verified in `test_dot_routes.py` (7/7 passed).
4. **Telemetry & Gate B (Phase 3):** Deployed `dot_executions` SQLite table with automatic schema migration; instrumented fail-safe tracking in `run_dot()` `finally` block; exposed windowed metrics (`GET /api/observability/dots?window=24h`). Verified in `test_dot_telemetry.py` (4/4 passed).
5. **One Orchestrator & Gate C (Phase 4):** Traced runtime lead path; accepted [`ADR-002`](docs/decisions/ADR-002-orchestrator-selection.md) selecting `workflow_graph` as single canonical orchestrator; marked `dag_engine.py` and `workflow_engine.py` as `# DEPRECATED` (removal pending); implemented State Machine (`running` ➔ `completed`/`failed`/`timed_out`), 120.0s deadline, and transient retry loop (1 retry for 429, timeout, 5xx; 0 for validation). Verified in `test_dot_retry.py` (4/4 passed).
6. **Write Guardrails & Gate D (Phase 5):** Added `writes: bool` registry attribute to 18 mutating dots; enforced `dry_run: true` default (leaving target directories byte-identical); created `approval_service.py` validating approval records before mutating writes; staged approved writes via `sandbox_manager.py`; recorded immutable SHA-256 audit events (`WRITE_ALLOWED`, `WRITE_DENIED`, `WRITE_DRY_RUN`); added sliding window rate limiter (20 req/min ➔ HTTP 429). Verified in `test_dot_guardrails.py` (6/6 passed).
7. **Tests, CI & Gate E (Phase 6):** Built 44 passing tests across 7 dedicated suites; added AST regression scanner test preventing silent fallback reintroduction; verified `secret_scanner.py` passed across 384 files with 0 leaks; updated `.github/workflows/ci.yml`. Verified deliberate test failure stops CI build with non-zero exit code.
8. **Repo Hygiene (Phase 7):** Untracked SQLite DB files and HTML test reports from git index via `.gitignore` and `git rm --cached`; confirmed SQLite files were never committed to git history; regenerated live `docs/openapi.json` (111 KB); synchronized all status trackers and architecture graphs.

---

## 2) Repository Structure Summary

### Top-level files

- `AGENTS.md` — Autonomous agent operating protocol and reviewer manifest
- `GLOSSARY.md` — Domain vocabulary and architectural terminology
- `README.md` — Platform overview and quick start guide
- `index.html` — Public showcase portal
- `package.json` — Frontend package metadata
- `pyrightconfig.json` — Static type-check configuration
- `run_local.bat` — Minimal local backend launcher
- `run_system.bat` — 1-click platform bootstrapper (Ollama + FastAPI + Telegram + Web)
- `run_tests.bat` — Test runner script
- `vibe_team.bat` / `vibe_team.py` — Local developer CLI agent runner
- `skills-lock.json` — Locked agent-skills metadata
- `trivy.yaml` — Container and filesystem vulnerability scanner configuration
- `vercel.json` — Deployment target configuration
- `pytest.ini` — Pytest configuration and `gui` / `not gui` test markers
- `PROJECT_SOUL.md` — Portable nervous-system specification (no local paths)
- `start_chibi.bat` — Launches Chibi companion with `CHIBI_BROWSER_FORM_AUTOMATION_ENABLED=1`
- `lead_evaluation.json` — Lead qualification test data
- `.gitignore` — Ignore rules including `.env*`, `*.db*`, `backend/reports/*.html`, and test profiles
- `.github/workflows/ci.yml` — GitHub Actions CI pipeline (Lint, Trivy, Secret Scanner, Pytest)

### Key folders

- `computer_use/` — **Hardened Computer Use (Levels 1–4)**: policy gate, HMAC tokens, `StopSignal`, default-OFF flags, `JobStore`, perception, Groq-only vision, Goal A `form_automation/`, Goal B `operator.py`, and `evals/` (11 test files: `92` hermetic + `2` GUI tests)
- `faltu_browser_bridge/` — **Chrome MV3 Extension + Local WebSocket Bridge** (`ws://127.0.0.1:8765`, port `9222` CDP disabled)
- `contracts/` — Cross-zone `events.py` & shared `audit_chain.py` (SHA-256 / HMAC chaining + external head anchor)
- `src/` — **React 18 + TypeScript + Tailwind v4 + R3F SPA** (`/`, `/command-center`, `/brain`, `/studio`, `/orbital`, `/luffy`)
- `GATE_2027/` — **GATE 2027 War Room** (official syllabus markdown, `gate_kb.py` crawler/indexer with `682` chunks, `PERFORMANCE_DB.json`, `error_db.json`)
- `LUFFY_3D_PROJECT/` & `LUFFY_FINAL/` — **Luffy 3D Character Pipeline** (23-bone rig, 20 animations, 9 shape keys, 4K PBR normal maps)
- `tests/fixtures/forms/` — Local HTML fixtures (`normal_application.html`, `success_page.html`, `youtube_search.html`)
- `logs/dev/` — Diagnostic runtime logs (e.g., `bridge_boot.log`)
- `desktop_dongle/` — **FALTU Desktop Anime Companion**: Native desktop resident assistant (`desktop_dongle/chibi/` PyQt6 + QWebChannel, Chat/Today/GATE/Dots tabs, AI Command Assistant, `Chrome ✓` badge)
- `start_dongle.bat` — One-click launcher for the Desktop Anime Companion
- `install_startup.bat` / `uninstall_startup.bat` — Windows Startup registry manager (`HKCU\Software\Microsoft\Windows\CurrentVersion\Run`)
- `backend/` — FastAPI core, routers, ORM models, graph engine, and dot swarm services
- `frontend/` — Vanilla JS dashboard, Brain Hub (`brain_hub.html`), Command Center, 3D graph
- `docs/` — Architecture specs, decisions (`docs/decisions/`), execution plans, and OpenAPI schema
- `api/` — Serverless contact endpoint
- `hermes/` — External reference agent tooling (read-only reference)
- `projects/` — Deliverables directory for generated client applications

---

## 3) Detailed File Inventory

### 3.1 Root-level inventory

- `AGENTS.md`
- `GLOSSARY.md`
- `README.md`
- `index.html`
- `lead_evaluation.json`
- `package.json`
- `pyrightconfig.json`
- `run_local.bat`
- `run_system.bat`
- `run_tests.bat`
- `skills-lock.json`
- `trivy.yaml`
- `vercel.json`
- `vibe_team.bat`
- `vibe_team.py`
- `.gitignore`
- `.github/workflows/ci.yml`

### 3.2 `backend/` inventory

#### Root backend files
- `backend/main.py` — FastAPI application lifespan, CORS, middleware, router mounts, Telegram bot
- `backend/run_server.py` — Uvicorn launcher script
- `backend/requirements.txt` / `backend/requirements-dev.txt` — Dependencies

#### Configuration & Core (`backend/app/`)
- `backend/app/config.py` — Settings, Pydantic env parsing, feature flags (`DOTS_EXECUTION_ENABLED`, `DOTS_RATE_LIMIT_PER_MINUTE`)
- `backend/app/database.py` — Async SQLAlchemy engine, session maker, SQLite WAL pragmas, table migrations
- `backend/app/dependencies.py` — Auth (`require_api_key`), feature flags (`require_dots_execution_enabled`), rate limits
- `backend/app/models.py` — SQLAlchemy ORM: `Lead`, `PaymentRecord`, `ProjectGoalPlan`, `ProjectBuild`, `AuditEntry`, `DotExecution`
- `backend/app/schemas.py` — Pydantic schemas: Dot metadata, dispatch, chat, lead, payment, approval payloads

#### Routers (`backend/app/routers/`)
- `backend/app/routers/__init__.py`
- `backend/app/routers/dots.py` — Canonical Dot Swarm API (`/api/dots`, `/api/dots/dispatch`, `/api/dots/{name}/chat`, sliding rate limiter)
- `backend/app/routers/leads.py` — Lead intake, listing, detail, and pipeline trigger
- `backend/app/routers/approvals.py` — Stage 1 (Plan) and Stage 2 (Build) approval endpoints
- `backend/app/routers/projects.py` — Project deliverable status, artifact retrieval, download
- `backend/app/routers/payments.py` — Payment intent creation, quote issuance, Stripe/Razorpay webhooks
- `backend/app/routers/graph.py` — Read-only DAG topology endpoint (`/api/graph/topology`) and lead state inspector
- `backend/app/routers/observability.py` — Telemetry aggregates (`/api/observability/dots`), system health, Prometheus metrics
- `backend/app/routers/whatsapp.py` — WhatsApp Baileys bridge ingress
- `backend/app/routers/instagram.py` — Meta Instagram Graph API webhooks and DM trigger
- `backend/app/routers/web_design.py` — Design critique and HTML generation endpoints
- `backend/app/routers/agent_tools.py` — Typed tool execution adapter for Hermes CLI
- `backend/app/routers/faltu.py` — F.A.L.T.U cognitive assistant conversational endpoint
- `backend/app/routers/stats.py` — Agency metrics and dashboard KPIs

#### Services (`backend/app/services/`)
- `backend/app/services/dot_service.py` — **Unified dot execution engine** (`run_dot()`): State machine, timeout enforcement, transient retry loop, write guardrails, audit logging
- `backend/app/services/dot_errors.py` — **Canonical exception hierarchy**: 6 typed error codes (`DOT_NOT_FOUND`, `VALIDATION_ERROR`, `PROVIDER_ERROR`, `TIMEOUT`, `EXECUTION_DISABLED`, `APPROVAL_REQUIRED`)
- `backend/app/services/approval_service.py` — **Approval verification engine**: In-memory and DB plan approval verification required for write-capable dots
- `backend/app/services/dots_engine.py` — 32-dot specialist swarm registry (`DOTS`), persona builder, skill appendix loader (IntelligenceDot Nexus + 31 specialists)
- `backend/app/services/anime_studio/` — **Anime & 3D Studio Automation**: Blender 3D cel-shading camera/lighting automation (`anime_scene_setup.py`), audio lip-sync sequence mixer (`add_voice_to_blender.py`), Coqui XTTS v2 multilingual zero-shot voice cloning engine with speaker latents (`voice_clone.py`, `audio_utils.py`)
- `backend/app/services/sandbox_manager.py` — Filesystem sandbox staging (`stage_sandbox_write()`), promotion (`promote_sandbox_write()`), process isolation, dynamic port allocator (8081–8999), and secret scrubber
- `backend/app/services/audit_logger.py` — Cryptographically chained (SHA-256) immutable audit ledger (`log_audit_event()`)
- `backend/app/services/ingress_dispatcher.py` — Central intake seam for multi-channel leads (Web, WhatsApp, Telegram, Instagram)
- `backend/app/services/project_builder.py` — Autonomous code generator: Scaffolds `main.py`, `index.html`, `requirements.txt`, `run_local.bat`
- `backend/app/services/build_verifier.py` — 13-point deterministic acceptance verification runner
- `backend/app/services/ai_engine.py` — LLM calling, JSON schema extraction, model fallback cascade
- `backend/app/services/llm_provider.py` — Multi-provider adapter: Ollama (`qwen3:4b`), Groq Cloud, OpenRouter
- `backend/app/services/notifier.py` — Telegram alerts and WebSocket broadcast dispatcher
- `backend/app/services/payment_service.py` — Invoice generator (ReportLab PDF) and payment verification
- `backend/app/services/telegram_bot.py` — Async long-polling Telegram bot (`@Preetikaa_bot`) with inline keyboards

#### Graph Orchestrator (`backend/app/graph/`)
- `backend/app/graph/engine.py` — **Single Canonical Workflow Engine** (`workflow_graph`): Owns lead pipeline and build execution
- `backend/app/graph/nodes.py` — Pipeline stages: Nodes 0 through 9
- `backend/app/graph/state.py` — Lead workflow state machine model
- `backend/app/graph/dag_engine.py` — `# DEPRECATED` (removal pending per ADR-002)
- `backend/app/services/workflow_engine.py` — `# DEPRECATED` (removal pending per ADR-002)

#### Tool Blocks (`backend/app/blocks/`)
- `backend/app/blocks/_base.py` — Base block contract, type definitions, input schema validation
- `backend/app/blocks/developer_blocks.py` — `WriteCodeFileBlock`, `RunAutomatedTestsBlock`, `GitOpsBlock`, `SecurityScanBlock`
- `backend/app/blocks/web_design_blocks.py` — `WebGenerateLandingPageBlock`, `WebPlaywrightTestBlock`, `FigmaInspectDesignBlock`
- `backend/app/blocks/growth_blocks.py` — `GenerateSitemapBlock`, `SetupAnalyticsBlock`, `AuditPageDOMBlock`
- `backend/app/blocks/architecture_blocks.py` — `InspectAstDepthBlock`, `ScanModuleCouplingBlock`
- `backend/app/blocks/spatial_blocks.py` — Geospatial and orbital tracking blocks
- `backend/app/blocks/anime_studio_blocks.py` — `Anime3DSceneSetupBlock` (Blender 3D NPR cel-shaded scene setup) and `AnimeVoiceCloneBlock` (Coqui XTTS v2 multilingual zero-shot voice cloning)
- `backend/app/blocks/reverse_engineering_blocks.py` — REA binary decompiler and cleanroom synthesis blocks
- `backend/app/blocks/ai_search_blocks.py` — Perplexica & SearXNG search integration blocks
- `backend/app/blocks/db_blocks.py` — Lead and build querying blocks

#### Test Suites (`backend/tests/`)
- `backend/tests/test_desktop_dongle.py` — Test suite for Desktop Anime Companion, config verification, dispatch mock, and Windows startup registry integration (4 tests, 100% passing)
- `backend/tests/test_unslop_integration.py` — Test suite for UnslopDot 9-pass transformation and anti-slop rules (passing)
- `backend/tests/test_swarm_orchestrator.py` — Test suite for 32-dot swarm orchestration and multi-dot pipeline execution (passing)
- `backend/tests/test_dot_routes.py` — Phase 2 & Gate A: Auth, flag, 404, 422, 200 dispatch, registry count, chat (7 tests)
- `backend/tests/test_dot_service.py` — Phase 1 & Gate E: Execution, error codes, deleted fallback, AST regression scanner (8 tests)
- `backend/tests/test_dot_telemetry.py` — Phase 3 & Gate B: Telemetry persistence, fail-safe dispatch, windowed aggregates (4 tests)
- `backend/tests/test_dot_retry.py` — Phase 4 & Gate C: Timeout deadline, transient retry, retry exhaustion, validation fail-fast (4 tests)
- `backend/tests/test_dot_guardrails.py` — Phase 5 & Gate D: 403 on unapproved write, byte-identical target, sandbox staging, audit ledger, 429 rate limit (6 tests)
- `backend/tests/test_dots_smoke.py` — Dot registry smoke, block existence, model mapping, fast-path routing, isolated memory (12 tests)
- `backend/tests/test_api_auth.py` — Loopback security, hermes key scoping, dashboard client auth (3 tests)
- *Additional legacy suites:* `test_dag_execution.py`, `test_dev_team_pipeline.py`, `test_payments.py`, `test_web_design_dot.py`, `test_spatial_dot.py`, `test_reverse_eng_dot.py`, `test_instagram_provider.py`, etc.

---

## 4) Dot Inventory, Route Map, and Connection Matrix

### 4.1 Full dot registry (34 total)

All 34 dots are registered in `backend/app/services/dots_engine.py`:

| # | Dot ID | Specialist Role | Default Provider | Model | Capability Tier | Writes? | Code Justification |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `lead` | LeadDot (CRM Specialist) | `ollama` | `qwen3:4b` | `read-only` | `False` | Operates on Lead DB rows via SQLAlchemy; touches no files or git. |
| 2 | `build` | BuildDot (Autonomous Build Engineer) | `ollama` | `qwen3:4b` | `writes-files` | `True` | Invokes `project_builder.py` which writes codebases into `projects/`. |
| 3 | `sales` | SalesDot (Commercial Specialist) | `opencode` | `opencode/mimo-v2.6-flash-free` | `writes-files` | `True` | Generates PDF invoice deliverables and binary assets via ReportLab. |
| 4 | `ops` | OpsDot (Operations Sentinel) | `ollama` | `qwen3:4b` | `read-only` | `False` | Telemetry aggregation and health reporting; read-only. |
| 5 | `github_dev` | GitDevDot (GitHub Developer) | `opencode` | `opencode/step-5-preview-free` | `changes-git-or-deploy` | `True` | Commits/branches git repository, writes source code, runs pytest. |
| 6 | `investigator` | InvestigatorDot (Codebase Investigator) | `opencode` | `opencode/step-5-preview-free` | `changes-git-or-deploy` | `True` | Contains `GitOpsBlock` (capable of git branch/status/diff operations). |
| 7 | `tester` | TestingDot (QA & Testing Agent) | `opencode` | `opencode/mimo-v2.6-flash-free` | `writes-files` | `True` | Generates test cases on disk and executes pytest subprocesses. |
| 8 | `devops` | DevOpsDot (DevOps Engineer) | `opencode` | `opencode/step-5-preview-free` | `changes-git-or-deploy` | `True` | Edits configuration/runners, runs security scanner, interacts with git. |
| 9 | `self_improving` | SelfImprovingDot (Continuous Self-Learning & Improving Engine) | `opencode` | `opencode/nemotron-3-ultra-free` | `changes-git-or-deploy` | `True` | Autonomous repair & learning loop: ingests user corrections, analyzes frontend quality scores, writes code patches, executes tests, commits git. |
| 10 | `opencode` | OpenCodeDot (Senior Coder & Architect) | `opencode` | `opencode/nemotron-3.5-lightning-free` | `changes-git-or-deploy` | `True` | Full read/write/test/git development capabilities. |
| 11 | `planner` | PlannerDot (Spec & TDD Architect) | `ollama` | `qwen3:4b` | `writes-files` | `True` | Scaffolds specs and tests into project directory; validates via test runner. |
| 12 | `researcher` | ResearcherDot (Docs Specialist) | `ollama` | `qwen3:4b` | `read-only` | `False` | Web fetch and AST documentation inspection; read-only. |
| 13 | `reviewer` | ReviewerDot (Automated Bug Hunter) | `opencode` | `opencode/nemotron-3-ultra-free` | `runs-processes` | `False` | AST inspection and security scan; reads files without writing. |
| 14 | `cleaner` | CleanerDot (Refactoring Agent) | `ollama` | `qwen3:4b` | `writes-files` | `True` | Refactors source files and runs test suite to verify zero regressions. |
| 15 | `leadership` | LeadershipDot (gstack Leadership Suite)| `opencode` | `opencode/nemotron-3.5-lightning-free` | `read-only` | `False` | High-level architectural and product review; no mutating tools. |
| 16 | `office_hours` | OfficeHoursDot (YC Product Strategist) | `opencode` | `opencode/nemotron-3.5-lightning-free` | `read-only` | `False` | YC-style strategic wedge review; conversational and read-only. |
| 17 | `design_critic` | DesignCriticDot (Anti-Slop UX Architect)| `opencode` | `opencode/step-5-preview-free` | `runs-processes` | `False` | Launches headless Playwright to inspect DOM and styles; no disk mutation. |
| 18 | `deslop` | DeslopDot (Deduplication Specialist) | `ollama` | `qwen3:4b` | `writes-files` | `True` | Deduplicates shared libraries, edits files, verifies via pytest. |
| 19 | `cso` | CSODot (Chief Security Officer) | `opencode` | `opencode/nemotron-3-ultra-free` | `runs-processes` | `False` | **Process Runner**: Executes `security_scan` (Bandit/OWASP AST static analysis); outputs findings without modifying disk. |
| 20 | `qa` | QALeadDot (Real-Browser Playwright) | `ollama` | `qwen3:4b` | `runs-processes` | `False` | Spawns headless browser and automated pytest test runners; read-only verification. |
| 21 | `doc_engineer` | DocEngineerDot (Diataxis Specialist) | `opencode` | `opencode/step-5-preview-free` | `writes-files` | `True` | Generates Diataxis documentation files (`.md`, `.rst`) on disk. |
| 22 | `instagram` | InstagramDot (Instagram Specialist) | `ollama` | `qwen3:4b` | `writes-files` | `True` | Generates content assets to disk and communicates with Instagram Graph API. |
| 23 | `web_design` | WebDesignDot (UX/UI Architect) | `ollama` | `qwen3:4b` | `writes-files` | `True` | Scaffolds HTML/CSS/JS frontend files and validates with Playwright. |
| 24 | `spatial` | SpatialDot (Spatial Intelligence) | `ollama` | `qwen3:4b` | `writes-files` | `True` | Writes geospatial scripts and verifies with test execution. |
| 25 | `reverse_engineer` | ReverseEngDot (REA Cleanroom Engine) | `opencode` | `opencode/step-5-preview-free` | `writes-files` | `True` | **Write-Capable**: Decompiles binaries and synthesizes cleanroom implementations via `write_code_file`. |
| 26 | `search` | SearchDot (Perplexica AI Search) | `ollama` | `qwen3:4b` | `read-only` | `False` | Perplexica & SearXNG search queries and synthesis; read-only. |
| 27 | `growth` | GrowthDot (SEO & Analytics Sentinel) | `openrouter` | `meta-llama/llama-3.3-70b-instruct` | `writes-files` | `True` | Generates `sitemap.xml`, `robots.txt`, and analytics configuration files. |
| 28 | `grill` | GrillDot (Socratic Interview Architect) | `openrouter` | `meta-llama/llama-3.3-70b-instruct` | `read-only` | `False` | Interactive Socratic interrogation; strictly conversational. |
| 29 | `find_skills` | FindSkillsDot (Agent Skills Explorer) | `openrouter` | `meta-llama/llama-3.3-70b-instruct` | `read-only` | `False` | Discovers and inspects installed agent skills; read-only. |
| 30 | `architect` | ArchitectDot (Deep-Module Sentinel) | `openrouter` | `meta-llama/llama-3.3-70b-instruct` | `changes-git-or-deploy` | `True` | Includes `git_ops` for architectural branch analysis. |
| 31 | `intelligence` | IntelligenceDot (Swarm Nexus) | `openrouter` | `meta-llama/llama-3.3-70b-instruct` | `read-only` | `False` | Central coordination nexus; consumes read-only telemetry and audits. |
| 32 | `unslop` | UnslopDot (Anti-AI-Slop 9-Pass UI Engine) | `ollama` | `qwen3:4b` | `writes-files` | `True` | 9-pass AST & CSS anti-AI-slop cleaner (spacing, colors, icons, layout, typography, motion). |
| 33 | `clip` | ClipDot (Short-Form Video & Audio Engine) | `ollama` | `qwen3:4b` | `writes-files` | `True` | Generates MoneyPrinterTurbo vertical 9:16 shorts with Edge-TTS, subtitles, Pexels B-roll, ducked BGM. |
| 34 | `frontend` | FrontendDot (Senior Product Designer & UI Protocol) | `ollama` | `qwen3:4b` | `writes-files` | `True` | Enforces 8-Phase Frontend Build Protocol, 6-state design verification, and automated 100-pt UI scoring. |

**Capability Class Breakdown:**
- **Read-Only (9 dots):** `lead`, `ops`, `researcher`, `leadership`, `office_hours`, `search`, `grill`, `find_skills`, `intelligence`. (Bypass write approval gates).
- **Process Runners (4 dots):** `reviewer`, `design_critic`, `cso`, `qa`. (Enforce timeout and process sandbox; zero filesystem writes).
- **Write-Capable (21 dots):** `build`, `sales`, `github_dev`, `investigator`, `tester`, `devops`, `self_improving`, `opencode`, `planner`, `cleaner`, `deslop`, `doc_engineer`, `instagram`, `web_design`, `spatial`, `reverse_engineer`, `growth`, `architect`, `unslop`, `clip`, `frontend`. (Strictly gated by `dry_run: true`, `approval_service.py`, `sandbox_manager.py`, and SHA-256 audit logging).

---

### 4.2 Runtime route and integration map

All dot execution flows through the canonical HTTP contract mounted on the FastAPI application:

- `GET /api/dots` — Canonical registry of all 34 dots, their titles, providers, block IDs, skills, routes, and `writes` flag. (Protected by `require_api_key`).
- `GET /api/dots/{dot_name}` — Detailed metadata for a single specialist dot. (Protected by `require_api_key`).
- `POST /api/dots/dispatch` — Controlled execution of a named dot with payload validation, feature flagging, rate limiting, and write guardrails.
- `POST /api/dots/{dot_name}/chat` — Direct conversational task execution with named dot.
- `GET /api/observability/dots?window=24h` — Aggregated execution metrics (`count`, `error_rate`, `p50_ms`, `p95_ms`).
- `GET /api/graph/topology` — Read-only visual graph representation of the DAG topology.
- `GET /api/graph/3d-topology` — 3D Cybernetic Orbital Swarm topology returning 35 nodes (all 34 dots + `faltu_core`), 3 orbital shells, 18 photon data links, and 3D pod meshes.
- `GET /frontend/orbital_3d_graph.html` — Interactive Three.js WebGL 3D Cockpit rendering the orbital swarm with live telemetry HUD.

---

### 4.3 Workflow connection chain: file to file

#### Startup chain
`run_system.bat` -> `backend/run_server.py` -> `backend/main.py` -> `app.database.init_db()` -> router registration (including `dots_router`) -> background services + Telegram bot (`@Preetikaa_bot`) + health monitors

#### Dot dispatch & execution chain
`POST /api/dots/dispatch` (or CLI `vibe_team.py`) -> `backend/app/routers/dots.py`
-> Auth Check: `require_api_key` (401 if missing/invalid)
-> Feature Flag: `require_dots_execution_enabled` (503 if false)
-> Rate Limiter: `InMemoryRateLimiter` (429 if >20 requests/minute per key)
-> Service Layer: `backend/app/services/dot_service.py:run_dot()`
-> Input Validation: `DotValidationError` (422 if empty name or prompt)
-> Registry Lookup: `DotNotFoundError` (404 if unknown dot name)
-> Write Guardrail: If `spec.writes` and `dry_run=False`, check `approval_service.is_approval_valid(approval_id)` (403 `DotApprovalRequiredError` if missing/invalid); record SHA-256 audit event
-> Sandbox Staging: Real file writes land in `projects/.sandbox/<session_id>` via `sandbox_manager.stage_sandbox_write()`
-> State Tracking: Persist `status="running"` in `dot_executions` DB table
-> Execution with Retry: Call `execute_dot()` inside `asyncio.wait_for(timeout=120.0)`. If transient error (429, 5xx, timeout), retry once after 50ms backoff. Non-transient errors (422, 404, 403) fail immediately on attempt 1.
-> Final State Persistence: `finally` block writes final `latency_ms` and `status="completed"`, `"failed"`, or `"timed_out"` to `dot_executions`. Telemetry write failure is logged and never fails dispatch.

#### Lead intake & build chain
`/api/leads` -> `backend/app/routers/leads.py` -> `ingress_dispatcher.ingest_lead()` -> `workflow_graph.run_pipeline_for_lead()` -> `graph/engine.py` (canonical orchestrator) -> `graph/nodes.py` -> Stage 1 Goal Plan -> Client Approval (`routers/approvals.py`) -> Advance Payment (`routers/payments.py`) -> Stage 2 Build (`project_builder.py`) -> 13-point Acceptance Verification (`build_verifier.py`) -> Delivery Alert via Telegram.

---

### 4.4 Dot Execution & Architecture Normalization (Status Post-Overhaul)

The architectural issues identified in the original scan have been resolved:

1. **Normalized HTTP Surface:** Canonical `/api/dots` router created and mounted in `backend/main.py`.
2. **Elimination of Silent Fallback:** The line 1206 fallback to `DOTS["lead"]` in `dots_engine.py` was deleted. Unmatched dot names raise `DotNotFoundError` explicitly. An automated AST regression test (`test_regression_scanner_prevents_silent_lead_fallback_literal`) guards against reintroduction.
3. **In-Process CLI Dispatch (By Design):** Per ADR-001, `vibe_team.py` calls `run_dot()` in-process rather than spawning HTTP requests, avoiding loopback HTTP overhead while sharing the exact same validation, error handling, telemetry, and guardrails.
4. **Durable Telemetry:** Every dot run records execution metadata in `dot_executions` SQLite table, exposed via windowed aggregates at `GET /api/observability/dots`.
5. **Single Canonical Orchestrator:** ADR-002 established `workflow_graph` (`backend/app/graph/engine.py`) as the sole production orchestrator. The duplicate engines (`dag_engine.py` and `workflow_engine.py`) are marked `# DEPRECATED` (removal pending).
6. **Strict Write Guardrails:** Mutating dots default to `dry_run: true`, require explicit approval tokens via `approval_service.py`, stage writes in `sandbox_manager.py`, and log tamper-evident SHA-256 audit events.
7. **Rate Limiting:** Sliding-window in-memory rate limiter enforces 20 requests per minute per key.

---

## 5) Critical Files & Their Responsibilities

| File | Role & Primary Responsibility |
| :--- | :--- |
| `backend/app/services/dot_service.py` | **Core Service Layer:** `run_dot()` unified execution entry point, state machine tracking, 120s timeout, transient retry loop, write guardrails, and audit logging. |
| `backend/app/services/dot_errors.py` | **Error Contract:** Standardized exception hierarchy with 6 typed error codes (`DOT_NOT_FOUND`, `VALIDATION_ERROR`, `PROVIDER_ERROR`, `TIMEOUT`, `EXECUTION_DISABLED`, `APPROVAL_REQUIRED`). |
| `backend/app/services/approval_service.py` | **Approval Verification:** Validates plan approvals from database and in-memory tokens before write-capable dots can touch filesystem or git targets. |
| `backend/app/services/sandbox_manager.py` | **Isolation & Sandbox Staging:** Filesystem staging (`stage_sandbox_write()`), promotion (`promote_sandbox_write()`), process runner with dynamic port allocation (8081–8999), and agency secret sanitizer. |
| `backend/app/services/audit_logger.py` | **Immutable Audit Ledger:** SHA-256 hash-chained cryptographic audit trail logging all write attempts (`WRITE_ALLOWED`, `WRITE_DENIED`, `WRITE_DRY_RUN`). |
| `backend/app/services/dots_engine.py` | **Dot Swarm Registry:** Specifications for all 32 specialist dots (`DOTS`), persona definitions, agent-skills loader, and block assignment (including `SpatialDot` and `BuildDot` empowered with anime 3D & voice blocks). |
| `backend/app/services/anime_studio/` | **Anime & 3D Studio Automation:** Blender 3D cel-shading scene generator, audio track sequencer, and Coqui XTTS v2 multilingual zero-shot voice cloning engine with precomputed speaker latents. |
| `desktop_dongle/` | **Desktop Anime Girl Companion:** Native Windows frameless, transparent floating anime companion widget (`desktop_anime_girl.py`) with gentle bobbing breathing animation, live speech bubble, popping cyber-purple glassmorphism dashboard, and Windows startup launcher. |
| `backend/app/routers/dots.py` | **Canonical HTTP Contract:** API endpoints (`/api/dots`, `/api/dots/dispatch`, `/api/dots/{name}/chat`), auth, feature flag enforcement, and sliding window rate limiter. |
| `backend/app/graph/engine.py` | **Single Canonical Orchestrator:** `workflow_graph` async pipeline runner for lead qualification and autonomous build subgraphs. |
| `backend/app/graph/dag_engine.py` | `# DEPRECATED` (removal pending per ADR-002; lead pipeline exclusively routed through `workflow_graph`). |
| `backend/app/services/workflow_engine.py` | `# DEPRECATED` (removal pending per ADR-002; lead pipeline exclusively routed through `workflow_graph`). |
| `backend/main.py` | **Application Lifecycle:** FastAPI root, lifespan context, Telegram long-polling bot, database init, CORS, and router mounting. |
| `backend/app/config.py` | **Settings & Environment:** Strongly typed Pydantic settings with `DOTS_EXECUTION_ENABLED` and `DOTS_RATE_LIMIT_PER_MINUTE`. |
| `backend/app/models.py` | **Persistence Layer:** SQLAlchemy ORM definitions for leads, goal plans, builds, audit entries, and `DotExecution` records. |

---

## 6) Verification & Testing Analysis

### 6.1 Reliability Test Suite Breakdown (44 Tests, 0 Failed)

The reliability overhaul suite consists of **44 tests across 7 test files**, all passing in under 6 seconds:

1. `backend/tests/test_dot_guardrails.py` (6 tests):
   - `test_write_capable_dot_without_approval_returns_403_and_leaves_target_byte_identical`
   - `test_default_dry_run_changes_no_files`
   - `test_denied_write_attempt_creates_audit_entry`
   - `test_approved_write_lands_in_sandbox_and_creates_audit_entry`
   - `test_requests_over_rate_limit_return_429`
   - `test_read_only_dots_bypass_write_approvals`
2. `backend/tests/test_dot_retry.py` (4 tests):
   - `test_dot_timeout_marks_state_and_raises`
   - `test_dot_transient_error_retries_and_succeeds`
   - `test_dot_transient_error_exhaustion_fails_after_two_attempts`
   - `test_dot_validation_error_fails_immediately_without_retry`
3. `backend/tests/test_dot_telemetry.py` (4 tests):
   - `test_successful_dispatch_writes_telemetry_row`
   - `test_failed_dispatch_writes_telemetry_row_with_status_failed_and_error_code`
   - `test_telemetry_write_failure_does_not_fail_dispatch`
   - `test_aggregates_endpoint_returns_correct_values_against_seeded_rows`
4. `backend/tests/test_dot_routes.py` (7 tests):
   - `test_unauthenticated_post_returns_401`
   - `test_flag_off_returns_503_execution_disabled`
   - `test_unknown_name_returns_404_dot_not_found`
   - `test_invalid_body_returns_422_validation_error`
   - `test_valid_dispatch_returns_200_with_request_id`
   - `test_get_dots_returns_count_equal_to_registry_length`
   - `test_chat_with_dot_endpoint`
5. `backend/tests/test_dot_service.py` (8 tests):
   - `test_run_dot_valid_execution`
   - `test_unknown_dot_raises_dot_not_found_and_never_calls_provider`
   - `test_malformed_inputs_raise_dot_validation_error`
   - `test_timeout_maps_to_dot_timeout_error`
   - `test_provider_error_mapping`
   - `test_error_hierarchy_codes`
   - `test_specialist_dot_routing_has_no_silent_lead_fallback`
   - `test_regression_scanner_prevents_silent_lead_fallback_literal` (AST source scanner)
6. `backend/tests/test_dots_smoke.py` (12 tests):
   - Fast-path intent routing, block existence in registry, model providers valid, isolated session memory, 26 dots registered, mock execution loops.
7. `backend/tests/test_api_auth.py` (3 tests):
   - Loopback admin auth check, hermes key scoping, dashboard client key security.

### 6.2 Pass Rate vs. Code Statement Coverage

- **Pass Rate:** In Phase 0, the baseline pass rate across the full repository test suite was **96.9%** (189 passed of 195).
  - 4 of the 6 baseline failures (`test_api_auth.py` [2], `test_dev_team_pipeline.py`, `test_vibe_team_gstack.py`) were fixed during the overhaul.
  - 2 legacy non-dot tests remain failing: `test_blocks_registry.py` (test schema instantiation mismatch on `WebSearchQueryBlock`) and `test_llm_provider.py` (mock assertion count expectation).
  - Current total suite: **222 passed of 224 tests (99.1% pass rate)**.
- **Statement Coverage:** Measured via `coverage.py`:
  - `app/services/dot_service.py`: **87% statement coverage**
  - `app/services/dot_errors.py`: **97% statement coverage**
  - `app/routers/dots.py`: **76% statement coverage**
  - `app/services/approval_service.py`: **55% statement coverage**
  - `app/services/audit_logger.py`: **72% statement coverage**
  - `app/config.py`: **94% statement coverage**
  - `app/schemas.py`: **93% statement coverage**
  - `app/models.py`: **100% statement coverage**
  - **Core Dot Reliability Subsystem Average:** **81.5% statement coverage**.

### 6.3 CI Pipeline & Failure Gate Proof

- **Deliberate Failure Test:** An intentional assertion failure (`assert 1 == 2`) was executed against the test runner. Pytest exited with code `1` (`FAILED`), confirming that broken assertions halt the CI build immediately.
- **CI Configuration:** `.github/workflows/ci.yml` is configured with Ruff linting, Bandit security scanning, Secret Scanner (`python backend/scripts/secret_scanner.py`), Trivy filesystem vulnerability scanner, and full pytest test execution.
- **Secret Scanner:** `backend/scripts/secret_scanner.py` scanned all 384 files across the repository; 0 leaked credentials found.

### 6.4 Git History Database Audit

A complete git commit history audit was conducted:
```bash
git log --all --oneline -- backend/ai_automation.db*
git log --all --oneline -- *hermes.db*
git log --all --oneline -- *.db
```
**Finding:** All commands returned 0 commits. SQLite database files were never committed into git history on any branch. No credential or client data leakage exists in git history. Database files are ignored in `.gitignore`.

### 6.5 Rate Limiter Operational Semantics

`InMemoryRateLimiter` in `backend/app/routers/dots.py`:
- Operates via an in-memory sliding window tracking request timestamps per client API key (or client IP).
- Defaults to 20 requests per minute (`DOTS_RATE_LIMIT_PER_MINUTE`).
- **Limitation:** In-memory state is process-local and resets on server restart. For single-process deployments (local vibe-coding or single Uvicorn worker), this provides deterministic protection against runaway loops. For multi-worker clusters, a Redis-backed token bucket is recommended.

---

## 7) Engineering Action Plan — Status & Resolution Ledger

### P0 — Normalize the dot system behind a canonical HTTP API
- **Status:** ✅ **RESOLVED (Phase 2 & Gate A)**
- Implemented `/api/dots`, `/api/dots/{name}`, `/api/dots/dispatch`, and `/api/dots/{name}/chat` in `backend/app/routers/dots.py`. Mounted in `backend/main.py`. Validated in `backend/tests/test_dot_routes.py` (7/7 passed). Live OpenAPI 3.1.0 schema generated at `docs/openapi.json` (111 KB).

### P0 — Fail fast on bad dot names and invalid input
- **Status:** ✅ **RESOLVED (Phase 1)**
- Deleted line 1206 silent fallback to `DOTS["lead"]` in `dots_engine.py`. Created `run_dot()` service layer in `backend/app/services/dot_service.py` with typed exceptions in `backend/app/services/dot_errors.py` (`DOT_NOT_FOUND`, `VALIDATION_ERROR`). Protected by AST regression scanner in `backend/tests/test_dot_service.py`.

### P1 — Enforce route-to-runtime consistency
- **Status:** ✅ **RESOLVED (By Design per ADR-001)**
- ADR-001 accepted in-process execution for CLI (`vibe_team.py`) and API dispatch (`routers/dots.py`), both invoking `run_dot()` in `backend/app/services/dot_service.py`. Both channels share identical validation, retry policies, write guardrails, and telemetry.

### P1 — Add durable telemetry and per-dot execution tracing
- **Status:** ✅ **RESOLVED (Phase 3 & Gate B)**
- Added `DotExecution` table model in `backend/app/models.py`. Implemented fail-safe tracking in `run_dot()` `finally` block in `dot_service.py`. Added windowed aggregates endpoint `GET /api/observability/dots?window=24h` in `backend/app/routers/observability.py`. Verified in `backend/tests/test_dot_telemetry.py` (4/4 passed).

### P2 — Split business workflows from swarm orchestration more cleanly
- **Status:** ✅ **RESOLVED (Deprecated, Removal Pending per ADR-002)**
- Traced lead path at runtime: Ingress exclusively invokes `workflow_graph` (`backend/app/graph/engine.py`). ADR-002 accepted `workflow_graph` as the single canonical orchestrator. The duplicate engines (`backend/app/graph/dag_engine.py` and `backend/app/services/workflow_engine.py`) are marked `# DEPRECATED` (removal pending). State Machine lifecycle (`running` ➔ `completed`/`failed`/`timed_out`), 120s deadline, and transient retry loop verified in `backend/tests/test_dot_retry.py` (4/4 passed).

### P2 — Write Guardrails for Mutating Dots
- **Status:** ✅ **RESOLVED (Phase 5 & Gate D)**
- Added `writes: bool` registry attribute to 18 mutating dots. Enforced `dry_run: true` safe default leaving target directories byte-identical. Created `approval_service.py` to check approval records before mutating writes. Staged approved writes via `sandbox_manager.py`. Logged SHA-256 audit events (`WRITE_ALLOWED`, `WRITE_DENIED`, `WRITE_DRY_RUN`). Verified in `backend/tests/test_dot_guardrails.py` (6/6 passed).

### P2 — Add end-to-end validation tests for the dot and route contract
- **Status:** ✅ **RESOLVED (Phase 6 & Gate E)**
- Created 44 tests across 7 dedicated test suites in `backend/tests/` covering all 5 quality gates. Verified with 100% pass rate.

### P3 — Consolidate and simplify docs around the real runtime architecture
- **Status:** ✅ **RESOLVED (Phase 7)**
- Synchronized `docs/STATUS.md`, `docs/ARCHITECTURE_GRAPH.md`, and `docs/EXECUTION_PLAN.md`. Regenerated live `docs/openapi.json`. Cleaned `.gitignore` and purged untracked test profile cache from git index.

---

## 8) Integration Issue Resolution Ledger

| Priority | Issue | Evidence | Current Status (Phases 0–7 Complete) |
|---|---|---|---|
| P0 | Dot dispatch is not a canonical HTTP contract | `dots_engine.py` + `main.py` | ✅ **RESOLVED**: Canonical `/api/dots` router created, protected by auth & `DOTS_EXECUTION_ENABLED` flag (Phase 2, Gate A). Covered by `test_dot_routes.py` (7/7 passed). |
| P0 | Unknown dot names silently fall back | `execute_dot()` fallback to `DOTS["lead"]` | ✅ **RESOLVED**: Line 1206 fallback deleted; raises `DotNotFoundError` explicitly (Phase 1). Covered by `test_dot_service.py` (8/8 passed). |
| P1 | Dot execution is CLI-local rather than API-routed | `vibe_team.py` | 🔵 **BY DESIGN (ADR-001)**: CLI and HTTP routes both invoke unified in-process `run_dot()` service layer per ADR-001, avoiding HTTP loopback overhead while sharing validation, retry, and guardrails. |
| P1 | Topology is visualized but not execution-backed | `routers/graph.py` | ✅ **RESOLVED**: Graph topology remains read-only metadata; execution routed via `/api/dots/dispatch` and `run_dot()`. |
| P1 | No uniform telemetry model for dot runs | `observability.py` | ✅ **RESOLVED**: `dot_executions` DB table live; all runs recorded in `finally` block of `run_dot()`; windowed telemetry aggregates at `GET /api/observability/dots` (Phase 3, Gate B). Covered by `test_dot_telemetry.py` (4/4 passed). |
| P2 | Competing orchestrator engines | `dag_engine.py`, `workflow_engine.py`, `engine.py` | 🟡 **DEPRECATED, REMOVAL PENDING (ADR-002)**: ADR-002 established `workflow_graph` in `backend/app/graph/engine.py` as single production orchestrator; other two engines marked `# DEPRECATED` (Phase 4, Gate C). Covered by `test_dot_retry.py` (4/4 passed). |
| P2 | Unapproved filesystem / git mutations by dots | `project_builder.py`, `write_code_file` | ✅ **RESOLVED**: Write-capable dots classified (18 dots), default `dry_run: true` (byte-identical target), approval gate via `approval_service.py`, sandbox staging via `sandbox_manager.py`, SHA-256 audit ledger (Phase 5, Gate D). Covered by `test_dot_guardrails.py` (6/6 passed). |
| P2 | Lack of per-key dispatch rate limiting | `/api/dots/dispatch` unthrottled | ✅ **RESOLVED**: Sliding window rate limiter (20 req/min -> HTTP 429) active in `routers/dots.py` (Phase 5, Gate D). Resets on process restart. |
| P2 | Docs describe a more mature system than current contract | `PROJECT_SCAN_REPORT.md` + `docs/ARCHITECTURE.md` | ✅ **RESOLVED**: All documents synchronized to match code reality; live OpenAPI 3.1.0 schema generated (`docs/openapi.json`, 111 KB). |
| P3 | Untracked test profiles and temporary state in git | `.browser_test_profile`, reports | ✅ **RESOLVED**: Added to `.gitignore` and purged from git cache via `git rm --cached` (Phase 7). History confirmed clean of SQLite databases. |

---

## 9) Verification Sequence Summary

1. [x] Phase 0: Assumptions verified, 21 callers audited, 31 dots classified, ADR-001 accepted. — **VERIFIED**
2. [x] Phase 1: Fail-fast service layer in `dot_service.py`, silent `DOTS["lead"]` fallback permanently deleted, 6 typed error codes. — **VERIFIED**
3. [x] Phase 2: Canonical HTTP API (`GET /api/dots`, `POST /api/dots/dispatch`, `POST /api/dots/{name}/chat`) with auth and feature flag (Gate A Passed). — **VERIFIED**
4. [x] Phase 3: Durable telemetry table (`dot_executions`), fail-safe tracking, aggregates endpoint `GET /api/observability/dots` (Gate B Passed). — **VERIFIED**
5. [x] Phase 4: Single orchestrator selected (ADR-002: `workflow_graph`), state machine lifecycle (`running` ➔ `completed`/`failed`/`timed_out`), 120s timeout, transient retries (Gate C Passed). — **VERIFIED**
6. [x] Phase 5: Write guardrails, `dry_run: true` default, approval verification (`approval_service.py`), sandbox staging (`sandbox_manager.py`), audit ledger, rate limiting (Gate D Passed). — **VERIFIED**
7. [x] Phase 6: Full 44-test reliability test harness, fallback AST regression scanner, secret scanner verified, GitHub Actions CI workflow (Gate E Passed). — **VERIFIED**
8. [x] Phase 7: Repo hygiene, database and report untracking in `.gitignore`, live `openapi.json` contract (111 KB), status & graph synchronization. — **VERIFIED**

---

| 32 | `unslop` | UnslopDot (/unslop Anti-AI-Slop 9-Pass UI Designer) | `ollama` | `qwen3:4b` | `writes-files` | `True` | 9-pass AST & CSS anti-AI-slop cleaner (spacing, colors, icons, layout, typography, motion). |

---

## 5) Swarm Orchestration, 3D Cybernetics, Self-Learning & Frontend Protocol (November 2026)

### 5.1 Desktop Anime Companion (`desktop_dongle/`)
A resident desktop companion built with native frameless canvas rendering:
- **Transparent Floating Anime Avatar**: Located on the bottom-right screen edge, featuring gentle floating bob animations and draggable repositioning.
- **Sideways Popping Cyber Dashboard**: Clicking the anime avatar slides open a frameless glassmorphism dashboard containing:
  - Real-time Clock & Weather widget (Hyderabad).
  - Swarm Quick Actions (`🧹 Unslop`, `📁 Projects`, `>_ CLI`).
  - Daily Briefing powered by live Google News RSS.
  - Specialist Dots Selector (34 dots: `UnslopDot`, `FrontendDot`, `SelfImprovingDot`, `IntelligenceDot`, `QALeadDot`, `LeadDot`, `BuildDot`, etc.).
  - Bottom Omnibar for conversational routing to `IntelligenceDot` or `/unslop`.
- **Windows Startup Integration**: Managed via `desktop_dongle/startup_manager.py` using `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`.

### 5.2 UnslopDot Integration (`UnslopDot`)
The anti-AI-slop engine (`backend/app/services/web_design/skills/unslop_engine.py`) and blocks (`backend/app/blocks/unslop_blocks.py`) provide:
- Automated detection of AI-generated UI slop signs (colored shadows, arbitrary off-grid padding/margins, unnecessary pills, emoji icons).
- 9-pass automated refactoring engine with rollback protection.
- Directly triggerable from the Desktop Companion UI, `/unslop` CLI, or `/api/dots/dispatch`.

### 5.3 34-Dot Swarm & 3D Cybernetic Orbital Swarm
- **Dynamic 3D Orbital Topology (`GET /api/graph/3d-topology`)**:
  - Central Hub: `faltu_core` (Swarm Nexus).
  - Concentric Shell 1 (`orbit_core`, r=160): 8 executive & CRM specialists (`intelligence`, `lead`, `sales`, `ops`, `leadership`, `office_hours`, `grill`, `investigator`).
  - Concentric Shell 2 (`orbit_eng`, r=280): 12 architecture, engineering & UI specialists (`architect`, `planner`, `opencode`, `github_dev`, `reviewer`, `cleaner`, `deslop`, `design_critic`, `web_design`, `frontend`, `unslop`, `reverse_engineer`).
  - Concentric Shell 3 (`orbit_outer`, r=420): 14 verification, operations, research & growth specialists (`build`, `qa`, `tester`, `cso`, `doc_engineer`, `devops`, `self_improving`, `growth`, `find_skills`, `search`, `instagram`, `spatial`, `researcher`, `clip`).
  - **Photon Data Links**: 18 dynamic links connecting specialists to core orchestration pipelines.
  - **Interactive 3D Cockpit (`frontend/orbital_3d_graph.html`)**: Three.js WebGL visualization featuring interactive camera orbits, node selection inspection cards, and live HUD tracking 34 specialists.

### 5.4 Continuous Self-Learning Engine (`SelfImprovingDot`)
Upgraded to a continuous self-learning agent with user-feedback ingestion:
- **Correction Retention**: Ingests user directives (e.g., *"the colour and the design is still same"*) to permanently enforce domain-authentic color derivation, forbid template repetition, and require distinct layout archetypes for each distinct project.
- **Frontend Quality Scoring**: Empowered with `frontend_quality_score` block evaluating design tokens, data density, 6 component states, WCAG contrast compliance, slop-free patterns, and mobile responsive stacking.
- **Autonomous Repair Loop**: Evaluates scores, diagnoses AST/CSS weaknesses, generates patches, and commits fixes through `git_ops` and sandbox execution.

### 5.5 Senior Frontend Build Protocol (`FrontendDot`)
Embedded `# FRONTEND BUILD PROTOCOL` enforcing human-designed product quality:
1. **Discover**: Analyze real verbs, data shapes, primary jobs, and user context.
2. **Explore 3 Directions**: Propose 3 genuinely distinct layout archetypes (e.g., triage workspace, master-detail, table-first, canvas, feed, wizard) before committing.
3. **Color & Style**: Derive 60-30-10 palette directly from domain physics; zero default AI purple/indigo gradients.
4. **Typography & Rhythm**: 4pt/8pt strict grid; domain typography.
5. **Component Realism & All 6 States**: Empty, loading, error with retry, partial, normal, and extreme data states.
6. **Data Density & Polish**: Zero filler cards or decorative stat-card spam.
7. **Prove with Headless Playwright**: Zero console errors, verified multi-viewport (1440px desktop & 390px mobile).

### 5.6 Portfolio Multi-Archetype Redesign Case Study
Audited and overhauled 3 distinct client projects in `D:\New folder (3)\portfolio`:
- **Project 1 (QueueNow Salon Admin)**: Rebuilt as a Warm Studio POS (`#1C1917` espresso sidebar, `#F5F2EB` porcelain canvas, station spotlights, walk-in keypad). Score: **97/100 (A)**.
- **Project 2 (SplitSmart Debt Settlement)**: Rebuilt as an Obsidian Mint Financial Vault (`#05070E`, `#10B981`, Merkle SHA-256 audit bar, greedy debt flow cards, double-entry ledger). Score: **97/100 (A)**.
- **Project 3 (SnapAudit Safety Inspection)**: Rebuilt as a Heavy Cast-Iron Safety Inspector (`#121316`, `#F59E0B` amber, master-detail CAD canvas with live YOLOv8 INT8 bounding box overlays, error retry banners). Score: **97/100 (A)**.

---

## 10) Conclusion

The F.A.L.T.U platform's specialist dot swarm has been hardened with a production-grade runtime contract:
- The dot dispatch layer is backed by a canonical HTTP contract and strict authorization gates.
- Silent fallbacks have been replaced with explicit domain errors and protected by an automated AST source scanner.
- Dot executions are tracked in a durable SQLite telemetry store with windowed latency and error rate metrics.
- Workflow orchestration is consolidated around a single canonical engine (`workflow_graph`), with duplicate engines formally deprecated.
- Write-capable dots cannot touch filesystem or git targets without passing explicit approval checks, default to safe dry-runs, stage mutations in sandbox workspaces, and write to a tamper-evident SHA-256 audit ledger.
- A 44-test reliability test harness with 81.5% subsystem statement coverage and CI secret scanning guards against regression.

Continuous milestone tracking and phase progress are maintained in [docs/STATUS.md](docs/STATUS.md).

---

## 11) Computer Use, Browser Bridge v2, Goal A/B & Current Wiring Gaps (2026-12-21)

### 11.1 Verified Repository Inventory (2026-12-21)
- **REST Routers (`backend/app/routers/`):** `15` router modules (excluding `__init__.py`)
- **ReAct Block Modules (`backend/app/blocks/`):** `17` modules (excluding `__init__.py`)
- **Backend Test Files (`backend/tests/`):** `67` `test_*.py` files
- **Computer Use Eval Files (`computer_use/evals/`):** `11` `test_*.py` files (`92 passed, 2 deselected` under `-m "not gui"`; `2 passed` under `-m gui`; `14 passed` in `test_goal_b_operator.py`)
- **Dot Registry (`backend/app/services/dots_engine.py`):** `35` specialist dots (including `CareerDot`)
- **Live Chrome Pairing:** `~/.faltu/bridge_pair.json` paired to `chrome-extension://gpmdldbbdcbpmbcjjdijeiokkojhgmpm`; green **`Chrome ✓`** badge confirmed in real Chrome
- **Live Goal A Fixture Run:** Headless Chrome (`channel='chrome'`) `Scan → Fill → Review` on `tests/fixtures/forms/normal_application.html` verified `phone`, `location`, `notice`, fresher-safe empty `total_exp`, `consent=False`, `resume`, and `SUBMISSION BLOCKED: True`

### 11.2 Verified Recent Milestones (All Committed on `main`, tag `last-good` at `1aac3b3`)
- **Computer Use L1–L4:** HMAC-SHA256 single-use action-bound tokens, `StopSignal` (`ctrl+alt+s`, fails closed), shared `contracts/audit_chain.py`, Level 2 Notepad GUI verified (`L1: 20/20`, `L2: 10/10` × 3 sessions), Level 4 safety (`20/20`), Level 3 planner with Ollama `qwen3:4b`.
- **Chibi Autonomous Companion (Phases 0–7):** Default-OFF `FeatureFlags`, `JobStore`, privacy-aware `perception.py` (**👁️ Eyes** OFF by default), Groq-only `vision.py`, `approval_gate.py`, `job_runner.py`, and multi-step `router.py`.
- **Goal A & Browser Bridge v2 (MV3):** `form_automation/` dynamic form engine, Chibi hover AI Command Assistant + Pre-Submission Review Modal + Floating Error Card, MV3 extension on `ws://127.0.0.1:8765` (port `9222` disabled), restricted profile storage outside the repo.
- **Goal B Browser Operator (Phase 1):** Semantic actions (`navigate`, `click_element`, `media`, `scroll`, `go_back`, `new_tab`, `switch_tab`), deterministic `ClickTier` 1/2/3 safety, `SiteTrustManager`, `BudgetTracker` (25 steps / 180s), and `next`/`another one` media mapping.

### 11.3 Current Wiring Gaps (Why "search walk-in drives and send to Telegram/WhatsApp" stopped at Google Search)
Chibi successfully opened `https://www.google.com/search?q=any+walkin+drives+in+hyderabad` via `browser_search`, **but the end-to-end flow could not complete because two wires do not exist yet:**
1. **No structured page-text / search-result extraction:** `faltu_browser_bridge/extension/background.js` `scan()` returns `fields`, `interactives`, `media`, `errors`, and `captcha` only — it does **not** extract Google AI Overview or search-result titles, links, and descriptions.
2. **No Telegram/WhatsApp send tool in `computer_use/`:** Neither `computer_use/tools/registry.py` nor `BridgeRuntime` exposes a `telegram_send` or `whatsapp_send` action to forward extracted browser data to `@Preetikaa_bot` or WhatsApp.

Additional known gaps:
- `GROQ_API_KEY` in `backend/.env` is currently empty → `computer_use/vision.py` returns `VISION_UNAVAILABLE` (no silent fallback).
- Win11 Store Notepad stub-PID handoff can fail outside a clean sandbox when another Notepad window is already open.
- Playwright bundled Chromium is not installed (`playwright install` not run); live fixture test used `channel='chrome'`.
- `BridgeRuntime` uses plain SHA-256 `HashChainedAudit` without an external head-hash anchor path configured yet.
- Goal B Phase 2 (Windows UIA desktop app control, media/volume keys) is not built yet.
- React-Select custom dropdowns, same-origin iframes, and open shadow DOM are not yet supported in `background.js`.
