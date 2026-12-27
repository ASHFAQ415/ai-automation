# F.A.L.T.U Autonomous AI Automation Ecosystem — Full Project Analysis & Gap Report

> **Scope:** Everything in `ai automation/` **except `ecc/`** (also excluding `.git/`, `node_modules/`, `.venv/`, `__pycache__/`, `.next/`, `out/`)  
> **Creator & Executive Owner:** Mohd Ashfaq  
> **Platform Version:** `2.6.0` (6 Integrated Zones + Hardened General-Purpose Core Phases 0–6 on `core/general-agent`, `b140c8f`)  
> **Last Updated:** `2026-12-27`  
> **Verified Test Status:** **`196 passed, 32 deselected`** (`computer_use/evals` hermetic suite in `14.32s`) · CI Unicode & personal-path checks **exit 0** · **`8` pre-existing stale backend tests** remain untouched  
> **Verified Disk Footprint:** **`21,905` files** (`2199.32 MB`)  
> **Live Surface:** **`35` Dots** · **`15` REST routers** · **`17` block modules (`0` IDs)** · **`17` Computer Use tools** · **`67` backend test files** · **`16` CU eval files** · **`35` local skills** · **`3,033` GATE flashcards**

---

## 1. Executive Summary

**F.A.L.T.U** is a multi-zone autonomous AI agency, desktop companion, GATE 2027 study intelligence system, 3D asset pipeline, and policy-gated browser/desktop automation engine running locally on a **Windows laptop (RTX 3050 4 GB VRAM, 16 GB RAM)** with local **Ollama (`qwen3:4b`)** and multi-tier cloud fallbacks.

Compared with `ecc/` (a cross-harness **engineering prompt/plugin/skill OS**), **F.A.L.T.U is a full live runtime platform** with:
- Real inbound/outbound channels (Telegram `@Preetikaa_bot`, WhatsApp, Instagram, Webhooks, WebSocket `/ws/notifications`)
- Real billing/invoices/approvals/sandboxed builds (`backend/`)
- Real 3D desktop companion (`desktop_dongle/chibi/`) + MV3 Chrome extension (`faltu_browser_bridge/`)
- Real cryptographic policy-gated Computer Use engine (`computer_use/` + `contracts/audit_chain.py`)
- Real offline-first **GATE 2027 CS Study Studio** (`gate_2027_app/`, Next.js 15 + Capacitor + Dexie + KaTeX + SM-2 + **3,033 clean Q&A flashcards**)
- Real 3D rigged character studio (`LUFFY_3D_PROJECT/`, `LUFFY_FINAL/`, `/luffy`)

---

## 2. Master Architecture Diagram (All 6 Zones)

```mermaid
flowchart TD
    subgraph Surfaces["User & Ingress Surfaces"]
        TG["Telegram (@Preetikaa_bot)"]
        WA["WhatsApp & Instagram"]
        WEB["React 18 + Vite SPA (src/)"]
        CHIBI["3D Chibi Companion (desktop_dongle/chibi/)"]
        CLI["Vibe Team CLI (vibe_team.py)"]
        GAPP["GATE 2027 Study Studio (gate_2027_app/)"]
    end

    subgraph Backend["Zone 1: FastAPI Brain (backend/)"]
        API["15 REST Routers + /ws/notifications"]
        DAG["workflow_graph (Canonical DAG Orchestrator)"]
        DOTSVC["run_dot() (Fail-Fast Dot Service)"]
        SWARM["35 Specialist Dots + 17 Block Modules"]
        LLM["LLM Cascade: Ollama qwen3:4b -> Groq -> OpenRouter -> DeepSeek -> NVIDIA"]
        DB["SQLite WAL (ai_automation.db)"]
    end

    subgraph CU["Zone 5: Computer Use & Browser Bridge v2"]
        PIPE["Single Entry Point (computer_use/pipeline.py)"]
        PLAN["General Planner (default OFF) + plan_executor.py"]
        POL["evaluate_policy() + HMAC Tokens + StopSignal (Ctrl+Alt+S) + CloudConsentGate"]
        MEM["LocalMemoryStore (cu_memory.sqlite, secret-refusing)"]
        BR["faltu_browser_bridge/ (MV3 WS 127.0.0.1:8765)"]
        CUDB["cu_chibi_state.sqlite (HMAC HashChainedAudit + external anchor)"]
    end

    subgraph Assets["Zones 2, 3, 4 & 6"]
        GATE["GATE_2027/ (10 Notes, 682 KB Chunks, 0 PYQs Parsed)"]
        LUFFY["LUFFY_3D_PROJECT/ & LUFFY_FINAL/ (189.7 MB GLB)"]
        SKILLS[".agents/ (Local Skills & Plugins)"]
        HERMES["hermes/ (SOUL, Toolsets, Skills)"]
    end

    TG & WA & WEB & CHIBI & CLI --> API --> DAG & DOTSVC --> SWARM --> LLM
    SWARM --> DB
    CHIBI --> PIPE --> PLAN --> POL --> BR
    PIPE --> MEM
    POL --> CUDB
    GATE --> GAPP
    GATE --> CHIBI
    LUFFY --> WEB
    SKILLS & HERMES --> Backend
```

---

## 3. Workspace File & Extension Breakdown (Excluding `ecc/`)

### 3.1 Top-Level Directories & Root Files
| Path | File Count |
|---|---:|
| `hermes` | 13,034 |
| `backend` | 7,892 |
| `projects` | 298 |
| `.browser_test_profile` | 182 |
| `GATE_2027` | 87 |
| `.agents` | 62 |
| `gate_2027_app` | 55 |
| `<root>` | 51 |
| `computer_use` | 47 |
| `desktop_dongle` | 38 |
| `LUFFY_FINAL` | 34 |
| `docs` | 31 |
| `.ruff_cache` | 27 |
| `LUFFY_3D_PROJECT` | 23 |
| `src` | 19 |
| `faltu_browser_bridge` | 7 |
| `contracts` | 4 |
| `logs` | 4 |
| `tests` | 3 |
| `.vercel` | 2 |
| `.github` | 1 |
| `.playwright_browsers` | 1 |
| `.vscode` | 1 |
| `api` | 1 |
| `public` | 1 |

### 3.2 File Extensions
| Extension | File Count |
|---|---:|
| `.py` | 8,275 |
| `.md` | 4,664 |
| `.ts` | 2,334 |
| `<none>` | 1,927 |
| `.tsx` | 951 |
| `.com` | 908 |
| `.json` | 726 |
| `.yaml` | 226 |
| `.mjs` | 226 |
| `.html` | 162 |
| `.png` | 161 |
| `.js` | 150 |
| `.cjs` | 142 |
| `.txt` | 115 |
| `.yml` | 110 |
| `.sh` | 72 |
| `.pdf` | 58 |
| `.local` | 51 |
| `.css` | 35 |
| `.csv` | 30 |
| `.mp3` | 30 |
| `.bat` | 29 |
| `.go` | 25 |
| `.ps1` | 20 |
| `.nix` | 18 |

### 3.3 Root Entrypoints & Launchers
`.chibi_startup_enabled`, `.env.example`, `.gitattributes`, `.gitignore`, `.semgrep.yml`, `.startup_enabled`, `.trivyignore`, `.vercelignore`, `AGENTS.md`, `FALTU_Documentary.docx`, `FALTU_Documentary.html`, `FALTU_Documentary.pdf`, `FALTU_FutureRoadmap.docx`, `GLOSSARY.md`, `MIGRATION_PLAN.md`, `PROJECT_SOUL.md`, `README.md`, `index.html`, `install_startup.bat`, `lead_evaluation.json`, `luffy.glb`, `open_clips.bat`, `package-lock.json`, `package.json`, `pyrightconfig.json`, `pytest.ini`, `run_local.bat`, `run_system.bat`, `run_tests.bat`, `setup_chibi.bat`, `skills-lock.json`, `start_chibi.bat`, `start_chibi.cmd`, `start_dongle.bat`, `start_dongle.cmd`, `start_gate_app.bat`, `start_live_clipper.bat`, `start_live_clipper.ps1`, `stop_dongle.bat`, `trivy.yaml`, `tsconfig.app.json`, `tsconfig.app.tsbuildinfo`, `tsconfig.json`, `tsconfig.node.json`, `tsconfig.node.tsbuildinfo`, `uninstall_chibi.bat`, `uninstall_startup.bat`, `vercel.json`, `vibe_team.bat`, `vibe_team.py`, `vite.config.ts`

---

## 4. Zone 1 — Backend Swarm & Lead-to-Cash Engine (`backend/`)

### 4.1 REST Routers (`backend/app/routers/` — 15)
`agent_tools`, `approvals`, `dots`, `faltu`, `graph`, `instagram`, `intelligence`, `leads`, `observability`, `payments`, `projects`, `stats`, `tasks`, `web_design`, `whatsapp`

### 4.2 DAG Orchestrator (`backend/app/graph/` — 5)
`block_dag`, `dag_engine`, `engine`, `nodes`, `state`

### 4.3 Specialist Dots (`backend/app/services/dots_engine.py` — 35 detected)
`architect`, `build`, `career`, `cleaner`, `clip`, `cso`, `design_critic`, `deslop`, `devops`, `doc_engineer`, `find_skills`, `frontend`, `github_dev`, `grill`, `growth`, `instagram`, `intelligence`, `investigator`, `lead`, `leadership`, `office_hours`, `opencode`, `ops`, `planner`, `qa`, `researcher`, `reverse_engineer`, `reviewer`, `sales`, `search`, `self_improving`, `spatial`, `tester`, `unslop`, `web_design`

### 4.4 Typed Block Modules (`backend/app/blocks/` — 17 modules)
`_base`, `ai_search_blocks`, `anime_studio_blocks`, `architecture_blocks`, `db_blocks`, `developer_blocks`, `frontend_blocks`, `growth_blocks`, `instagram_blocks`, `job_blocks`, `mcp_blocks`, `reverse_engineering_blocks`, `spatial_blocks`, `swarm_blocks`, `unslop_blocks`, `video_blocks`, `web_design_blocks`

### 4.5 Services (`backend/app/services/` — 59)
`acceptance_tests.py`, `admin_auth.py`, `agent_tasks`, `agent_tools.py`, `ai_engine.py`, `anime_studio`, `approval_service.py`, `approval_tokens.py`, `architecture`, `audit_logger.py`, `autopilot.py`, `backup_service.py`, `build_verifier.py`, `capability_policy`, `context7_researcher.py`, `dev_team_pipeline.py`, `dot_errors.py`, `dot_service.py`, `dots_engine.py`, `evaluation`, `figma_provider.py`, `followup_agent.py`, `growth`, `health_monitor.py`, `ingress_dispatcher.py`, `instagram`, `instagram_provider.py`, `intelligence`, `invoice_service.py`, `llm_provider.py`, `llm_service.py`, `memory_service.py`, `mock_providers.py`, `model_router`, `notifier.py`, `observability.py`, `orchestrator`, `outreach_controller.py`, `payment_service.py`, `project_builder.py`, `project_memory`, `react_agent.py`, `regression_benchmarks.py`, `risk_assessor.py`, `sandbox_manager.py`, `sbom_inspector.py`, `scheduler.py`, `self_improving_hub.py`, `session_ids.py`, `skill_service.py`, `task_spawner.py`, `telegram_bot.py`, `tenancy`, `verification_runner.py`, `verification_sandbox.py`, `video_engine`, `web_design`, `whatsapp_provider.py`, `workflow_engine.py`

### 4.6 Backend Test Suites (`backend/tests/` — 67 files)
`test_advanced_tooling`, `test_agent_task_runtime`, `test_anime_studio_blocks`, `test_api_auth`, `test_approval_tokens`, `test_architecture_and_pocock_skills`, `test_autopilot`, `test_block_dag_module`, `test_blocks_registry`, `test_build_authorization`, `test_capability_policy`, `test_chibi_companion`, `test_dag_execution`, `test_database`, `test_desktop_dongle`, `test_dev_team_pipeline`, `test_developer_dots`, `test_dot_guardrails`, `test_dot_observability_contract`, `test_dot_retry`, `test_dot_routes`, `test_dot_service`, `test_dot_telemetry`, `test_dots_engine`, `test_dots_smoke`, `test_e2e_lead_to_build`, `test_enhanced_dots_capabilities`, `test_eval_harness`, `test_faltu_assistant`, `test_faltu_tools_adapter`, `test_growth_and_dots`, `test_instagram_dot`, `test_instagram_provider`, `test_intelligence_knowledge`, `test_llm_provider`, `test_mcp_adapter`, `test_mcp_blocks`, `test_mock_providers`, `test_model_router`, `test_orchestrator`, `test_payments`, `test_phase1_verification`, `test_phase2_sandbox`, `test_phase3_workflow`, `test_phase4_risk`, `test_phase5_channels`, `test_phase6_data_payment`, `test_phase7_deployment`, `test_phase8_observability`, `test_phase9_legal_audit`, `test_project_memory`, `test_react_agent`, `test_reverse_eng_dot`, `test_sandbox_promotion`, `test_self_improving_dot_hub`, `test_session_id_validation`, `test_skills_and_scheduler`, `test_spatial_dot`, `test_superintelligence_eval`, `test_swarm_orchestrator`, `test_task_routes`, `test_tenancy`, `test_test_mode_guard`, `test_unslop_integration`, `test_vibe_team_gstack`, `test_video_blocks`, `test_web_design_dot`

---

## 5. Zone 2 — Desktop Companion (`desktop_dongle/`) & `hermes/`

- **`desktop_dongle/` (37 files excl. `.glb`):** `.chibi_pos.json`, `.companion_pos.json`, `.daily_jobs_cache.json`, `README.md`, `anime_companion.py`, `anime_ui.html`, `assets/anime_avatar.png`, `assets/anime_companion_avatar.png`, `assets/anime_girl.png`, `assets/anime_girl_b64.txt`, `assets/anime_girl_clean.png`, `assets/anime_girl_raw_crop.png`, `assets/anime_girl_transparent.png`, `assets/girl_from_img1.png`, `assets/pure_anime_girl.png`, `assets/test_crop.png`, `chibi/main.py`, `chibi/requirements.txt`, `chibi/web/GLTFLoader.js`, `chibi/web/app.css`, `chibi/web/app.js`, `chibi/web/chibi.js`, `chibi/web/chibi_data.js`, `chibi/web/index.html`, `chibi/web/three.min.js`, `cleanup_duplicates.py`, `desktop_anime_girl.py`, `dongle.py`, `dongle_client.py`, `dongle_config.py`, `dongle_tray.py`, `dongle_ui.py`, `gate_schedule.py`, `job_service.py`, `news_service.py`, `robot_ui.py`, `startup_manager.py`
- **`hermes/` (24664 files):** `.bytecode-fingerprint`, `.coderabbit.yaml`, `.dockerignore`, `.env`, `.env.example`, `.envrc`, `.gitattributes`, `.github/ISSUE_TEMPLATE/bug_report.yml`, `.github/ISSUE_TEMPLATE/config.yml`, `.github/ISSUE_TEMPLATE/feature_request.yml`, `.github/ISSUE_TEMPLATE/setup_help.yml`, `.github/PULL_REQUEST_TEMPLATE.md`, `.github/actionlint.yaml`, `.github/actions/detect-changes/action.yml`, `.github/actions/e2e-screen-record/action.yml`, `.github/actions/get-app-token/action.yml`, `.github/actions/nix-setup/action.yml`, `.github/actions/plugin-validate/action.yml`, `.github/actions/retry/action.yml`, `.github/dependabot.yml`, `.github/scripts/run-workspace-checks.mjs`, `.github/workflows/case-collision-check.yml`, `.github/workflows/ci-review-comment.yml`, `.github/workflows/ci.yaml`, `.github/workflows/contributor-check.yml`, `.github/workflows/deploy-site.yml`, `.github/workflows/docker-lint.yml`, `.github/workflows/docker.yml`, `.github/workflows/docs-site-checks.yml`, `.github/workflows/e2e-desktop.yml`, `.github/workflows/history-check.yml`, `.github/workflows/infographic-check.yml`, `.github/workflows/install-e2e-macos-run.yml`, `.github/workflows/install-e2e-run.yml`, `.github/workflows/install-e2e-windows-run.yml`, `.github/workflows/install-e2e.yml`, `.github/workflows/installer-tests.yml`, `.github/workflows/js-autofix.yml`, `.github/workflows/js-tests.yml`, `.github/workflows/label-rerun.yml`

---

## 6. Zone 3 — GATE 2027 War Room (`GATE_2027/`) & Study Studio App (`gate_2027_app/`)

- **Stored subject notes (`GATE_2027/SUBJECT_NOTES/` — 12 files):** `01_Engineering_Mathematics.md`, `02_Programming_and_Data_Structures.md`, `03_Algorithms.md`, `04_Theory_of_Computation.md`, `05_Compiler_Design.md`, `06_Operating_System.md`, `07_Databases.md`, `08_Computer_Networks.md`, `09_Digital_Logic.md`, `10_COA.md`, `46_DAY_SPRINT_PLAN.md`, `README.md`
- **Compiled Study Studio App (`gate_2027_app/`):** Next.js 15 static export (`output: 'export'`), React 19, TypeScript strict, Tailwind CSS v4, Dexie (IndexedDB), Zustand, TanStack Query, KaTeX, Framer Motion, Capacitor 7 config (`in.ashfaq.gate2027`), PWA (`sw.js` v2).
- **Verified Flashcard Deck:** **`3,033` clean Q&A flashcards** — `{'concept': 1249, 'cloze': 145, 'table': 719, 'formula': 633, 'trap': 137, 'example': 150}`
- **Launcher:** `start_gate_app.bat` (serves verified `gate_2027_app/out/` on `http://localhost:3027`).

---

## 7. Zone 4 — Luffy 3D Pipeline (`LUFFY_3D_PROJECT/`, `LUFFY_FINAL/`, `src/`)

- Rigged 23-bone `Luffy_Rig`, 20 animations, 9 facial shape keys, 4× 4K PBR normal maps, viewer at `/luffy`.
### Large Assets (`>10 MB` — Candidate for Optimization)
| Size (MB) | Path |
|---:|---|
| 181.4 MB | `LUFFY_FINAL/working/luffy_working_v2.blend1` |
| 181.4 MB | `LUFFY_FINAL/working/luffy_working_v2.blend` |
| 181.1 MB | `LUFFY_FINAL/working/luffy_working.blend` |
| 181.0 MB | `public/models/Luffy_Animated.glb` |
| 181.0 MB | `LUFFY_FINAL/output/corrected_luffy_v2.glb` |
| 180.9 MB | `LUFFY_FINAL/output/corrected_luffy.glb` |
| 53.2 MB | `backend/scratch/moneyprinter_turbo/resource/fonts/STHeitiMedium.ttc` |
| 53.2 MB | `backend/scratch/moneyprinter_turbo/resource/fonts/STHeitiLight.ttc` |
| 46.8 MB | `LUFFY_FINAL/textures/updated_textures/Straw_Normal_4K.png` |
| 46.6 MB | `LUFFY_FINAL/textures/updated_textures/Plush_Normal_4K.png` |
| 42.5 MB | `LUFFY_FINAL/textures/updated_textures/Denim_Normal_4K.png` |
| 41.2 MB | `LUFFY_FINAL/textures/updated_textures/Cotton_Normal_4K.png` |
| 28.8 MB | `LUFFY_3D_PROJECT/07_BACKUPS/Luffy_HighPoly_Welded.blend` |
| 28.8 MB | `LUFFY_3D_PROJECT/02_BLENDER/Luffy_Working.blend1` |
| 28.7 MB | `LUFFY_3D_PROJECT/02_BLENDER/Luffy_Master_Original.blend` |
| 24.6 MB | `luffy.glb` |
| 24.6 MB | `LUFFY_FINAL/original_backup/luffy_original.glb` |
| 24.6 MB | `LUFFY_3D_PROJECT/01_ORIGINAL/luffy.glb` |
| 22.6 MB | `LUFFY_3D_PROJECT/06_EXPORT/Luffy_Animated_Chibi_V2.glb` |
| 22.3 MB | `desktop_dongle/chibi/web/chibi_data.js` |
| 21.7 MB | `LUFFY_3D_PROJECT/05_ANIMATIONS/Luffy_Animated_Chibi_V2.blend` |
| 18.8 MB | `backend/scratch/moneyprinter_turbo/resource/fonts/MicrosoftYaHeiNormal.ttc` |
| 18.0 MB | `LUFFY_FINAL/renders/corrected_front.png` |
| 16.7 MB | `desktop_dongle/chibi/web/chibi_style_anime_girl.glb` |
| 16.7 MB | `backend/assets/3d/chibi_style_anime_girl.glb` |
| 16.1 MB | `backend/scratch/moneyprinter_turbo/resource/fonts/MicrosoftYaHeiBold.ttc` |

---

## 8. Zone 5 — Computer Use (`computer_use/`), `contracts/` & `faltu_browser_bridge/`

### 8.1 Registered Tools (`computer_use/tools/registry.py` — 17)
`browser_search`, `fill_form`, `inspect_file`, `inspect_form`, `llm_transform`, `monitor_submission`, `notepad_gui_write`, `page_links`, `page_text`, `playwright_browse`, `run_dot`, `send_message`, `uia_read_window`, `upload_resume`, `validate_form`, `verify_path`, `write_note`

### 8.2 Modules (`computer_use/` — 46)
`__init__.py`, `approval_gate.py`, `auth.py`, `context.py`, `controller.py`, `evals/run_level1_and_2_eval.py`, `evals/test_browser_bridge.py`, `evals/test_browser_form_automation.py`, `evals/test_computer_use.py`, `evals/test_goal_b_operator.py`, `evals/test_level3_planner.py`, `evals/test_level4_safety.py`, `evals/test_live_model_general.py`, `evals/test_live_model_holdout.py`, `evals/test_phase0_foundations.py`, `evals/test_phase1_context_privacy.py`, `evals/test_phase2_vision.py`, `evals/test_phase3_and_4_gate_runner.py`, `evals/test_phase5_to_7_tools_browser_router.py`, `evals/test_step1_bug_a.py`, `evals/test_step2_general_primitives.py`, `evals/test_step3_general_planner.py`, `executor.py`, `flags.py`, `form_automation/__init__.py`, `form_automation/browser_form_engine.py`, `form_automation/command_parser.py`, `form_automation/error_recovery.py`, `form_automation/form_detector.py`, `form_automation/models.py`, `form_automation/profile.py`, `job_runner.py`, `jobs.py`, `models.py`, `operator.py`, `perception.py`, `plan_executor.py`, `planner.py`, `policy.py`, `router.py`, `stop_signal.py`, `tools/__init__.py`, `tools/browser_tool.py`, `tools/registry.py`, `verifier.py`, `vision.py`

### 8.3 Eval Test Files (`computer_use/evals/` — 16)
`test_browser_bridge`, `test_browser_form_automation`, `test_computer_use`, `test_goal_b_operator`, `test_level3_planner`, `test_level4_safety`, `test_live_model_general`, `test_live_model_holdout`, `test_phase0_foundations`, `test_phase1_context_privacy`, `test_phase2_vision`, `test_phase3_and_4_gate_runner`, `test_phase5_to_7_tools_browser_router`, `test_step1_bug_a`, `test_step2_general_primitives`, `test_step3_general_planner`

### 8.4 Shared Contracts (`contracts/` — 2)
`audit_chain`, `events`

### 8.5 Browser Bridge v2 MV3 (`faltu_browser_bridge/` — 7)
`README.md`, `__init__.py`, `bridge/__init__.py`, `bridge/adapter.py`, `bridge/browser_bridge.py`, `extension/background.js`, `extension/manifest.json`

---

## 9. Local Skills (`.agents/`), Documentation (`docs/`)

### 9.1 Local Skills (35)
`api-and-interface-design`, `browser-testing-with-devtools`, `ci-cd-and-automation`, `code-review-and-quality`, `code-simplification`, `codebase-design`, `constraint-driven-development`, `context-engineering`, `debugging-and-error-recovery`, `deprecation-and-migration`, `diagnosing-bugs`, `documentation-and-adrs`, `domain-modeling`, `doubt-driven-development`, `find-skills`, `frontend-ui-engineering`, `git-workflow-and-versioning`, `grill-me`, `grilling`, `idea-refine`, `improve-codebase-architecture`, `incremental-implementation`, `interview-me`, `observability-and-instrumentation`, `performance-optimization`, `planning-and-task-breakdown`, `security-and-hardening`, `shipping-and-launch`, `source-driven-development`, `spec-driven-development`, `test-driven-development`, `to-tickets`, `using-agent-skills`, `video-clipping`, `writing-for-agents`

### 9.2 Docs (`docs/` — 28 markdown files)
`ARCHITECTURE.md`, `COMMERCIAL.md`, `DEPLOYMENT.md`, `EXECUTION_PLAN.md`, `FALTU_FUTURE_ROADMAP.md`, `FALTU_PROJECT_DOCUMENTARY.md`, `FALTU_SUPERINTELLIGENCE_PLAN.md`, `INTEGRATIONS.md`, `LICENSE_INVENTORY.md`, `README.md`, `STATUS.md`, `decisions/ADR-001-cli-and-flags.md`, `decisions/ADR-002-orchestrator-selection.md`, `decisions/ADR-003-lint-scope.md`, `decisions/ADR-004-zone-boundaries-and-roadmap.md`, `decisions/ADR-005-computer-use-approval-tokens.md`, `decisions/ADR-006-chibi-autonomous-companion.md`, `decisions/AGENT_TASK_RUNTIME_DESIGN.md`, `decisions/FALTU_PRODUCT_WEDGE.md`, `decisions/MULTI_AGENT_EVALUATION_PLAN.md`, `decisions/MULTI_AGENT_READINESS.md`, `decisions/PHASE_8_ARCHITECTURE_PROPOSAL.md`, `decisions/POST_RELIABILITY_AUDIT.md`, `decisions/auth-and-approvals.md`, `decisions/baseline.md`, `decisions/caller-audit.md`, `decisions/dot-capabilities.md`, `decisions/test-mode-audit.md`

---

## 10. Full Gap Analysis (F.A.L.T.U vs. ECC + Internal Gaps)

### 10.1 F.A.L.T.U vs. `ecc/` Side-by-Side Comparison
| Dimension | F.A.L.T.U (Your Project) | ECC (`ecc/` v2.2.3) | Gap / Opportunity |
|---|---|---|---|
| **Agents / Dots** | `35` runtime Dots with HTTP/Telegram/DAG | `72` Markdown specialist specs | Borrow ECC language reviewers (`rust-reviewer`, `fastapi-reviewer`, `typescript-reviewer`, `a11y-architect`, `silent-failure-hunter`) |
| **Skills Catalog** | `35` local skills in `.agents/` | `329` canonical skills | Selective import only — do NOT dump all 329 into context |
| **CI / Repo Validators** | `secret_scanner.py`, Ruff, Bandit, Semgrep, Trivy, pytest | 15+ deterministic validators (`check-unicode-safety`, `validate-no-personal-paths`, `validate-skills`, `scan-supply-chain-iocs`) | **High-value gap:** add Unicode safety & personal-path scanner to F.A.L.T.U CI |
| **Hook Governance** | Zone 5 `evaluate_policy()`, HMAC tokens, `StopSignal`, SHA-256 chain | `GateGuard`, `Hookify`, `config-protection`, `block-destructive-ops`, `suggest-compact` | Borrow `config-protection` & `block-destructive-ops` concepts for agent shell/edit guards |
| **Cross-Harness Portability** | Antigravity + Chibi + Telegram + Vibe CLI | 22 harness adapter dirs (`.claude`, `.codex`, `.cursor`, `.gemini`, `.opencode`, `.antigravity-plugin`, etc.) | F.A.L.T.U is stronger on **live execution/channels**; ECC is stronger on **editor portability** |
| **Control Plane** | FastAPI + SQLite + WebSocket + 3D Orbital UI | Rust `ecc2/` Alpha TUI + SQLite + bounded SHA-256 `harness-eval` | Keep Python/FastAPI now; evaluate Rust `ecc2/` pattern post-GATE |
| **Live Automation Runtime** | ✅ Real Telegram, WhatsApp, Instagram, Browser MV3, Billing, GATE App | ❌ Prompt/plugin toolkit only (no live apps/billing) | **F.A.L.T.U advantage** — keep this core clean and tested |
| **Test Files** | `83` (`67` backend + `16` CU) | `692` files | Add CI coverage gate & fix the 9 known pre-existing backend test failures |

### 10.2 Known Internal Gaps & Tech Debt in F.A.L.T.U
| # | Area | Gap | Priority |
|---:|---|---|---|
| 1 | **Computer Use (`computer_use/`)** | `WhatsApp`, `email`, Desktop UIA (Goal B Phase 2), and React-Select/iframe/shadow DOM widgets remain **unsupported**. | P2 |
| 2 | **Vision Fallback** | `GROQ_API_KEY` empty in `backend/.env` → `VISION_UNAVAILABLE` (fail-closed, no silent fallback). | P2 |
| 3 | **Audit Chain Anchoring** | Plain SHA-256 `HashChainedAudit` in `cu_chibi_state.sqlite` has no external HMAC/anchor head hash yet. | P2 |
| 4 | **Backend `career` Dot Bug** | Uncommitted `dots_engine.py:1056` references missing block `ai_search_query` (should be `web_search_query`). | P1 |
| 5 | **Pre-Existing Dirty Tree** | 9 `backend/tests` failures on dirty working tree (5 tracked pass on clean `HEAD`, 4 untracked stale tests expecting 32 Dots / legacy launcher names). | P2 |
| 6 | **Playwright Chromium** | Bundled Playwright Chromium not installed (`channel='chrome'` workaround used). | P3 |
| 7 | **3D Asset Size / RTX 3050 4GB** | Uncompressed ~`189.7 MB` Luffy GLB (compress with meshopt/Draco + KTX2); Ollama auto-load at boot competes for 4 GB VRAM. | P2 |
| 8 | **GATE 2027 PYQs** | `GATE_2027/PYQ_DATABASE/` currently has **`0`** parsed official papers (zero-fabrication rule respected). | P1 (Exam Track) |
| 9 | **GATE App Android APK** | `gate_2027_app/` Capacitor config ready (`in.ashfaq.gate2027`); needs Android Studio/SDK locally to compile signed `.apk`. | P3 |
| 10 | **Rate Limiter** | `InMemoryRateLimiter` (20 req/min) is process-local and resets on restart (Redis only needed for multi-worker cloud). | P3 |
| 11 | **CI Hygiene** | Add `validate-no-personal-paths.py` and Unicode/homoglyph check across repo (inspired by `ecc/scripts/ci/`). | P2 |
| 12 | **Branch Hygiene** | Unmerged feature branches: `feat/general-planner-flag-off` and `feat/gate-2027-study-studio` (keep clean merges after verification). | P2 |

---

## 11. Complete Alphabetical Keyword Index

`_base`, `acceptance`, `acceptance_tests`, `admin`, `admin_auth`, `adrs`, `agent`, `agent_tasks`, `agent_tools`, `agents`, `ai_engine`, `ai_search_blocks`, `and`, `anime`, `anime_studio`, `anime_studio_blocks`, `api`, `api-and-interface-design`, `approval`, `approval_service`, `approval_tokens`, `approvals`, `architect`, `architecture`, `architecture_blocks`, `assessor`, `audit`, `audit-chain`, `audit_chain`, `audit_logger`, `auth`, `automation`, `autopilot`, `backup`, `backup_service`, `baileys`, `bandit`, `base`, `benchmarks`, `blender`, `block`, `block_dag`, `blocks`, `bot`, `breakdown`, `browse`, `browser`, `browser-testing-with-devtools`, `browser_search`, `bugs`, `build`, `build_verifier`, `builder`, `capability`, `capability_policy`, `capacitor`, `career`, `chain`, `chibi`, `ci-cd-and-automation`, `cleaner`, `clip`, `clipping`, `cloudflare`, `code`, `code-review-and-quality`, `code-simplification`, `codebase`, `codebase-design`, `constraint`, `constraint-driven-development`, `context`, `context-engineering`, `context7`, `context7_researcher`, `controller`, `critic`, `cso`, `cyclonedx`, `dag`, `dag_engine`, `db_blocks`, `debugging`, `debugging-and-error-recovery`, `deepseek`, `deprecation`, `deprecation-and-migration`, `design`, `design_critic`, `deslop`, `dev`, `dev_team_pipeline`, `developer`, `developer_blocks`, `development`, `devops`, `devtools`, `dexie`, `diagnosing`, `diagnosing-bugs`, `diataxis`, `dispatcher`, `doc`, `doc_engineer`, `documentation`, `documentation-and-adrs`, `domain`, `domain-modeling`, `dot`, `dot_errors`, `dot_service`, `dots`, `dots_engine`, `doubt`, `doubt-driven-development`, `drei`, `driven`, `edge-tts`, `engine`, `engineer`, `engineering`, `error`, `errors`, `evaluation`, `events`, `faltu`, `fastapi`, `figma`, `figma_provider`, `file`, `fill`, `fill_form`, `find`, `find-skills`, `find_skills`, `flashcards`, `followup`, `followup_agent`, `for`, `form`, `frontend`, `frontend-ui-engineering`, `frontend_blocks`, `fts5`, `gate2027`, `ghidra`, `git`, `git-workflow-and-versioning`, `github`, `github_dev`, `glb`, `graph`, `grill`, `grill-me`, `grilling`, `groq`, `growth`, `growth_blocks`, `gstack`, `gui`, `hardening`, `health`, `health_monitor`, `hermes`, `hmac`, `hours`, `hub`, `idea`, `idea-refine`, `idempotency`, `ids`, `iitm`, `implementation`, `improve`, `improve-codebase-architecture`, `improving`, `incremental`, `incremental-implementation`, `indexeddb`, `ingress`, `ingress_dispatcher`, `inspect`, `inspect_file`, `inspect_form`, `inspector`, `instagram`, `instagram_blocks`, `instagram_provider`, `instrumentation`, `intelligence`, `interface`, `interview`, `interview-me`, `investigator`, `invoice`, `invoice_service`, `job`, `job_blocks`, `katex`, `launch`, `lead`, `leadership`, `leads`, `links`, `llm`, `llm_provider`, `llm_service`, `llm_transform`, `logger`, `luffy`, `manager`, `mcp`, `mcp_blocks`, `memory`, `memory_service`, `message`, `migration`, `mock`, `mock_providers`, `model`, `model_router`, `modeling`, `moneyprinterturbo`, `monitor`, `monitor_submission`, `mv3`, `nextjs`, `nodes`, `note`, `notepad`, `notepad_gui_write`, `notifier`, `nvidia`, `observability`, `observability-and-instrumentation`, `office`, `office_hours`, `ollama`, `opencode`, `openrouter`, `ops`, `optimization`, `orchestrator`, `outreach`, `outreach_controller`, `page`, `page_links`, `page_text`, `path`, `payment`, `payment_service`, `payments`, `pbr`, `performance`, `performance-optimization`, `perplexica`, `pexels`, `pipeline`, `planner`, `planning`, `planning-and-task-breakdown`, `playwright`, `playwright_browse`, `policy`, `project`, `project_builder`, `project_memory`, `projects`, `prometheus`, `provider`, `providers`, `pwa`, `pydantic`, `pyqt6`, `qa`, `quality`, `qwebchannel`, `qwebengineview`, `qwen3:4b`, `r3f`, `razorpay`, `rea`, `react`, `react_agent`, `read`, `recovery`, `refine`, `regression`, `regression_benchmarks`, `reportlab`, `researcher`, `resume`, `reverse`, `reverse_engineer`, `reverse_engineering_blocks`, `review`, `reviewer`, `risk`, `risk_assessor`, `router`, `rtx3050`, `run`, `run_dot`, `runner`, `sales`, `sandbox`, `sandbox_manager`, `sbom`, `sbom_inspector`, `scheduler`, `search`, `searxng`, `security`, `security-and-hardening`, `self`, `self_improving`, `self_improving_hub`, `semgrep`, `send`, `send_message`, `service`, `session`, `session_ids`, `sha256`, `shipping`, `shipping-and-launch`, `simplification`, `site-trust`, `skill`, `skill_service`, `skills`, `slowapi`, `sm2`, `source`, `source-driven-development`, `spatial`, `spatial_blocks`, `spawner`, `spec`, `spec-driven-development`, `sqlalchemy`, `sqlite`, `state`, `stats`, `stopsignal`, `stripe`, `studio`, `submission`, `superpowers`, `swarm`, `swarm_blocks`, `tailwind`, `tanstack`, `task`, `task_spawner`, `tasks`, `team`, `telegram`, `telegram_bot`, `tenancy`, `test`, `test-driven-development`, `tester`, `testing`, `tests`, `text`, `threejs`, `tickets`, `to-tickets`, `tokens`, `tools`, `transform`, `trivy`, `typescript`, `uia`, `uia_read_window`, `uipi`, `unslop`, `unslop_blocks`, `upload`, `upload_resume`, `using`, `using-agent-skills`, `validate`, `validate_form`, `vercel`, `verification`, `verification_runner`, `verification_sandbox`, `verifier`, `verify`, `verify_path`, `versioning`, `video`, `video-clipping`, `video_blocks`, `video_engine`, `vite`, `wal`, `web`, `web_design`, `web_design_blocks`, `websocket`, `whatsapp`, `whatsapp_provider`, `window`, `with`, `workflow`, `workflow_engine`, `write`, `write_note`, `writing`, `writing-for-agents`, `yolov8`, `zustand`
