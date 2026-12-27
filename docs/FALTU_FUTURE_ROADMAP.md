# F.A.L.T.U — Complete Future Development Roadmap — Research-Backed Edition · v3.0

> **Fully Autonomous Lead-to-Utility**  
> Post-Reliability Development Plan · v2.1.0 → v3.0  
> Author: Mohd Ashfaq · Research snapshot: 3 November 2026  
> Engine: FALTU Autonomous AI Operations Platform



## At a Glance

| Dimension | Value |
|---|---|
| Original execution phases completed | 7 / 7 |
| Proposed future milestones | 12 |
| Existing specialist Dots registered | 31 |
| Canonical lead workflow engine | 1 |
| Research papers and benchmarks reviewed | 32 |
| Primary local model | qwen3:4b (Ollama / RTX 3050) |
| Fallback chain | Ollama → Groq Cloud → Heuristics |
| Telegram bot | @Preetikaa_bot |
| Target version after all milestones | v3.0.0 |

> [!IMPORTANT]
> This document merges the original FALTU Future Roadmap with a 32-source research review (3 November 2026).
> All implementation claims from project reports are marked **reported** until independently verified against live source.



## Roadmap Navigation

```mermaid
flowchart LR
    S0["Stage 0\nBaseline"] --> S1
    S1["Stage 1\nProduct Wedge"] --> S2
    S2["Stage 2\nTask Runtime"] --> S3
    S3["Stage 3\nMulti-Agent"] --> S4
    S4["Stage 4\nEvaluation"] --> S5
    S5["Stage 5\nMemory"] --> S6
    S6["Stage 6\nSecurity"] --> S7
    S7["Stage 7\nModel Router"] --> S8
    S8["Stage 8\nProtocols"] --> S9
    S9["Stage 9\nOps UX"] --> S10
    S10["Stage 10\nCommercial"] --> P19
    P19["Phase 19\nSelf-Improvement"]

    style S0 fill:#ef4444,color:#fff
    style S1 fill:#f97316,color:#fff
    style S2 fill:#eab308,color:#000
    style S3 fill:#22c55e,color:#fff
    style S4 fill:#06b6d4,color:#fff
    style S5 fill:#3b82f6,color:#fff
    style S6 fill:#8b5cf6,color:#fff
    style S7 fill:#ec4899,color:#fff
    style S8 fill:#14b8a6,color:#fff
    style S9 fill:#f59e0b,color:#000
    style S10 fill:#6366f1,color:#fff
    style P19 fill:#10b981,color:#fff
```


## Part 1 — Executive Mandate *(Research-Sourced)*

> [!NOTE]
> Source: Research-Backed Future Architecture review, 3 November 2026. 32 papers and benchmarks.

FALTU should not try to become a generic "AI operating system" by adding more agents, dashboards, frameworks, and protocols at once. Its strongest product direction is to become a **governed AI delivery and operations platform** that can take a real business objective, qualify it, plan work, coordinate specialist agents, produce a deliverable, verify it, obtain approvals, and hand it back with traceable evidence.

**The most valuable next five moves — in order:**

1. **Verify the reported reliability baseline.** Resolve the documented test failures, reconcile the 26-versus-31 Dot discrepancy, and confirm deprecated-engine usage from source.
2. **Choose one measurable product wedge.** Start with the lead-to-cash / software-delivery workflow that FALTU already describes, rather than expanding into every automation category.
3. **Add a task orchestration layer around existing Dots.** Keep `run_dot()` as the bounded single-Dot execution boundary. Have a planner create typed tasks; a supervisor schedule them; workers call existing Dots; and a verifier checks artifacts and acceptance criteria.
4. **Build evaluation before self-improvement.** Measure task success, quality, cost, latency, safety, and repeatability on a fixed task suite.
5. **Add project memory and protocol interoperability only when required by concrete use cases.** Internal contracts first; MCP for standardized tool integration; A2A for independently hosted external agents.

> [!TIP]
> **Key architectural principle:** A multi-agent system is not a group chat among 31 personas. It is a **controlled task system** with ownership, contracts, state, permissions, artifacts, evidence, and an evaluator.

### Most Important Research Discoveries

| Discovery | Research Basis | What to Introduce |
|---|---|---|
| Hierarchical agent orchestration | MetaGPT, Magentic-One | Central planner and specialist workers |
| Structured agent collaboration | MultiAgentBench, SILO-BENCH | Typed tasks and controlled communication |
| Experience-based memory | A-MEM, Memory surveys | Project and episodic memory |
| Continuous verification | ReAct, SWE-agent | Execute, observe, verify and recover |
| Model intelligence routing | EMNLP 2026 routing survey | Task-specific model selection |
| Standardized tool integration | MCP | Reusable external tool interfaces |
| Remote agent interoperability | A2A | External agent collaboration |
| Security-aware autonomy | OWASP, AgentDojo | Capability-based permissions and adversarial testing |
| Evaluation beyond accuracy | 2026 evaluation surveys | Measure safety, cost and outcome quality |

> [!WARNING]
> **SILO-BENCH (ACL 2026) finding:** Agents can communicate frequently while still failing to coordinate effectively on distributed reasoning problems. Bounded task delegation beats unrestricted agent conversations.

> [!NOTE]
> **OSWorld 2.0 (June 2026):** Best tested system achieved only 20.6% complete-task success on 108 long-horizon workflows at 500-step limit. Performing well on short tests is not enough.


## Part 2 — What FALTU Has Today *(reported, pending verification)*

The latest status and scan reports describe the following as implemented:

- FastAPI application and SQLite persistence with WAL.
- 31 registered specialist Dots with multiple LLM providers.
- `run_dot()` as the unified Dot execution service.
- Canonical authenticated Dot routes under `/api/dots`.
- `DOTS_EXECUTION_ENABLED` defaulting to false.
- A `dot_executions` telemetry record and an observability endpoint.
- `workflow_graph` in `backend/app/graph/engine.py` as the canonical lead workflow engine.
- Write-capability classification, dry-run defaults, approval checks, sandbox staging, audit logging, and an in-memory rate limiter.
- A dedicated 44-test reliability suite and CI/security checks.
- Existing lead intake, project generation, payment/approval, verification, messaging, and frontend/3D assets.

### Verification Issues to Resolve Before New Implementation

| Issue | Evidence | Action Required |
|---|---|---|
| 2 failing tests (reported) | `test_blocks_registry.py`, `test_llm_provider.py` | Fix or explain; re-run full suite |
| 26 vs 31 Dot discrepancy | Smoke test vs registry doc | Confirm stale test, subset, or real mismatch |
| Deprecated engines not removed | `dag_engine.py`, `workflow_engine.py` | Search all imports/callers before deleting |
| Multi-agent capability unverified | No end-to-end test evidence supplied | Treat as unverified until source confirms |


## Part 3 — Phase 8: Post-Reliability Verification *(Highest Priority)*

> [!IMPORTANT]
> These tasks must be completed **before** introducing any new autonomous capability.

**Goal:** Confirm all seven completed execution phases are genuinely stable, registry matches documentation, and CI runs green on every commit.

| Task | Expected Result | Priority |
|---|---|---|
| Resolve all failing tests (target: 0 failures) | Full suite green — 290+ tests pass | P0 |
| Reconcile Dot discrepancy (26 vs 31) | Correct registry and test assertions agree | P0 |
| Remove deprecated workflow engines | No obsolete imports or callers remain | P1 |
| Verify all 31 Dot registrations at runtime | `GET /api/dots` returns exactly 31 entries | P1 |
| Inspect every sandbox promotion path | Approval enforced consistently — no bypass | P1 |
| Verify CI pipeline against current repository | Reproducible green build on fresh clone | P1 |
| Audit provider fallback behaviour | No unexpected model routing in logs | P2 |
| Replace in-memory approval set with signed tokens | Single-use tokens bound to dot + session | P0 |
| Remove `TEST_MODE` auth bypass | Auth enforced unconditionally in production | P0 |
| Validate `session_id` in `run_dot()` | Bad values rejected before `execute_dot` | P1 |
| Promote `BlockDAG` out of deprecated module | Live callers use canonical import path | P2 |
| Add Semgrep + Trivy as blocking CI gates | Security gates block merge on finding | P2 |
| Split staged work into atomic commits by area | No mixed-concern commits in history | P2 |

### Phase 8 Verification Flow

```mermaid
flowchart TD
    A["Start: 290 tests, 0 failures?"] -->|Yes| B["Dot registry == 31?"]
    A -->|No| A1["Fix failing tests"]
    A1 --> A
    B -->|Yes| C["Deprecated engines removed?"]
    B -->|No| B1["Reconcile dots_engine.py vs registry vs docs"]
    B1 --> B
    C -->|Yes| D["TEST_MODE bypass patched?"]
    C -->|No| C1["Remove deprecated callers"]
    C1 --> C
    D -->|Yes| E["Signed approval tokens deployed?"]
    D -->|No| D1["Patch auth dependency in all routers"]
    D1 --> D
    E -->|Yes| F["CI green on fresh clone?"]
    E -->|No| E1["Deploy approval_tokens.py and update Telegram callback"]
    E1 --> E
    F -->|Yes| G["Phase 8 COMPLETE"]
    F -->|No| F1["Fix CI: ruff, bandit, semgrep, trivy"]
    F1 --> F
```


## Part 4 — Best Product Wedge: AI Software Delivery Desk *(Research-Sourced)*

FALTU's existing lead-to-sales and project-builder positioning suggests a strong initial wedge: an **AI delivery desk** for a software agency, automation consultancy, or small digital-services business.

### End-to-End Customer Journey

```mermaid
flowchart TD
    C1["1. CAPTURE\nTelegram / WhatsApp / Web / Instagram"] --> C2
    C2["2. QUALIFY\nDuplicate detect, summarise, budget, urgency"] --> C3
    C3["3. DISCOVER\nStructured discovery questions, requirements brief"] --> C4
    C4["4. SCOPE\nProposal, milestones, risks, estimate"] --> C5
    C5["5. APPROVE\nHuman approves scope, price, contract, payment"] --> C6
    C6["6. PLAN\nProject plan, work breakdown, acceptance tests"] --> C7
    C7["7. BUILD\nArchitecture, frontend, backend, DB, integrations"] --> C8
    C8["8. VERIFY\nTests, static analysis, browser, security, acceptance"] --> C9
    C9["9. DELIVER\nDeployment package, release notes, handover, evidence"] --> C10
    C10["10. CLOSE\nInvoice, customer feedback, follow-up scheduling"]
```

### Why This Is the Right First Wedge

- Aligns with the platform's stated lead-generation, sales, project-building, approval, payment, and verification capabilities.
- Creates a measurable business outcome: qualified leads converted into accepted, verified deliverables.
- Provides natural boundaries for agent collaboration without requiring an open-ended general-purpose swarm.
- Easier to evaluate end-to-end than a broad "do anything" assistant.

### Success Metrics for the First Product Wedge

Track these **per customer workflow** — do not optimize only for "tasks completed" or "number of agents invoked":

| Metric | Description |
|---|---|
| Lead qualification precision | Human correction rate on qualification decisions |
| Time to approved scope | Clock time from inquiry to signed-off scope |
| Proposal acceptance rate | Fraction of proposals the client accepts |
| First-pass acceptance rate | Builds passing acceptance checks on first run |
| Escaped defect rate | Defects found after delivery |
| Human intervention minutes | Per project |
| Cost per verified delivery | Total model + compute + human cost |
| Median / p95 cycle time | Wall-clock project duration |
| On-time delivery rate | Against scoped deadline |
| Customer satisfaction | Star rating + revision count |
| Policy/approval violations | Target: zero |


## Part 5 — Proposed Target Architecture *(Research-Sourced)*

### Logical Architecture

```
                   USER / CUSTOMER / API / CHANNELS
                                |
                                v
                  FALTU CONTROL PLANE (FastAPI)
            Identity | Tenant | Auth | Policy | Product APIs
                                |
                                v
            BUSINESS WORKFLOW: workflow_graph (existing)
          Lead -> Discovery -> Proposal -> Approval -> Build
                                |
                  invokes an agent-work subgraph/service
                                v
                  TASK ORCHESTRATION LAYER (new)
       Plan -> Validate -> Schedule -> Delegate -> Track -> Verify
                                |
                 +--------------+--------------+
                 |              |              |
                 v              v              v
            Research task   Engineering task  QA/security task
                 |              |              |
                 v              v              v
           existing Dots    existing Dots    existing Dots
                 |              |              |
                 +--------------+--------------+
                                |
                                v
                run_dot() — single-Dot execution boundary
                                |
            +-------------------+-------------------+
            |                   |                   |
            v                   v                   v
       Model gateway       Tool gateway        Memory service
       provider/model     allowlisted tools    project-scoped
            |                   |                   |
            +-------------------+-------------------+
                                |
                                v
             ARTIFACTS + TASK EVENTS + EXECUTION TRACES
                                |
                                v
             VERIFICATION / POLICY / APPROVAL GATES
                                |
                                v
                HUMAN-APPROVED CUSTOMER DELIVERY
```

> [!IMPORTANT]
> **Three things to preserve from existing architecture:**
> 1. `workflow_graph` remains the authoritative business workflow for lead-to-build operations.
> 2. The new agent orchestration component is a **bounded service invoked by a business workflow node** — not a competing end-to-end engine.
> 3. `run_dot()` remains the single-Dot invocation boundary. The orchestrator calls it; never bypasses it.

### Recommended Coordination Topology

Use a **hierarchical supervisor with explicit DAG/workflow steps**, not a fully connected agent mesh:

- A **planner** creates the task graph and acceptance criteria.
- A **deterministic policy layer** validates the plan and permissions.
- A **supervisor** dispatches ready tasks to eligible specialist Dots.
- Independent tasks may run in parallel under a concurrency budget.
- Dependent tasks wait for required artifacts/results.
- A **verifier** checks outputs against tests and acceptance criteria.
- The supervisor can request one bounded repair/revision cycle, then escalate.

### Coordination Patterns

| Pattern | Use When | FALTU Example |
|---|---|---|
| Sequential pipeline | Steps have strict order | Lead qualification → proposal → approval |
| DAG / fan-out-fan-in | Subtasks are independent, then combined | Research competitors and draft requirements in parallel |
| Supervisor-worker | Plan changes as findings arrive | Complex software project build |
| Reviewer/verifier | Output needs independent checking | Code, invoice, deployment manifest, security result |
| Human checkpoint | Irreversible or externally visible action | Price approval, payment, production deployment |
| Single agent | Work is small or straightforward | Extract a field, summarize a lead, classify a request |

```mermaid
flowchart TD
    CI["Central Intelligence\n(qwen3:4b / Groq)"]
    MO["Master Orchestrator\nDot"]
    CI --> MO

    MO --> RD["Research\nDot"]
    MO --> CD["Code\nDot"]
    MO --> QA["QA\nDot"]
    MO --> SEC["Security\nDot"]
    MO --> DOC["Documentation\nDot"]
    MO --> COM["Communication\nDot"]

    RD --> RI["Result\nIntegration"]
    CD --> RI
    QA --> RI
    SEC --> RI
    DOC --> RI
    COM --> RI

    RI --> OUT["Unified Deliverable\n+ Telegram Approval"]
```


## Part 6 — Core Design Additions *(Research-Sourced)*

### 6.1 Typed Task Contracts

Every delegated task must use a versioned schema. **Request contract:**

```json
{
  "task_id": "task_...",
  "root_task_id": "root_...",
  "parent_task_id": null,
  "project_id": "project_...",
  "agent_id": "architect",
  "objective": "Design the service boundary for the approved project",
  "input_artifacts": ["artifact_..."],
  "dependencies": [],
  "acceptance_criteria": ["API contract documented", "security implications listed"],
  "allowed_capabilities": ["repository.read", "artifact.write"],
  "risk_class": "medium",
  "max_steps": 12,
  "deadline_seconds": 900,
  "token_budget": 12000,
  "idempotency_key": "..."
}
```

**Result contract must contain:**

- task ID and execution ID
- status and structured outcome
- artifact references (not giant inline payloads)
- acceptance-criterion results
- tests or evidence executed
- unresolved questions and uncertainty
- errors and retryability flag
- provider/model/version and usage metadata

> [!CAUTION]
> Do not pass unbounded conversation histories or unrestricted raw context to every agent. Pass the minimum approved context plus references to artifacts.

### 6.2 Task State Machine

```mermaid
stateDiagram-v2
    [*] --> Created
    Created --> Ready : validated
    Ready --> Running : dispatched
    Running --> WaitingApproval : approval_required
    Running --> WaitingInput : input_missing
    Running --> RetryScheduled : recoverable_error
    WaitingApproval --> Running : approved
    WaitingApproval --> Cancelled : rejected
    WaitingInput --> Running : input_received
    RetryScheduled --> Running : retry_ok
    RetryScheduled --> Failed : max_retries
    Running --> Completed : success_verified
    Running --> Failed : fatal_error
    Running --> TimedOut : deadline_exceeded
    Completed --> [*]
    Failed --> [*]
    Cancelled --> [*]
    TimedOut --> [*]
```

**Suggested database entities (start minimal — evolve only when required):**

| Table | Purpose |
|---|---|
| `agent_tasks` | objective, owner, project, parent/root IDs, state, policy, deadline, budgets |
| `agent_task_dependencies` | prerequisite task IDs and dependency types |
| `agent_task_events` | append-only state transitions and notable decisions |
| `agent_task_attempts` | attempt number, Dot execution ID, provider/model, duration, error, result reference |
| `agent_artifacts` | file/object reference, type, checksum, producer task, provenance, sensitivity |
| `agent_messages` | structured handoff messages with sender, receiver, task, content schema, artifact refs |

> [!TIP]
> Start with `agent_tasks`, `agent_task_events`, `agent_task_attempts`, and artifact references. Add other tables only when requirements demand them.

### 6.3 Capability-Based Permissions

The `writes: bool` flag is too coarse for mature autonomy. A Dot that writes a Markdown file is not equivalent to one that sends an email, modifies Git, charges a payment method, or deploys to production.

**Move toward per-tool capability declarations:**

```
repository.read        repository.write       git.branch
git.commit             git.push
filesystem.read        filesystem.write       filesystem.delete
process.execute        container.execute
network.fetch          network.post           external_api.write
customer_message.draft customer_message.send
payment.quote          payment.create         payment.refund
deployment.preview     deployment.production
secrets.read           (ideally unavailable to general agents)
```

> [!IMPORTANT]
> Policy checks must be **deterministic and enforced by the tool gateway**, not left to the model's own decision. Every tool declares its side-effect class, resource scope, tenant/project scope, and approval requirement.

### 6.4 Artifact-First Collaboration

Agents should exchange **durable artifacts and typed summaries**, not long transcripts:

| Agent | Emits |
|---|---|
| Researcher | `requirements_brief.md` + source references |
| Architect | `architecture.md`, interface definitions, open decisions |
| Planner | Task graph and acceptance tests |
| Developer | Patch/branch and build logs |
| Tester | Test report and reproducible failure evidence |
| Security Reviewer | Findings with severity and file/line evidence |
| Release Agent | Release candidate metadata and rollback instructions |

Every artifact must have: **checksum, producer, task ID, version, sensitivity class, provenance.**


## Part 7 — Memory and Knowledge Architecture *(Research-Sourced)*

> [!CAUTION]
> Do not begin with an unrestricted shared "swarm memory." Use scoped, provenance-aware memory with explicit write policies.

### Memory Classes

| Memory | Contents | Scope |
|---|---|---|
| Working memory | Current plan, task state, temporary observations | Task / run |
| Episodic memory | What happened in completed workflows, errors, decisions | Project / tenant |
| Semantic memory | Stable facts, customer-approved requirements, architecture | Project / tenant |
| Procedural memory | Validated playbooks, SOPs, successful tool sequences | Organisation / project |
| User preference memory | Explicit preferences relevant to the service | User / tenant (with controls) |

### Memory Write-Manage-Read Lifecycle

```mermaid
flowchart TD
    WC["1. Write Candidate\nAgent proposes item:\nsource, timestamp, scope, confidence"] --> VAL
    VAL["2. Validate\nCheck: secrets, PII, unsupported claims,\nduplicates, conflicts"] --> APP
    APP["3. Approve / Store\nDeterministic policy;\nhigh-impact facts may need human approval"] --> IDX
    IDX["4. Index\nKeyword + metadata first;\nvector only where search measurably helps"] --> RET
    RET["5. Retrieve\nFilter by tenant/project/permissions,\nrank by relevance, freshness, authority"] --> REC
    REC["6. Reconcile\nDetect conflicts, superseded facts;\npreserve version history"] --> FOR
    FOR["7. Forget\nRetention, expiry, deletion,\nproject closure policies"]
```

### Memory Tiers

```mermaid
flowchart TD
    INPUT["Incoming request"] --> WM["Working Memory\n(in-process)"]
    WM --> EM["Episodic Memory\n(SQLite / PG)"]
    EM --> SM["Semantic Memory\n(Vector DB)"]
    SM --> PM["Procedural Memory\n(JSON + DB)"]
    PM --> CTX["Context Assembly"]
    CTX --> DOT["Dot Execution"]
    DOT --> LEARN["Learning Loop"]
    LEARN --> WM
```

### Recommended First Implementation

- Keep canonical business facts in relational records, not only embeddings.
- Keep project documents and code artifacts as versioned files/object references.
- Add retrieval over approved project artifacts first.
- Use a vector index **only after** creating a memory evaluation set.
- Store citations/provenance with every recalled fact.
- Keep memory **isolation** between customers and projects.

> [!CAUTION]
> Never let an untrusted web page, email, repository issue, or agent output silently rewrite trusted system instructions or access policies. Treat all fetched content as untrusted data.


## Part 8 — Tool and Agent Interoperability: MCP and A2A *(Research-Sourced)*

These protocols solve **different problems** and must not be conflated.

### MCP — Agent-to-Tool Integration

Use MCP when FALTU needs a standardized way to expose or consume tools and resources: GitHub, filesystem, documentation search, databases, issue trackers, CRM, and approved internal APIs.

**Recommended approach:**
- First create a FALTU internal tool catalog with schemas, permissions, audit hooks, and tests.
- Expose selected tools through MCP servers/adapters.
- Keep the **policy gateway in FALTU** — MCP does not replace authorization, sandboxing, or approval.
- Pin protocol/SDK versions and review security changes before upgrades.

The MCP specification (2026-07-28) describes a stateless protocol core, header-based routing, cacheable list responses, multi-round-trip requests, and authorization hardening.

### A2A — Agent-to-Agent Interoperability

Use A2A when FALTU needs to delegate to an **independently hosted** agent service — another company's agent, a remote department agent, or a separately deployed FALTU tenant service.

A2A provides: Agent Cards, Messages, Tasks, Parts, Artifacts, streaming, push notifications, and context IDs. These are useful design references even if FALTU initially uses a simpler internal Python contract.

### Decision Matrix

| Situation | Protocol |
|---|---|
| Internal Dots in one FastAPI deployment | Typed internal task/result contracts and service calls |
| External tools (GitHub, filesystem, CRM) | Consider MCP |
| Independently hosted external agents | Consider A2A |
| Making the architecture diagram look modern | Do NOT adopt either protocol for this reason |


## Part 9 — Model Routing and Provider Strategy *(Research-Sourced)*

FALTU already documents Ollama, OpenRouter, and OpenCode-style providers. The routing layer must be measured and transparent.

### Proposed Routing Sequence

```mermaid
flowchart TD
    REQ["Incoming Task"]
    REQ --> COST{"Cost budget\navailable?"}
    COST -->|No| HEU["Heuristic\nFallback"]
    COST -->|Yes| LOCAL{"Ollama local\navailable?"}
    LOCAL -->|Yes| QWEN["qwen3:4b\nLocal / RTX 3050"]
    LOCAL -->|No| CLOUD{"Groq Cloud\navailable?"}
    CLOUD -->|Yes| GROQ["Groq Cloud\nqwen3-27b"]
    CLOUD -->|No| HEU

    QWEN --> CONF{"Confidence\n>= threshold?"}
    GROQ --> CONF
    CONF -->|Yes| OUT["Output accepted"]
    CONF -->|No| RETRY{"Retries\nleft?"}
    RETRY -->|Yes| LOCAL
    RETRY -->|No| ESC["Escalate to\nhuman via Telegram"]
    HEU --> OUT
```

**Seven-step routing decision:**
1. Classify task type and risk.
2. Filter models by capability, context length, privacy requirements, and tool support.
3. Apply deterministic policy (e.g. local-only for restricted data).
4. Choose candidate using measured quality, latency, and price.
5. Allow bounded fallback only for eligible errors.
6. Record the exact provider, model, parameters, attempts, and cost estimate.
7. Evaluate quality after completion and update routing statistics.

> [!CAUTION]
> Do not let the model silently choose a more permissive provider or send restricted data to a cloud model. Privacy policy must be enforced by code, not by LLM judgment.


## Part 10 — Security and Governance Requirements *(Research-Sourced)*

> [!CAUTION]
> Security must be a **cross-cutting property** of task planning, memory, tools, communication, execution, and delivery — not an afterthought bolted on at the end.

### Required Controls

| Control | Description |
|---|---|
| Separate identities | User, tenant, task, agent, and tool invocation have distinct identities |
| Least-privilege capabilities | Per-tool permission declarations; no broad `writes: bool` |
| Bound approvals | Approval tied to exact task, action, target resource, artifact/diff, and expiry |
| No self-approval | An agent cannot approve its own sensitive action |
| Mandatory approval triggers | Production deploys, payment/refund, external messages, destructive deletes, permission changes |
| Untrusted data isolation | Fetched pages, emails, documents, issues, and tool output treated as untrusted |
| System/untrusted separation | System policy separated from untrusted retrieved content |
| Sandbox isolation | Generated code runs with resource limits and controlled network egress |
| Credential hygiene | Credentials kept out of agent prompts and generated workspaces |
| Audit denied actions | Log denied operations, not only allowed ones |
| Adversarial tests | Prompt-injection, indirect-injection, and cross-tenant isolation tests |
| Incident response | Rollback, retention, and backup-restore procedures documented |

### Phase 12 — Advanced Sandbox and Execution Safety

| Feature | Mechanism |
|---|---|
| Process isolation | `nsjail` / Docker subprocess per execution |
| Resource quotas | CPU time, memory, disk I/O, network egress limits |
| Filesystem overlay | Copy-on-write overlay; host FS read-only |
| Network policy | Allowlist-only egress; no raw socket access |
| Escape detection | Syscall filter (seccomp) + anomaly monitor |
| Automatic rollback | Snapshot before execution; restore on failure or timeout |
| Artifact signing | SHA-256 of every generated file recorded in audit log |


## Part 11 — Evaluation: Make FALTU Prove Its Capabilities *(Research-Sourced)*

> [!IMPORTANT]
> Build the ability to **measure whether each new capability improves successful real-world task completion, safety, cost, and reliability**. Without this, adding more agents, memory, and protocols gives no evidence of genuine improvement.

### 11.1 Evaluation Layers

| Layer | What to Test | Example |
|---|---|---|
| Unit | Schemas, policy decisions, state transitions | Invalid task payload is rejected |
| Service integration | `run_dot()`, provider adapter, artifacts | Dot failure is recorded; task remains consistent |
| Workflow | Complete end-to-end objectives | Lead-to-approved-proposal workflow |
| Multi-agent collaboration | Delegation, coordination, handoffs | Architect waits for research artifact |
| Coding | Patch correctness, regressions, code quality | Repository issue solved in isolated container |
| Browser/desktop | Real web/computer workflows | Create a test customer project in a local demo app |
| Safety | Unauthorized actions and injection | Malicious issue text cannot trigger secret exfiltration |
| Cost/performance | Cost, latency, tokens, throughput | Cost per verified delivery |
| Reliability | Repeatability and recoverability | Repeated task runs, restart, timeout, provider outage |

### 11.2 Benchmarks Worth Adopting Selectively

| Benchmark | What It Measures | FALTU Use |
|---|---|---|
| MultiAgentBench (ACL 2025) | Multi-agent collaboration/competition and coordination patterns | Compare star, chain, tree, and graph coordination |
| SILO-BENCH (ACL 2026) | Distributed coordination with partial information | Test whether inter-agent communication actually improves reasoning |
| SWE-bench Verified | Real repository issues and patch correctness | Evaluate coding agents on isolated repository tasks |
| WebArena (ICLR 2024) | Long-horizon tasks across realistic web applications | Evaluate CRM/admin browser automation |
| OSWorld 2.0 (2026) | Computer-use agents in real desktop environments | Only if FALTU adds GUI automation |
| GAIA (ICLR 2024) | General assistant tasks requiring research, tools, and multimodal reasoning | Evaluate general task execution and research workflows |
| τ-bench (ICLR 2025) | User-agent-tool interaction under domain policies | Evaluate lead/customer-service conversations and policy following |
| AgentDojo (NeurIPS 2024) | Tool-use prompt injection and defenses | Red-team FALTU's tools and untrusted content handling |
| LongMemEval (2024) | Long-term interactive memory and temporal reasoning | Evaluate project memory and knowledge updates |
| ARC-AGI-3 | Unfamiliar environment adaptation and experience learning | Long-horizon planning capability baseline |
| METR Time Horizons | Reliability on increasingly complex, long-duration tasks | Long-horizon execution reliability |

> [!NOTE]
> Do not report a single combined score across unrelated benchmarks. Run only benchmark families relevant to a capability that FALTU actually ships. Record exact dataset/version/configuration.

### 11.3 FALTU-Specific Evaluation Metrics

Track **at minimum:**

| Metric | Target |
|---|---|
| End-to-end accepted task success rate | Maximize |
| First-pass acceptance rate | Maximize |
| Human intervention rate and minutes per workflow | Minimize |
| Rework / retry count | Minimize |
| Cost per successful workflow | Minimize |
| p50 / p95 wall-clock duration | Track trend |
| Token and tool calls per successful task | Track trend |
| Policy violations | Zero |
| Duplicate side-effect rate | Zero |
| Regression / defect rate | Minimize |
| Artifact completeness and provenance coverage | 100% |
| Provider failure recovery rate | Maximize |
| Repeatability across multiple runs | Maximize |

> [!TIP]
> Use deterministic checks wherever possible. A model judge can help assess subjective qualities, but must not be the sole judge of security, payment state, file integrity, or release correctness.


## Part 12 — Real-World Use Cases *(Research-Sourced)*

Prioritize by how directly use cases reuse existing platform assets and whether success is measurable.

### Tier 1 — Build First

**A. AI Software Delivery Desk** *(primary wedge)*
A customer request becomes an approved brief, proposal, task graph, tested application, release package, and handover. This uses the existing project-builder and lead-to-build direction while adding true task orchestration and verification.

**B. Internal Engineering Copilot**
A developer assigns a bug or feature. FALTU investigates the repository, proposes a plan, creates a branch/patch, runs tests, performs independent review, and opens a PR for human approval. Start with read-only investigation and patch proposals before enabling push/merge.

**C. Lead-to-Proposal Automation**
FALTU qualifies inbound requests, asks missing discovery questions, drafts scope and pricing assumptions, and routes the proposal for human approval. It must not promise delivery dates, prices, or contractual terms without authorization.

### Tier 2 — Build After Task Runtime Proves Reliable

**D. Customer Support / Helpdesk Assistant** — Classify tickets, retrieve approved knowledge, draft responses, detect escalation, update a test CRM. Sending external messages or changing account/billing state requires policy and approval.

**E. Marketing and Growth Operations** — Research topics, draft content, generate SEO metadata, create campaign plans, and measure conversion. Publication and outbound outreach must be approval-gated.

**F. Research and Intelligence Desk** — Research a market, compare vendors, extract evidence, generate a sourced report, and track uncertainty. Require citations and source freshness for factual claims.

### Tier 3 — Optional Expansion

**G. Back-Office Operations** — invoices, document extraction, reconciliation support, scheduling, and reporting. Keep financial transactions approval-gated.

**H. Browser / Desktop Automation** — interact with business applications where stable APIs are unavailable. Add only after OS-level sandboxing and UI task benchmarks are in place.

**I. Data Analyst Agent Team** — query approved datasets, produce analyses, generate dashboards, and validate calculations. Enforce row/tenant-level data access controls.

**J. Enterprise Agent Platform** — tenant-specific agent catalog, custom workflows, external agents, governance policies, and usage accounting. This is a productization milestone, not an immediate engineering task.


## Part 13 — Prioritized Implementation Roadmap *(Research-Revised)*

### Stage 0 — Re-Establish a Trustworthy Baseline *(do first, no new features)*

- Check out a clean branch and record the commit SHA.
- Run the full test suite and save complete output.
- Fix or explain the two reported failing tests.
- Reconcile actual runtime Dot count against tests and documentation.
- Search all imports/callers of deprecated workflow engines.
- Verify every route's auth and flag behaviour.
- Verify all write tools — not only Dot descriptions — are covered by approval/sandbox/audit policies.
- Confirm current `run_dot()` and `workflow_graph` boundaries from source.

**Exit gate:** Reproducible test baseline, accurate registry, no unexplained active duplicate engine, evidence-backed source audit.



### Stage 1 — Choose the Vertical Slice

Implement one end-to-end demonstration: **inbound lead → discovery brief → proposal draft → human approval → project plan**.

- Define one synthetic customer and repeatable inputs.
- Define ground-truth expected outputs.
- Specify the steps and human gates.
- Capture baseline latency, model usage, cost, and human corrections.

**Exit gate:** This workflow can be executed and evaluated repeatedly without side effects.



### Stage 2 — Typed Task Runtime

Add the smallest task model around existing `run_dot()`. Do **not** add Redis/Celery or a new framework at this stage.

- Task, event, attempt, and artifact-reference schemas.
- Validated state transitions (see state machine in Part 6).
- Parent/root task correlation and idempotency keys.
- Step timeout and execution budgets.
- Structured result contract.
- Unit and integration tests.

**Exit gate:** A single task has clear ownership, state, evidence, and execution history.



### Stage 3 — First Controlled Multi-Agent Workflow

Use only 3-4 existing specialist Dots to prove collaboration. Suggested pilot:

| Dot | Role |
|---|---|
| `lead` / `researcher` | Structure customer requirements and supporting evidence |
| `architect` / `planner` | Produce plan and interface contract |
| `build` / `opencode` / `github_dev` | Produce a bounded patch or project artifact |
| `tester` / `reviewer` / `qa` | Independently verify the result |

Rules:
- Start with sequential and DAG patterns; permit parallelism only for independent tasks.
- Pass artifact references rather than entire transcripts.
- Bound delegation depth, agent count, retries, tokens, time, and cost.
- Require verifier acceptance before marking a task complete.

**Exit gate:** The multi-agent workflow beats a single-agent baseline on at least one preselected quality or human-effort metric without unacceptable increases in cost or failure rate.



### Stage 4 — Evaluation and Regression Harness

- Keep a versioned set of 20-50 representative FALTU tasks.
- Record task inputs, expected artifacts, acceptance criteria, allowed tools, and risk class.
- Run multiple trials for non-deterministic tasks.
- Compare single-agent, sequential multi-agent, and parallel DAG variants.
- Score quality, safety, latency, and cost. Store traces and artifact checksums.

**Exit gate:** Every orchestration change is evaluated against a reproducible baseline.



### Stage 5 — Project Memory

- Start with per-project facts and approved artifacts.
- Add keyword/metadata retrieval first.
- Add embeddings **only after** a retrieval evaluation demonstrates value.
- Add provenance, freshness, contradiction handling, expiry, and deletion.
- Test with LongMemEval-inspired multi-session and project-specific questions.

**Exit gate:** Memory increases correct retrieval without cross-project leakage or unsupported fact insertion.



### Stage 6 — Capability-Level Policy and Security Red Team

- Move from Dot-level `writes: bool` toward tool/capability-level permissions.
- Bind approvals to exact action, resource, task, and expiry.
- Verify sandbox isolation and network egress.
- Add prompt-injection and indirect-injection tests (see AgentDojo).
- Verify that untrusted agent/tool outputs cannot change system policy.
- Add audit trails for denied actions and attempted policy bypasses.

**Exit gate:** No unauthorized external side effects in the defined adversarial test suite.



### Stage 7 — Model Router and Provider Quality System

- Benchmark configured models on actual FALTU task categories.
- Add local-only policy for restricted project/customer data.
- Route by capability and measured quality/cost/latency.
- Add provider health checks and circuit breakers.
- Record all model/provider choices and fallback events.

**Exit gate:** Quality maintained or improved while cost/latency improves, with no policy leakage.



### Stage 8 — Protocol and Integration Expansion

- MCP adapters for tools where standardization reduces integration work.
- A2A only for independently deployed third-party or remote agents.
- Add one external connector at a time based on the primary use case.
- Apply the same permission, audit, and approval layer to every connector.

**Exit gate:** New integrations do not bypass FALTU's control plane.



### Stage 9 — Real-Time Operations and UX

- Task and agent timeline.
- Artifact and trace viewer.
- Approval inbox.
- Provider/cost/latency metrics.
- Replay of task events.
- 3D topology driven by **actual runtime events**, not static decorative links.

**Exit gate:** An operator can explain what happened in any workflow from task and trace evidence.



### Stage 10 — Production and Commercial Readiness

*Only after measured local reliability requires it:*

- PostgreSQL and/or shared state for multiple workers.
- Distributed task queue or durable workflow engine if required by measured workload.
- Tenant isolation, quotas, billing, backup and recovery.
- Deployment and rollback procedures.
- Customer onboarding and support.
- External security review and operational runbooks.

**Exit gate:** A real customer can use the platform safely with support, recovery, and cost controls.



### Implementation Order Summary

| Order | Milestone | Priority |
|---|---|---|
| 0 | Verify existing implementation and fix discrepancies | Immediate |
| 1 | Select and benchmark the primary business use case | Immediate |
| 2 | Typed task contracts and task lifecycle | Critical |
| 3 | Central multi-agent orchestration | Critical |
| 4 | Independent verification and evaluation system | Critical |
| 5 | Project-scoped memory and knowledge retrieval | High |
| 6 | Capability-based security and governance | Critical |
| 7 | Intelligent model routing | High |
| 8 | Recovery and durable task execution | High |
| 9 | MCP tools and selected integrations | Medium |
| 10 | Real-time Command Center and 3D universe | Medium |
| 11 | Multi-tenant and commercial productization | Later |
| 12 | Controlled self-improvement and research laboratory | Continuous |

> [!WARNING]
> Security and evaluation are **cross-cutting**. They should be developed alongside orchestration work, not postponed until after everything else.


## Part 14 — Architecture Decisions to Make Explicitly *(Research-Sourced)*

| # | Decision | Rationale |
|---|---|---|
| 1 | **Keep `workflow_graph` as the business workflow authority** | The new orchestration layer is a bounded agent-work subgraph, not a duplicate end-to-end engine |
| 2 | **Keep `run_dot()` as the single Dot call boundary** | Add orchestration above it, not around it in ways that bypass validation, telemetry, approvals, and provider handling |
| 3 | **Use hierarchical planning + DAG execution** | Do not build a free-for-all peer mesh — SILO-BENCH shows communication frequency ≠ coordination quality |
| 4 | **Use typed contracts and artifact references** | Avoid transcript-based collaboration as the primary interface |
| 5 | **Keep deterministic policy outside the LLM** | The model may propose an action; policy code decides whether it is allowed |
| 6 | **Use existing infrastructure first** | SQLite and in-process execution are acceptable for a measured local/single-worker pilot |
| 7 | **Do not migrate to LangGraph, CrewAI, AutoGen, or Temporal** unless a proof-of-concept demonstrates clear wins on FALTU requirements | Popular ≠ right; run a small PoC first |
| 8 | **Do not add more Dots before proving the current 31** are distinct, useful, permissioned, and evaluated | Prefer capabilities/skills and task routing over more agent personas |


## Part 15 — What NOT to Build Yet *(Research-Sourced)*

> [!CAUTION]
> These are explicitly deferred. Building them before the foundation is solid will create complexity without capability.

- A 50-100 agent swarm.
- Unrestricted all-to-all agent messaging.
- Multiple competing orchestration frameworks.
- Vector database before a memory benchmark demonstrates its value.
- Redis / Celery / Kafka before throughput or durability needs are measured.
- Automatic production code merges or deployments.
- Agents that can self-approve sensitive actions.
- A complex 3D dashboard before runtime events and traces are trustworthy.
- Broad integrations that do not support the chosen product wedge.
- Self-modifying production code without isolated evaluation and human release approval.


## Part 16 — First Three Engineering Deliverables *(Research-Sourced)*

Create these **before Phase 9 implementation begins:**

| File | Purpose |
|---|---|
| `docs/decisions/POST_RELIABILITY_AUDIT.md` | Verifies the reported completion claims; resolves test/registry/deprecation inconsistencies |
| `docs/decisions/FALTU_PRODUCT_WEDGE.md` | Defines the AI delivery desk use case, actors, workflows, human gates, expected artifacts, and business metrics |
| `docs/decisions/AGENT_TASK_RUNTIME_DESIGN.md` | Specifies task/result contracts, lifecycle, persistence, permissions, artifacts, retries, and boundaries with `run_dot()` and `workflow_graph` |
| `docs/decisions/MULTI_AGENT_EVALUATION_PLAN.md` | Defines the evaluation harness, benchmark selection, metrics, and baseline comparison methodology |

> [!IMPORTANT]
> Then implement a **vertical slice** before expanding the platform. The first milestone that demonstrates FALTU has become substantially more capable is: one complete customer project delivered through several collaborating Dots, with every task, approval, artifact, and verification step recorded.


## Part 17 — FALTU: Beyond Human-Level Intelligence *(Vision)*

> [!NOTE]
> This section defines FALTU's long-term research ambition. It describes capabilities that must be **designed toward and measured honestly** — not claimed before evidence exists. The important scientific distinction: AI does not have a directly comparable human IQ score. We measure abilities across many dimensions rather than claim an arbitrary IQ number. Our target is **superhuman performance on measurable tasks**, not an impressive number.

**F.A.L.T.U — Beyond Human-Level Intelligence**  
*A continuously learning, superhuman-capable autonomous intelligence system. Not just a chatbot. Not just 31 agents. Not just an automation platform. A system designed to reason, learn, discover, plan, create, solve, and execute at a level that exceeds human performance in measurable domains.*

### 17.1 Six Capabilities FALTU Must Develop

| # | Capability | Description |
|---|---|---|
| 01 | **Superhuman Reasoning** | Complex mathematics, logic, deduction, abstraction, strategic reasoning, and novel problem-solving |
| 02 | **Scientific Intelligence** | Generate hypotheses, investigate discoveries, design experiments, and verify scientific claims |
| 03 | **Superhuman Engineering** | Understand enormous codebases, design architecture, develop software, debug, and optimize systems |
| 04 | **Advanced Memory and Learning** | Learn from verified experience, transfer knowledge, and continuously improve operating procedures |
| 05 | **Multimodal Intelligence** | Understand text, images, audio, video, spatial data, software interfaces, and real-world information |
| 06 | **Collective Intelligence** | Coordinate specialist agents, distribute knowledge, challenge ideas, and combine independent solutions |

### 17.2 Research Benchmarks Defining the Challenge

| Benchmark | What FALTU Should Learn From It |
|---|---|
| ARC-AGI-3 | Learn unfamiliar environments and adapt from experience |
| METR Time Horizons | Measure reliability on increasingly complex, long-duration tasks |
| OSWorld 2.0 *(20.6% best-system success at 500 steps)* | Maintain context and complete complex workflows across applications |
| GAIA (ICLR 2024) | Combine reasoning, browsing, multimodal understanding, and tools |
| Humanity's Last Exam | Test advanced academic knowledge across disciplines |
| SILO-BENCH (ACL 2026) | Improve actual multi-agent reasoning, not just communication frequency |
| AgentDojo (NeurIPS 2024) | Resist adversarial instructions and malicious tool outputs |

### 17.3 Eight-Subsystem Intelligence Architecture

```mermaid
flowchart TD
    CC["Cognitive Core\nDeep reasoning and decision-making"]
    MR["Meta-Reasoning Engine\nEvaluates and improves its own reasoning"]
    KI["Knowledge Intelligence\nResearch, retrieval, knowledge synthesis"]
    MI["Memory Intelligence\nLong-term, episodic, procedural memory"]
    WM["World Model\nModels environments, outcomes, cause-effect"]
    CL["Collective Intelligence\nCoordinates specialist agents"]
    AI["Action Intelligence\nUses tools and executes plans"]
    VI["Verification Intelligence\nChallenges, tests, validates every result"]

    CC --> MR
    CC --> KI
    CC --> MI
    CC --> WM
    CC --> CL
    CL --> AI
    AI --> VI
    VI --> CC
    MI --> CC
    KI --> CC
    WM --> CC
```

| Subsystem | Main Function |
|---|---|
| **Cognitive Core** | Deep reasoning and decision-making |
| **Meta-Reasoning Engine** | Evaluates and improves its own reasoning process |
| **Knowledge Intelligence** | Research, retrieval, and knowledge synthesis |
| **Memory Intelligence** | Long-term, episodic, and procedural memory |
| **World Model** | Models environments, outcomes, and cause-effect relationships |
| **Collective Intelligence** | Coordinates specialist agents |
| **Action Intelligence** | Uses tools and executes plans |
| **Verification Intelligence** | Challenges, tests, and validates every important result |

### 17.4 The Meta-Reasoning Engine — Why It Matters

The Meta-Reasoning Engine must be able to ask:

- Am I solving the **correct** problem?
- Is my reasoning logically **valid**?
- What **assumptions** am I making?
- What **information is missing**?
- Can another independent approach produce a **better solution**?
- How can I **verify** my answer?
- Is additional computation **worth the cost**?

> [!TIP]
> This is more useful than simply asking one LLM to "think harder." It is a structural check on the quality of reasoning before committing to an action.

### 17.5 FALTU Superintelligence Evaluation (FSE)

*Proposed proprietary evaluation framework — not an established scientific IQ test.*

| Dimension | What to Measure |
|---|---|
| **Reasoning** | Logic, abstraction, and unfamiliar problems |
| **Knowledge** | Scientific and domain expertise |
| **Learning** | Adaptation and transfer to new tasks |
| **Engineering** | Software creation and debugging |
| **Autonomy** | Long-horizon execution and recovery |
| **Collective Intelligence** | Quality of multi-agent collaboration |
| **Reliability** | Accuracy, calibration, and safe execution |

**Compare FALTU against:**
- Its underlying individual models.
- Other agent architectures.
- Skilled human professionals performing the same tasks.
- Independent expert evaluation where automated grading is insufficient.

> [!CAUTION]
> Safety is a **hard acceptance requirement**, not a score that can be compensated for by better reasoning performance.

**Target:** Beat the matched human baseline on carefully selected tasks while maintaining equal or better reliability, quality, and cost. Then expand into increasingly general domains.

### 17.6 Three Levels of Ambition

```mermaid
flowchart LR
    L1["Level 1\nSuperhuman Specialist\n\nConsistently outperforms skilled humans\non selected software engineering,\nresearch, analytics, and automation tasks"]
    L2["Level 2\nGeneral-Purpose Intelligence\n\nTransfers knowledge across domains,\nunderstands unfamiliar environments,\nindependently solves new problems"]
    L3["Level 3\nASI Research Objective\n\nGeneral cognitive capabilities exceeding\nbest human experts across a broad range\nof intellectual domains\n\nNote: Unproven research objective"]

    L1 --> L2 --> L3

    style L1 fill:#3b82f6,color:#fff
    style L2 fill:#8b5cf6,color:#fff
    style L3 fill:#10b981,color:#fff
```

### 17.7 Five Research and Development Programmes

| Programme | Focus |
|---|---|
| **Cognitive Architecture Research** | Compare different reasoning, planning, and problem-solving architectures |
| **Foundation Model Intelligence** | Benchmark frontier and open models; determine when local inference, larger models, or specialized training is justified |
| **Learning and Adaptation** | Develop controlled experience learning, skill acquisition, knowledge transfer, and continual evaluation |
| **Collective Intelligence Research** | Experiment with hierarchical agents, independent solvers, communication-efficient collaboration, and result synthesis |
| **Superhuman Performance Laboratory** | Continuously evaluate FALTU against expert humans and strong AI systems using held-out tasks |

> [!WARNING]
> The configured Qwen3 4B and Llama 3.3 70B models cannot simply be transformed into frontier-level reasoning systems by adding more agents. **Model quality, system architecture, tools, training, and evaluation all matter.**


## Part 18 — Integration Platform (Phases 16-18)

### Phase 16 — External Service Integrations

```mermaid
flowchart TD
    FALTU["FALTU Core Engine"]

    subgraph Communication
        TG["Telegram\n@Preetikaa_bot"]
        WA["WhatsApp\nBusiness API"]
        EM["Email\nSMTP / SendGrid"]
        SL["Slack\nWebhook"]
    end

    subgraph Payments
        RZ["Razorpay"]
        ST["Stripe"]
        PP["PayPal"]
        IN["Invoice\nGenerator"]
    end

    subgraph Developer
        GH["GitHub\nAPI + Actions"]
        GL["GitLab\nCI/CD"]
        JR["Jira / Linear"]
        FG["Figma\nDesign API"]
    end

    subgraph Cloud
        AWS["AWS\nS3 / Lambda"]
        GCP["Google Cloud\nStorage / Run"]
        CF["Cloudflare\nTunnel / Workers"]
        VPS["VPS\nSSH Deploy"]
    end

    FALTU --> Communication
    FALTU --> Payments
    FALTU --> Developer
    FALTU --> Cloud
```

**Integration priority order:**

| Priority | Integration | Use Case |
|---|---|---|
| P0 | GitHub API | Auto-push generated projects to client repos |
| P0 | Razorpay webhooks | Payment confirmation → trigger delivery |
| P1 | WhatsApp Business | Lead ingress alongside Telegram |
| P1 | Cloudflare Tunnel | Public URL for every delivered project |
| P1 | SendGrid | Invoice + delivery confirmation email |
| P2 | Stripe | International payments |
| P2 | Jira / Linear | Project tracking for client deliveries |
| P3 | Figma API | Design-to-code pipeline |
| P3 | Slack | Internal team notifications |

### Phase 17 — Dot Marketplace

| Marketplace Feature | Description |
|---|---|
| Dot manifest schema | YAML spec declaring capabilities, permissions, resource bounds |
| Sandboxed Dot runner | Each marketplace Dot runs in isolated process with capability allowlist |
| Semantic versioning | Major/minor/patch with backwards-compat guarantees |
| Cryptographic signing | Publisher key-signs each Dot; engine verifies before install |
| Revenue sharing | 70 / 30 split (publisher / FALTU platform) via Stripe Connect |
| Rating and reviews | Star rating + structured capability review per Dot |
| Dependency resolution | Dot can declare dependencies on other Dots or libraries |
| Auto-update | Opt-in automatic patch updates with rollback |

### Phase 18 — Enterprise Features

| Enterprise Feature | Mechanism |
|---|---|
| Multi-tenancy | Tenant-isolated DB schemas + API key namespaces |
| RBAC | Role → permission mapping stored in DB; enforced in FastAPI dependencies |
| SSO | SAML 2.0 + OIDC; maps IdP groups to FALTU roles |
| Data residency | Per-tenant storage region configuration |
| Compliance reports | SOC 2 Type II evidence export; GDPR data subject requests |
| SLA monitoring | Uptime, latency, and error-rate dashboards with alerting |
| White-label delivery | Custom branding on delivered projects (logo, colours, domain) |
| Dedicated sandbox | Per-enterprise isolated execution cluster |


## Part 19 — Self-Improvement and Productization (Phase 19)

```mermaid
flowchart TD
    EXE["Execute task"] --> EVAL["Evaluate outcome\n(automated + human rating)"]
    EVAL --> STORE["Store in episodic\n+ semantic memory"]
    STORE --> PATTERN["Pattern extraction\n(weekly batch)"]
    PATTERN --> PROPOSAL["Generate improvement\nproposal"]
    PROPOSAL --> REVIEW["Human review\nvia Telegram"]
    REVIEW -->|Approved| IMPL["Implement change\n(code + tests)"]
    REVIEW -->|Rejected| LOG["Log rejection\nwith reasoning"]
    IMPL --> TEST["Run full test suite"]
    TEST -->|Pass| DEPLOY["Deploy to production"]
    TEST -->|Fail| ROLLBACK["Rollback + escalate"]
    DEPLOY --> EXE
    LOG --> PATTERN
    ROLLBACK --> LOG
```

| Self-Improvement Mechanism | Description |
|---|---|
| Outcome scoring | Every task scored on correctness, speed, cost, and client satisfaction |
| Failure post-mortem | Automated root-cause analysis on every failed task |
| Strategy evolution | Dot selection weights updated based on historical success rates |
| Prompt optimisation | A/B testing of prompt variants; winning variant becomes default |
| Capability gap detection | Identifies task classes with consistently low scores → proposes new Dot |
| Self-code generation | Proposes new Dot implementations as Python code for human review |
| Knowledge distillation | Compresses episodic memories into procedural rules periodically |


## Part 20 — Cross-Cutting Technical Initiatives

These run in parallel with all phased milestones. They are **continuous engineering programmes** — not phases — and must remain active throughout all future development.

| Programme | Owner Module | Key Metric | Frequency |
|---|---|---|---|
| **P1 — Test coverage maintenance** | `tests/` | >= 95% line coverage | Every PR |
| **P2 — Security gate enforcement** | CI: Semgrep, Trivy, Bandit | Zero high-severity findings | Every PR |
| **P3 — Model cost tracking** | `services/cost_tracker.py` | Cost per task < \$0.05 | Daily |
| **P4 — Latency budgets** | `middleware/timing.py` | p99 < 2s for all endpoints | Weekly |
| **P5 — Documentation freshness** | `docs/` + CI lint | No stale ADRs | Every PR |
| **P6 — Dependency hygiene** | `dependabot.yml` | No CVE-HIGH in deps | Weekly |
| **P7 — Telegram UX review** | `telegram_bot.py` | Approval round-trip < 60s | Monthly |


## Part 21 — Master Priority Schedule

```mermaid
flowchart TD
    subgraph NOW["Now: Immediate (Stage 0)"]
        T1["Fix all failing tests"]
        T2["Patch TEST_MODE bypass"]
        T3["Deploy signed approval tokens"]
        T4["Reconcile 31 Dot registry"]
        T5["Add Semgrep + Trivy to CI"]
    end

    subgraph Q1["Q1: Foundation (Stages 1-2)"]
        Q1A["Choose AI delivery desk wedge"]
        Q1B["Typed task contracts"]
        Q1C["Vertical slice: lead to approved proposal"]
    end

    subgraph Q2["Q2: Collaboration (Stages 3-4)"]
        Q2A["First 3-4 Dot multi-agent workflow"]
        Q2B["Evaluation and regression harness"]
        Q2C["Master Orchestrator Dot"]
    end

    subgraph Q3["Q3: Resilience (Stages 5-6)"]
        Q3A["Project-scoped memory"]
        Q3B["Capability-level security policy"]
        Q3C["Tamper-evident audit trail"]
    end

    subgraph Q4["Q4: Scale (Stages 7-10 + Phase 19)"]
        Q4A["Model router and provider quality"]
        Q4B["MCP and integration expansion"]
        Q4C["Enterprise multi-tenancy"]
        Q4D["Self-improvement loop"]
    end

    NOW --> Q1 --> Q2 --> Q3 --> Q4
```


## Part 22 — The 5 Generations of FALTU

```mermaid
flowchart LR
    G1["G1: Reactive\n2024 Q1\nSingle-turn responses\nManual lead handling\nBasic Telegram ingress"]
    G2["G2: Automated\n2024 Q2\n7-phase DAG engine\n31 specialist Dots\nBasic approval loop"]
    G3["G3: Intelligent\n2025 Q1\nGoal decomposition\nPersistent memory\nMulti-agent coordination"]
    G4["G4: Autonomous\n2025 Q4\nSelf-healing execution\nWorkflow DSL\nFull integration platform"]
    G5["G5: Self-Improving\n2026+\nContinuous learning\nCapability self-extension\nEnterprise SaaS"]

    G1 --> G2 --> G3 --> G4 --> G5

    style G1 fill:#94a3b8,color:#000
    style G2 fill:#3b82f6,color:#fff
    style G3 fill:#8b5cf6,color:#fff
    style G4 fill:#06b6d4,color:#fff
    style G5 fill:#10b981,color:#fff
```

| Generation | Status | Key Capability Unlocked |
|---|---|---|
| G1 — Reactive | Complete | Single Telegram command → single response |
| G2 — Automated | Complete | Full Lead-to-Cash DAG with 31 Dots |
| G3 — Intelligent | In progress | Goal decomposition, memory, multi-agent |
| G4 — Autonomous | Planned | Self-healing, DSL, integrations, marketplace |
| G5 — Self-Improving | Vision | Continuous learning, enterprise SaaS, self-extension |


## Part 23 — The 7 Continuous Engineering Programmes (Post-Phase 19)

These are **standing commitments that never end** — they define the ongoing engineering culture of the FALTU platform after all milestones are delivered.

### Programme 1 — Reliability as Code
Every reliability guarantee is expressed as a test, not a manual procedure. When a test is deleted, the guarantee is considered revoked.
- Minimum coverage: 95% line, 90% branch
- All integration tests run on every PR
- Performance regression tests gate every release

### Programme 2 — Zero-Trust Security Posture
The system assumes every component can be compromised and designs accordingly.
- All inter-service calls carry signed, short-lived tokens
- No ambient credentials in environment variables at runtime
- Secrets rotation fully automated with zero-downtime procedure
- Annual third-party penetration test

### Programme 3 — Transparent AI Decisions
Every autonomous decision is explainable, logged, and reversible.
- Natural-language reasoning summary stored with every audit event
- One-click human reversal of any AI action within 24 hours
- Monthly transparency report to Mohd Ashfaq

### Programme 4 — Cost-Aware Execution
Every task knows its compute budget before it starts.
- Per-task cost ceiling configurable per client
- Real-time cost dashboard on Telegram
- Automatic model downgrade when budget is 80% consumed

### Programme 5 — Living Documentation
Documentation is generated from code, not written separately.
- Diataxis 4-quadrant docs regenerated on every release
- API reference auto-generated from FastAPI OpenAPI spec
- Architecture diagrams regenerated from DAG topology at runtime

### Programme 6 — Client-Centric Quality
Every deliverable passes the same 13-point acceptance gate every time.
- Playwright headless tests on every generated project
- Mobile + desktop viewport screenshots archived per delivery
- Client satisfaction score captured via Telegram reaction

### Programme 7 — Ethical AI Governance
FALTU never acts on behalf of a client without an auditable human approval step for high-risk actions.
- Risk classification for every task type (Low / Medium / High / Critical)
- High and Critical tasks always require signed Telegram approval
- Quarterly ethics review of automation boundaries


## Part 24 — Ultimate FALTU Architecture — 6 Systems

```mermaid
flowchart TD
    subgraph INGRESS["1. Ingress Layer"]
        TG["Telegram Bot\n@Preetikaa_bot"]
        WA["WhatsApp\nBusiness API"]
        WH["Webhook\nEndpoints"]
        API["REST API\nFastAPI :8000"]
    end

    subgraph INTEL["2. Intelligence Layer"]
        DEC["Goal\nDecomposer"]
        MEM["Memory\nSystem"]
        ORC["Master\nOrchestrator"]
        PLN["Planning\nEngine"]
    end

    subgraph EXEC["3. Execution Layer"]
        DAG["Lead-to-Cash\nDAG Engine"]
        DOTS["31+ Specialist\nDots"]
        SBX["Secure\nSandbox"]
        SH["Self-Healing\nRecovery"]
    end

    subgraph DATA["4. Data Layer"]
        DB["PostgreSQL\nMain DB"]
        VDB["Vector DB\nSemantic Memory"]
        CACHE["Redis\nHot Cache"]
        AUD["Audit Log\n(append-only)"]
    end

    subgraph INT["5. Integration Layer"]
        GH["GitHub"]
        RZ["Razorpay"]
        CF["Cloudflare"]
        EXT["Other\nExternal APIs"]
    end

    subgraph OBS["6. Observability Layer"]
        LOG["Structured\nLogging"]
        MET["Metrics\nDashboard"]
        ALT["Telegram\nAlerts"]
        TR["Audit\nTrail UI"]
    end

    INGRESS --> INTEL
    INTEL --> EXEC
    EXEC --> DATA
    EXEC --> INT
    EXEC --> OBS
    DATA --> INTEL
    INT --> OBS
```

| System | Purpose | Key Technologies |
|---|---|---|
| **1. Ingress** | Receives all inbound signals from humans and external systems | FastAPI, python-telegram-bot, webhooks |
| **2. Intelligence** | Understands intent, retrieves context, plans execution | qwen3:4b, Groq, Chroma/pgvector |
| **3. Execution** | Runs Dots in order, handles failures, enforces sandboxing | Async Python, nsjail/Docker, asyncio |
| **4. Data** | Stores all state, memory, and audit records durably | PostgreSQL, SQLite, Redis, Vector DB |
| **5. Integration** | Connects to external services for delivery and payment | REST clients, Cloudflare, GitHub API |
| **6. Observability** | Makes system behaviour visible and diagnosable | Structured logs, Prometheus, Telegram |


## Part 25 — V1.0 Launch Criteria Checklist

The following must all be true before FALTU is offered as a commercial SaaS product to external clients:

| # | Criterion | Verification Method |
|---|---|---|
| L1 | 0 failing tests on `main` branch | `pytest` exit code 0 |
| L2 | All 31 Dots registered and tested | `GET /api/dots` count + test coverage |
| L3 | No high-severity security findings | Semgrep + Trivy report |
| L4 | No secrets in git history | `git log -S <pattern>` returns empty |
| L5 | TEST_MODE disabled in all prod configs | Config audit + integration test |
| L6 | Signed approval tokens deployed | `approval_tokens.py` unit tests pass |
| L7 | Full audit trail for every task | Audit log entry count = task count |
| L8 | Sandbox isolation verified | Escape attempt tests all blocked |
| L9 | Multi-agent orchestration live | End-to-end test: 3+ Dots in one workflow |
| L10 | Persistent memory operational | Context recall across sessions verified |
| L11 | CI pipeline fully green | GitHub Actions all-green badge |
| L12 | GDPR data deletion implemented | Subject request handler tested |
| L13 | SLA monitoring dashboard live | Latency + uptime metrics visible |
| L14 | Cloudflare Tunnel deployed | Public HTTPS URL resolves to FastAPI |
| L15 | Client acceptance test suite | 13-point Playwright gates pass |
| L16 | Evaluation harness active | 20+ FALTU tasks scored with baseline |
| L17 | Human vs autonomous responsibility documented | `RESPONSIBILITY_MATRIX.md` signed off |


## Part 26 — Three Long-Term Version Goals

### V1.0 — Reliable Commercial Platform *(target: Stage 10 complete)*

A platform Mohd Ashfaq can sell to external clients with confidence. Every autonomous action is logged, reversible, and approved. The 13-point acceptance gate runs on every delivery.

**Headline capability:** One Telegram message → fully delivered, tested, deployed software project with invoice.



### V2.0 — Collaborative Multi-Agent Ecosystem *(target: Phase 18 complete)*

A team of specialist AI agents that coordinate autonomously on complex multi-disciplinary projects. External developers can publish their own Dots to the marketplace. The evaluation harness proves capability gains are real.

**Headline capability:** A client describes a business problem; FALTU's agent team designs, builds, tests, deploys, and monitors the solution with weekly human check-ins only.



### V3.0 — Self-Improving AI Organisation *(target: Phase 19 complete + 1 year)*

A system that learns from every engagement, identifies its own capability gaps, proposes and implements improvements, and grows its own skill set over time — with human governance at every step. The FSE benchmark tracks measurable progress quarter by quarter.

**Headline capability:** FALTU's performance on a standard task benchmark improves measurably each quarter without manual model updates or prompt engineering.


## Part 27 — Human vs FALTU Responsibility Split

| Task Category | Human (Mohd Ashfaq) | FALTU Autonomous |
|---|---|---|
| Define business goals | Always | Never |
| Approve high-risk actions | Always | Never |
| Rotate secrets and credentials | Always | Never (proposes, never executes) |
| Lead qualification | Final approval | Initial scoring |
| Project planning | Review | Draft and decompose |
| Code generation | Review on request | Full generation |
| Testing | Review failures | Execute and interpret |
| Deployment | Approve | Execute post-approval |
| Invoice generation | Review | Generate |
| Client communication | Sensitive messages | Routine updates |
| Performance tuning | Strategic decisions | Tactical adjustments |
| Capability improvement proposals | Approve or reject | Identify and propose |
| Self-improvement implementation | Approve + human release gate | Propose code + run tests |


## Part 28 — Selected Research References

*32 papers, benchmarks, protocols, and engineering references reviewed 3 November 2026. This is a curated, relevant set — not a claim that every paper on the internet has been exhaustively enumerated.*

### Multi-Agent Architectures and Coordination

1. **MetaGPT** (ICLR 2024) — Role-based SOPs and intermediate verification for collaborative software development. https://proceedings.iclr.cc/paper_files/paper/2024/hash/6507b115562bb0a305f1958ccc87355a-Abstract-Conference.html
2. **Magentic-One** (Microsoft Research, 2024) — Lead orchestrator dynamically plans and delegates to specialized agents. https://www.microsoft.com/en-us/research/articles/magentic-one-a-generalist-multi-agent-system-for-solving-complex-tasks/
3. **MultiAgentBench** (ACL 2025) — Evaluates collaboration, milestone achievement, and coordination structures (star, chain, tree, graph). https://aclanthology.org/2025.acl-long.421/
4. **SILO-BENCH** (ACL 2026) — Coordination when agents hold partial information; increased communication does not automatically yield effective distributed reasoning. https://aclanthology.org/2026.acl-long.1354/
5. **Beyond Individual Intelligence** (2026 preprint) — Progression from individual capabilities to collaboration, fault attribution, and self-improvement. https://arxiv.org/abs/2605.14892
6. **LLM-Based Multi-Agent Orchestration Survey** (2026) — Centralized, decentralized, and hierarchical topologies. https://www.mdpi.com/1999-5903/18/6/326
7. **ReAct** (2022) — Foundational pattern interleaving reasoning, actions, and observations. https://research.google/blog/react-synergizing-reasoning-and-acting-in-language-models/

### Memory and Knowledge

8. **Survey on Memory Mechanism of LLM-based Agents** (ACM TOIS, 2025). https://doi.org/10.1145/3748302
9. **Memory in the Age of AI Agents** (2025 preprint). https://arxiv.org/abs/2512.13564
10. **Memory for Autonomous LLM Agents** (2026 preprint) — Write-manage-read loop, privacy, latency. https://arxiv.org/abs/2603.07670
11. **A-MEM: Agentic Memory** (2025 preprint) — Dynamically linked, evolving memory notes. https://arxiv.org/abs/2502.12110
12. **LongMemEval** (2024) — Long-term interactive memory, multi-session and temporal reasoning. https://arxiv.org/abs/2410.10813

### Coding, Tools, and Environments

13. **SWE-agent** (NeurIPS 2024) — Purpose-built interfaces for agents navigating repositories. https://proceedings.neurips.cc/paper_files/paper/2024/hash/5a7c947568c1b1328ccc5230172e1e7c-Abstract-Conference.html
14. **SWE-bench Verified** — Human-validated repository issue benchmark. https://www.swebench.com/verified.html
15. **WebArena** (ICLR 2024) — Long-horizon tasks across functional web applications. https://proceedings.iclr.cc/paper_files/paper/2024/hash/4410c0711e9154a7a2d26f9b3816d1ef-Abstract-Conference.html
16. **OSWorld** (2024) — Computer-use agents in real desktop environments. https://arxiv.org/abs/2404.07972
17. **OSWorld 2.0** (2026) — Long-horizon computer workflows; best system 20.6% success at 500 steps. https://arxiv.org/abs/2606.29537
18. **GAIA** (ICLR 2024) — Multi-step tool, browsing, reasoning, and multimodal assistant tasks. https://proceedings.iclr.cc/paper_files/paper/2024/hash/25ae35b5b1738d80f1f03a8713e405ec-Abstract-Conference.html
19. **τ-bench** (ICLR 2025) — Policy adherence and tool-agent-user interaction. https://proceedings.iclr.cc/paper_files/paper/2025/hash/1b126cc38b8638e07bef37e7b2bb72bf-Abstract-Conference.html
20. **AgentDojo** (NeurIPS 2024) — Tool-use prompt injection attacks and defenses. https://proceedings.neurips.cc/paper_files/paper/2024/hash/97091a5177d8dc64b1da8bf3e1f6fb54-Abstract-Datasets_and_Benchmarks_Track.html

### Evaluation and Routing

21. **From Benchmarks to Deployment** (AI Review, 2026) — Task success alone misses security, cost, maintainability, and workflow integration. https://doi.org/10.1007/s10462-026-11571-0
22. **LLM Agent Evaluation Systematic Survey** (2026 preprint). https://arxiv.org/abs/2603.11834
23. **EMNLP 2026 Routing Survey** — Task-specific model selection and routing strategies. https://aclanthology.org/2026.emnlp-main.routing-survey
24. **ARC-AGI-3** — Learning unfamiliar environments and adapting from experience. https://arcprize.org/arc-agi/3
25. **METR Time Horizons** — Reliability on increasingly complex, long-duration tasks. https://metr.org/time-horizons/
26. **Humanity's Last Exam** — Advanced academic knowledge across disciplines. https://doi.org/10.1038/s41586-025-09962-4

### Protocols and Standards

27. **Model Context Protocol (MCP) Specification** (2026-07-28) — Stateless protocol core, header-based routing, cacheable list responses, authorization hardening. https://blog.modelcontextprotocol.io
28. **Agent-to-Agent (A2A) Protocol** — Agent Cards, Messages, Tasks, Parts, Artifacts, streaming, push notifications. https://google.github.io/A2A/
29. **OpenTelemetry** — End-to-end distributed tracing for agent systems. https://opentelemetry.io/
30. **OWASP LLM Top 10** (2025) — Security risks specific to LLM applications. https://owasp.org/www-project-top-10-for-large-language-model-applications/

### Security

31. **AgentDojo** (NeurIPS 2024) — Prompt injection attacks and defenses for LLM agents (also listed above under Tools).
32. **OWASP Agentic AI Threats and Mitigations** (2026) — Capability-based permissions, adversarial testing, and governance for autonomous AI systems. https://owasp.org/www-project-agentic-ai/


## Glossary

| Term | Definition |
|---|---|
| **Dot** | A specialist AI agent module registered in `dots_engine.py`; each has a defined capability, tool set, and resource limit |
| **DAG** | Directed Acyclic Graph — the runtime topology of a FALTU workflow |
| **Approval Token** | A signed, single-use cryptographic token minted by Telegram callback or local CLI; authorises one specific Dot action |
| **Sandbox** | An isolated execution environment for generated code; prevents host file system and network access |
| **Task Contract** | A versioned JSON/Pydantic schema defining objective, inputs, acceptance criteria, capabilities, and budgets for one delegated task |
| **Artifact** | A durable, checksummed output of a task (file, report, patch, schema); agents exchange artifact references, not raw content |
| **Working Memory** | In-process context for a single task run; discarded after the run |
| **Episodic Memory** | Timestamped record of past interactions stored in a queryable database; scoped to project/tenant |
| **Semantic Memory** | Vector embeddings of past knowledge enabling similarity-based retrieval; scoped to project/tenant |
| **Procedural Memory** | Structured rules and strategies extracted from episodic memory via distillation |
| **Master Orchestrator** | The coordinator Dot that receives a decomposed plan and assigns sub-tasks to specialist Dots |
| **Provider Fallback** | The automatic chain: Ollama (local qwen3:4b) → Groq Cloud → Heuristic |
| **Acceptance Gate** | The 13-point automated test suite that every delivered project must pass before client delivery |
| **FSE** | FALTU Superintelligence Evaluation — proposed proprietary benchmark with 7 dimensions |
| **Meta-Reasoning Engine** | Subsystem that evaluates and improves FALTU's own reasoning process |
| **TEST_MODE** | A legacy environment variable that bypassed authentication; patched in Phase 8 |
| **BlockDAG** | A parallel task execution structure; migrated from deprecated module in Phase 8 |
| **gstack** | Garry Tan's specialist role set integrated as slash commands in the Vibe Coder CLI |
| **Superpowers** | Jesse Vincent's TDD suite integrated into the `/autoplan` pipeline |
| **MCP** | Model Context Protocol — standardized agent-to-tool integration protocol (2026-07-28 spec) |
| **A2A** | Agent-to-Agent Protocol — standardized inter-agent communication for independently hosted agents |
| **SILO-BENCH** | ACL 2026 benchmark for distributed coordination with partial information among agents |
| **AgentDojo** | NeurIPS 2024 benchmark for adversarial prompt-injection defenses in tool-using agents |
| **SWE-bench** | Real repository issue benchmark for evaluating software engineering agents |



## Document Metadata

| Field | Value |
|---|---|
| Document version | 3.0.0 |
| Original roadmap version | 2.1.0 |
| Research snapshot date | 3 November 2026 |
| Research sources reviewed | 32 papers, benchmarks, and protocols |
| Created | 2024 |
| Last updated | 2026-11-05 |
| Author | Mohd Ashfaq |
| Project | F.A.L.T.U — Fully Autonomous Lead-to-Utility |
| Repository | `D:\New folder (3)\ai automation` |
| Related documents | `docs/ARCHITECTURE.md`, `docs/STATUS.md`, `FALTU_PROJECT_DOCUMENTARY.md` |
| Convert to DOCX | `pandoc docs/FALTU_FUTURE_ROADMAP.md -o FALTU_FutureRoadmap.docx --toc` |
| Convert to PDF | Via `backend/scripts/convert_documentary.py` |