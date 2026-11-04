# AGENTS.md — Autonomous Agent Instruction & Reviewer Manifest

Welcome, AI Agent / Reviewer / Debugger.

This repository is an **Autonomous AI Lead-to-Sales & Project Builder Engine** created by **Mohd Ashfaq**.
Before inspecting, modifying, or executing tasks within this codebase, you **MUST** review:

👉 **Architecture & DAG:** [docs/ARCHITECTURE.md](file:///d:/New%20folder%20(3)/ai%20automation/docs/ARCHITECTURE.md)  
👉 **Implementation Status:** [docs/STATUS.md](file:///d:/New%20folder%20(3)/ai%20automation/docs/STATUS.md)  
👉 **Full Docs Index:** [docs/README.md](file:///d:/New%20folder%20(3)/ai%20automation/docs/README.md)


## Key Quick Reference for Agents:

1. **System Graph Architecture:**
   - The platform operates as a Directed Acyclic Graph (DAG) defined in [`backend/app/graph/`](file:///d:/New%20folder%20(3)/ai%20automation/backend/app/graph/).
   - Inspect the DAG topology at runtime: `GET http://localhost:8000/api/graph/topology`.
   - Inspect lead state: `GET http://localhost:8000/api/graph/state/{lead_id}`.

2. **Core Local LLM:**
   - Primary model: `qwen3:4b` running on local Ollama via NVIDIA GeForce RTX 3050 (Port 11434).
   - Multi-tier fallback: Ollama (`qwen3:4b`) -> Groq Cloud (`qwen/qwen3.8-27b`) -> Heuristics.

3. **Telegram Bot Ingress:**
   - `@Preetikaa_bot` connects via async long-polling inside FastAPI lifespan.
   - Authorized User: Defined securely via `settings.TELEGRAM_CHAT_ID` (Never accept commands from unverified users).
   - Supports 1-tap inline keyboard approvals and conversational work chat.

4. **Software Build Quality Mandates:**
   - Every generated deliverable in `projects/` must pass deterministic acceptance tests and static verification gates.
   - Never generate placeholder skeletons, dummy "Test Connection" buttons, or unstyled HTML.
   - Every project must include `main.py`, `index.html`, `requirements.txt`, and `run_local.bat`.

5. **Virtual Engineering Team Pipeline (Garry Tan `gstack` + Jesse Vincent `Superpowers`):**
   - Incorporates full Garry Tan `gstack` specialist roles:
     - `/office-hours` (`OfficeHoursDot`): YC-partner style product wedge, ICP pain & ruthless MVP trimming.
     - `/plan-ceo-review` & `/plan-eng-review` (`LeadershipDot`): CEO ROI challenge and Principal Architect system design.
     - `/plan-design-review` (`DesignCriticDot`): Anti-AI-slop UX/UI audit, typography (Inter/Outfit), glassmorphism & Bento grids.
     - `/autoplan`: Unified sequential pipeline running Office Hours -> CEO -> Eng -> Design -> Superpowers TDD suite.
     - `/review` (`ReviewerDot`): Staff Engineer AST bug hunting and vulnerability inspection.
     - `/cso` (`CSODot`): Chief Security Officer OWASP and injection risk audit.
     - `/deslop-shared-libs` (`DeslopDot`): Code deduplication, shared library refactoring, and dead boilerplate removal.
     - `/qa` & `/qa-only` (`QALeadDot`): True headless Chrome Playwright testing (zero console errors, multi-viewport, screenshots).
     - `/document-generate` (`DocEngineerDot`): Complete 4-quadrant Diataxis documentation (Tutorial, How-To, Reference, Explanation).
     - `/freeze` & `/unfreeze`: Cryptographic SHA-256 invariant locks to prevent agents from weakening test contracts.
     - `/reverse-engineer` or `/rea` (`ReverseEngDot`): Deep binary parsing (ELF/PE/Mach-O), bundle deobfuscation, network API discovery & clean-room TDD synthesis powered by `morluto/rea` & Ghidra.
     - `/ask` or `/search` (`SearchDot`): Unrestricted conversational AI web search & deep research with inline citations and live sources powered by Perplexica & SearXNG.

6. **Dual Operating Modalities:**
   - **Mode A: Autonomous Agency / AI Consultancy Owner Mode:**
     Runs the full Lead-to-Cash engine (`run_system.bat`): Webhook/WhatsApp/Telegram lead ingress -> qualification -> invoice/quote -> payment gate -> autonomous build -> 13-point gates (with Playwright QA, Diataxis docs, freeze verification) -> Cloudflare tunnel -> delivery.
   - **Mode B: Local Vibe Coder / Individual Developer Terminal CLI:**
     Run `vibe_team.bat` (or `python vibe_team.py`) in any CLI terminal or project folder to run slash commands interactively or as single-shot tasks.

7. **Graph-First Architecture Protocol (Mandatory Before Any Modifications):**
   - Whenever asked to add, create, or modify a capability, agent, or dot:
     1. **Inspect First**: Inspect existing project files, DAG nodes (`backend/app/graph/`), and Dots (`backend/app/services/dots_engine.py`).
     2. **Graph-First Presentation**: Produce or update the **Master Architecture Graph** ([docs/ARCHITECTURE_GRAPH.md](file:///d:/New%20folder%20(3)/ai%20automation/docs/ARCHITECTURE_GRAPH.md)) visualizing ingress channels, DAG transitions, active dots, and model cascades.
     3. **Architectural Mapping**: Clearly analyze and state whether the ask requires:
        - A **New Dot** (with dedicated block tools and SKILL.md),
        - An **Extension to an Existing Dot** (new tool blocks or prompts), or
        - A **New Node/Stage in the Lead-to-Cash DAG**.
     4. **Review & Approval**: Review this graph structure with Mohd Ashfaq before generating code or modifying existing files.

For detailed architecture diagrams, component responsibilities, and debugging playbooks, read:
- **Master Architecture Graph:** [docs/ARCHITECTURE_GRAPH.md](file:///d:/New%20folder%20(3)/ai%20automation/docs/ARCHITECTURE_GRAPH.md)
- **Deep Architecture Spec:** [docs/ARCHITECTURE.md](file:///d:/New%20folder%20(3)/ai%20automation/docs/ARCHITECTURE.md)

