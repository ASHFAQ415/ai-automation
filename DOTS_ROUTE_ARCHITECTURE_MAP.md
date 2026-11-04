# Dots Route Architecture Map & Integration Review

This document maps the actual dot architecture, the runtime entry points, and the integration gaps between the documented swarm behavior and the real application routes.

## 1) Executive Summary

The repository has a real multi-dot architecture centered on `backend/app/services/dots_engine.py`, but the integration is split across three different layers:

1. CLI slash-command layer
2. Graph/topology inspection layer
3. FastAPI router layer for business workflows

The problem is that the dots are not exposed as a single coherent HTTP API surface. Instead, they are mainly implemented as a local dispatch system and a CLI experience, while the production backend routes are mostly lead/project/payment routes.

This creates a real architecture gap: docs and UI imply a unified swarm with connected routes, but the actual app exposes a more fragmented system.

## 2) Runtime Architecture Map

```mermaid
flowchart TD
    A[Frontend / Browser / Brain Hub] --> B[FastAPI Backend]
    B --> C[app/routers/leads.py]
    B --> D[app/routers/projects.py]
    B --> E[app/routers/graph.py]
    B --> F[app/routers/agent_tools.py]
    B --> G[app/routers/web_design.py]
    B --> H[app/routers/instagram.py]

    I[CLI / vibe_team.py] --> J[app/services/dots_engine.py]
    J --> K[DOT Registry]
    K --> L[lead / sales / ops / build / planner / reviewer / qa / etc.]
    L --> M[LLM provider cascade]
    M --> N[Ollama / OpenRouter / Groq / OpenCode-style backend]

    O[graph.py topology endpoint] --> P[DOTS metadata / slash_cmd]
    Q[docs / architecture files] --> R[Swarm product narrative]

    style A fill:#0f172a,stroke:#38bdf8,color:#f8fafc
    style B fill:#111827,stroke:#a78bfa,color:#f8fafc
    style J fill:#1f2937,stroke:#34d399,color:#f8fafc
    style K fill:#1f2937,stroke:#fbbf24,color:#f8fafc
```

## 3) Dot Registry Map

The actual dot system is defined in `backend/app/services/dots_engine.py`.

Major domains include:

- `lead` — CRM and lead qualification
- `build` — project build orchestration
- `sales` — billing and quote/invoice logic
- `ops` — telemetry and ops summaries
- `github_dev` — git and code execution workflows
- `investigator` — codebase tracing and root-cause analysis
- `tester` — QA and test execution
- `devops` — CI/CD and deployment hygiene
- `self_improving` — autonomous repair and refactor loop
- `opencode` — high-context coding and architecture
- `planner` — spec and TDD planning
- `researcher` — docs and version lookup
- `reviewer` — code review / bug hunting
- `cleaner` — refactor and simplification
- `leadership` — executive review and autoplan control
- `office_hours` — product wedge / ICP review
- `design_critic` — anti-slop UX review
- `deslop` — dedupe and refactor
- `cso` — security review and freeze checks
- `qa` — real-browser QA
- `doc_engineer` — document generation
- `instagram` — IG growth and DM automation
- `web_design` — landing page and design system generation
- `spatial` — recon / globe / satellite-style intelligence
- `reverse_engineer` — binary and bundle reverse engineering
- `search` — web research / Perplexica-style querying
- `growth` — SEO, AEO, GA4 and conversion work
- `grill` — Socratic design interrogation
- `find_skills` — skill discovery and lifecycle
- `architect` — architecture deep-module review
- `intelligence` — F.A.L.T.U central swarm coordinator

## 4) Real Integration Routes

### 4.1 Business API routes (real runtime routes)

These are the actual Express/FastAPI endpoints that exist in the application:

- `GET /api/graph/topology`
- `GET /api/graph/state/{lead_id}`
- `GET /api/graph/3d-topology`
- `POST /api/leads`
- `GET /api/leads`
- `GET /api/leads/{lead_id}`
- `POST /api/leads/{lead_id}/generate-plan`
- `POST /api/web-design/...`
- `POST /api/webhooks/instagram`
- `GET /api/webhooks/instagram`
- `GET /api/health`
- `GET /api/health/live`
- `GET /api/health/ready`
- `GET /api/agent/v1/leads/{lead_id}`
- `GET /api/agent/v1/builds/{lead_id}`

Source references:

- `backend/main.py`
- `backend/app/routers/graph.py`
- `backend/app/routers/leads.py`
- `backend/app/routers/web_design.py`
- `backend/app/routers/instagram.py`
- `backend/app/routers/agent_tools.py`

### 4.2 CLI route layer (slash command dispatch)

The dot system exposes slash-command style routes through the CLI:

- `/build`
- `/office-hours`
- `/autoplan`
- `/plan-ceo-review`
- `/plan-eng-review`
- `/plan-design-review`
- `/qa`
- `/document-generate`
- `/review`
- `/deslop`
- `/cso`
- `/freeze`
- `/reverse-engineer`
- `/growth`
- `/seo`
- `/audit`
- `/reddit`
- `/grill-me`
- `/find-skills`
- `/improve-architecture`
- `/to-tickets`
- `/search`
- `/ask`
- `/dots`
- `/models`
- `/chat <dot> <prompt>`

Source: `backend/app/cli/vibe_team.py`

### 4.3 Graph topology route layer

`backend/app/routers/graph.py` exposes an orbital topology payload that includes:

- shell/planet metadata
- dot list
- orbital links
- slash command metadata (`slash_cmd`)

This is a visualization layer rather than an execution API: it renders the swarm map, but does not route real runtime work to the dot engine via HTTP.

## 5) Where the integration is actually weak

### Issue 1 — Dots are CLI-local, not API-routed

The strongest integration gap is this:

- `DOTS` lives in `backend/app/services/dots_engine.py`
- `execute_dot()` is the actual runtime dispatch logic
- slash commands are wired in `backend/app/cli/vibe_team.py`
- FastAPI app registers business routers, but there is no router that exposes dot execution over HTTP

Result:

- the project can describe a full dot swarm and show it in UI
- the swarm is not fully callable as a production API surface
- backend callers must go through the CLI or internal Python calls instead of a formal route contract

This means the UI/architecture documentation is ahead of the actual API integration.

### Issue 2 — Dot routing is implicit, not contract-driven

`execute_dot()` resolves a dot through a dictionary lookup:

```python
dot = DOTS.get(dot_name) or DOTS["lead"]
```

This is a fallback system, not a strict routed contract. If a caller passes an unregistered dot or a variant string, the system silently falls back rather than failing loudly.

This is acceptable for local CLI ergonomics, but risky in production integrations because it hides misconfiguration and causes the wrong dot to answer a request.

### Issue 3 — Router naming and docs are ahead of a real endpoint interface

The docs and topology layer present a “swarm” architecture with orbit shells and slash commands, but the backend does not provide a matching canonical route set such as:

- `/api/dots/{dot_name}/chat`
- `/api/dots/{dot_name}/summary`
- `/api/dots/registry`
- `/api/dots/dispatch`

Without these endpoints, frontend integrations or external automation tools cannot reliably reach the dot engine over HTTP.

### Issue 4 — Dot registry is rich, but execution path is not normalized

The `DOTS` registry is a big collection of specialized agents, but the execution engine is a one-shot dispatch wrapper. It is not clear whether there is a canonical lifecycle for:

- session memory ownership
- per-dot task queues
- conversation persistence
- route-level auth and RBAC
- telemetry per dot execution

This is a real design gap between “multi-dot concept” and “runtime process model”.

## 6) Evidence Snapshot

### Dot registry file

- `backend/app/services/dots_engine.py`

Key logic:

- `DOTS: dict[str, DotSpec] = { ... }`
- `async def execute_dot(...)`
- `classify_intent(...)` fast-path to dot names

### CLI slash command layer

- `backend/app/cli/vibe_team.py`

This file shows the actual user-facing mappable commands and the dot dispatch behavior.

### Graph visualization layer

- `backend/app/routers/graph.py`

This file generates 3D topology and slash command metadata but does not establish a dispatchable route contract for dot execution.

### API registration layer

- `backend/main.py`

This file includes the business routers, but does not include dot execution routes.

## 7) Recommended Integration Design

The clean architecture should be:

```
Frontend / Bot / Webhook
   -> FastAPI route
   -> dot_dispatch_router
   -> execute_dot(dot_name, message, session_id)
   -> provider selection
   -> logger / telemetry / session memory
```

Recommended public routes:

- `GET /api/dots`
- `POST /api/dots/dispatch`
- `POST /api/dots/{dot_name}/chat`
- `GET /api/dots/{dot_name}/status`
- `GET /api/dots/{dot_name}/memory`

This would align the UI narrative with real runtime connectivity.

## 8) Conclusion

The repo has a real and valuable dot system, but it is not yet fully integrated as a formal platform API. The dot model exists conceptually and in CLI form, while the backend route surface is mostly operational business logic.

This is not a total failure — it is a classic architecture gap caused by a very ambitious multi-dot product vision being built incrementally. The fix is not creating more dots; it is normalizing the dot execution API contract and making the route layer match the architecture artifacts.

## 9) Priority Fix List

1. Add a canonical dot API router and route contract.
2. Fail fast for unknown dot names instead of silent fallback.
3. Align router names and slash command names with the `DOTS` registry.
4. Add telemetry and RBAC around each dot execution.
5. Add end-to-end integration tests for dot dispatch.

## 10) Bottom Line

The architecture is conceptually strong, but the runtime routes are not yet fully connected to the dot swarm. In senior engineering terms: the system has a rich swarm design and a real dispatch engine, but it is still missing a proper stable execution API layer.
