"""Hermes / Faltu Virtual Engineering Team CLI.

Dual-Mode Terminal for:
1. Individual Developer / "Vibe Coder" — Interactive local IDE/CLI tool with Garry Tan gstack slash commands
2. Autonomous Business Agency / AI Consultancy Owner — Full Lead-to-Cash pipeline runner
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import Any

# Ensure backend root is on sys.path
CLI_DIR = Path(__file__).resolve().parent
BACKEND_DIR = CLI_DIR.parent.parent
WORKSPACE_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.dev_team_pipeline import dev_team_pipeline
from app.services.dot_service import run_dot
from app.services.dots_engine import DOTS, classify_intent

async def dispatch_to_dot(dot_name: str, user_query: str) -> str:
    """Send query directly to the named Dot agent."""
    dot_title, response_text = await run_dot(
        name=dot_name,
        prompt=user_query,
        session_id="vibe-coder-cli",
    )
    return response_text

# Terminal Colors & Icons
class Colors:
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    PURPLE = "\033[95m"
    BLUE = "\033[94m"
    BOLD = "\033[1m"
    RESET = "\033[0m"

def print_banner():
    banner = f"""
{Colors.CYAN}{Colors.BOLD}╔══════════════════════════════════════════════════════════════════════╗
║        ⚡ ONE MASTER AI SOFTWARE ENGINE (HERMES + GSTACK) ⚡          ║
║      Unified Solo Developer Vibe Coding + Autonomous Lead-to-Cash     ║
╚══════════════════════════════════════════════════════════════════════╝{Colors.RESET}
    """
    print(banner)


def print_help():
    help_text = f"""
{Colors.BOLD}Unified Virtual Engineering Team & Autonomous Pipeline:{Colors.RESET}

  {Colors.GREEN}/build <requirement>{Colors.RESET}       🚀 FULL AUTONOMOUS ENGINE: Takes idea -> Office Hours -> CEO/Eng -> TDD -> Code -> QA -> 13 Gates -> Live App!
  {Colors.GREEN}/office-hours <idea>{Colors.RESET}       YC Partner session: stress-tests assumptions, finds the narrow wedge & ICP.
  {Colors.GREEN}/autoplan <requirement>{Colors.RESET}    Runs full multi-role review loop (Office Hours -> CEO -> Eng -> Design -> TDD).
  {Colors.GREEN}/plan-ceo-review <req>{Colors.RESET}     CEO Review: ruthlessly cuts bloat, locks killer MVP features & ROI.
  {Colors.GREEN}/plan-eng-review <spec>{Colors.RESET}    Principal Architect: locks system design, schemas, and REST endpoints.
  {Colors.GREEN}/plan-design-review <path>{Colors.RESET} Anti-slop UI/UX audit: typography, glassmorphism, Bento layout & micro-interactions.
  {Colors.GREEN}/qa [path]{Colors.RESET}                 QA Lead: executes real headless Chrome Playwright testing & console error probe.
  {Colors.GREEN}/document-generate [path]{Colors.RESET}  Generates complete 4-quadrant Diataxis docs (Tutorial, How-To, Ref, Explain).
  {Colors.GREEN}/review [path]{Colors.RESET}             Staff Engineer AST code review: hunts logic bugs, bare excepts, and secrets.
  {Colors.GREEN}/deslop [path]{Colors.RESET}             Deslop Cleaner: deduplicates helpers, removes redundant imports & dead boilerplate.
  {Colors.GREEN}/cso [path]{Colors.RESET}                Chief Security Officer: scans OWASP injection, secrets, and security score.
  {Colors.GREEN}/freeze [path]{Colors.RESET}              Security Sentinel: creates cryptographic SHA-256 locks on invariant files.
  {Colors.GREEN}/reverse-engineer [target]{Colors.RESET} REA Reverse Engineer: binary inspection, bundle deobfuscation & clean-room synthesis.
  {Colors.GREEN}/growth [path]{Colors.RESET}            🚀 Full Growth Suite: SEO, AEO, sitemap.xml, robots.txt, GA4, Lighthouse DOM audit & Reddit campaign.
  {Colors.GREEN}/seo [path]{Colors.RESET}               SEO/AEO Sentinel: sitemap.xml, robots.txt (AI bot rules), Schema.org FAQ & Google Search Console.
  {Colors.GREEN}/audit [path]{Colors.RESET}             DOM Quality Auditor: mobile responsiveness, broken link probe, forms & dead buttons check.
  {Colors.GREEN}/reddit [path]{Colors.RESET}            Reddit & Local Directory: high-authority discussion drafts, AEO cite blocks & directories.
  {Colors.GREEN}/grill-me <idea/plan>{Colors.RESET}     Matt Pocock Socratic Interview: design tree frontier questioning with recommended answers.
  {Colors.GREEN}/find-skills <query>{Colors.RESET}      Vercel Skills Finder: searches the open agent skills ecosystem (skills.sh).
  {Colors.GREEN}/improve-architecture [path]{Colors.RESET} ArchitectDot: scans for deep-module deepening & generates visual HTML report.
  {Colors.GREEN}/to-tickets <plan>{Colors.RESET}        PlannerDot: decomposes plan into tracer-bullet tickets with dependency edges.
  {Colors.GREEN}/search <query>{Colors.RESET}            Unrestricted Codebase Search: regex/symbol scan across entire repository.
  {Colors.GREEN}/ask <question>{Colors.RESET}            Perplexica AI Search: answers ANY question with live web research & citations.
  {Colors.GREEN}/dots{Colors.RESET} or {Colors.GREEN}/models{Colors.RESET}          Lists all 31 specialized Dots and their configured LLMs.
  {Colors.GREEN}/chat <dot> <prompt>{Colors.RESET}        Directly chats with a specific specialized Dot in the Swarm.
  {Colors.GREEN}/exit{Colors.RESET}                       Exits the interactive terminal.
    """
    print(help_text)

def format_json_output(data: dict[str, Any], title: str = "Result"):
    print(f"\n{Colors.BOLD}{Colors.PURPLE}━━━ {title} ━━━{Colors.RESET}")
    print(json.dumps(data, indent=2, ensure_ascii=False))
    print(f"{Colors.PURPLE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━{Colors.RESET}\n")

async def handle_slash_command(command_str: str) -> None:
    parts = command_str.strip().split(maxsplit=1)
    if not parts:
        return

    cmd = parts[0].lower()
    arg = parts[1] if len(parts) > 1 else ""

    if cmd in ("/help", "help", "?"):
        print_help()

    elif cmd in ("/build", "build", "/ship", "ship"):
        req = arg or "Enterprise Task Management and Orchestration Suite"
        print(f"\n{Colors.CYAN}[Hermes Autonomous Engine]{Colors.RESET} Initiating full autonomous build for: '{req}'...")
        from app.database import AsyncSessionLocal, init_db
        from app.models import Lead, ProjectGoalPlan
        from app.services.ai_engine import generate_project_plan
        from app.services.project_builder import execute_autonomous_build

        await init_db()
        async with AsyncSessionLocal() as session:
            lead = Lead(
                name="Developer CLI Build",
                company="Autonomous Studio",
                email="dev@local.studio",
                phone="0000000000",
                source="vibe_cli",
                requirement=req,
                budget="₹50,000",
                timeline="Immediate",
                score=95,
                status="STAGE1_APPROVED",
                payment_status="ADVANCE_PAID",
                advance_amount=15000,
            )
            session.add(lead)
            await session.commit()
            await session.refresh(lead)

            print(f"{Colors.GREEN}[+] Ingested requirement as Lead #{lead.id}{Colors.RESET}")
            plan_dict = await generate_project_plan(
                {"name": lead.name, "requirement": lead.requirement, "budget": lead.budget, "timeline": lead.timeline},
                {"score": 95, "temperature": "HOT"},
            )
            plan = ProjectGoalPlan(
                lead_id=lead.id,
                title=plan_dict.get("title", "Autonomous Application Suite"),
                target_deliverable=plan_dict.get("target_deliverable", "Full-Stack Application"),
                core_features=json.dumps(plan_dict.get("core_features", ["CRUD", "Dashboard", "Export"])),
                tech_stack=json.dumps(plan_dict.get("tech_stack", ["FastAPI", "SQLite", "Vanilla JS", "Glassmorphic CSS"])),
                architecture_overview=plan_dict.get("architecture_overview", "FastAPI + Glassmorphic UI"),
                implementation_steps=json.dumps(plan_dict.get("implementation_steps", [])),
                approval_status="APPROVED",
            )
            session.add(plan)
            lead.status = "STAGE1_APPROVED"
            await session.commit()

            print(f"{Colors.CYAN}[*] Synthesizing, verifying, and executing Playwright QA...{Colors.RESET}")
            build_record = await execute_autonomous_build(lead_id=lead.id, db=session)
            format_json_output({
                "build_id": build_record.id,
                "project_name": build_record.project_name,
                "project_path": build_record.project_path,
                "status": build_record.status,
                "gates_passed": build_record.gate_passed,
                "artifact_checksum": build_record.artifact_checksum,
                "run_command": f"cd \"{build_record.project_path}\" && run_local.bat",
            }, "Hermes Autonomous Build Deliverable")

    elif cmd in ("/office-hours", "office-hours", "/wedge"):
        idea = arg or "An AI-powered automated client onboarding SaaS"
        print(f"\n{Colors.CYAN}[Office Hours]{Colors.RESET} Conducting YC-Partner product interrogation for: '{idea}'...")
        res = await dev_team_pipeline.run_office_hours(idea)
        format_json_output(res, "YC Office Hours & Wedge Discovery")

    elif cmd in ("/plan-ceo-review", "ceo-review", "/ceo"):
        req = arg or "Build a multi-tier customer support ticket escalation system"
        print(f"\n{Colors.CYAN}[CEO Review]{Colors.RESET} Challenging scope & trimming MVP bloat for: '{req}'...")
        res = await dev_team_pipeline.run_ceo_review(req)
        format_json_output(res, "Garry Tan /plan-ceo-review")

    elif cmd in ("/plan-eng-review", "eng-review", "/eng"):
        req = arg or "Timetable scheduling system with conflicts and CSV export"
        print(f"\n{Colors.CYAN}[Eng Review]{Colors.RESET} Locking architecture & API contracts for: '{req}'...")
        ceo_dummy = {"core_value_proposition": req, "must_have_features": ["CRUD", "Telemetry", "Export"]}
        res = await dev_team_pipeline.run_eng_review(req, ceo_dummy)
        format_json_output(res, "Principal Architect /plan-eng-review")

    elif cmd in ("/plan-design-review", "design-review", "/design"):
        target_path = Path(arg) if arg else (WORKSPACE_ROOT / "projects")
        print(f"\n{Colors.CYAN}[Design Review]{Colors.RESET} Auditing UI/UX aesthetics & anti-slop guidelines at {target_path}...")
        res = await dev_team_pipeline.run_design_review(str(arg or "Interactive Glassmorphic Dashboard"), target_path if target_path.exists() else None)
        format_json_output(res, "Anti-Slop /plan-design-review")

    elif cmd in ("/autoplan", "autoplan"):
        req = arg or "Real-time automated inventory tracking system with barcode lookup"
        print(f"\n{Colors.CYAN}[AutoPlan]{Colors.RESET} Running end-to-end multi-role pipeline (Office Hours -> CEO -> Eng -> Design -> TDD)...")
        res = await dev_team_pipeline.run_autoplan(req)
        format_json_output({
            "status": res["status"],
            "office_hours_wedge": res["office_hours"].get("killer_wedge_feature"),
            "ceo_must_haves": res["ceo_review"].get("must_have_features"),
            "eng_title": res["eng_review"].get("system_title"),
            "eng_endpoints": res["eng_review"].get("endpoints"),
            "design_score": res["design_review"].get("design_score"),
            "tdd_contract_lines": len(res.get("tdd_contract_suite", "").splitlines()),
        }, "Unified AutoPlan Suite")

    elif cmd in ("/review", "review", "/code-review"):
        target_path = Path(arg) if arg else WORKSPACE_ROOT
        print(f"\n{Colors.CYAN}[Code Review]{Colors.RESET} Scanning AST, logic bugs, and exceptions at: {target_path}...")
        res = dev_team_pipeline.run_code_review(target_path)
        format_json_output(res, "Staff Engineer /code-review")

    elif cmd in ("/cso", "cso", "/security"):
        target_path = Path(arg) if arg else WORKSPACE_ROOT
        print(f"\n{Colors.CYAN}[CSO Audit]{Colors.RESET} Running Chief Security Officer vulnerability audit at: {target_path}...")
        res = dev_team_pipeline.run_cso_security_review(target_path)
        format_json_output(res, "Chief Security Officer /cso Audit")

    elif cmd in ("/deslop", "deslop", "/deslop-shared-libs"):
        target_path = Path(arg) if arg else WORKSPACE_ROOT
        print(f"\n{Colors.CYAN}[Deslop]{Colors.RESET} Deduplicating helpers and cleaning boilerplate at: {target_path}...")
        res = dev_team_pipeline.run_deslop(target_path)
        format_json_output(res, "Deslop Shared Libs Refactorer")

    elif cmd in ("/qa", "qa", "/qa-only"):
        target_path = Path(arg) if arg else (WORKSPACE_ROOT / "projects")
        print(f"\n{Colors.CYAN}[QA Probe]{Colors.RESET} Executing real headless Chrome browser Playwright test on: {target_path}...")
        res = await dev_team_pipeline.run_playwright_qa(target_path)
        format_json_output(res, "Playwright Headless Browser /qa")

    elif cmd in ("/document-generate", "document-generate", "/diataxis"):
        target_path = Path(arg) if arg else (WORKSPACE_ROOT / "projects")
        print(f"\n{Colors.CYAN}[Diataxis Docs]{Colors.RESET} Generating 4-quadrant standard documentation in: {target_path}...")
        spec = {"system_title": target_path.name, "endpoints": ["GET /", "GET /api/health"], "tech_stack": ["FastAPI", "SQLite", "Vanilla JS"]}
        res = dev_team_pipeline.run_diataxis_doc_generation(target_path.name, spec, target_path)
        format_json_output(res, "Diataxis Documentation Suite")

    elif cmd in ("/freeze", "freeze"):
        target_path = Path(arg) if arg else WORKSPACE_ROOT
        print(f"\n{Colors.CYAN}[Freeze]{Colors.RESET} Locking critical invariant files with SHA-256 hashes at: {target_path}...")
        res = dev_team_pipeline.run_freeze(target_path)
        format_json_output(res, "Cryptographic Invariant Freeze")

    elif cmd in ("/reverse-engineer", "reverse-engineer", "/rea", "rea", "/reverse"):
        target = arg or "app.exe"
        print(f"\n{Colors.CYAN}[REA Reverse Engineer]{Colors.RESET} Analyzing target with REA + Ghidra suite: '{target}'...")
        res = dev_team_pipeline.run_reverse_engineer(target, WORKSPACE_ROOT)
        format_json_output(res, "REA (Reverse Engineer Anything) Engine")

    elif cmd in ("/growth", "growth"):
        from app.services.growth.growth_service import growth_service
        target = arg or "projects/gods_eye_view"
        print(f"\n{Colors.CYAN}[Growth Engine]{Colors.RESET} Running full SEO, AEO, GA4, and DOM Quality Suite on '{target}'...")
        res = growth_service.run_full_growth_suite(target)
        format_json_output(res, "Full Growth & Quality Audit Suite")

    elif cmd in ("/seo", "seo"):
        from app.services.growth.growth_service import growth_service
        target = arg or "projects/gods_eye_view"
        p = growth_service.resolve_project_path(target)
        print(f"\n{Colors.CYAN}[SEO Sentinel]{Colors.RESET} Generating sitemap, robots.txt (AI bot rules), and schema on '{target}'...")
        res = growth_service.run_seo_suite(p)
        format_json_output(res, "SEO, Sitemap & AEO Directives")

    elif cmd in ("/audit", "audit"):
        from app.services.growth.growth_service import growth_service
        target = arg or "projects/gods_eye_view"
        p = growth_service.resolve_project_path(target)
        print(f"\n{Colors.CYAN}[DOM Quality Audit]{Colors.RESET} Auditing mobile responsiveness, broken links, forms, and dead buttons on '{target}'...")
        res = growth_service.run_audit_suite(p)
        format_json_output(res, "Lighthouse & DOM Quality Audit")

    elif cmd in ("/reddit", "reddit", "/aeo", "aeo"):
        from app.services.growth.growth_service import growth_service
        target = arg or "projects/gods_eye_view"
        p = growth_service.resolve_project_path(target)
        print(f"\n{Colors.CYAN}[Reddit & AEO Syndication]{Colors.RESET} Generating anti-ban Reddit threads, AEO cite blocks & directory packet on '{target}'...")
        res = growth_service.run_syndication_suite(p)
        format_json_output(res, "Reddit Discussion & AEO Syndication Packet")

    elif cmd in ("/grill-me", "grill-me", "/grill", "grill"):
        req = arg or "Autonomous SaaS & Project Builder Platform"
        print(f"\n{Colors.CYAN}[GrillDot]{Colors.RESET} Initiating Matt Pocock Socratic interview on '{req}'...")
        resp = await dispatch_to_dot(dot_name="grill", user_query=f"Grill me relentlessly about this project plan: {req}")
        print(f"\n{Colors.BOLD}{Colors.PURPLE}━━━ GrillDot Socratic Frontier ━━━{Colors.RESET}\n")
        print(resp)
        print(f"\n{Colors.PURPLE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{Colors.RESET}\n")

    elif cmd in ("/find-skills", "find-skills", "/skills-find", "/skills"):
        query = arg or "react"
        print(f"\n{Colors.CYAN}[Skills Explorer]{Colors.RESET} Searching open agent skills ecosystem for '{query}'...")
        from app.blocks.growth_blocks import SkillsSearchBlock, SkillsSearchInput
        block = SkillsSearchBlock()
        res = await block.run(SkillsSearchInput(query=query))
        format_json_output(res.model_dump(), f"Agent Skills for '{query}'")

    elif cmd in ("/improve-architecture", "improve-architecture", "/architecture", "architecture", "/codebase-architecture"):
        target = arg or ""
        print(f"\n{Colors.CYAN}[ArchitectDot]{Colors.RESET} Scanning codebase for deep-module deepening opportunities...")
        from app.blocks.architecture_blocks import AnalyzeArchitectureBlock, AnalyzeArchitectureInput
        block = AnalyzeArchitectureBlock()
        res = await block.run(AnalyzeArchitectureInput(target_path=target))
        format_json_output({
            "target": res.target,
            "scanned_modules": res.scanned_modules_count,
            "total_loc": res.total_loc,
            "shallow_modules_count": res.shallow_count,
            "deep_modules_count": res.deep_count,
            "report_html_path": res.report_html_path,
            "top_deepening_opportunities": [
                {
                    "title": c["title"],
                    "strength": c["strength"],
                    "files": c["files"],
                    "problem": c["problem"][:120] + "...",
                    "solution": c["solution"][:120] + "...",
                }
                for c in res.top_candidates
            ],
        }, "ArchitectDot: Codebase Deepening Report")
        print(f"\n{Colors.BOLD}{Colors.GREEN}✨ Interactive Visual HTML Report:{Colors.RESET} {res.report_html_path}\n")

    elif cmd in ("/intelligence", "intelligence", "/faltu", "faltu"):
        query = arg or "Synthesize full system status, active leads, and swarm health."
        print(f"\n{Colors.CYAN}[F.A.L.T.U IntelligenceDot]{Colors.RESET} Synthesizing cognitive swarm intelligence across all 31 specialist dots...")
        resp = await dispatch_to_dot(
            dot_name="intelligence",
            user_query=query,
        )
        print(f"\n{Colors.BOLD}{Colors.PURPLE}━━━ F.A.L.T.U Master Intelligence Briefing ━━━{Colors.RESET}\n")
        print(resp)
        print(f"\n{Colors.PURPLE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{Colors.RESET}\n")

    elif cmd in ("/to-tickets", "to-tickets", "/tickets"):
        req = arg or "Full-Stack Feature Architecture"
        print(f"\n{Colors.CYAN}[PlannerDot /to-tickets]{Colors.RESET} Decomposing requirement into tracer-bullet tickets with dependency edges...")
        resp = await dispatch_to_dot(
            dot_name="planner",
            user_query=f"Break this plan into a set of tracer-bullet tickets with explicit blocking dependency edges: {req}",
        )
        print(f"\n{Colors.BOLD}{Colors.PURPLE}━━━ Tracer-Bullet Dependency Tickets ━━━{Colors.RESET}\n")
        print(resp)
        print(f"\n{Colors.PURPLE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{Colors.RESET}\n")

    elif cmd in ("/search", "search", "/find", "find"):
        if not arg:
            print(f"{Colors.YELLOW}Usage: /search <query_or_symbol>{Colors.RESET}")
            return
        from app.blocks.developer_blocks import CodeSearchBlock, CodeSearchInput
        print(f"\n{Colors.CYAN}[Unrestricted Codebase Search]{Colors.RESET} Searching repository for '{arg}'...")
        block = CodeSearchBlock()
        res = await block.run(CodeSearchInput(query=arg, max_results=20))
        format_json_output({
            "query": res.query,
            "total_matches": res.total_matches,
            "matches": res.matches,
        }, f"Code Search: '{arg}'")

    elif cmd in ("/ask", "ask", "/perplexica", "perplexica", "/research", "research"):
        if not arg:
            print(f"{Colors.YELLOW}Usage: /ask <question to research>{Colors.RESET}")
            return
        from app.blocks.ai_search_blocks import AISearchSynthesizeBlock, AISearchSynthesizeInput
        print(f"\n{Colors.CYAN}[Perplexica Live AI Search]{Colors.RESET} Researching question: '{arg}'...")
        block = AISearchSynthesizeBlock()
        res = await block.run(AISearchSynthesizeInput(question=arg))
        print(f"\n{Colors.BOLD}{Colors.PURPLE}━━━ Perplexica Grounded Answer ━━━{Colors.RESET}\n")
        print(res.answer)
        if res.sources:
            print(f"\n{Colors.CYAN}Sources Consulted ({len(res.sources)}):{Colors.RESET}")
            for i, s in enumerate(res.sources, 1):
                print(f"  [{i}] {s.get('title')} ({s.get('url')})")
        print(f"\n{Colors.PURPLE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{Colors.RESET}\n")

    elif cmd in ("/dots", "dots", "/models", "models", "/llms", "llms"):
        print(f"\n{Colors.BOLD}{Colors.PURPLE}=== F.A.L.T.U MULTI-AGENT DOTS SWARM & CONFIGURED LLMS ({len(DOTS)} SPECIALISTS) ==={Colors.RESET}")
        header = f"  {'DOT ID':<18} | {'PROVIDER':<12} | {'CONFIGURED LLM MODEL':<40} | {'SPECIALIST ROLE'}"
        print(f"{Colors.CYAN}{header}{Colors.RESET}")
        print("  " + "-" * 115)
        for dot_id, spec in DOTS.items():
            provider = spec.default_model_provider or "cascade"
            model = spec.preferred_model or "qwen3:4b (Ollama local)"
            role = spec.title or spec.name
            print(f"  {Colors.GREEN}{dot_id:<18}{Colors.RESET} | {Colors.YELLOW}{provider:<12}{Colors.RESET} | {Colors.CYAN}{model:<40}{Colors.RESET} | {role}")
        print(f"{Colors.PURPLE}==================================================================================================================={Colors.RESET}\n")
    elif cmd in ("/chat", "chat"):
        chat_parts = arg.split(maxsplit=1)
        if len(chat_parts) < 2:
            print(f"{Colors.YELLOW}Usage: /chat <dot_name> <message>{Colors.RESET}")
            return
        dot_name, user_msg = chat_parts[0], chat_parts[1]
        print(f"\n{Colors.CYAN}[Chatting with {dot_name}]{Colors.RESET} Dispatching query...")
        try:
            resp = await dispatch_to_dot(dot_name=dot_name, user_query=user_msg)
            print(f"\n{Colors.BOLD}{Colors.GREEN}{dot_name.upper()} Response:{Colors.RESET}\n{resp}\n")
        except Exception as e:
            print(f"{Colors.RED}Error chatting with {dot_name}: {e}{Colors.RESET}")

    elif cmd in ("/agency-demo", "agency-demo", "/agency"):
        print(f"{Colors.YELLOW}[Agency Demo] Not yet implemented. Use '/build <requirement>' instead.{Colors.RESET}")

    else:
        # Default fallback: Route through natural language Dots Router
        print(f"\n{Colors.CYAN}[Hermes Router]{Colors.RESET} Routing query to best specialist Dot: '{command_str}'...")
        try:
            target_dot = await classify_intent(command_str)
            result_title, result = await run_dot(
                name=target_dot,
                prompt=command_str,
                session_id="vibe-coder-cli",
            )
            print(f"\n{Colors.BOLD}{Colors.GREEN}{result_title} Output:{Colors.RESET}\n{result}\n")
        except Exception as e:
            print(f"{Colors.RED}Execution error: {e}{Colors.RESET}")

async def interactive_repl():
    print_banner()
    print_help()
    print(f"{Colors.YELLOW}Type your slash command or product requirement below (or '/exit' to quit):{Colors.RESET}\n")

    while True:
        try:
            user_input = input(f"{Colors.BOLD}{Colors.CYAN}vibe-coder > {Colors.RESET}").strip()
            if not user_input:
                continue
            if user_input.lower() in ("/exit", "exit", "quit", ":q"):
                print(f"{Colors.GREEN}Good luck shipping! Exiting Hermes Vibe Coder.{Colors.RESET}")
                break
            await handle_slash_command(user_input)
        except (KeyboardInterrupt, EOFError):
            print(f"\n{Colors.GREEN}Session terminated. Keep building!{Colors.RESET}")
            break
        except Exception as e:
            print(f"{Colors.RED}Unexpected error: {e}{Colors.RESET}")

def main():
    if len(sys.argv) > 1:
        full_cmd = " ".join(sys.argv[1:])
        asyncio.run(handle_slash_command(full_cmd))
    else:
        asyncio.run(interactive_repl())

if __name__ == "__main__":
    main()
