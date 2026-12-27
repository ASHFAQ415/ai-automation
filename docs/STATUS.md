# Implementation Status & Phase Progress

> **Platform:** F.A.L.T.U Autonomous AI Lead-to-Sales & Project Builder Engine  
> **Creator & Executive Owner:** Mohd Ashfaq  
> **Version:** 2.6.0 (Hardening + General-Purpose Automation Core Phases 0–6)  
> **Last Updated:** 2026-12-27  
> **Active Branch:** `core/general-agent` (`b140c8f`, local — no push/merge)  

---

## 1. Dot Execution Reliability & Swarm Evolution Plan

| Phase | Milestone | Status | Key Deliverables & Evidence |
| :--- | :--- | :---: | :--- |
| **Phase 0** | **Verify Assumptions** | ✅ **COMPLETE** | Audited 21 caller locations; 31-dot capability matrix in [`dot-capabilities.md`](decisions/dot-capabilities.md); accepted [`ADR-001`](decisions/ADR-001-cli-and-flags.md). |
| **Phase 1** | **Fail-Fast Service Layer** | ✅ **COMPLETE** | `run_dot()` single execution function in [`dot_service.py`](../backend/app/services/dot_service.py); 6 typed error codes; zero silent CRM fallback. Verified (8/8 passed). |
| **Phase 2** | **Canonical HTTP Contract + Auth** | ✅ **COMPLETE & GATE A** | Live canonical endpoints in [`routers/dots.py`](../backend/app/routers/dots.py) (`GET /api/dots`, `POST /api/dots/dispatch`, `POST /api/dots/{name}/chat`). Auth $\to$ Flag $\to$ Validation $\to$ Execution. Verified (7/7 passed). |
| **Phase 3** | **Telemetry** | ✅ **COMPLETE & GATE B** | `dot_executions` SQLite ledger; fail-safe telemetry in `run_dot()`; aggregates at `GET /api/observability/dots?window=24h`. Verified (4/4 passed). |
| **Phase 4** | **One Orchestrator** | ✅ **COMPLETE & GATE C** | `workflow_graph` canonical orchestrator ([`ADR-002`](decisions/ADR-002-orchestrator-selection.md)); 120s deadline, transient retry loop. Verified (4/4 passed). |
| **Phase 5** | **Write Guardrails** | ✅ **COMPLETE & GATE D** | `writes: bool` registry attribute; `dry_run: true` safe default; filesystem staging/promotion in [`sandbox_manager.py`](../backend/app/services/sandbox_manager.py); immutable SHA-256 ledger. Verified (6/6 passed). |
| **Phase 6** | **Tests and CI** | ✅ **COMPLETE & GATE E** | 44 dedicated tests across 7 test suites passing in 5.01s; AST regression scanner test; `secret_scanner.py` passed across 384 files (0 leaks); coverage: 81.5%. |
| **Phase 7** | **Docs & Hygiene** | ✅ **COMPLETE & VERIFIED** | Git index sanitized; OpenAPI schema generated; documentation synchronized. All 5 quality gates verified. |
| **Phase 8A** | **Security & Invariant Hardening** | ✅ **COMPLETE & 100% GATES** | Closed 13 reliability findings: test isolation in `conftest.py`; session ID containment; HMAC-SHA256 single-use tokens; Ruff Option B, Bandit, Semgrep, Trivy 0 failures. |
| **Phase 8B** | **Frontend Protocol & Portfolio Overhaul** | ✅ **COMPLETE & VERIFIED** | Embedded `# FRONTEND BUILD PROTOCOL` across `FrontendDot`, `WebDesignDot`, `DesignCriticDot`, `UnslopDot`, `DeslopDot`. Overhauled `portfolio` (Project 1 QueueNow, Project 2 SplitSmart, Project 3 SnapAudit) into radically distinct domain-authentic designs with 97/100 Grade A quality scores. |
| **Phase 8C** | **Self-Learning Swarm & 3D Orbital Universe** | ✅ **COMPLETE & VERIFIED** | Upgraded `SelfImprovingDot` to Master Self-Learning & Evolution Agent with user-correction retention. Upgraded `GET /api/graph/3d-topology` and `frontend/orbital_3d_graph.html` to render all 34 Swarm Dots across 3 concentric orbital shells with photon energy links. |
| **Phase 9A** | **Luffy 3D Character Pipeline & R3F Studio** | ✅ **COMPLETE & VERIFIED** | Rigged 23-bone `Luffy_Rig` with 20 animations & 9 facial shape keys (`LUFFY_3D_PROJECT/`), repaired material seams & 4K PBR normal maps in Blender 5.2 (`LUFFY_FINAL/output/corrected_luffy_v2.glb`, `189.7 MB`, verified via clean-scene reimport), and built `/luffy` R3F + Drei studio (`src/features/luffy/LuffyModel.tsx`, `src/pages/LuffyStudioPage.tsx`, `tsc` + `vite build` exit 0). |
| **Phase 9B** | **GATE 2027 War Room & Chibi Companion Wiring** | ✅ **COMPLETE & VERIFIED** | Built `GATE_2027/` workspace (`MASTER_DASHBOARD.md`, `CANDIDATE_PROFILE.md`, `PERFORMANCE_DB.json`, `error_db.json`, `CS_2027_OFFICIAL_SYLLABUS.md`, `DA_2027_OFFICIAL_SYLLABUS.md`), zero-dep + `pypdf-7.3.1` crawler (`gate_kb.py`, `682` indexed chunks from `gate2027.iitm.ac.in` & `GATE2027-IB.pdf`), scheduled `GATE 2027 Daily Digest` automation (`CRON_TZ=Asia/Kolkata 0 6 * * *`), 7 specialist subagent definitions, and wired live `GATE` tab + deterministic Diagnostic Round 1 grading into `desktop_dongle/chibi/` + `gate_schedule.py`. |
| **Phase 9C** | **Computer Use L1–L4 & Chibi Autonomous Companion (Phases 0–7)** | ✅ **COMPLETE & VERIFIED** | Hardened `computer_use/` with HMAC-SHA256 single-use action-bound tokens, Win32 `StopSignal` (`ctrl+alt+s`, fail-closed), shared hash-chained audit ledger (`contracts/audit_chain.py`), Level 2 Notepad GUI verified (`L1: 20/20`, `L2: 10/10` × 3 sessions incl. post-reboot), Level 4 safety suite (`20/20`), Level 3 planner with local Ollama `qwen3:4b` cascade (`think=False` + JSON schema), default-OFF `FeatureFlags`, `JobStore` (`RUNNING -> INTERRUPTED`), privacy-aware `perception.py` (**👁️ Eyes** OFF by default), Groq-only `vision.py`, `approval_gate.py`, `job_runner.py`, and `router.py` (`ADR-006`). |
| **Phase 9D** | **Goal A Form Automation & FALTU Browser Bridge v2 (MV3)** | ✅ **COMPLETE & VERIFIED** | Built `computer_use/form_automation/` (`Scan → Fill → Review`, Submit NEVER auto-clicked, profile saved outside repo at `~/.gemini/secrets/cu_user_profile.json` with `icacls`/`0o600`), unpacked Chrome MV3 extension in `faltu_browser_bridge/` (`ws://127.0.0.1:8765`, port `9222` CDP disabled), paired live Chrome (`~/.faltu/bridge_pair.json`, green **`Chrome ✓`** badge confirmed), fixed Chibi header overlap & hover/error card sizing (`FLOAT_OPENED = 576×460`), and replaced greedy regexes with Pydantic `extra="forbid"` multi-step parser. Live Chrome (`channel='chrome'`) fixture test verified (`SUBMISSION BLOCKED: True`). |
| **Phase 9E** | **Goal B Semantic Browser Operator** | ✅ **COMPLETE (Browser Phase 1)** | Added `navigate`, `click_element`, `media`, `scroll`, `go_back`, `new_tab`, `switch_tab` in `background.js` & `browser_bridge.py`; added `computer_use/operator.py` (`ClickTier` 1/2/3, `SiteTrustManager`, `select_best_media_result`, `BudgetTracker` 25 steps / 180s), `execute_operator_plan()` in `adapter.py`, `next`/`another one` mapping (`1aac3b3`), and `tests/fixtures/forms/youtube_search.html`. Verified: **`92 passed, 2 deselected`** (`-m "not gui"`), **`14 passed`** (`test_goal_b_operator.py`), **`2 passed`** (`-m gui`), **`4 passed`** (`test_phase9_legal_audit.py`). |
| **Phase 9F** | **Hardening & General-Purpose Core (Phases 0–6)** | ✅ **COMPLETE (HERMETIC)** | On `core/general-agent` (19 commits above `1aeb4d3` / `9c16401`, no push/merge): default-OFF `CHIBI_GENERAL_PLANNER_ENABLED`; plain-text Approve/Deny cards for both `_try_general_planner` and Goal A `formCommand` (`0` unguarded `issue_approval_token` calls in `main.py`, legacy `cu_approval_request` XSS fixed); `Ctrl+Alt+S` fail-closed Stop hotkey; HMAC audit chaining + external head-hash anchor (`~/.gemini/secrets/cu_audit_hmac.key`, `~/.gemini/audit/cu_audit.anchor`); single canonical `computer_use/pipeline.py` (`run_pipeline`) wired across Chibi chat/form, Telegram `/do` (fixed `is_authorized("") == True` bug), and CLI `--do` (fixed `vibe_team.py` `ROOT_DIR`); extended `ToolSpec` contract across 17 tools + 10 read-only Dot wrappers (`dot.<name>`) + safe `file_ops` (`file_list`, `file_move`, `file_zip`); bounded read-only retry + `0` mutating auto-retry + file SHA-256 readback + scope-locked replanning; local editable `LocalMemoryStore` (`cu_memory.sqlite`) with secret refusal wired into Chibi/Telegram/CLI; `suite_50` (150 hermetic runs, `0` unapproved risky, `0` wrong actions); opt-in `CloudConsentGate` wired into `llm_transform` cloud fallback; fixed `career` Dot block id (`ai_search_query` → `web_search_query`); added & passed CI scripts (`check_unicode_safety.py`, `check_no_personal_paths.py`, fixed 2 `U+200D` ZWJ chars in `project_builder.py`). Verified: **`196 passed, 32 deselected in 14.32s`**. |

---

## 2. 35-Dot Specialist Swarm Registry & Configured LLMs

| # | Dot ID | Specialist Role | Default Provider | Configured LLM Model | Capability Class | Writes? | Code Justification |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `lead` | LeadDot (CRM Specialist) | `ollama` | `qwen3:4b` | `read-only` | `False` | Operates on Lead DB rows via SQLAlchemy; touches no files or git. |
| 2 | `build` | BuildDot (Autonomous Build Engineer) | `ollama` | `qwen3:4b` | `writes-files` | `True` | Invokes `project_builder.py` which writes codebases into `projects/`. |
| 3 | `sales` | SalesDot (Commercial Specialist) | `opencode` | `opencode/mimo-v2.6-flash-free` | `writes-files` | `True` | Generates PDF invoice deliverables and binary assets via ReportLab. |
| 4 | `ops` | OpsDot (Operations Sentinel) | `ollama` | `qwen3:4b` | `read-only` | `False` | Telemetry aggregation and health reporting; read-only. |
| 5 | `github_dev` | GitDevDot (GitHub Developer) | `opencode` | `opencode/step-5-preview-free` | `changes-git-or-deploy` | `True` | Commits/branches git repository, writes source code, runs pytest. |
| 6 | `investigator` | InvestigatorDot (Codebase Investigator) | `opencode` | `opencode/step-5-preview-free` | `changes-git-or-deploy` | `True` | Contains `GitOpsBlock` (capable of git branch/status/diff operations). |
| 7 | `tester` | TestingDot (QA & Testing Agent) | `opencode` | `opencode/mimo-v2.6-flash-free` | `writes-files` | `True` | Generates test cases on disk and executes pytest subprocesses. |
| 8 | `devops` | DevOpsDot (DevOps Engineer) | `opencode` | `opencode/step-5-preview-free` | `changes-git-or-deploy` | `True` | Edits configuration/runners, runs security scanner, interacts with git. |
| 9 | `self_improving` | SelfImprovingDot (Master Self-Learning & Evolution Agent) | `opencode` | `opencode/nemotron-3-ultra-free` | `changes-git-or-deploy` | `True` | Closed-loop self-healing, user-correction retention, project memory persistence, frontend quality validation. |
| 10 | `opencode` | OpenCodeDot (Senior Coder & Architect) | `opencode` | `opencode/nemotron-3.5-lightning-free` | `changes-git-or-deploy` | `True` | Full read/write/test/git development capabilities. |
| 11 | `planner` | PlannerDot (Spec & TDD Architect) | `ollama` | `qwen3:4b` | `writes-files` | `True` | Scaffolds specs and tests into project directory; validates via test runner. |
| 12 | `researcher` | ResearcherDot (Docs Specialist) | `ollama` | `qwen3:4b` | `read-only` | `False` | Web fetch and AST documentation inspection; read-only. |
| 13 | `reviewer` | ReviewerDot (Automated Bug Hunter) | `opencode` | `opencode/nemotron-3-ultra-free` | `runs-processes` | `False` | AST inspection and security scan; reads files without writing. |
| 14 | `cleaner` | CleanerDot (Refactoring Agent) | `ollama` | `qwen3:4b` | `writes-files` | `True` | Refactors source files and runs test suite to verify zero regressions. |
| 15 | `leadership` | LeadershipDot (gstack Leadership Suite)| `opencode` | `opencode/nemotron-3.5-lightning-free` | `read-only` | `False` | High-level architectural and product review; no mutating tools. |
| 16 | `office_hours` | OfficeHoursDot (YC Product Strategist) | `opencode` | `opencode/nemotron-3.5-lightning-free` | `read-only` | `False` | YC-style strategic wedge review; conversational and read-only. |
| 17 | `design_critic` | DesignCriticDot (Anti-Slop UX Architect)| `opencode` | `opencode/step-5-preview-free` | `runs-processes` | `False` | Evaluates 3 archetype directions, conducts 3-round critique loops, audits Playwright screenshots. |
| 18 | `deslop` | DeslopDot (Deduplication Specialist) | `ollama` | `qwen3:4b` | `writes-files` | `True` | Deduplicates shared libraries, extracts shared UI primitives (`tokens.css`), verifies via pytest. |
| 19 | `cso` | CSODot (Chief Security Officer) | `opencode` | `opencode/nemotron-3-ultra-free` | `runs-processes` | `False` | **Process Runner**: Executes `security_scan` (Bandit/OWASP AST analysis); outputs findings without modifying disk. |
| 20 | `qa` | QALeadDot (Real-Browser Playwright) | `ollama` | `qwen3:4b` | `runs-processes` | `False` | Spawns headless browser and automated pytest test runners; multi-viewport verification. |
| 21 | `doc_engineer` | DocEngineerDot (Diataxis Specialist) | `opencode` | `opencode/step-5-preview-free` | `writes-files` | `True` | Generates Diataxis documentation files (`.md`, `.rst`) on disk. |
| 22 | `instagram` | InstagramDot (Instagram Specialist) | `ollama` | `qwen3:4b` | `writes-files` | `True` | Generates content assets to disk and communicates with Instagram Graph API. |
| 23 | `web_design` | WebDesignDot (UX/UI Architect) | `ollama` | `qwen3:4b` | `writes-files` | `True` | Scaffolds HTML/CSS/JS with `tokens.css` first, domain-derived color physics, 60-30-10 rule. |
| 24 | `spatial` | SpatialDot (Spatial Intelligence) | `ollama` | `qwen3:4b` | `writes-files` | `True` | Writes geospatial scripts and verifies with test execution. |
| 25 | `reverse_engineer` | ReverseEngDot (REA Cleanroom Engine) | `opencode` | `opencode/step-5-preview-free` | `writes-files` | `True` | **Write-Capable**: Decompiles binaries and synthesizes cleanroom implementations via `write_code_file`. |
| 26 | `search` | SearchDot (Perplexica AI Search) | `ollama` | `qwen3:4b` | `read-only` | `False` | Perplexica & SearXNG search queries and synthesis; read-only. |
| 27 | `growth` | GrowthDot (SEO & Analytics Sentinel) | `openrouter` | `meta-llama/llama-3.3-70b-instruct` | `writes-files` | `True` | Generates `sitemap.xml`, `robots.txt`, and analytics configuration files. |
| 28 | `grill` | GrillDot (Socratic Interview Architect) | `openrouter` | `meta-llama/llama-3.3-70b-instruct` | `read-only` | `False` | Interactive Socratic interrogation; strictly conversational. |
| 29 | `find_skills` | FindSkillsDot (Agent Skills Explorer) | `openrouter` | `meta-llama/llama-3.3-70b-instruct` | `read-only` | `False` | Discovers and inspects installed agent skills; read-only. |
| 30 | `architect` | ArchitectDot (Deep-Module Sentinel) | `openrouter` | `meta-llama/llama-3.3-70b-instruct` | `changes-git-or-deploy` | `True` | Includes `git_ops` for architectural branch analysis. |
| 31 | `intelligence` | IntelligenceDot (Swarm Nexus) | `openrouter` | `meta-llama/llama-3.3-70b-instruct` | `read-only` | `False` | Central coordination nexus; consumes read-only telemetry and audits. |
| 32 | `unslop` | UnslopDot (Anti-AI-Slop 9-Pass UI Designer) | `openrouter` | `meta-llama/llama-3.3-70b-instruct` | `writes-files` | `True` | 9-pass design refinement, removes AI gradients, audits Phase 8 banned patterns. |
| 33 | `clip` | ClipDot (Autonomous Video Creation & Long-Video Clipper) | `ollama` | `qwen3:4b` | `writes-files` | `True` | MoneyPrinterTurbo pipeline: Edge-TTS zero-cost voice, ASS/SRT subtitles, Pexels B-roll, 9:16 vertical MP4 shorts composition, and long video highlight clipping. |
| 34 | `frontend` | FrontendDot (Master Frontend Engineering Orchestrator) | `opencode` | `opencode/step-5-preview-free` | `writes-files` | `True` | Master 8-Phase Frontend Build Protocol orchestrator: Discovery brief, 3 archetype directions, tokens.css first, 6 states, responsive viewports, contrast check, and Playwright verification. |
| 35 | `career` | CareerDot (Autonomous Talent & Job Search Sentinel) | `ollama` | `qwen3:4b` | `read-only` | `False` | Discovers, filters, and curates tech & AI startup jobs across Wellfound, RemoteOK, and Arbeitnow with 1-tap browser links and daily companion feed integration. |

**Capability Class Summary:**
- **Read-Only (10 dots):** `lead`, `ops`, `researcher`, `leadership`, `office_hours`, `search`, `grill`, `find_skills`, `intelligence`, `career`.
- **Process Runners (4 dots):** `reviewer`, `design_critic`, `cso`, `qa`.
- **Write-Capable (21 dots):** `build`, `sales`, `github_dev`, `investigator`, `tester`, `devops`, `self_improving`, `opencode`, `planner`, `cleaner`, `deslop`, `doc_engineer`, `instagram`, `web_design`, `spatial`, `reverse_engineer`, `growth`, `architect`, `unslop`, `clip`, `frontend`.

---

## 3. Portfolio Multi-Archetype Frontend Verification (`D:\New folder (3)\portfolio`)

| Project Name | Domain Archetype | Design System & Palette | Verification Score |
| :--- | :--- | :--- | :---: |
| **Project 1 (QueueNow)** | Modern Service Salon & Counter Dispatch | Warm Porcelain (`#F5F2EB`), Deep Espresso (`#1C1917`), Terracotta Accent (`#C2410C`), Station Spotlights, Walk-in Dispenser Keypad | **97 / 100 (A)** |
| **Project 2 (SplitSmart)** | High-Precision Integer Currency Vault | Midnight Obsidian (`#05070E`), Hairline Slate (`#182238`), Mint Currency Green (`#10B981`) & Cyan, Merkle SHA-256 Consensus, Greedy Debt Graph Cards | **97 / 100 (A)** |
| **Project 3 (SnapAudit)** | Heavy Industrial Construction Safety Inspector | Cast-Iron Slate (`#121316`), Heavy Borders (`#2E323D`), Safety Amber (`#F59E0B`), Master-Detail CAD Canvas with Live YOLOv8 INT8 Bounding Box Overlays | **97 / 100 (A)** |

---

## 4. Master Lead-to-Cash Phase Ledger (Historical Infrastructure)

| Phase | Description | Status | Verification Summary |
|---|---|---|---|
| **Phase 0** | Stop the Bleeding (Secrets, WAL, Payment Idempotency, DEMO_MODE) | ✅ VERIFIED | WAL enabled, Mocks active, Webhooks verified |
| **Phase 1** | Real Build Verification + Domain Correctness (13-point gates) | ✅ VERIFIED | 13 gates, Layer A & B tests, checksums |
| **Phase 2** | Isolation & Sandbox Policy (Container/Process, Secret Separation) | ✅ VERIFIED | Port allocator, Secret quarantine, Watchdog |
| **Phase 3** | Workflow Durability & Transactional Integrity (State machine, Ledger) | ✅ VERIFIED | State transitions, Node ledger idempotency |
| **Phase 4** | Risk Classification & Human Checkpoints (LOW/MED/HIGH Gating) | ✅ VERIFIED | Multi-signal scoring, Acceptance gate |
| **Phase 5** | Channel & Integration Hardening (WhatsApp, Telegram RBAC, LLM) | ✅ VERIFIED | Cloud API, RBAC, Outreach compliance |
| **Phase 6** | Data & Payment Maturity (Invoices, Quotes, Tenant Isolation, Backup) | ✅ VERIFIED | Invoice/Quote PDF, Tenant isolation, Backup |
| **Phase 7** | Production Deployment (NSSM/Supervision, VPS, Health Probes) | ✅ VERIFIED | Liveness/Readiness probes, Crash recovery |
| **Phase 8** | Observability & Regression (JSON telemetry, Benchmarks, CI) | ✅ VERIFIED | MetricsCollector, ErrorTracker, 10 domains |
| **Phase 9** | Legal, Licensing & Polish (SBOM, Audit Log, Commercial Readiness) | ✅ VERIFIED | CycloneDX SBOM, AuditLogger |
| **Phase 10** | Open-Source Tooling (Trivy, Semgrep, Playwright, Prometheus) | ✅ VERIFIED | Trivy CVE scan, Semgrep AST, Prometheus |

---

## 5. Known Automation Gaps (Verified 2026-12-21)

| # | Gap | Current Behavior | Impact |
| :--- | :--- | :--- | :--- |
| 1 | **Search-result / page-body extraction** | 🟡 **closed behind a default-OFF flag, pending manual verification** | `page_text` & `page_links` added to `background.js`, `browser_bridge.py`, `adapter.py` (`is_privacy_sensitive_window` + `SiteTrustManager`), `TOOL_REGISTRY`, and `plan_executor.py` (with `is_valid_css_scope`). Behind default-OFF `CHIBI_GENERAL_PLANNER_ENABLED`; when enabled, mutating steps now require a plain-text Approve/Deny card and active `Ctrl+Alt+S` Stop hotkey (fail-closed). |
| 2 | **Chibi / `computer_use/` → Telegram, file, or clipboard send** | 🟡 **closed behind a default-OFF flag, pending manual verification** | `send_message(telegram|file|clipboard)` added in `TOOL_REGISTRY`, `policy.py`, and `plan_executor.py` (post-upstream exact-message SHA-256 approval, hard-wired owner Telegram chat, fixed sanitized outputs dir, elevated `clipboard` risk tier). **Still unsupported:** `WhatsApp`, `email`, `Desktop UIA`, `React-Select/iframe/shadow DOM`. |
| 3 | **Empty `GROQ_API_KEY` in `backend/.env`** | `computer_use/vision.py` returns `VISION_UNAVAILABLE` (no silent fallback). | Cloud vision fallback is inactive until a key is set. |
| 4 | **Win11 Store Notepad stub-PID handoff** | Passes `10/10` × 3 sessions in clean sandbox; can fail if another Notepad window is already open. | Live desktop Notepad test sensitive to existing user windows. |
| 5 | **Playwright bundled Chromium missing** | Not installed via `playwright install`. | Live fixture test used installed Chrome via `channel='chrome'`. |
| 6 | **External audit anchor on `BridgeRuntime`** | Uses plain SHA-256 `HashChainedAudit` without an external head-hash anchor path configured. | Casual edits detected, but HMAC + external anchor path still needs wiring. |
| 7 | **Goal B Phase 2 (Desktop UIA)** | Not implemented yet. | Arbitrary desktop app control (volume/media keys, UIA tree actions) is pending. |
| 8 | **Advanced DOM widgets** | React-Select dropdowns, same-origin iframes, and open shadow DOM not handled in `background.js`. | Some modern job portals require manual selection for custom widgets. |

---

## 6. Verified Repository Scan & Audit Summary (Merged from `PROJECT_SCAN_REPORT.md`)

### 6.1 Verified Counts (2026-12-21)
- **REST Routers (`backend/app/routers/`):** `15` router modules (excluding `__init__.py`)
- **ReAct Block Modules (`backend/app/blocks/`):** `17` modules (excluding `__init__.py`)
- **Backend Test Files (`backend/tests/`):** `67` `test_*.py` files
- **Computer Use Eval Files (`computer_use/evals/`):** `19` `test_*.py` files (**`144 passed, 32 deselected`** under `-m "not gui and not live_model"` on `fix/human-approval`; includes Task 1–5 hardening tests).
- **Backend Test Run (`TEST_MODE=true pytest backend/tests`):** `471 passed, 8 failed, 2 skipped` after fixing `career` Dot (`ai_search_query` -> `web_search_query`). Previously `470 passed, 9 failed, 2 skipped`.
- **Channel-Swap Guard Note:** Word-boundary check against `UNSUPPORTED_MESSAGE_CHANNELS` is intentionally conservative — commands containing a quoted unsupported channel word (e.g. `'send "email me later" to telegram'`) are currently rejected as a false positive.
- **Still Unsupported:** `WhatsApp`, `email`, `Desktop UIA` (Goal B Phase 2), and `React-Select / same-origin iframe / shadow DOM` widgets.
- **BUG B Note:** BUG B was not reproduced; the idempotency store is hardening only. (`test_bug_b_probe_single_command_emits_no_duplicate_steps` passed on original code; SQLite `cu_idempotency` lives in `computer_use/plan_executor.py`.)
- **Known pre-existing backend test failures (not caused by Zone 5 changes):** 9 failures in `backend/tests` (`9 failed, 470 passed, 2 skipped`) come from pre-existing uncommitted `backend/` & `frontend/` edits outside Steps 1–3 (`5` tracked tests pass on clean `HEAD` `6752173` before those uncommitted edits; `4` tests are in untracked files):
  - `test_api_auth.py::test_dashboard_clients_do_not_fetch_admin_key_from_api` (tracked; passes on `HEAD`; working tree deleted `frontend/app.js` in favor of `src/`)
  - `test_dot_routes.py::test_unknown_name_returns_404_dot_not_found` (tracked; passes on `HEAD`; uncommitted `backend/` change)
  - `test_dots_engine.py::test_dot_api_registry_and_dispatch_contract` (tracked; passes on `HEAD`; uncommitted `backend/` change)
  - `test_dots_smoke.py::test_every_dot_blocks_exist_in_registry` (**FIXED in Task 6**: `dots_engine.py:1056` changed `ai_search_query` -> `web_search_query`)
  - `test_self_improving_dot_hub.py::test_self_improving_dot_specification` (tracked; passes on `HEAD`; uncommitted title rename in `dots_engine.py`)
  - `test_anime_studio_blocks.py::test_dots_empowered_with_anime_blocks` (untracked test file; expects `len(DOTS)==32`, now `35`)
  - `test_desktop_dongle.py::test_startup_registration_functions` (untracked test file; expects legacy launcher name)
  - `test_swarm_orchestrator.py::test_32_dot_knowledge_catalog_completeness` (untracked test file; `33 != 32`)
  - `test_swarm_orchestrator.py::test_catalog_summary_generation` (untracked test file; missing `frontend` in old catalog)
- **Dot Registry (`backend/app/services/dots_engine.py`):** `35` specialist dots (including `CareerDot`)
- **Live Chrome Pairing:** `~/.faltu/bridge_pair.json` paired to `chrome-extension://gpmdldbbdcbpmbcjjdijeiokkojhgmpm`; green **`Chrome ✓`** badge confirmed in real Chrome
- **Live Goal A Fixture Run:** Headless Chrome (`channel='chrome'`) `Scan → Fill → Review` on `tests/fixtures/forms/normal_application.html` verified `phone`, `location`, `notice`, fresher-safe empty `total_exp`, `consent=False`, `resume`, and `SUBMISSION BLOCKED: True`

### 6.2 Core Dot Reliability Statement Coverage (Historical Phase 6 Baseline)
- `app/services/dot_service.py`: **87%**
- `app/services/dot_errors.py`: **97%**
- `app/routers/dots.py`: **76%**
- `app/services/approval_service.py`: **55%**
- `app/services/audit_logger.py`: **72%**
- `app/config.py`: **94%** | `app/schemas.py`: **93%** | `app/models.py`: **100%**
- **Core Dot Reliability Subsystem Average:** **81.5% statement coverage**
- **Secret Scanner:** `backend/scripts/secret_scanner.py` passed across 384 files (0 leaks).
- **Git History DB Audit:** `git log --all --oneline -- *.db` returned 0 commits (no SQLite DBs ever committed).
- **Rate Limiter Note:** `InMemoryRateLimiter` (20 req/min default) is process-local and resets on restart; use Redis for multi-worker deployments.

### 6.3 Core Dot Reliability Test Suite Breakdown (44 Tests / 7 Suites)
- `backend/tests/test_dot_guardrails.py` (**6 tests**): 403 on unapproved write, byte-identical target, default `dry_run`, denied/approved SHA-256 audit entries, sandbox staging, 429 rate limit, read-only bypass.
- `backend/tests/test_dot_retry.py` (**4 tests**): 120s timeout state marking, transient retry success, retry exhaustion after 2 attempts, zero retry on validation error.
- `backend/tests/test_dot_telemetry.py` (**4 tests**): telemetry row on success/failure, fail-safe telemetry write failure, windowed aggregates endpoint.
- `backend/tests/test_dot_routes.py` (**7 tests**): 401 auth, 503 flag off, 404 unknown dot, 422 invalid body, 200 dispatch with `request_id`, registry count, chat endpoint.
- `backend/tests/test_dot_service.py` (**8 tests**): valid execution, `DOT_NOT_FOUND`, `VALIDATION_ERROR`, timeout/provider mapping, error codes, no silent `DOTS["lead"]` fallback, AST regression scanner.
- `backend/tests/test_dots_smoke.py` (**12 tests**): fast-path routing, block existence, provider mapping, isolated memory, mock execution loops.
- `backend/tests/test_api_auth.py` (**3 tests**): loopback admin auth, Hermes key scoping, dashboard client key security.
