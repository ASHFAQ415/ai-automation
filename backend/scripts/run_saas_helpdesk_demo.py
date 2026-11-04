"""Autonomous SaaS Customer Helpdesk & Ticket Routing Suite Demonstration.

Executes the full 7-step autonomous dev team pipeline:
1. Ingests client lead for CloudPulse Technologies
2. Runs Leadership Review (/plan-ceo-review & /plan-eng-review inspired by Garry Tan's gstack)
3. Injects Context7 version-specific docs (FastAPI 0.110+, Pydantic v2, SQLite WAL)
4. Synthesizes Superpowers test-first TDD suite (test_main.py)
5. Synthesizes full-stack deliverable files (main.py, index.html, requirements.txt, run_local.bat)
6. Executes Reviewer (/code-review AST bug hunter) & Cleaner (/simplify refactorer)
7. Executes QA (/qa live browser & DOM probe)
8. Evaluates 13-Point Enterprise Build Verification Gates deterministically
"""
from __future__ import annotations

import asyncio
import json
import logging
import sys
from pathlib import Path

# Set up paths so script can import backend app
SCRIPT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = SCRIPT_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from app.database import AsyncSessionLocal, init_db
from app.models import Lead, ProjectGoalPlan
from app.services.ai_engine import generate_project_plan
from app.services.dev_team_pipeline import dev_team_pipeline
from app.services.project_builder import execute_autonomous_build

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("helpdesk_demo")


async def main():
    print("=" * 75)
    print("   HERMES 7-STEP DEV TEAM ENGINE: SAAS CUSTOMER HELPDESK DEMO BUILD")
    print("=" * 75)

    await init_db()

    async with AsyncSessionLocal() as session:
        # 1. Ingest Commercial Lead
        lead = Lead(
            name="Sarah Lin",
            company="CloudPulse Technologies",
            email="sarah.lin@cloudpulse.io",
            phone="919876543299",
            source="telegram",
            requirement=(
                "We need an AI-powered SaaS customer helpdesk & ticket routing suite. "
                "Must include real-time ticket triage, priority scoring (P1-Critical to P4-Low), "
                "SLA countdown timers, agent assignment modal, status filters (Open, In Progress, Resolved), "
                "and resolution analytics dashboard."
            ),
            budget="INR 65,000",
            timeline="Urgent (2 days)",
            score=95,
            temperature="HOT",
            status="NEW",
        )
        session.add(lead)
        await session.commit()
        await session.refresh(lead)
        lead_id = lead.id
        print(f"\n[+] Ingested Client Lead #{lead_id}: {lead.name} ({lead.company})")
        print(f"    Requirement: {lead.requirement[:80]}...")
        print("    Budget: INR 65,000 | Timeline: Urgent (2 days)")

        # 2. Step 1: Leadership Review (gstack Garry Tan)
        print("\n[Step 1] Leadership Review (/plan-ceo-review & /plan-eng-review)...")
        ceo_review = await dev_team_pipeline.run_ceo_review(lead.requirement, lead.budget)
        print(f"    CEO Value Prop : {ceo_review.get('core_value_proposition')}")
        print(f"    Must-Have Specs: {ceo_review.get('must_have_features')}")
        print(f"    Scope Cuts     : {ceo_review.get('scope_cuts')}")

        eng_review = await dev_team_pipeline.run_eng_review(lead.requirement, ceo_review)
        print(f"    System Title   : {eng_review.get('system_title')}")
        print(f"    API Contracts  : {eng_review.get('endpoints')}")

        # 3. Step 2 & 3: Architect Plan with Context7 & Superpowers
        print("\n[Step 2 & 3] Architecting Plan with Context7 & Superpowers...")
        lead_dict = {
            "name": lead.name,
            "company": lead.company,
            "requirement": lead.requirement,
            "budget": lead.budget,
            "timeline": lead.timeline,
        }
        plan_dict = await generate_project_plan(lead_dict, {"score": 95, "temperature": "HOT"})
        plan = ProjectGoalPlan(
            lead_id=lead_id,
            title=plan_dict.get("title", "CloudPulse AI Customer Helpdesk & Ticket Routing Suite"),
            target_deliverable=plan_dict.get("target_deliverable", "Enterprise Helpdesk & SLA Routing Suite"),
            core_features=json.dumps(plan_dict.get("core_features", [])),
            tech_stack=json.dumps(plan_dict.get("tech_stack", ["FastAPI", "Pydantic v2", "Vanilla JS", "Glassmorphic CSS"])),
            architecture_overview=plan_dict.get("architecture_overview", "FastAPI backend with real-time ticket triage and SLA routing."),
            implementation_steps=json.dumps(plan_dict.get("implementation_steps", [])),
            approval_status="APPROVED",
        )
        session.add(plan)
        lead.status = "STAGE1_APPROVED"
        await session.commit()
        print(f"    Plan Created: {plan.title}")

        # 4. Step 4-7: Autonomous Code Synthesis, Review, Clean & QA
        print("\n[Step 4-7] Executing Autonomous Build Pipeline (OpenCode + Qwen + QA)...")
        build_record = await execute_autonomous_build(lead_id=lead_id, db=session)

        # 5. Output Verification
        print("\n" + "=" * 75)
        print("   DEV TEAM PIPELINE EXECUTION SUMMARY")
        print("=" * 75)
        print(f"Build ID       : {build_record.id}")
        print(f"Project Name   : {build_record.project_name}")
        print(f"Project Path   : {build_record.project_path}")
        print(f"Status         : {build_record.status}")
        print(f"Gate Passed    : {build_record.gate_passed}")
        print(f"Artifact Hash  : {build_record.artifact_checksum}")
        print(f"Generated Files: {build_record.generated_files}")

        print("\n--- Recent Build Logs ---")
        for line in (build_record.build_logs or "").splitlines()[-15:]:
            safe_line = line.encode("ascii", "replace").decode("ascii")
            print(f"  {safe_line}")

        assert build_record.gate_passed is True, "Build verification failed!"
        print("\n[SUCCESS] SaaS Helpdesk Demo Project synthesized, verified, and ready!")


if __name__ == "__main__":
    asyncio.run(main())
