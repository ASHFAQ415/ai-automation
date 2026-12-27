# 📖 Project Domain Glossary (`GLOSSARY.md`)

> **Autonomous AI Lead-to-Sales & Project Builder Engine**  
> *Domain Language & Ubiquitous Vocabulary (Matt Pocock Domain-Modeling Standard)*

This glossary defines the authoritative domain terms used across all code, tests, Dot personas, and agent prompts in this repository. Use these exact terms; avoid drifting into generic synonyms.

---

## 🏛️ Core Business & Lifecycle Entities

### Lead
An inbound commercial inquiry from a business client seeking bespoke software or automation.
- **Ingress Channels:** WhatsApp, Telegram (`@Preetikaa_bot`), Discord, Gmail, REST Webhooks.
- **Temperatures:**
  - `HOT` ($\ge 75$): Clear high budget, urgent commercial need, well-specified.
  - `WARM` (45–74): Viable commercial interest with flexible timeline or moderate budget.
  - `COLD` ($< 45$): Vague inquiry, educational hobbyist, or non-commercial spam.
- **Lifecycle Statuses:** `NEW` $\rightarrow$ `SCORED` $\rightarrow$ `STAGE1_APPROVED` $\rightarrow$ `ADVANCE_PAID` $\rightarrow$ `IN_BUILD` $\rightarrow$ `DEMO_READY` $\rightarrow$ `DELIVERED` $\rightarrow$ `COMPLETED`.

### ProjectGoalPlan
A high-level architectural specification, tech stack contract, and feature roadmap synthesized by Hermes for an approved `Lead`. Contains title, target deliverable, core features, and system architecture.

### ProjectBuild
The concrete autonomous build record tracking the synthesis, compiling, testing, and delivery of a project in `projects/<project_slug>/`. Holds checksums, Playwright QA logs, and 13-gate verification reports.

---

## 🤖 Multi-Agent Swarm Vocabulary

### Dot
A domain-specialized, persona-bounded autonomous agent within the Hermes Swarm (`DOTS` registry in `dots_engine.py`). Each Dot has:
- An isolated session memory.
- A preferred model tier (Local Ollama vs Cloud Cascade).
- Mapped `SKILL.md` engineering workflows.
- A whitelist of authorized `Block` tools.

### Block
A self-contained, typed Pydantic tool unit conforming to AutoGPT block architecture.
- **Side Effects:**
  - `READ`: Safe queries, metrics, reports.
  - `WRITE`: Idempotent mutations, file authoring, drafting.
  - `IRREVERSIBLE`: State-altering commercial actions (charging payments, dispatching external messages).

---

## 📐 Deep Module & Architecture Vocabulary (`codebase-design`)

### Module
A unit of software that provides an interface and an implementation.

### Depth (Deep vs Shallow Module)
The ratio of implementation complexity to interface surface:
$$\text{Depth} = \frac{\text{Internal Implementation LOC}}{\text{Public Interface Surface Area}}$$
- **Deep Module:** A compact, simple interface hiding substantial internal logic (e.g., `growth_service.run_full_growth_suite()`, `execute_autonomous_build()`, `dev_team_pipeline`).
- **Shallow Module:** An interface almost as wide as its implementation, creating unnecessary cognitive indirection without hiding complexity. Target for deepening or consolidation.

### Seam
A boundary where an implementation can be altered or decoupled without altering its callers.
- *Rule of Seams:* One adapter = hypothetical seam; two adapters = real seam. Transport adapters (Telegram, WhatsApp, REST) sit behind an Ingress Seam.

### Locality
The discipline of keeping related state, business logic, and invariant checks together so understanding or altering an operation does not require hopping across scattered files.

### Deletion Test
A test for module shallowness: if deleting a module simply moves its complexity into the calling code rather than simplifying it, the module is shallow and should be absorbed.

---

## 🛡️ Quality & Verification Gates

### 13-Point Acceptance Gate
The deterministic verification pipeline executed before any generated project deliverable is promoted to `DEMO_READY`. Includes AST syntax verification, SecretSanitizer quarantine, Semgrep SAST, CycloneDX SBOM, headless Chrome Playwright testing, and SHA-256 cryptographic invariant freezing.

