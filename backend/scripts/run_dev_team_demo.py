"""Autonomous 7-Step Dev Team Pipeline End-to-End Demonstration Script.

Runs a complete lifecycle build for a commercial client deliverable:
1. Ingests domain requirement
2. Executes Leadership review (CEO & Eng)
3. Generates Superpowers TDD test suite (test_main.py)
4. Injects Context7 version-specific documentation
5. Synthesizes complete full-stack codebase
6. Executes Reviewer (/code-review) and Cleaner (/simplify) passes
7. Runs QA (/qa) DOM & Design probe
8. Evaluates 13-Point Enterprise Build Verification Gates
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

from app.database import AsyncSessionLocal, init_db
from app.models import Lead, ProjectGoalPlan
from app.services.ai_engine import generate_project_plan
from app.services.dev_team_pipeline import dev_team_pipeline
from app.services.project_builder import execute_autonomous_build

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("dev_team_demo")


async def main():
    print("=" * 70)
    print("   FALTU AUTONOMOUS 7-STEP DEV TEAM ENGINE — LIVE BUILD DEMO")
    print("=" * 70)

    await init_db()

    async with AsyncSessionLocal() as session:
        # 1. Create a commercial lead
        lead = Lead(
            name="Apex Academy",
            company="Apex Education Trust",
            email="principal@apexacademy.edu",
            phone="919876543210",
            source="whatsapp",
            requirement=(
                "We need an automated school timetable schedule system for Grades 8-12. "
                "Must include period matrix (Periods 1-7, Mon-Fri), classroom & teacher conflict alerts, "
                "subject teacher assignment modal, and instant CSV schedule export."
            ),
            budget="₹45,000",
            timeline="Urgent (3 days)",
            score=90,
            temperature="HOT",
            status="NEW",
        )
        session.add(lead)
        await session.commit()
        await session.refresh(lead)
        lead_id = lead.id
        print(f"\n[+] Ingested Client Lead #{lead_id}: {lead.name} ({lead.company})")
        print(f"    Requirement: {lead.requirement[:80]}...")

        # 2. Step 1: Leadership Review (CEO & Eng)
        print("\n[Step 1] Leadership Review (inspired by Garry Tan's gstack)...")
        ceo_review = await dev_team_pipeline.run_ceo_review(lead.requirement, lead.budget)
        print(f"    CEO Value Prop : {ceo_review.get('core_value_proposition')}")
        print(f"    Must-Have Specs: {ceo_review.get('must_have_features')}")
        print(f"    Scope Cuts     : {ceo_review.get('scope_cuts')}")

        eng_review = await dev_team_pipeline.run_eng_review(lead.requirement, ceo_review)
        print(f"    System Title   : {eng_review.get('system_title')}")
        print(f"    API Contracts  : {eng_review.get('endpoints')}")

        # 3. Architect Plan
        print("\n[Step 2 & 3] Architecting Plan with Context7 & Superpowers...")
        lead_dict = {
            "name": lead.name,
            "company": lead.company,
            "requirement": lead.requirement,
            "budget": lead.budget,
            "timeline": lead.timeline,
        }
        plan_dict = await generate_project_plan(lead_dict, {"score": 90, "temperature": "HOT"})
        plan = ProjectGoalPlan(
            lead_id=lead_id,
            title=plan_dict.get("title", "Apex Timetable System"),
            target_deliverable=plan_dict.get("target_deliverable", "Timetable Management Suite"),
            core_features=json.dumps(plan_dict.get("core_features", [])),
            tech_stack=json.dumps(plan_dict.get("tech_stack", ["FastAPI", "Vanilla JS", "Glassmorphic CSS"])),
            architecture_overview=plan_dict.get("architecture_overview", "Modular FastAPI backend with Glassmorphic frontend"),
            implementation_steps=json.dumps(plan_dict.get("implementation_steps", [])),
            approval_status="APPROVED",
        )
        session.add(plan)
        lead.status = "STAGE1_APPROVED"
        await session.commit()
        print(f"    Plan Created: {plan.title}")

        # 4. Trigger Autonomous Build
        print("\n[Step 4-7] Executing Autonomous Build Pipeline...")
        build_record = await execute_autonomous_build(lead_id=lead_id, db=session)

        # 5. Output Verification
        print("\n" + "=" * 70)
        print("   DEV TEAM PIPELINE EXECUTION SUMMARY")
        print("=" * 70)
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

        print("\n[OK] Dev Team Pipeline Execution Completed Successfully!")


if __name__ == "__main__":
    asyncio.run(main())
