# AGENTS.md — Autonomous Agent Instruction & Reviewer Manifest

Welcome, AI Agent / Reviewer / Debugger.

This repository is an **Autonomous AI Lead-to-Sales & Project Builder Engine** created by **Mohd Ashfaq**.
Before inspecting, modifying, or executing tasks within this codebase, you **MUST** review:

👉 **Project Soul & Nervous System:** [PROJECT_SOUL.md](file:///d:/New%20folder%20(3)/ai%20automation/PROJECT_SOUL.md)  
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
     - `/clip` or `/video` (`ClipDot`): MoneyPrinterTurbo-inspired autonomous short-form video generation (Edge-TTS zero-cost voice, word-aligned subtitles, Pexels B-roll, ducked BGM, and vertical 9:16 MP4 shorts) & long video clipping.
     - `/unslop` (`UnslopDot`): 9-pass AST & CSS anti-AI-slop cleaner (spacing, colors, icons, layout, typography, motion).
     - `/frontend` (`FrontendDot`): Professional human product design engine enforcing the 8-Phase Frontend Build Protocol, 6 component states, and automated 100-point UI scoring.
     - `/self-improve` (`SelfImprovingDot`): Master autonomous self-learning, improving & evolution agent with permanent correction retention (ingesting user critique to prevent repetitive slop or template reuse) and automated quality scoring.
     - `/career` or `/jobs` (`CareerDot`): Autonomous career intelligence and job search sentinel querying Wellfound, RemoteOK, and Arbeitnow with 1-tap browser application and daily companion feed integration.

6. **Dual Operating Modalities:**
   - **Mode A: Autonomous Agency / AI Consultancy Owner Mode:**
     Runs the full Lead-to-Cash engine (`run_system.bat`): Webhook/WhatsApp/Telegram lead ingress -> qualification -> invoice/quote -> payment gate -> autonomous build -> 13-point gates (with Playwright QA, Diataxis docs, freeze verification) -> Cloudflare tunnel -> delivery.
   - **Mode B: Local Vibe Coder / Individual Developer Terminal CLI:**
     Run `vibe_team.bat` (or `python vibe_team.py`) in any CLI terminal or project folder to run slash commands interactively or as single-shot tasks.

7. **Graph-First Architecture Protocol (Mandatory Before Any Modifications):**
   - Whenever asked to add, create, or modify a capability, agent, or dot:
     1. **Inspect First**: Inspect existing project files, DAG nodes (`backend/app/graph/`), and Dots (`backend/app/services/dots_engine.py`).
     2. **Graph-First Presentation**: Produce or update the **Master Architecture Spec** ([docs/ARCHITECTURE.md](file:///d:/New%20folder%20(3)/ai%20automation/docs/ARCHITECTURE.md)) visualizing ingress channels, DAG transitions, active dots, and model cascades.
     3. **Architectural Mapping**: Clearly analyze and state whether the ask requires:
        - A **New Dot** (with dedicated block tools and SKILL.md),
        - An **Extension to an Existing Dot** (new tool blocks or prompts), or
        - A **New Node/Stage in the Lead-to-Cash DAG**.
     4. **Review & Approval**: Review this graph structure with Mohd Ashfaq before generating code or modifying existing files.

8. **Continuous Self-Learning & Anti-Template Frontend Invariant Protocol:**
   - Every frontend design or code generation task **MUST** follow the `# FRONTEND BUILD PROTOCOL`:
     - **Domain-Authentic Palette**: Derive palettes from real-world domain physics (finance = restrained obsidian/emerald, salon/hospitality = warm espresso/porcelain, safety/industrial = cast iron/hazard amber). Never default to generic AI purple/indigo gradients or neon glow.
     - **Distinct Layout Archetype**: Every product must have an archetype tailored to its core object (e.g. Master-Detail for CAD inspections, High-Density Table with Keypad for POS salon queues, Merkle-Audited Flow for debt settlements). Never repeat the same layout or card structure across projects.
     - **All 6 Component States**: Empty, loading, error with retry, partial, normal, and extreme data states.
     - **Permanent User Correction Retention**: Ingest and retain user feedback (e.g., *"the colour and the design is still same"*). An agent must immediately reject generic templates and compute distinct designs with verified contrast ratios and real multi-viewport tests.

For detailed architecture diagrams, component responsibilities, and debugging playbooks, read:
- **Master Architecture Spec:** [docs/ARCHITECTURE.md](file:///d:/New%20folder%20(3)/ai%20automation/docs/ARCHITECTURE.md)
- **Status & Verified Scan Report:** [docs/STATUS.md](file:///d:/New%20folder%20(3)/ai%20automation/docs/STATUS.md)

