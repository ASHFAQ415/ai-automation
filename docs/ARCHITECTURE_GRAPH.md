# 🌐 Master Project Architecture & Codebase Structure

> **System Engine:** Autonomous AI Lead-to-Sales & Project Builder Engine  
> **Creator & Executive Owner:** Mohd Ashfaq  
> **Core Architecture:** FastAPI Backend + Directed Acyclic Graph (DAG) + 31 Dot Specialist Swarm (with F.A.L.T.U IntelligenceDot Nexus)  

---

## 1. Actual Filesystem & Component Organization

This graph visualizes the physical directory layout on disk, the Python packages, and the seams connecting them:

```mermaid
flowchart TB
    subgraph ROOT ["📂 Project Root (ai automation/)"]
        direction TB

        subgraph ENTRY ["CLI & Runtime Launchers"]
            VIBE_BAT["vibe_team.bat"]
            VIBE_PY["vibe_team.py (Auto-venv detection)"]
            RUN_BAT["run_local.bat"]
            RUN_SYS["run_system.bat"]
        end

        subgraph FRONTEND ["📂 frontend/ (Vanilla Web UI)"]
            INDEX_HTML["index.html (Client Portal)"]
            APP_JS["app.js (REST calls & WS client)"]
            CMD_HTML["command_center.html (Live Monitor)"]
            BRAIN_HTML["brain_hub.html (Agent Hub)"]
        end

        subgraph BACKEND ["📂 backend/ (FastAPI Core)"]
            direction TB
            MAIN["main.py (App startup, Lifespan, WS)"]
            CONFIG["app/config.py (Settings & .env)"]
            MODELS["app/models.py (SQLAlchemy ORM)"]
            SCHEMAS["app/schemas.py (Pydantic validation)"]

            subgraph ROUTERS ["app/routers/ (API Endpoints)"]
                R_DOTS["dots.py (/api/dots canonical registry & dispatch)"]
                R_LEADS["leads.py (Lead intake & listing)"]
                R_APPROV["approvals.py (Telegram/UI gates)"]
                R_PROJ["projects.py (Deliverable status)"]
                R_PAY["payments.py (Quotes & Stripe/Razorpay)"]
                R_GRAPH["graph.py (DAG runtime topology)"]
                R_WA["whatsapp.py (Baileys bridge)"]
                R_IG["instagram.py (Meta Graph API)"]
            end

            subgraph SERVICES ["app/services/ (Deep Business Logic)"]
                INGRESS["ingress_dispatcher.py (Unified Intake Seam)"]
                DOT_SRV["dot_service.py (run_dot unified execution with Gate D Guardrails)<br/>• dry_run: true default & approval_service validation<br/>• sandbox_manager staging & audit_logger hash chaining"]
                DOT_ERR["dot_errors.py (Standard DotError hierarchy & 6 codes)"]
                BUILDER["project_builder.py (Autonomous Code Gen)"]
                VERIFY["verification_runner.py (QA, Gates, Docs)"]
                DOTS_ENG["dots_engine.py (31 Specialist Dots Registry + IntelligenceDot Nexus)"]
                AI_ENG["ai_engine.py (LLM Prompting & Schema Parse)"]
                LLM_PROV["llm_provider.py (Ollama/Groq/OpenRouter Fallback)"]
                TG_BOT["telegram_bot.py (Polling Bot & Inline Buttons)"]
                GROWTH_SRV["growth/ (SEO, Sitemap, GA4, DOM Audit)"]
                ARCH_SRV["architecture/ (AST Depth Scanner)"]
            end

            subgraph GRAPH_DAG ["app/graph/ (Deterministic Workflow)"]
                DAG_ENG["engine.py (workflow_graph - Single Canonical Orchestrator)<br/>• dag_engine.py & workflow_engine.py DEPRECATED (ADR-002)"]
                DAG_NODES["nodes.py (Nodes 0 through 9)"]
                DAG_STATE["state.py (Lead & Build State Machine)"]
            end

            subgraph BLOCKS ["app/blocks/ (Composable Agent Tools)"]
                B_BASE["_base.py (Block Contract)"]
                B_GROWTH["growth_blocks.py"]
                B_ARCH["architecture_blocks.py"]
                B_DEV["developer_blocks.py"]
                B_WEB["web_design_blocks.py"]
            end
        end

        subgraph PROJECTS_OUT ["📂 projects/ (Generated Deliverables)"]
            PROJ_DIR["projects/<lead_slug>/<br/>• main.py (FastAPI app)<br/>• index.html (UI)<br/>• requirements.txt<br/>• run_local.bat<br/>• sitemap.xml & robots.txt<br/>• docs/ (Diataxis Tutorials & Guides)"]
        end

        subgraph STORAGE ["💾 Persistence & Environment"]
            SQLITE[("hermes.db (SQLite Database)<br/>• leads, project_builds, audit_log<br/>• dot_executions (Phase 3 Telemetry)")]
            DOT_ENV["backend/.env (Secrets & API Keys)"]
            VENV["backend/.venv/ (Python 3.11 Runtime)"]
        end
    end

    ENTRY --> BACKEND
    FRONTEND <-->|REST & WebSocket| BACKEND
    ROUTERS --> SERVICES
    SERVICES --> GRAPH_DAG
    GRAPH_DAG --> SERVICES
    SERVICES --> BLOCKS
    SERVICES --> MODELS
    MODELS <--> SQLITE
    BUILDER --> PROJECTS_OUT
```

---

## 2. Runtime Flow: Inbound Lead to Verified Software Delivery

```mermaid
flowchart TD
    IN[Inbound Lead / Web / WhatsApp / Telegram] --> DISPATCH[ingress_dispatcher.py<br/>Atomic Commit + WebSocket Alert]
    DISPATCH --> DB[(SQLite: hermes.db)]
    DISPATCH --> DAG_RUN[Background DAG Engine]

    subgraph PHASE1 [Phase 1: Qualification & Pricing]
        DAG_RUN --> N0[Node 0: Deduplication]
        N0 --> N1[Node 1: AI Qualification<br/>Score 0-100]
        N1 --> N2[Node 2: Budget Estimator<br/>INR Pricing & Scope]
        N2 --> N3[Node 3: Plan Architect<br/>Spec & Architecture]
        N3 --> N4[Node 4: Stage 1 Gate<br/>Telegram 1-Tap Inline Approval]
    end

    N4 -->|Approval from Ashfaq| N5[Node 5: Build Gate Check]
    N5 --> N6[Node 6: Project Builder<br/>services/project_builder.py]

    subgraph PHASE2 [Phase 2: Autonomous Build & Deep Verification]
        N6 --> GEN[Generate Full-Stack Deliverable<br/>FastAPI + SQLite + HTML UI]
        GEN --> VERIFY[verification_runner.py]
        
        subgraph VERIFICATION_STEPS [Deep Verification Steps]
            V1[1. Python Syntax Self-Healing py_compile]
            V2[2. Reviewer AST Bug Inspection]
            V3[3. Cleaner & Deslop Deduplication]
            V4[4. Diataxis 4-Quadrant Docs]
            V5[5. Playwright Headless Browser QA]
            V6[6. Growth SEO, robots.txt, GA4 Audit]
            V7[7. 13-Point Acceptance & Freeze Gate]
        end
        VERIFY --> VERIFICATION_STEPS
    end

    VERIFICATION_STEPS --> N8[Node 8: Cloudflare Ephemeral Tunnel]
    N8 --> N9[Node 9: Delivery Dispatcher]
    N9 --> DELIVERED([✅ Client Delivery + Telegram/WA Link])
```

---

## 3. Solo Developer CLI & Canonical Service Layer Flow

All execution paths (CLI and HTTP) now flow strictly through the canonical `dot_service.py` layer:

```mermaid
flowchart TD
    CLI["CLI Command / REPL<br/>(vibe_team.bat / vibe_team.py)"] -->|In-Process Call| SRV["dot_service.py: run_dot()"]
    HTTP["HTTP POST /api/dots/dispatch<br/>(Remote Web / Dashboard / Bot)"] -->|Auth + Flag Gate| ROUTER["routers/dots.py"]
    ROUTER -->|Async Call| SRV

    subgraph SERVICE_LAYER ["Canonical Service Layer (backend/app/services/dot_service.py)"]
        SRV --> VAL{"1. Input Validation<br/>(non-empty name & prompt)"}
        VAL -->|Invalid| ERR_VAL["Raise DotValidationError<br/>code=VALIDATION_ERROR"]
        VAL -->|Valid| REG{"2. Registry Check<br/>(name in DOTS?)"}
        REG -->|Unknown| ERR_NF["Raise DotNotFoundError<br/>code=DOT_NOT_FOUND"]
        REG -->|Registered| EXEC["3. execute_dot(isolated memory)"]
        EXEC --> TIMEOUT{"4. Timeout & Provider Check"}
        TIMEOUT -->|Timeout| ERR_TO["Raise DotTimeoutError<br/>code=TIMEOUT"]
        TIMEOUT -->|Provider Failure| ERR_PRV["Raise DotProviderError<br/>code=PROVIDER_ERROR"]
        TIMEOUT -->|Success| TELEMETRY["5. Telemetry Metric Recording<br/>(dot_runs_total, duration_ms)"]
    end

    EXEC --> ENG["dots_engine.py (31 Specialist Dots Registry)"]
    ENG --> CASCADE["Multi-Tier LLM Provider Cascade<br/>Ollama (RTX 3050) ➔ Groq ➔ OpenRouter ➔ NVIDIA NIM"]
```

### 3.1 HTTP Ingress Gate A Evaluation Pipeline

Every remote HTTP request to `/api/dots/dispatch` and `/api/dots/{name}/chat` executes strict order-of-evaluation gates:

```mermaid
sequenceDiagram
    autonumber
    actor Caller as Client (Browser / Bot / Tool)
    participant Auth as require_api_key (dependencies.py)
    participant Flag as require_dots_execution_enabled
    participant Schema as Pydantic Schema Validator
    participant Service as dot_service.run_dot()
    participant Engine as dots_engine (31 Dots)

    Caller->>Auth: POST /api/dots/dispatch (X-Api-Key)
    alt Missing or Invalid API Key
        Auth-->>Caller: 401 Unauthorized (WWW-Authenticate: ApiKey)
    else Authenticated
        Auth->>Flag: Check DOTS_EXECUTION_ENABLED
        alt Flag is False (Safe Default)
            Flag-->>Caller: 503 Service Unavailable ("EXECUTION_DISABLED")
        else Flag is True
            Flag->>Schema: Validate DotDispatchRequest payload
            alt Missing or empty fields
                Schema-->>Caller: 422 Unprocessable Entity ("VALIDATION_ERROR")
            else Valid Payload
                Schema->>Service: run_dot(name, prompt, session_id)
                alt Unknown Dot Name
                    Service-->>Caller: 404 Not Found ("DOT_NOT_FOUND")
                else Valid Dot
                    Service->>Engine: execute_dot(isolated memory)
                    Engine-->>Service: (title, response)
                    Service-->>Caller: 200 OK (DotDispatchResponse + request_id)
                end
            end
        end
    end
```

---

## 4. Subsystem File Index

| Subsystem | Key Files | Purpose |
|---|---|---|
| **Dot Service Layer** | [`backend/app/services/dot_service.py`](file:///d:/New%20folder%20(3)/ai%20automation/backend/app/services/dot_service.py), [`dot_errors.py`](file:///d:/New%20folder%20(3)/ai%20automation/backend/app/services/dot_errors.py) | Fail-fast execution layer (`run_dot`), strict error contracts (6 codes), zero silent fallbacks. |
| **Dot API Router** | [`backend/app/routers/dots.py`](file:///d:/New%20folder%20(3)/ai%20automation/backend/app/routers/dots.py) | Canonical `/api/dots` endpoints (registry metadata, authenticated dispatch). |
| **CLI Engine** | [`vibe_team.py`](file:///d:/New%20folder%20(3)/ai%20automation/vibe_team.py), [`backend/app/cli/vibe_team.py`](file:///d:/New%20folder%20(3)/ai%20automation/backend/app/cli/vibe_team.py) | Interactive terminal for 31 dots calling `run_dot()` in-process with automatic venv detection. |
| **Ingress Seam** | [`backend/app/services/ingress_dispatcher.py`](file:///d:/New%20folder%20(3)/ai%20automation/backend/app/services/ingress_dispatcher.py) | Single entry point converting REST, WhatsApp, Telegram, or Webhook payloads into domain `Lead` records. |
| **DAG Engine** | [`backend/app/graph/engine.py`](file:///d:/New%20folder%20(3)/ai%20automation/backend/app/graph/engine.py), [`nodes.py`](file:///d:/New%20folder%20(3)/ai%20automation/backend/app/graph/nodes.py) | 10-node deterministic state machine controlling lead progression. |
| **Builder & Verifier** | [`backend/app/services/project_builder.py`](file:///d:/New%20folder%20(3)/ai%20automation/backend/app/services/project_builder.py), [`backend/app/services/verification_runner.py`](file:///d:/New%20folder%20(3)/ai%20automation/backend/app/services/verification_runner.py) | Generates working applications, runs Playwright QA, generates Diataxis docs, and executes 13-point gates. |
| **Growth & SEO** | [`backend/app/services/growth/`](file:///d:/New%20folder%20(3)/ai%20automation/backend/app/services/growth/) | Generates `sitemap.xml`, `robots.txt`, GA4 tracking, and DOM responsiveness audits. |
| **Architecture Engine** | [`backend/app/services/architecture/`](file:///d:/New%20folder%20(3)/ai%20automation/backend/app/services/architecture/) | Performs AST depth analysis and outputs visual HTML reports. |
| **Multi-Tier LLM Cascade** | [`backend/app/services/llm_provider.py`](file:///d:/New%20folder%20(3)/ai%20automation/backend/app/services/llm_provider.py) | Fallback cascade: Ollama (`qwen3:4b`) $\to$ Groq Cloud $\to$ OpenRouter $\to$ DeepSeek $\to$ NVIDIA NIM $\to$ Bytez. |
