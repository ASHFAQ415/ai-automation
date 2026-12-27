# F.A.L.T.U — Project Documentary
## *Autonomous AI Lead-to-Sales & Project Builder Engine*

> **Author & Creator:** Mohd Ashfaq  
> **Document Type:** Technical Documentary / Research Reference  
> **Version:** 2.1.0 — Phase 8A Complete  
> **Date:** November 2026  
> **Repository:** `github.com/ASHFAQ415/ai-automation`

---

> **How to Use This Document**  
> This documentary is a full narrative record of the FALTU project: its origin, design decisions, architecture evolution, security hardening, and research directions. It is written to support academic paper writing, patent applications, investor briefings, and onboarding future contributors. Every section uses consistent terminology matching the codebase.

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)  
2. [Project Origin & Vision](#2-project-origin--vision)  
3. [Terminology Glossary](#3-terminology-glossary)  
4. [System Architecture](#4-system-architecture)  
5. [Core Components Deep Dive](#5-core-components-deep-dive)  
6. [The Dots Swarm — Multi-Agent Design](#6-the-dots-swarm--multi-agent-design)  
7. [The Lead-to-Cash Pipeline (DAG)](#7-the-lead-to-cash-pipeline-dag)  
8. [LLM Multi-Tier Fallback System](#8-llm-multi-tier-fallback-system)  
9. [Security Architecture](#9-security-architecture)  
10. [Engineering Phases — Timeline](#10-engineering-phases--timeline)  
11. [Reliability Engineering (Phase 8A)](#11-reliability-engineering-phase-8a)  
12. [Testing & Quality Gates](#12-testing--quality-gates)  
13. [Technology Stack](#13-technology-stack)  
14. [Project Statistics](#14-project-statistics)  
15. [Known Limitations & Future Work](#15-known-limitations--future-work)  
16. [Research Directions & Paper Outline](#16-research-directions--paper-outline)
17. [Acknowledgements](#17-acknowledgements)
18. [Appendices](#appendix-a--environment-variables-reference)

---

## 1. Executive Summary

**F.A.L.T.U** (*Fully Autonomous Lead-To-Utility*) is a **self-contained, locally-hosted AI consultancy engine** that accepts leads from any communication channel (Telegram, WhatsApp, web forms), qualifies them, generates invoices, gates payment, autonomously builds software deliverables, runs acceptance tests, and delivers the finished product — all without human intervention.

The system operates in two modes:

| Mode | Name | Description |
|:-----|:-----|:------------|
| **Mode A** | Autonomous Agency | Full Lead-to-Cash pipeline. Runs as a persistent background service. |
| **Mode B** | Vibe Coder CLI | Interactive terminal; human developer triggers slash commands to run specialist "Dot" agents on demand. |

**Core numbers at v2.1.0:**

| Metric | Value |
|:-------|:------|
| Registered Dot agents | 31 |
| Passing tests | 290 (0 failures) |
| Verification checks (Phase 8A) | 33/33 PASS |
| Total repository files | 12,624 |
| Python source files | 6,448 |
| Primary LLM | `qwen3:4b` on local Ollama (NVIDIA RTX 3050) |
| API backend | FastAPI + SQLite |
| Credential exposure after hardening | Zero |

---

## 2. Project Origin & Vision

### 2.1 The Problem

Solo developers and micro-agencies waste most of their time on **non-creative busywork**: responding to inquiries, generating quotes, chasing payments, writing boilerplate, running tests. This overhead prevents deep technical work and limits scalability to a single operator's bandwidth.

### 2.2 The Hypothesis

If a single machine can:
1. Listen on multiple channels simultaneously
2. Understand natural-language project requests
3. Execute the full sales-to-delivery pipeline autonomously
4. Generate and verify working software

…then a single person can run what appears to be a full software agency.

### 2.3 Design Philosophy

```
Principle 1: Every decision is audited.
Principle 2: Every write operation requires explicit approval.
Principle 3: The system fails loudly, never silently.
Principle 4: No credential ever touches a git commit.
Principle 5: Local compute first; cloud fallback second.
```

---

## 3. Terminology Glossary

Understanding FALTU requires precise vocabulary. These terms are used consistently across all source files, documentation, and tests.

| Term | Definition | Where Used |
|:-----|:-----------|:-----------|
| **Dot** | A named, config-driven specialist AI agent. Each Dot has a persona, skill set, model assignment, and tool list. | `dots_engine.py`, all test files |
| **Dots Engine** | The runtime router that selects the correct Dot for a user message using LLM intent classification. | `services/dots_engine.py` |
| **run_dot()** | The single canonical function through which ALL dot executions must pass. Enforces auth, telemetry, write-gating, and retry logic. | `services/dot_service.py` |
| **Dot Registry** | The in-memory dictionary mapping dot names to DotSpec objects, populated at startup. | `routers/dots.py`, `dots_engine.py` |
| **DotSpec** | A dataclass holding a Dot's config: name, persona, model, skills, tools, writes flag, dry_run flag. | `services/dots_engine.py` |
| **BlockDAG** | A Directed Acyclic Graph engine that orchestrates multi-step workflows with dependency resolution. | `graph/block_dag.py` |
| **Lead** | An incoming business inquiry from any channel. Modeled as a SQLite row with stage, status, metadata. | `models.py`, `routers/leads.py` |
| **Lead Stage** | Enum of pipeline stages: `new → qualified → quoted → invoiced → paid → building → delivered`. | `models.py` |
| **FALTU_AGENT_API_KEY** | The bearer token required to authenticate ALL API requests. 64-char random secret. | `config.py`, `dependencies.py` |
| **APPROVAL_SIGNING_KEY** | HMAC-SHA256 key used to mint and verify cryptographic approval tokens for write operations. | `services/approval_tokens.py` |
| **ApprovalToken** | A single-use, time-limited HMAC token binding a specific Dot, session, prompt, and scope. | `services/approval_tokens.py` |
| **Write Guardrail** | The enforcement layer that prevents any mutating Dot operation without a valid, unspent approval token. | `services/dot_service.py` |
| **Sandbox** | An isolated directory where Dot-generated code is staged before promotion to production. | `services/sandbox_manager.py` |
| **Promotion** | The operator-controlled act of copying verified sandbox content to a production destination with token verification and audit logging. | `cli/promote.py` |
| **Telemetry** | Automatic recording of every dot execution to the `dot_executions` SQLite table (start time, duration, success/failure). | `services/observability.py` |
| **TEST_MODE** | A boolean config flag that, when true in pytest only, enables test helpers. NEVER disables auth. | `config.py`, `dependencies.py` |
| **DOTS_EXECUTION_ENABLED** | Master circuit-breaker flag. When false, all dispatch calls return 503. Default: false. | `config.py` |
| **Ingress Dispatcher** | The component that routes incoming messages from any channel to the correct pipeline handler. | `services/ingress_dispatcher.py` |
| **ReAct Agent** | A Reasoning + Acting agent loop that calls tools iteratively until a task is solved. | `services/react_agent.py` |
| **Vibe Team** | The interactive CLI mode where the developer runs specialist Dots via slash commands. | `cli/vibe_team.py`, `vibe_team.bat` |
| **gstack** | The Garry Tan-inspired specialist role pipeline: Office Hours → CEO Review → Eng Review → Design Review → QA. | `services/dev_team_pipeline.py` |
| **SKILL.md** | A structured markdown file containing a Dot's workflow instructions, loaded at runtime. | `services/dots_engine.py` |
| **Phase 8A** | The reliability & security hardening phase: TEST_MODE defense, approval tokens, BlockDAG modularization, security scan gates. | `docs/STATUS.md` |
| **Hermes** | The underlying AI assistant infrastructure (open-source submodule) providing plugin/skill/MCP server architecture. | `hermes/` directory |
| **OpenAPI Schema** | Auto-generated 3.1.0 spec for all 111 KB of API endpoints. | `docs/openapi.json` |
| **secret_scanner.py** | A script that scans all committed files for credential patterns. Part of CI. | `backend/scripts/secret_scanner.py` |
| **d41692a** | SHA of the first public commit ("Initial commit for Hermes AI Automation Engine", Oct 10 2026). | Git history |

---

## 4. System Architecture

### 4.1 Top-Level System View

```mermaid
flowchart TD
    subgraph INGRESS["Ingress Channels"]
        TG["Telegram Bot\n@Preetikaa_bot"]
        WA["WhatsApp\nWebhook"]
        WF["Web Form\napi/contact.js"]
        CLI["Vibe Team CLI\nvibe_team.bat"]
    end

    subgraph CORE["FALTU Core Engine - FastAPI"]
        ID["Ingress Dispatcher\ningress_dispatcher.py"]
        DE["Dots Engine\ndots_engine.py"]
        RS["run_dot\ndot_service.py"]
        DAG["BlockDAG Orchestrator\ngraph/block_dag.py"]
    end

    subgraph DOTS["Dot Agents (31 Registered)"]
        D1["lead\nQualification"]
        D2["coder\nDeveloper"]
        D3["web_design\nUI/UX"]
        D4["growth\nMarketing"]
        D5["instagram\nSocial"]
        D6["reverse_eng\nAnalysis"]
        D7["spatial\nMapping"]
        D8["24 more Dots"]
    end

    subgraph LLM["LLM Cascade"]
        L1["Ollama Local\nqwen3:4b\nRTX 3050"]
        L2["Groq Cloud\nqwen3:8b-27b"]
        L3["Heuristics\nFallback"]
    end

    subgraph DATA["Data Layer"]
        DB["SQLite\nai_automation.db"]
        SB["Sandbox\nprojects/.sandbox"]
        MEM["Per-Dot Memory\nSQLite"]
    end

    subgraph SECURITY["Security Layer"]
        AUTH["Bearer Token\nAuth - 401"]
        AT["Approval Tokens\nHMAC-SHA256"]
        WG["Write Guardrail\nrun_dot"]
        AL["Audit Ledger\nSHA-256 chain"]
    end

    subgraph DELIVERY["Delivery"]
        PB["Project Builder\nproject_builder.py"]
        ACC["Acceptance Tests\n13-point gates"]
        NOT["Notifier\nTelegram/Email"]
    end

    TG & WA & WF --> ID
    CLI --> DE
    ID --> DE
    DE --> RS
    RS --> AUTH
    AUTH --> WG
    WG --> AT
    WG --> DAG
    DAG --> D1 & D2 & D3 & D4 & D5 & D6 & D7 & D8
    D1 & D2 & D3 & D4 --> L1
    L1 -->|fail| L2
    L2 -->|fail| L3
    RS --> DB
    PB --> SB
    SB --> DELIVERY
    DELIVERY --> NOT
    WG --> AL
```

### 4.2 Request Lifecycle — HTTP API

```mermaid
sequenceDiagram
    participant Client
    participant FastAPI
    participant Auth as Auth Check
    participant Flag as Flag Check
    participant Validator as Schema Validator
    participant RunDot as run_dot
    participant LLM as LLM Cascade
    participant DB as SQLite

    Client->>FastAPI: POST /api/dots/dispatch
    FastAPI->>Auth: Verify Bearer token
    Auth-->>FastAPI: 401 if no or wrong key
    FastAPI->>Flag: DOTS_EXECUTION_ENABLED?
    Flag-->>FastAPI: 503 if flag is off
    FastAPI->>Validator: Validate session_id and body
    Validator-->>FastAPI: 422 if bad input
    FastAPI->>RunDot: execute dot_name with payload
    RunDot->>DB: INSERT telemetry start row
    RunDot->>LLM: Call qwen3:4b via Ollama
    LLM-->>RunDot: Response text
    RunDot->>DB: UPDATE telemetry end row
    RunDot-->>FastAPI: 200 result JSON
    FastAPI-->>Client: 200 response
```

### 4.3 Approval Token Flow for Write Operations

```mermaid
sequenceDiagram
    participant Op as Operator
    participant CLI as approve.py CLI
    participant AT as approval_tokens.py
    participant DS as dot_service.py
    participant AL as Audit Ledger

    Op->>CLI: python -m app.cli.approve --dot coder --scope dot_write
    CLI->>AT: mint_token with scope, dot, session, prompt, ttl
    AT-->>Op: HMAC-SHA256 single-use token
    Op->>DS: POST /api/dots/dispatch with approval_id token
    DS->>AT: verify_and_consume token
    AT-->>DS: Valid - marks consumed
    DS->>AL: LOG WRITE_ALLOWED
    DS-->>Op: 200 execution result

    Note over AT: Second call with same token
    DS->>AT: verify_and_consume same token again
    AT-->>DS: FAIL - already consumed
    DS-->>Op: 403 ApprovalDenied
```

---

## 5. Core Components Deep Dive

### 5.1 Backend Application Structure

```
backend/
├── app/
│   ├── config.py          Settings (Pydantic), env-var loading, TEST_MODE flag
│   ├── database.py        SQLite connection, schema migration, WAL mode
│   ├── dependencies.py    FastAPI dependency injection: auth, rate limiting
│   ├── models.py          SQLAlchemy ORM: Lead, DotExecution, ApprovalToken, AuditLog
│   ├── schemas.py         Pydantic request/response schemas; SessionIdStr validator
│   │
│   ├── blocks/            Tool Blocks (atomic, testable tool functions)
│   │   ├── _base.py           BaseBlock ABC, registry, input/output contracts
│   │   ├── ai_search_blocks.py
│   │   ├── architecture_blocks.py
│   │   ├── db_blocks.py
│   │   ├── developer_blocks.py
│   │   ├── growth_blocks.py
│   │   ├── instagram_blocks.py
│   │   ├── mcp_blocks.py
│   │   ├── reverse_engineering_blocks.py
│   │   ├── spatial_blocks.py
│   │   └── web_design_blocks.py
│   │
│   ├── cli/               Operator CLIs (run out-of-process)
│   │   ├── approve.py         Mint approval tokens for write operations
│   │   ├── promote.py         Promote sandbox to production with token gate
│   │   └── vibe_team.py       Interactive Dot runner (Vibe Coder Mode B)
│   │
│   ├── graph/             Orchestration layer
│   │   ├── block_dag.py       BlockDAG, DAGNode, DAGEdge (Phase 8A: modularized)
│   │   ├── dag_engine.py      Compatibility shim (deprecated, emits warning)
│   │   ├── engine.py          workflow_graph: canonical lead orchestrator
│   │   ├── nodes.py           DAG node implementations for each pipeline stage
│   │   └── state.py           LeadState, pipeline state machine
│   │
│   ├── routers/           FastAPI route handlers
│   │   ├── approvals.py       /api/approvals - token management
│   │   ├── dots.py            /api/dots/* - canonical dot dispatch API
│   │   ├── faltu.py           /api/faltu - assistant chat endpoint
│   │   ├── graph.py           /api/graph/topology and /api/graph/state/{id}
│   │   ├── leads.py           /api/leads/*
│   │   ├── observability.py   /api/observability/dots
│   │   ├── payments.py        /api/payments/*
│   │   └── projects.py        /api/projects/*
│   │
│   └── services/          Business logic layer
│       ├── dot_service.py     run_dot(): THE single execution gateway
│       ├── dots_engine.py     Dot registry, intent classification, skill loading
│       ├── approval_tokens.py HMAC token mint/verify/consume
│       ├── approval_service.py DB-backed approval lifecycle
│       ├── ai_engine.py       call_llm() with retry and provider cascade
│       ├── llm_provider.py    Multi-provider abstraction: Ollama, Groq, OpenAI
│       ├── react_agent.py     ReAct loop: Reason, Act, Observe
│       ├── project_builder.py Autonomous code generation (1136 lines)
│       ├── sandbox_manager.py Isolated staging environment management
│       ├── telegram_bot.py    Full Telegram bot (886 lines, inline keyboards)
│       ├── observability.py   Telemetry aggregation and windowed statistics
│       ├── audit_logger.py    Immutable audit log with SHA-256 chain
│       ├── acceptance_tests.py 13-point automated acceptance gate
│       ├── growth/            Growth stack: SEO, analytics, syndication
│       ├── instagram/         Instagram content creation engine
│       └── web_design/        Web design dot with Playwright testing
│           └── skills/
│               ├── impeccable.py  Impeccable UI quality skill
│               ├── emil_motion.py Motion design skill (Emil Kowalski-inspired)
│               └── taste.py       Design taste calibration
```

### 5.2 Data Models (Entity Relationship)

```mermaid
erDiagram
    Lead {
        int id PK
        string channel
        string status
        string stage
        string contact_name
        string contact_email
        string project_description
        float quoted_price
        string invoice_id
        string payment_status
        datetime created_at
        datetime updated_at
        json metadata
    }

    DotExecution {
        int id PK
        string dot_name
        string session_id
        datetime started_at
        float duration_ms
        bool success
        string error_code
        json input_summary
    }

    ApprovalToken {
        int id PK
        string token_id
        string scope
        string dot_name
        string session_id
        string prompt_hash
        datetime expires_at
        bool consumed
        datetime consumed_at
    }

    AuditLog {
        int id PK
        string event_type
        string dot_name
        string session_id
        json before_state
        json after_state
        string sha256_chain
        datetime created_at
    }

    Lead ||--o{ DotExecution : "triggers"
    ApprovalToken ||--o| AuditLog : "authorizes"
```

---

## 6. The Dots Swarm — Multi-Agent Design

### 6.1 What is a Dot?

A **Dot** is the fundamental unit of intelligent work in FALTU. Each Dot is:

- **Named:** A unique slug like `lead`, `coder`, `web_design`
- **Persona-driven:** A system prompt defining expertise, voice, and constraints
- **Skill-equipped:** Optionally loads a `SKILL.md` workflow at runtime
- **Model-assigned:** Can use a different LLM than other Dots
- **Tool-wired:** Has access to a specific subset of the 10 Block categories
- **Write-aware:** Declares `writes: bool` to trigger approval gating

### 6.2 Dot Categories

```mermaid
flowchart TD
    subgraph SALES["Sales and Lead Management"]
        lead["lead - Qualification"]
        outreach["outreach - Cold contact"]
        followup["followup - Follow-up sequences"]
        invoice["invoice - Quote generation"]
    end

    subgraph BUILD["Build and Code"]
        coder["coder - General development"]
        developer["developer - Full-stack builder"]
        reverse_eng["reverse_eng - Binary analysis"]
        architect["architect - System design"]
    end

    subgraph DESIGN["Design and UX"]
        web_design["web_design - UI/UX generation"]
        spatial["spatial - Mapping and GIS"]
        figma["figma - Design systems"]
    end

    subgraph CONTENT["Content and Growth"]
        instagram["instagram - Social media"]
        growth["growth - SEO and analytics"]
        content["content - Writing"]
        seo["seo - Search optimization"]
    end

    subgraph OPS["Operations and DevOps"]
        ops["ops - DevOps and infra"]
        security["security - Vulnerability audit"]
        qa["qa - Quality assurance"]
        deploy["deploy - Deployment"]
    end

    subgraph RESEARCH["Research and Analysis"]
        research["research - Web research"]
        mcp["mcp - MCP tool use"]
        db["db - Database queries"]
        ai_search["ai_search - AI-powered search"]
    end

    subgraph SPECIALIST["Specialist Autonomous"]
        react_agent["react_agent - ReAct loop"]
        autopilot["autopilot - Autonomous tasks"]
        self_improve["self_improve - Self-improvement"]
        scheduler["scheduler - Task scheduling"]
        skill_manager["skill_manager - Skill loading"]
        context7["context7 - Doc research"]
        payment["payment - Payment processing"]
    end
```

### 6.3 Dot Execution Flow

```mermaid
flowchart TD
    INPUT["User Message\nsession_id and dot_name"] --> ROUTE

    ROUTE["Dots Engine\nIntent Classification"]

    ROUTE -->|"Fast-path keyword match"| FAST["Direct dispatch under 5ms"]
    ROUTE -->|"LLM classification ambiguous input"| LLM_CLASS["qwen3:4b classifier call"]
    LLM_CLASS --> DOTSEL["Dot selected"]
    FAST --> DOTSEL

    DOTSEL --> LOAD["Load DotSpec plus SKILL.md workflow"]
    LOAD --> PERSONA["Assemble persona plus tools plus memory context"]
    PERSONA --> REACT["ReAct Agent Loop\nReason then Act then Observe"]

    REACT -->|"Tool call"| BLOCKS["Block Execution\n10 categories"]
    BLOCKS --> REACT
    REACT -->|"Done"| RESPONSE["Final response"]
    RESPONSE --> TEL["Write telemetry\ndot_executions table"]
    TEL --> AUDIT["Audit log if write operation"]
```

---

## 7. The Lead-to-Cash Pipeline (DAG)

The pipeline is a **linear-with-branches Directed Acyclic Graph** where each node is an async Python function. Failed nodes do not advance the stage; they emit structured error codes and trigger retry logic.

```mermaid
flowchart TD
    START(["Lead Arrives\nChannel: Telegram/WA/Web"]) --> NEW

    NEW["Stage: new\nStore contact info\nRaw classification"] --> QUALIFY

    QUALIFY{"Qualification Node\nlead Dot\nIs this a real project?"}
    QUALIFY -->|"Not qualified"| REJECT["Stage: rejected\nPolite decline\nNotify lead"]
    QUALIFY -->|"Qualified"| QUOTED

    QUOTED["Stage: quoted\nWeb research via react Dot\nScope analysis\nPrice calculation\nGenerate invoice PDF"] --> INVOICED

    INVOICED["Stage: invoiced\nSend invoice via\nTelegram or Email\nSet payment deadline"] --> PAYMENT_GATE

    PAYMENT_GATE{"Payment Gateway\nStripe or Razorpay\nWebhook confirmation"}
    PAYMENT_GATE -->|"Pending"| PAYMENT_GATE
    PAYMENT_GATE -->|"Paid"| BUILDING

    BUILDING["Stage: building\nProject Builder with coder Dot\nCode generation\nSandbox execution\n13-point acceptance tests\nPlaywright UI testing"] --> VERIFY

    VERIFY{"Acceptance Gate\n13 deterministic checks\nAll must pass"}
    VERIFY -->|"Fail"| REBUILD["Retry build\nFix specific failures\nMax 3 attempts"]
    REBUILD --> VERIFY
    VERIFY -->|"All 13 PASS"| DELIVER

    DELIVER["Stage: delivered\nCloudflare Tunnel\nLive URL generation\nNotify lead\nStore deliverable"] --> CLOSE

    CLOSE(["Pipeline Complete\nAudit record sealed\nDB entry finalized"])
```

### 7.1 Lead State Machine

```mermaid
stateDiagram-v2
    [*] --> new : Lead arrives
    new --> qualified : Qualification PASS
    new --> rejected : Qualification FAIL
    qualified --> quoted : Price computed
    quoted --> invoiced : Invoice sent
    invoiced --> paid : Payment confirmed
    paid --> building : Builder started
    building --> verification : Code generated
    verification --> delivered : All 13 gates PASS
    verification --> building : Gate failure retry
    building --> failed : Max retries exceeded
    delivered --> [*] : Pipeline closed
    rejected --> [*] : Lead archived
    failed --> [*] : Error logged
```

---

## 8. LLM Multi-Tier Fallback System

FALTU uses a **three-tier cascade** that prioritizes local privacy and falls back to cloud when needed.

```mermaid
flowchart LR
    REQ["LLM Request\ncall_llm()"] --> T1

    subgraph T1["Tier 1 Local Primary"]
        OLLAMA["Ollama\nqwen3:4b\nRTX 3050 GPU\nPort 11434"]
    end

    subgraph T2["Tier 2 Cloud Fallback"]
        GROQ["Groq Cloud\nqwen3:8b and 27b\nFree tier"]
    end

    subgraph T3["Tier 3 Heuristic Last Resort"]
        HEURISTIC["Rule-based\nResponse Templates\nNo LLM required"]
    end

    T1 -->|"Success"| RESP["Response"]
    T1 -->|"Timeout or Error"| T2
    T2 -->|"Success"| RESP
    T2 -->|"Quota or Error"| T3
    T3 --> RESP
```

### 8.1 Provider Configuration Table

| Provider | Model | Context Window | Speed | Privacy | Cost |
|:---------|:-------|:---------------|:------|:--------|:-----|
| Ollama (local) | `qwen3:4b` | 32K tokens | 1–3 seconds | Full local | Zero |
| Groq Cloud | `qwen/qwen3-8b-27b` | 128K tokens | 0.3 seconds | Cloud | Free tier |
| OpenAI | `gpt-4o-mini` | 128K tokens | 1 second | Cloud | Paid |
| Heuristics | Rule-based | — | Under 10ms | Full local | Zero |

---

## 9. Security Architecture

### 9.1 Defense-in-Depth Model

```mermaid
flowchart TD
    REQ["Incoming Request"] --> L1

    subgraph L1["Layer 1 Network"]
        L1A["CORS Policy\nOrigin whitelist"]
        L1B["Rate Limiting\n20 req/min sliding window"]
    end

    subgraph L2["Layer 2 Authentication"]
        L2A["Bearer Token\nFALTU_AGENT_API_KEY\n64-char CSPRNG\nconstant-time compare"]
        L2B["401 on missing or wrong key"]
    end

    subgraph L3["Layer 3 Authorization"]
        L3A["DOTS_EXECUTION_ENABLED\ncircuit breaker flag"]
        L3B["503 when disabled"]
    end

    subgraph L4["Layer 4 Input Validation"]
        L4A["SessionIdStr regex\na-z A-Z 0-9 underscore dash 8 to 64 chars"]
        L4B["Pydantic schema\nstrict types"]
        L4C["422 on bad input"]
    end

    subgraph L5["Layer 5 Write Authorization"]
        L5A["ApprovalToken required\nfor writes true Dots"]
        L5B["HMAC-SHA256 signed\nSingle-use TTL-bound"]
        L5C["Scope-locked to\ndot plus session plus prompt"]
        L5D["403 on missing or consumed token"]
    end

    subgraph L6["Layer 6 Audit"]
        L6A["Immutable audit log\nSHA-256 chain"]
        L6B["Events: WRITE_ALLOWED\nWRITE_DENIED\nWRITE_DRY_RUN"]
    end

    L1 --> L2 --> L3 --> L4 --> L5 --> L6 --> EXEC["Dot Execution"]
```

### 9.2 Security Checks Passing — Phase 8A

| Check ID | Category | Description | Result |
|:---------|:---------|:------------|:-------|
| S1 | Key hygiene | No literal key in `compare_digest()` | PASS |
| S2 | Config | `FALTU_AGENT_API_KEY` default is empty | PASS |
| S3 | Frontend | No default key fallback in JS or HTML | PASS |
| S4 | Scanner | Secret scanner has no substring skip list | PASS |
| S5 | CI | All CI steps are blocking, no `continue-on-error` | PASS |
| S6 | Architecture | No app code imports deprecated `dag_engine` | PASS |
| S7 | Promotion | Promote CLI has production callers | PASS |
| S8 | Tokens | Token minting only in allowed files | PASS |
| S9 | Env hygiene | All 3 keys are 64 characters each | PASS |
| S10 | Git | No staged `.env`, `.db`, or `.coverage` files | PASS |
| S11 | .gitignore | Covers secrets and state files | PASS |
| S12 | Tests | All new test files exist | PASS |

---

## 10. Engineering Phases — Timeline

```mermaid
flowchart LR
    P0["Phase 0\nOct 10 2026\nInitial Commit\nd41692a\nHermes Engine\n86 files"] --> P1

    P1["Phase 1\nFail-Fast\nService Layer\nrun_dot function\n6 error codes\nCRM fallback deleted"] --> P2

    P2["Phase 2\nCanonical HTTP Contract\n/api/dots endpoints\nAuth 401\nFlag 503\nValidation 422"] --> P3

    P3["Phase 3\nTelemetry\ndot_executions table\np50 p95 latency\nerror_rate"] --> P4

    P4["Phase 4\nOne Orchestrator\nworkflow_graph canonical\nRetry logic\nTimeout 120s"] --> P5

    P5["Phase 5\nWrite Guardrails\nwrites flag\ndry_run default\nApproval service\nRate limiting"] --> P6

    P6["Phase 6\nTests and CI\n290 tests\nGitHub Actions\nSemgrep and Trivy"] --> P7

    P7["Phase 7\nDeployment\nCloudflare Tunnel\nWindows Service\nRuntime docs"] --> P8A

    P8A["Phase 8A\nNov 4 2026\nSecurity Hardening\nApproval Tokens\nBlockDAG Module\nScan Gates\n33 of 33 PASS"]
```

### 10.1 Commit Timeline

| Commit SHA | Date | Message | Key Changes |
|:-----------|:-----|:--------|:------------|
| `d41692a` | Oct 10 2026 | Initial commit for Hermes AI Automation Engine | 86 files, full initial codebase, 12,624 total files |
| `07f8526` | Oct 2026 | Baseline checkpoint | Pre-reliability audit snapshot |
| `ecb3d85` | Nov 4 2026 | feat(reliability): single dot service, authenticated routes, telemetry, write guardrails, signed approvals, tests | 155 files, 26,690 insertions |
| `c25fdf0` | Nov 4 2026 | docs: decisions, status, audit records | 40 doc files, ADR-001 through ADR-003 |
| `95011cc` | Nov 4 2026 | chore(web): remove default API key fallbacks | 9 frontend files cleaned |
| `8a4a6db` | Nov 4 2026 | chore(scripts): launcher updates | 8 launcher scripts |

---

## 11. Reliability Engineering (Phase 8A)

Phase 8A was a focused hardening sprint driven by a formal reliability audit. All 11 tasks were completed and verified in a single day.

### 11.1 Tasks Completed

| Task | Problem Solved | Key File(s) | Test File(s) |
|:-----|:---------------|:------------|:-------------|
| Task 1 | Telemetry endpoint missing `count` key | `routers/observability.py` | `test_dot_observability_contract.py` |
| Task 2 | Block registry smoke test using wrong sample inputs | `tests/test_blocks_registry.py` | `test_blocks_registry.py` |
| Task 3 | LLM provider mock cascade not reaching mock | `services/llm_provider.py` | `test_llm_provider.py` |
| Task 4 | `session_id` validation only in HTTP layer, not service | `services/session_ids.py`, `schemas.py` | `test_session_id_validation.py` |
| Task 5 | `TEST_MODE=True` could bypass auth outside pytest | `config.py`, `dependencies.py`, `conftest.py` | `test_test_mode_guard.py`, `test_api_auth.py` |
| Task 6 | In-memory approval token set, not cryptographic | `services/approval_tokens.py`, `services/approval_service.py`, `cli/approve.py` | `test_approval_tokens.py`, `test_dot_guardrails.py` |
| Task 7 | Sandbox promotion had no production caller | `cli/promote.py` | `test_sandbox_promotion.py` |
| Task 8 | `BlockDAG` lived in deprecated `dag_engine.py` | `graph/block_dag.py`, `graph/dag_engine.py` | `test_block_dag_module.py` |
| Task 9 | Bandit B104 and B108, Ruff errors, Semgrep and Trivy not blocking | `config.py`, `services/verification_sandbox.py`, `.github/workflows/ci.yml` | G1 through G5 gates |
| Task 10 | Docs and audit records not committed | `docs/decisions/`, `docs/STATUS.md` | Manual review |
| Task 11 | Atomic git commits with hygiene checks | 4 clean commits | `verify_8a.ps1 S10 S11` |

### 11.2 Final Verification Table — 33 of 33 PASS

| Check | Description | Result |
|:------|:------------|:-------|
| S1 | No literal key in compare_digest | PASS |
| S2 | Agent key default is empty | PASS |
| S3 | Frontend has no default key fallback | PASS |
| S4 | Scanner has no substring skip list | PASS |
| S5 | All CI steps block on failure | PASS |
| S6 | No deprecated dag_engine import in app code | PASS |
| S7 | Promotion CLI has 3 production callers | PASS |
| S8 | Token minting only in approved files | PASS |
| S9 | All keys are 64 chars: api=64, agent=64, signing=64 | PASS |
| S10 | Zero forbidden staged paths | PASS |
| S11 | .gitignore covers secrets and state | PASS |
| S12 | All new test files present | PASS |
| P1a | DOTS_EXECUTION_ENABLED default is False | PASS |
| P1b | TEST_MODE default is False | PASS |
| P2 | No key returns 401 | PASS |
| P2 | Wrong key returns 401 | PASS |
| P2 | Old literal key returns 401 | PASS |
| P2 | Valid key returns 200 | PASS |
| P3 | Observability count matches total_executions | PASS |
| P4a | Bad session_id in HTTP returns 422 | PASS |
| P4b | Bad session_id in service does not reach execution | PASS |
| P5 | TEST_MODE does not bypass auth | PASS |
| P6a | In-memory token set removed | PASS |
| P6b | register_approved_token function removed | PASS |
| P6c | Unsigned token is rejected | PASS |
| T1 | Full pytest suite: 290 passed | PASS |
| T2 | LLM provider test without ambient keys | PASS |
| T3 | Secret scanner: PASS No leaked credentials found | PASS |
| G1 | Ruff linter exit 0 | PASS |
| G2 | Bandit security scanner exit 0 | PASS |
| G3 | Semgrep custom rules exit 0 | PASS |
| G4 | Trivy CVE scanner exit 0 | PASS |
| G5 | Python compile check exit 0 | PASS |

---

## 12. Testing & Quality Gates

### 12.1 Test Coverage by Domain

| Domain | Test File | Tests | Status |
|:-------|:----------|:------|:-------|
| Dot service layer | `test_dot_service.py` | 8 | All pass |
| HTTP auth enforcement | `test_api_auth.py` | 6 | All pass |
| Approval tokens | `test_approval_tokens.py` | 7 | All pass |
| Write guardrails | `test_dot_guardrails.py` | 6 | All pass |
| Session ID validation | `test_session_id_validation.py` | 5 | All pass |
| TEST_MODE guard | `test_test_mode_guard.py` | 4 | All pass |
| Observability contract | `test_dot_observability_contract.py` | 3 | All pass |
| Telemetry | `test_dot_telemetry.py` | 4 | All pass |
| BlockDAG module | `test_block_dag_module.py` | 4 | All pass |
| Sandbox promotion | `test_sandbox_promotion.py` | 5 | All pass |
| Phase 1 through 9 regression | 9 phase test files | 50+ | All pass |
| Dot smoke tests | 10 dot-specific test files | 60+ | All pass |
| **TOTAL** | **48 test files** | **290** | **0 failures** |

### 12.2 CI Pipeline Architecture

```mermaid
flowchart LR
    PUSH["Developer Push\nto main branch"] --> CI

    subgraph CI["GitHub Actions CI Pipeline"]
        S1["Step 1\nRuff Lint\n--select E9,F backend\nBlocks on failure"]
        S2["Step 2\nBandit Security\n--severity high\nBlocks on failure"]
        S3["Step 3\nPytest Suite\n290 tests\nBlocks on failure"]
        S4["Step 4\nSemgrep\ncustom rules\nBlocks on failure"]
        S5["Step 5\nTrivy\nCVE scan\nBlocks on failure"]
    end

    S1 --> S2 --> S3 --> S4 --> S5
    S5 -->|"All green"| MERGE["Merge allowed"]
    S1 & S2 & S3 & S4 & S5 -->|"Any red"| BLOCK["Merge blocked"]
```

---

## 13. Technology Stack

### 13.1 Backend Stack

| Layer | Technology | Version | Purpose |
|:------|:-----------|:--------|:--------|
| Framework | FastAPI | 0.111+ | Async HTTP API |
| ORM | SQLAlchemy | 2.0 | Database models |
| Database | SQLite WAL mode | 3.x | Persistence and telemetry |
| Validation | Pydantic v2 | 2.x | Schema validation |
| LLM Client | Ollama Python SDK | latest | Local LLM calls |
| Testing | Pytest + pytest-asyncio | 8.x | Full test suite |
| Linting | Ruff | 0.7+ | Fast Python linter |
| Security Scan | Bandit | 1.8+ | Python security |
| SAST | Semgrep | 1.183.0 | Custom rule scanning |
| CVE Scan | Trivy | 0.76.1 | Vulnerability scanning |
| Telegram | python-telegram-bot | 20.x | Bot integration |
| HTTP Client | HTTPX | 0.27+ | Async HTTP |
| Process | Uvicorn | 0.30+ | ASGI server |

### 13.2 Frontend Stack

| Component | Technology | File |
|:----------|:-----------|:-----|
| Main Dashboard | Vanilla HTML/JS + Tailwind | `frontend/brain_hub.html` |
| Command Center | Vanilla HTML/JS | `frontend/command_center.html` |
| 3D Orbital Graph | Three.js + WebGL | `frontend/orbital_3d_graph.html` |
| Landing Page | HTML + CSS | `index.html` |
| Contact API | Vercel Serverless | `api/contact.js` |

### 13.3 Infrastructure

| Component | Technology | Notes |
|:----------|:-----------|:------|
| Local GPU | NVIDIA GeForce RTX 3050 | Runs Ollama LLM |
| LLM Server | Ollama | Port 11434 |
| API Server | FastAPI/Uvicorn | Port 8000 |
| Tunnel | Cloudflare Tunnel | Exposes local server publicly |
| Deployment | Vercel for frontend | Static frontend hosting |
| CI/CD | GitHub Actions | Auto-runs on push |
| Windows Service | NSSM/BAT | `run_system.bat` |
| AI Assistant Infra | Hermes submodule | Plugin/MCP/skill architecture |

---

## 14. Project Statistics

### 14.1 Codebase Scale

| Metric | Value |
|:-------|:------|
| Total files | 12,624 |
| Python files | 6,448 |
| TypeScript files | 2,769 |
| Markdown documentation files | 2,024 |
| JavaScript files | 1,116 |
| Test files | 48 |
| Approximate lines of Python | 65,000+ |
| Largest single file | `telegram_bot.py` at 886 lines |
| Most complex service | `project_builder.py` at 1,136 lines |
| Initial commit files | 86 |
| Phase 8A additions | 155 files, 26,690 insertions |

### 14.2 API Surface

| Category | Endpoint Count | Description |
|:---------|:--------------|:------------|
| Dot endpoints | 4 | GET list, GET detail, POST dispatch, POST chat |
| Lead endpoints | 8 | CRUD plus stage transitions |
| Payment endpoints | 6 | Stripe/Razorpay webhooks plus status |
| Observability endpoints | 3 | Telemetry, health, stats |
| Graph endpoints | 2 | Topology plus state |
| Project endpoints | 5 | Build, status, artifacts |
| Total endpoints | 40+ | Full REST API |
| OpenAPI schema size | 111 KB | Auto-generated 3.1.0 |

### 14.3 Quality Metrics at Phase 8A Completion

| Metric | Value |
|:-------|:------|
| Test pass rate | 100 percent — 290 of 290 |
| Security checks | 33 of 33 PASS |
| Credential exposure in d41692a | Zero — scanner PASS |
| DB integrity | Byte-identical SHA-256 verified |
| Ruff lint errors | Zero after fixing 172 |
| Bandit high/critical findings | Zero |
| Trivy CVEs in app code | Zero |
| Semgrep violations | Zero |

---

## 15. Known Limitations & Future Work

### 15.1 Current Limitations

| ID | Limitation | Severity | Context |
|:---|:-----------|:---------|:--------|
| L1 | Multi-agent readiness not achieved | High | Requires Phase 8B: task runtime over `run_dot()` |
| L2 | Sandbox promotion has no live production workflow | High | CLI exists; no live CI deployment pipeline yet |
| L3 | Payment integration is mock only | Medium | `payment_service.py` returns mock URLs |
| L4 | WhatsApp provider is not production-wired | Medium | Webhook registered but not live |
| L5 | Figma integration is placeholder | Medium | `figma_provider.py` has stub methods |
| L6 | Ollama requires local GPU presence | Low | Groq fallback works without GPU |
| L7 | SQLite not suitable for concurrent scale | Low | Fine for single-operator; needs PostgreSQL at scale |
| L8 | No horizontal scaling | Low | Single-process design by intent |

### 15.2 Proposed Phase 8B: Task Runtime

```mermaid
flowchart TD
    P8B["Phase 8B: Task Runtime"] --> B1

    B1["B1: Task Queue\nAsyncio-based task manager\nover run_dot function\nPriority plus cancellation"] --> B2

    B2["B2: Multi-Agent Coordination\nDot-to-Dot delegation\nShared context bus\nParallel execution"] --> B3

    B3["B3: Persistent Sessions\nSession state in SQLite\nResume after system restart"] --> B4

    B4["B4: Live Approval Gate UI\nTelegram inline keyboard\nfor write authorization"] --> B5

    B5["B5: Production Promotion\nCI-integrated sandbox to prod\nwith automatic rollback"]
```

### 15.3 Scalability Roadmap

| Phase | Action | Expected Outcome |
|:------|:-------|:----------------|
| Phase 9 | Replace SQLite with PostgreSQL | Concurrent access, horizontal scale |
| Phase 10 | Kubernetes deployment | Multi-instance, auto-scaling |
| Phase 11 | Model fine-tuning | Domain-specific qwen3 fine-tune on lead data |
| Phase 12 | Federated Dots | Dots running on separate machines |
| Phase 13 | Public API | Metered SaaS offering |

---

## 16. Research Directions & Paper Outline

### 16.1 Novel Contributions

#### Contribution 1: Config-Driven Specialist Agent Swarms

Instead of a monolithic LLM, FALTU uses **31 lightweight, config-driven specialist agents** (Dots), each with a focused persona and tool set. This enables sub-problem decomposition at the agent level, independent model assignment per domain, and parallelism without shared mutable state.

**Research question:** Does specialization of small LLMs via system-prompt engineering and tool restriction outperform a single generalist large LLM on domain-specific tasks?

#### Contribution 2: Cryptographic Write Authorization for Autonomous Agents

FALTU introduces a novel **single-use HMAC-SHA256 approval token** scheme binding every write operation to a specific Dot, session, prompt, scope, and TTL. No approval token means no mutation.

**Research question:** Can cryptographic, single-use authorization tokens replace human-in-the-loop approval workflows for autonomous agent systems without sacrificing auditability?

#### Contribution 3: Immutable SHA-256 Audit Chain for Agent Actions

Every mutating agent action writes a tamper-evident audit record where each entry includes the SHA-256 hash of the previous entry, forming an immutable chain analogous to a blockchain audit trail.

**Research question:** Is a local append-only SHA-256 audit chain sufficient for regulatory compliance of autonomous AI actions in a micro-business context?

#### Contribution 4: Tiered LLM Fallback with Privacy Preservation

The local-first cascade (Local GPU → Cloud → Heuristics) keeps sensitive business data on-premises by default, falling back to cloud only when local capacity is exhausted.

**Research question:** What is the performance cost of privacy-preserving local LLM deployment versus cloud LLM in an agentic workflow?

#### Contribution 5: TEST_MODE Defense-in-Depth

Traditional test harnesses disable security for testability. FALTU's `TEST_MODE` flag does NOT disable auth — it only enables test-specific helpers. Auth is always enforced, eliminating the "test backdoor" anti-pattern.

**Research question:** Can production-equivalent security be maintained in automated test environments without sacrificing test completeness?

### 16.2 Suggested Paper Structure

```
Title: F.A.L.T.U: A Config-Driven Multi-Agent Architecture for
       Autonomous Software Delivery with Cryptographic Write Authorization

Abstract (250 words)

1. Introduction
   1.1 The Micro-Agency Problem
   1.2 Hypothesis and Contributions
   1.3 Paper Organization

2. Related Work
   2.1 Multi-Agent LLM Systems: AutoGPT, BabyAGI, CrewAI
   2.2 Agentic Workflow Frameworks: LangGraph, Autogen
   2.3 Autonomous Software Engineering: Devin, SWE-bench
   2.4 Agent Authorization and Safety

3. System Architecture
   3.1 The Dots Swarm Design
   3.2 The Lead-to-Cash DAG Pipeline
   3.3 Ingress Channels and Dispatcher
   3.4 LLM Cascade and Provider Abstraction

4. Security Model
   4.1 Defense-in-Depth Layers
   4.2 Cryptographic Write Authorization via Approval Tokens
   4.3 Immutable Audit Chain
   4.4 TEST_MODE Defense-in-Depth

5. Reliability Engineering
   5.1 Telemetry and Observability
   5.2 BlockDAG Orchestration
   5.3 Retry Logic and Circuit Breakers
   5.4 Formal Verification Gates (verify_8a.ps1)

6. Evaluation
   6.1 Test Suite Results: 290 tests, 0 failures
   6.2 Security Scan Results: 33 of 33 PASS
   6.3 LLM Latency Benchmarks: Ollama vs Groq
   6.4 End-to-End Lead Delivery Time

7. Limitations and Future Work
   7.1 Current Limitations
   7.2 Phase 8B: Task Runtime
   7.3 Scaling to Multi-Operator Use

8. Conclusion

References
Appendix A: Full API Surface
Appendix B: Dot Registry - 31 Dots
Appendix C: verify_8a.ps1 Verification Output
```

### 16.3 Key Citations to Build On

| Topic | Suggested Reference |
|:------|:-------------------|
| Multi-agent LLM | "AutoGPT: An Autonomous GPT-4 Experiment" (2023) |
| Agent safety | "Constitutional AI: Harmlessness from AI Feedback" (Anthropic 2022) |
| ReAct agents | "ReAct: Synergizing Reasoning and Acting in LLMs" (Yao et al. 2022) |
| Agentic workflows | "LangGraph: Building Stateful Multi-Actor Applications" (LangChain 2024) |
| Autonomous software | "SWE-bench: Can Language Models Resolve Real-World GitHub Issues?" (2024) |
| Small LLM efficiency | "Qwen Technical Report" (Alibaba 2024) |
| Local LLM deployment | "Ollama: Local Large Language Models" (2023) |

---

## 17. Acknowledgements

**Creator and Sole Engineer:** Mohd Ashfaq (`sonuashfaq41@gmail.com`)

**AI Assistants Used During Development:**

- Google Antigravity (Gemini 2.0/2.5) — primary coding assistant throughout development
- Claude Sonnet 4.6 — reliability audit execution and documentary writing

**Open Source Foundations Used:**

- **Hermes** — AI assistant infrastructure (submodule at `hermes/`)
- **FastAPI** — web framework
- **SQLAlchemy** — ORM
- **Ollama** — local LLM runtime
- **Qwen3** — primary language model (Alibaba Cloud)
- **Pydantic** — data validation
- **Pytest** — testing framework
- **Semgrep** — static analysis
- **Trivy** — vulnerability scanning

**Hardware:**

- Local development machine with NVIDIA GeForce RTX 3050 for Ollama GPU inference

---

## Appendix A — Environment Variables Reference

| Variable | Required | Default | Description |
|:---------|:---------|:--------|:------------|
| `FALTU_AGENT_API_KEY` | Yes | empty | Bearer token for all API requests. 64-char CSPRNG. |
| `APPROVAL_SIGNING_KEY` | Yes | empty | HMAC key for approval tokens. 64-char CSPRNG. |
| `API_SECRET_KEY` | Yes | empty | Legacy session secret. Must be rotated. |
| `DOTS_EXECUTION_ENABLED` | No | false | Master circuit breaker for dot dispatch. |
| `TEST_MODE` | No | false | Enables test helpers ONLY inside pytest. Never disables auth. |
| `TELEGRAM_BOT_TOKEN` | No | empty | Telegram bot API token. |
| `TELEGRAM_CHAT_ID` | No | empty | Authorized Telegram user ID. |
| `GROQ_API_KEY` | No | empty | Fallback LLM cloud provider key. |
| `OLLAMA_BASE_URL` | No | `http://localhost:11434` | Local Ollama endpoint. |
| `HOST` | No | `127.0.0.1` | Server bind address. Never use `0.0.0.0` in production. |
| `PORT` | No | `8000` | Server port. |
| `DATABASE_URL` | No | `sqlite:///./ai_automation.db` | SQLite connection string. |

---

## Appendix B — All 31 Dots Registry Summary

| # | Dot Name | Writes | Primary Skill | Deployment Tier |
|:--|:---------|:-------|:-------------|:----------------|
| 1 | `lead` | No | Lead qualification and scoring | Local |
| 2 | `outreach` | No | Cold email and message drafting | Local |
| 3 | `followup` | No | Follow-up sequence generation | Local |
| 4 | `invoice` | Yes | Quote and invoice PDF generation | Local |
| 5 | `coder` | Yes | General code generation | Local |
| 6 | `developer` | Yes | Full-stack project building | Local |
| 7 | `reverse_eng` | No | Binary and API reverse engineering | Local |
| 8 | `architect` | No | System design and ADR writing | Local |
| 9 | `web_design` | Yes | HTML/CSS/JS UI generation with Playwright testing | Local |
| 10 | `spatial` | No | GIS and mapping tasks | Local |
| 11 | `figma` | No | Figma design system queries | Local |
| 12 | `instagram` | Yes | Instagram content creation engine | Local |
| 13 | `growth` | No | Growth strategy and SEO | Local |
| 14 | `content` | Yes | Long-form content writing | Local |
| 15 | `seo` | No | SEO analysis and keywords | Local |
| 16 | `ops` | Yes | DevOps and infrastructure | Local |
| 17 | `security` | No | Vulnerability assessment and OWASP audit | Local |
| 18 | `qa` | No | Test plan and test generation | Local |
| 19 | `deploy` | Yes | Deployment configuration generation | Local |
| 20 | `research` | No | Web research and synthesis | Local |
| 21 | `mcp` | No | MCP tool execution | Local |
| 22 | `db` | No | Database query and analysis | Local |
| 23 | `ai_search` | No | AI-powered search | Local |
| 24 | `react_agent` | Yes | ReAct reasoning and acting loop | Local |
| 25 | `autopilot` | Yes | Autonomous multi-step task execution | Local |
| 26 | `self_improve` | Yes | System self-improvement analysis | Local |
| 27 | `scheduler` | No | Task scheduling and calendar management | Local |
| 28 | `skill_manager` | No | Skill loading and SKILL.md management | Local |
| 29 | `context7` | No | Documentation deep research | Local |
| 30 | `payment` | No | Payment status and processing | Local |
| 31 | `faltu_assistant` | No | General assistant fallback | Local |

---

## Appendix C — Architecture Decision Records Index

| ADR | Title | Decision |
|:----|:------|:---------|
| ADR-001 | CLI and Flags | In-process CLI dispatch; `DOTS_EXECUTION_ENABLED` flag as circuit breaker |
| ADR-002 | Orchestrator Selection | `workflow_graph` is the single canonical orchestrator; `dag_engine.py` deprecated |
| ADR-003 | Lint Scope | Ruff `--select E9,F` applied to `backend/` only in CI gate |

---

*End of F.A.L.T.U Project Documentary*  
*Generated: November 4, 2026 | Phase 8A Complete | FALTU v2.1.0*  
*Creator: Mohd Ashfaq | AI Assistant: Antigravity (Google Deepmind)*
