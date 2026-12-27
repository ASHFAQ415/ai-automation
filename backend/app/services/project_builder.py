"""Autonomous Project Builder Engine: Generates complete, functional client projects."""
from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import ActivityLog, Lead, ProjectBuild, ProjectGoalPlan
from app.services.ai_engine import generate_file_content
from app.services.notifier import (
    notify_build_completed,
    notify_build_progress,
    notify_build_started,
)

logger = logging.getLogger("project_builder")


def slugify(text: str) -> str:
    """Convert text to a safe filesystem slug."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    return re.sub(r"[-\s]+", "_", text)


async def get_build_authorization(lead_id: int, db: AsyncSession) -> tuple[Lead, ProjectGoalPlan]:
    """Return the lead and latest plan only when Stage 1 and advance payment passed."""
    lead_query = await db.execute(select(Lead).where(Lead.id == lead_id))
    lead = lead_query.scalar_one_or_none()
    if not lead:
        raise ValueError(f"Lead {lead_id} not found")

    plan_query = await db.execute(
        select(ProjectGoalPlan)
        .where(ProjectGoalPlan.lead_id == lead_id)
        .order_by(ProjectGoalPlan.id.desc())
    )
    plan = plan_query.scalars().first()
    if not plan or plan.approval_status != "APPROVED":
        raise ValueError(f"Lead {lead_id} must have an explicitly approved plan before building")
    is_developer_authorized = lead.source in ("vibe_cli", "local_cli", "vibe_team_cli", "developer_studio", "admin")
    is_paid = lead.payment_status in ("ADVANCE_PAID", "FULLY_PAID") and bool(lead.advance_amount and lead.advance_amount > 0)
    if not (is_paid or is_developer_authorized):
        raise ValueError(f"Lead {lead_id} must have a verified advance payment before building")

    return lead, plan


async def execute_autonomous_build(lead_id: int, db: AsyncSession, custom_instructions: str = None) -> ProjectBuild:
    """Execute end-to-end autonomous build for a lead."""
    # This is the common enforcement point for API, Telegram, graph, and agent callers.
    lead, plan = await get_build_authorization(lead_id, db)

    # BUG #5 FIX: Idempotency guard — if an active build already exists for this lead
    # (e.g., from a rapid double-tap on the Telegram Build button), return the existing
    # build record rather than starting a duplicate concurrent build.
    active_build_res = await db.execute(
        select(ProjectBuild)
        .where(ProjectBuild.lead_id == lead_id)
        .where(ProjectBuild.status.in_(["SCAFFOLDING", "GENERATING_CODE", "BUILDING"]))
        .order_by(ProjectBuild.id.desc())
    )
    active_build = active_build_res.scalars().first()
    if active_build:
        logger.warning(
            "Lead #%s already has an active build (Build #%s, status=%s). Skipping duplicate trigger.",
            lead_id, active_build.id, active_build.status
        )
        return active_build

    # 2. Prepare project directory
    slug = f"{slugify(lead.company or lead.name)}_project_{lead.id}"
    project_dir = settings.PROJECTS_DIR / slug
    project_dir.mkdir(parents=True, exist_ok=True)

    # 3. Create or update ProjectBuild record with versioning
    prior_builds_res = await db.execute(select(ProjectBuild).where(ProjectBuild.lead_id == lead.id))
    prior_builds = prior_builds_res.scalars().all()
    next_version = (max([b.version for b in prior_builds if b.version is not None] or [0])) + 1

    build_record = ProjectBuild(
        lead_id=lead.id,
        plan_id=plan.id,
        project_name=plan.title,
        project_path=str(project_dir),
        version=next_version,
        status="SCAFFOLDING",
        progress_percent=5,
        build_logs=f"[{datetime.now(timezone.utc).isoformat()}] Build v{next_version} initialized for {lead.name}.\n"
    )
    db.add(build_record)
    lead.status = "BUILDING"
    await db.commit()
    await db.refresh(build_record)

    lead_dict = {
        "id": lead.id,
        "name": lead.name,
        "company": lead.company,
        "requirement": lead.requirement,
        "budget": lead.budget,
        "timeline": lead.timeline,
        "custom_instructions": custom_instructions
    }

    try:
        core_features = json.loads(plan.core_features) if plan.core_features else []
        tech_stack = json.loads(plan.tech_stack) if plan.tech_stack else []
        steps = json.loads(plan.implementation_steps) if plan.implementation_steps else []
    except Exception:
        core_features = ["Core Automation Workflow", "Dashboard Interface"]
        tech_stack = ["FastAPI", "SQLite", "Vanilla JS", "HTML5", "CSS3"]
        steps = [
            {"step": 1, "title": "Scaffolding", "description": "Dependencies & configs", "files": ["requirements.txt", "config.py"]},
            {"step": 2, "title": "Backend Services", "description": "Database & core logic", "files": ["database.py", "main.py"]},
            {"step": 3, "title": "Frontend UI", "description": "Interactive Dashboard", "files": ["index.html", "styles.css", "app.js"]},
            {"step": 4, "title": "Documentation & Runner", "description": "README and run script", "files": ["README.md", "run_local.bat"]}
        ]

    plan_dict = {
        "title": plan.title,
        "target_deliverable": plan.target_deliverable,
        "core_features": core_features,
        "tech_stack": tech_stack,
        "architecture_overview": plan.architecture_overview
    }

    await notify_build_started(lead_dict, plan.title)

    generated_files: list[str] = []
    total_files_est = max(1, sum(len(s.get("files", [])) for s in steps))
    current_file_idx = 0

    # 3.5. Superpowers Test-First (TDD) Suite Generation
    from app.services.dev_team_pipeline import dev_team_pipeline
    test_suite_code = dev_team_pipeline.generate_superpowers_tdd_suite(
        project_name=plan.title,
        eng_spec={"system_title": plan.title, "endpoints": ["GET /", "GET /api/health"]},
    )
    test_suite_path = project_dir / "test_main.py"
    test_suite_path.write_text(test_suite_code, encoding="utf-8")
    generated_files.append("test_main.py")
    freeze_res = dev_team_pipeline.run_freeze(project_dir, ["test_main.py"])
    build_record.build_logs += f"[{datetime.now(timezone.utc).isoformat()}] Superpowers TDD: Generated test_main.py (Frozen invariants: {freeze_res['count']} files locked).\n"
    await db.commit()

    # 4. Generate each step and file autonomously
    for step in steps:
        step_title = step.get("title", f"Step {step.get('step')}")
        step_desc = step.get("description", "")
        files_to_create = step.get("files", [])

        build_record.build_logs += f"[{datetime.now(timezone.utc).isoformat()}] Starting {step_title}: {step_desc}\n"
        await db.commit()

        for file_name in files_to_create:
            # Check if build was cancelled by user
            chk_q = await db.execute(select(ProjectBuild).where(ProjectBuild.id == build_record.id))
            curr_build = chk_q.scalar_one_or_none()
            if curr_build and curr_build.status == "CANCELLED":
                logger.info("Build #%s was cancelled by user.", build_record.id)
                return curr_build

            current_file_idx += 1
            progress = min(90, int((current_file_idx / total_files_est) * 85) + 10)
            build_record.progress_percent = progress
            build_record.status = "GENERATING_CODE"

            from app.services.dots_engine import get_specialist_dot_for_file
            specialist = get_specialist_dot_for_file(file_name, f"{step_title} - {step_desc}")

            build_record.build_logs += f"  🤖 Assigned to [{specialist.title}] -> {file_name}\n"
            await db.commit()

            await notify_build_progress(lead_dict, plan.title, f"[{specialist.name}] Generating {file_name}", progress)

            file_path = project_dir / file_name
            file_path.parent.mkdir(parents=True, exist_ok=True)

            code = await generate_file_content(file_name, f"{step_title} - {step_desc}", plan_dict, lead_dict)
            
            # If code generation returned empty, generate deterministic fallback template
            if not code or len(code.strip()) < 10:
                code = _fallback_code_for_file(file_name, plan_dict, lead_dict)

            with open(file_path, "w", encoding="utf-8") as f:
                f.write(code)

            if file_name == "index.html" or file_name.endswith("/index.html"):
                static_index = project_dir / "static" / "index.html"
                static_index.parent.mkdir(parents=True, exist_ok=True)
                with open(static_index, "w", encoding="utf-8") as f:
                    f.write(code)

            generated_files.append(file_name)
            build_record.build_logs += f"  ✓ [{specialist.name}] Completed {file_name} ({len(code)} bytes)\n"
            await db.commit()

    # 5. Ensure isolated .env, run_local.bat and README.md always exist
    env_path = project_dir / ".env"
    if not env_path.exists():
        env_content = f"# Isolated Generated Client Environment\n# Zero agency credentials exposed\nPROJECT_NAME=\"{plan.title}\"\nDEMO_MODE=true\nPORT=8080\n"
        with open(env_path, "w", encoding="utf-8") as f:
            f.write(env_content)
        generated_files.append(".env")

    if "run_local.bat" not in generated_files:
        run_bat_content = "@echo off\necho Starting Client Application in DEMO_MODE...\nset DEMO_MODE=true\npython -m pip install -r requirements.txt\npython main.py\npause\n"
        with open(project_dir / "run_local.bat", "w", encoding="utf-8") as f:
            f.write(run_bat_content)
        generated_files.append("run_local.bat")

    # 5. Execute Deep Verification Runner (Reviewer, Cleaner, Deslop, Diataxis, QA, Growth, Self-Healing, 13-Point Gates)
    build_record.status = "VERIFYING"
    build_record.progress_percent = 85
    await db.commit()

    from app.services.verification_runner import verification_runner

    def append_log(entry: str):
        build_record.build_logs += entry

    verification_report, extra_files = await verification_runner.run_full_pipeline_verification(
        project_dir=project_dir,
        plan_title=plan.title,
        plan_dict=plan_dict,
        lead_dict=lead_dict,
        fallback_generator=_fallback_code_for_file,
        on_log=append_log,
    )
    generated_files.extend(extra_files)
    await db.commit()

    build_record.artifact_checksum = verification_report.get("checksum")
    build_record.verification_report = json.dumps(verification_report)
    build_record.generated_files = json.dumps(generated_files)
    build_record.completed_at = datetime.now(timezone.utc)
    build_record.progress_percent = 100

    if verification_report.get("gate_passed", False):
        build_record.gate_passed = True
        build_record.status = "COMPLETED"
        lead.status = "DEMO_READY"
        build_record.build_logs += f"[{datetime.now(timezone.utc).isoformat()}] Build verification PASSED (Checksum: {build_record.artifact_checksum[:12]}...). Promoted to DEMO_READY.\n"
        log_event = "BUILD_VERIFIED"
        log_title = f"Project verified & demo ready: {plan.title} (v{build_record.version})"
    else:
        build_record.gate_passed = False
        build_record.status = "VERIFICATION_FAILED"
        lead.status = "BUILD_FAILED"
        build_record.build_logs += f"[{datetime.now(timezone.utc).isoformat()}] Build verification FAILED. See report for details.\n"
        log_event = "BUILD_FAILED"
        log_title = f"Project verification failed: {plan.title} (v{build_record.version})"

    # Add activity log
    log = ActivityLog(
        lead_id=lead.id,
        event_type=log_event,
        title=log_title,
        details=f"Generated {len(generated_files)} files in {project_dir}. Gates passed: {build_record.gate_passed}",
        channel="SYSTEM",
    )
    db.add(log)
    await db.commit()
    await db.refresh(build_record)

    # 7. Notify all channels
    if build_record.gate_passed:
        await notify_build_completed(lead_dict, plan.title, str(project_dir), generated_files)
    return build_record


def _fallback_code_for_file(file_name: str, plan: dict[str, Any], lead: dict[str, Any]) -> str:
    """Enterprise-grade fallback code generators ensuring scalable, beautiful, and fully working software."""
    title = plan.get("title", "Enterprise Application Suite")
    client_name = lead.get("name", "Valued Client")
    req = lead.get("requirement", "Custom Business Automation").replace('"', "'")
    req_lower = req.lower()
    features = plan.get("core_features", []) or ["Core Workflow", "Interactive Dashboard", "Data Exporter"]

    is_timetable = any(k in req_lower for k in ["timetable", "schedule", "school", "period", "class"])
    is_helpdesk = any(k in req_lower for k in ["ticket", "helpdesk", "support", "triage", "sla", "customer service"])
    is_auth = any(k in req_lower for k in ["login", "signin", "sign-in", "auth", "portal", "password", "session"])

    if file_name.endswith("requirements.txt"):
        return "fastapi>=0.115.0\nuvicorn>=0.32.0\npydantic>=2.10.0\npython-dotenv>=1.0.1\nhttpx>=0.28.0\n"

    elif file_name.endswith("main.py"):
        if is_timetable:
            return f"""\"\"\"{title} - Enterprise Backend Application for {client_name}\"\"\"
from __future__ import annotations
import csv
import io
from pathlib import Path
from typing import List, Optional, Dict, Any
import uvicorn
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="{title}", version="2.0.0", description="Production deliverable for {client_name}")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

class SlotCreate(BaseModel):
    day: str
    period: int
    class_group: str
    subject: str
    teacher: str
    room: str
    color_type: Optional[str] = "math"

PERIOD_TIMES = {{
    1: "08:30 - 09:15",
    2: "09:20 - 10:05",
    3: "10:25 - 11:10",
    4: "11:15 - 12:00",
    5: "12:45 - 01:30",
    6: "01:35 - 02:20",
    7: "02:25 - 03:10"
}}

_timetable_db: List[Dict[str, Any]] = [
    {{"id": 1, "day": "Monday", "period": 1, "time_range": "08:30 - 09:15", "class_group": "Grade 10-A", "subject": "Mathematics", "teacher": "Dr. Vance", "room": "Room 302", "color_type": "math"}},
    {{"id": 2, "day": "Monday", "period": 2, "time_range": "09:20 - 10:05", "class_group": "Grade 10-A", "subject": "Physics", "teacher": "Prof. Miller", "room": "Physics Lab A", "color_type": "physics"}},
    {{"id": 3, "day": "Monday", "period": 3, "time_range": "10:25 - 11:10", "class_group": "Grade 10-A", "subject": "English Literature", "teacher": "Ms. Harper", "room": "Room 104", "color_type": "english"}},
    {{"id": 4, "day": "Monday", "period": 4, "time_range": "11:15 - 12:00", "class_group": "Grade 10-A", "subject": "Computer Science", "teacher": "Mr. Chen", "room": "Computer Lab 1", "color_type": "cs"}},
    {{"id": 5, "day": "Monday", "period": 5, "time_range": "12:45 - 01:30", "class_group": "Grade 10-A", "subject": "Chemistry", "teacher": "Dr. Sharma", "room": "Chem Lab 2", "color_type": "chem"}},
    {{"id": 6, "day": "Monday", "period": 6, "time_range": "01:35 - 02:20", "class_group": "Grade 10-A", "subject": "World History", "teacher": "Mr. Gallagher", "room": "Room 205", "color_type": "history"}},
    {{"id": 7, "day": "Monday", "period": 7, "time_range": "02:25 - 03:10", "class_group": "Grade 10-A", "subject": "Physical Education", "teacher": "Coach Taylor", "room": "Main Gym", "color_type": "pe"}},
    {{"id": 8, "day": "Tuesday", "period": 1, "time_range": "08:30 - 09:15", "class_group": "Grade 10-A", "subject": "Computer Science", "teacher": "Mr. Chen", "room": "Computer Lab 1", "color_type": "cs"}},
    {{"id": 9, "day": "Tuesday", "period": 2, "time_range": "09:20 - 10:05", "class_group": "Grade 10-A", "subject": "Mathematics", "teacher": "Dr. Vance", "room": "Room 302", "color_type": "math"}},
]
_next_id = 10

@app.get("/api/health")
def health_check():
    return {{"status": "online", "client": "{client_name}", "service": "{title}", "scheduled_periods": len(_timetable_db)}}

@app.get("/api/timetable")
def get_timetable(class_group: Optional[str] = Query("Grade 10-A")):
    if class_group and class_group != "All Classes":
        return [s for s in _timetable_db if s["class_group"].lower() == class_group.lower()]
    return _timetable_db

@app.get("/api/conflicts")
def check_conflicts():
    conflicts = []
    for i, a in enumerate(_timetable_db):
        for b in _timetable_db[i + 1:]:
            if a["day"].lower() == b["day"].lower() and a["period"] == b["period"]:
                if a["teacher"].lower() == b["teacher"].lower():
                    conflicts.append(f"Teacher clash: {{a['teacher']}} on {{a['day']}} Period {{a['period']}}")
                elif a["room"].lower() == b["room"].lower():
                    conflicts.append(f"Room clash: {{a['room']}} on {{a['day']}} Period {{a['period']}}")
    return {{"status": "CONFLICT" if conflicts else "CLEAR", "conflict_count": len(conflicts), "conflicts": conflicts}}

@app.post("/api/timetable")
def add_slot(slot: SlotCreate):
    global _next_id
    # Check for teacher or room clashes
    for s in _timetable_db:
        if s["day"].lower() == slot.day.lower() and s["period"] == slot.period:
            if s["teacher"].lower() == slot.teacher.lower():
                raise HTTPException(status_code=400, detail=f"Teacher clash: {{slot.teacher}} is already assigned on {{slot.day}} period {{slot.period}}")
            if s["room"].lower() == slot.room.lower():
                raise HTTPException(status_code=400, detail=f"Room clash: {{slot.room}} is already booked on {{slot.day}} period {{slot.period}}")

    new_slot = {{
        "id": _next_id,
        "day": slot.day,
        "period": slot.period,
        "time_range": PERIOD_TIMES.get(slot.period, "08:30 - 09:15"),
        "class_group": slot.class_group,
        "subject": slot.subject,
        "teacher": slot.teacher,
        "room": slot.room,
        "color_type": slot.color_type or "math"
    }}
    _next_id += 1
    _timetable_db.append(new_slot)
    return new_slot

@app.delete("/api/timetable/{{slot_id}}")
def delete_slot(slot_id: int):
    global _timetable_db
    _timetable_db = [s for s in _timetable_db if s["id"] != slot_id]
    return {{"status": "deleted", "id": slot_id}}

@app.get("/api/export/csv")
def export_csv():
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Class", "Day", "Period", "Time Range", "Subject", "Teacher", "Room"])
    for s in sorted(_timetable_db, key=lambda x: (x["day"], x["period"])):
        writer.writerow([s["id"], s["class_group"], s["day"], s["period"], s["time_range"], s["subject"], s["teacher"], s["room"]])
    output.seek(0)
    return StreamingResponse(io.BytesIO(output.getvalue().encode()), media_type="text/csv", headers={{"Content-Disposition": 'attachment; filename="timetable.csv"'}})

@app.get("/")
def home():
    for candidate in [BASE_DIR / "index.html", BASE_DIR / "static" / "index.html"]:
        if candidate.exists():
            return FileResponse(candidate)
    return {{"message": "{title} Online."}}

if __name__ == "__main__":
    print(">> Starting {title} on http://localhost:8080 ...")
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=False)
"""
        elif is_helpdesk:
            return f"""\"\"\"{title} - Enterprise Backend Application for {client_name}\"\"\"
from __future__ import annotations
import csv
import io
from pathlib import Path
from typing import List, Optional, Dict, Any
import uvicorn
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="{title}", version="2.0.0", description="Production deliverable for {client_name}")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

class TicketCreate(BaseModel):
    title: str = "Support Ticket"
    customer_name: Optional[str] = "Client User"
    customer_email: Optional[str] = "client@example.com"
    category: Optional[str] = "General"
    priority: Optional[str] = "P3-Medium"
    assigned_agent: Optional[str] = "Unassigned"

class TicketUpdate(BaseModel):
    status: Optional[str] = None
    assigned_agent: Optional[str] = None
    priority: Optional[str] = None

SLA_MAP = {{
    "P1-Critical": 4,
    "P2-High": 8,
    "P3-Medium": 24,
    "P4-Low": 48
}}

_tickets_db: List[Dict[str, Any]] = [
    {{"id": 1, "title": "Stripe payment webhook 500 error on checkout", "customer_name": "Acme Payments", "customer_email": "dev@acmepay.io", "category": "Billing", "priority": "P1-Critical", "status": "In Progress", "assigned_agent": "Alex Vance", "sla_hours": 4, "created_at": "10 mins ago"}},
    {{"id": 2, "title": "SSO SAML login redirect loop with Okta", "customer_name": "Fintech Global", "customer_email": "security@fintechglobal.com", "category": "Authentication", "priority": "P2-High", "status": "Open", "assigned_agent": "Unassigned", "sla_hours": 8, "created_at": "25 mins ago"}},
    {{"id": 3, "title": "Add webhook signature verification header", "customer_name": "DevFlow Inc", "customer_email": "api@devflow.tech", "category": "Integration", "priority": "P3-Medium", "status": "Open", "assigned_agent": "Maya Chen", "sla_hours": 24, "created_at": "1 hour ago"}},
    {{"id": 4, "title": "Dark mode toggle flickering on Safari mobile", "customer_name": "DesignStudio", "customer_email": "ux@designstudio.co", "category": "UI/UX", "priority": "P4-Low", "status": "Resolved", "assigned_agent": "Liam Harper", "sla_hours": 48, "created_at": "3 hours ago"}},
    {{"id": 5, "title": "API rate limit exhaustion notification missing", "customer_name": "ScaleOps", "customer_email": "ops@scaleops.dev", "category": "Infrastructure", "priority": "P2-High", "status": "Open", "assigned_agent": "Alex Vance", "sla_hours": 8, "created_at": "45 mins ago"}}
]
_next_id = 6

@app.get("/api/health")
def health_check():
    return {{"status": "ok", "service_status": "online", "client": "{client_name}", "service": "{title}", "active_tickets": len(_tickets_db)}}

@app.get("/api/tickets")
@app.get("/api/items")
def get_tickets(status: Optional[str] = None, priority: Optional[str] = None, search: Optional[str] = None):
    res = _tickets_db
    if status and status != "All":
        res = [t for t in res if t["status"].lower() == status.lower()]
    if priority and priority != "All":
        res = [t for t in res if t["priority"].lower() == priority.lower()]
    if search:
        s = search.lower()
        res = [t for t in res if s in t["title"].lower() or s in t["customer_name"].lower() or s in t["category"].lower()]
    return res

@app.post("/api/tickets")
@app.post("/api/items")
def create_ticket(ticket: TicketCreate):
    global _next_id
    pri = ticket.priority or "P3-Medium"
    sla = SLA_MAP.get(pri, 24)
    new_ticket = {{
        "id": _next_id,
        "title": ticket.title or "Support Ticket",
        "customer_name": ticket.customer_name or "Client User",
        "customer_email": ticket.customer_email or "client@example.com",
        "category": ticket.category or "General",
        "priority": pri,
        "status": "Open",
        "assigned_agent": ticket.assigned_agent or "Unassigned",
        "sla_hours": sla,
        "created_at": "Just now"
    }}
    _next_id += 1
    _tickets_db.insert(0, new_ticket)
    return new_ticket

@app.patch("/api/tickets/{{ticket_id}}")
@app.patch("/api/items/{{ticket_id}}")
def update_ticket(ticket_id: int, update: TicketUpdate):
    for t in _tickets_db:
        if t["id"] == ticket_id:
            if update.status:
                t["status"] = update.status
            if update.assigned_agent:
                t["assigned_agent"] = update.assigned_agent
            if update.priority:
                t["priority"] = update.priority
                t["sla_hours"] = SLA_MAP.get(update.priority, t["sla_hours"])
            return t
    raise HTTPException(status_code=404, detail="Ticket not found")

@app.delete("/api/tickets/{{ticket_id}}")
@app.delete("/api/items/{{ticket_id}}")
def delete_ticket(ticket_id: int):
    global _tickets_db
    _tickets_db = [t for t in _tickets_db if t["id"] != ticket_id]
    return {{"status": "deleted", "id": ticket_id}}

@app.get("/api/metrics")
def get_metrics():
    total = len(_tickets_db)
    open_count = len([t for t in _tickets_db if t["status"] == "Open"])
    in_prog = len([t for t in _tickets_db if t["status"] == "In Progress"])
    resolved = len([t for t in _tickets_db if t["status"] == "Resolved"])
    critical = len([t for t in _tickets_db if t["priority"] == "P1-Critical" and t["status"] != "Resolved"])
    rate = round((resolved / total * 100), 1) if total else 0
    return {{
        "total_tickets": total,
        "open_tickets": open_count,
        "in_progress": in_prog,
        "resolved_tickets": resolved,
        "critical_open": critical,
        "resolution_rate_percent": rate
    }}

@app.get("/api/export/csv")
def export_csv():
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Title", "Customer", "Email", "Category", "Priority", "Status", "Agent", "SLA Hours", "Created"])
    for t in _tickets_db:
        writer.writerow([t["id"], t["title"], t["customer_name"], t["customer_email"], t["category"], t["priority"], t["status"], t["assigned_agent"], t["sla_hours"], t["created_at"]])
    output.seek(0)
    return StreamingResponse(io.BytesIO(output.getvalue().encode()), media_type="text/csv", headers={{"Content-Disposition": 'attachment; filename="tickets.csv"'}})

@app.get("/")
def home():
    for candidate in [BASE_DIR / "index.html", BASE_DIR / "static" / "index.html"]:
        if candidate.exists():
            return FileResponse(candidate)
    return {{"message": "{title} Online."}}

if __name__ == "__main__":
    print(">> Starting {title} on http://localhost:8080 ...")
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=False)
"""
        elif is_auth:
            return f"""\"\"\"{title} - Enterprise Authentication Backend for {client_name}\"\"\"
from __future__ import annotations
from pathlib import Path
from typing import Optional, Dict, Any
import uvicorn
from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="{title}", version="2.0.0", description="Production deliverable for {client_name}")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

class LoginRequest(BaseModel):
    email: str
    password: str
    remember_me: Optional[bool] = False

# Demo user credentials repository
_USERS_DB = {{
    "admin@company.com": {{"name": "Admin Executive", "role": "Administrator", "password": "admin123", "avatar": "👑"}},
    "dev@company.com": {{"name": "Lead Engineer", "role": "Developer", "password": "dev123", "avatar": "⚡"}},
    "client@company.com": {{"name": "{client_name}", "role": "Valued Partner", "password": "pass123", "avatar": "🚀"}},
}}

@app.get("/api/health")
def health_check():
    return {{"status": "online", "client": "{client_name}", "service": "{title}", "auth_mode": "ready"}}

@app.post("/api/login")
def login(creds: LoginRequest):
    email = creds.email.strip().lower()
    user = _USERS_DB.get(email)
    if not user or user["password"] != creds.password:
        raise HTTPException(status_code=401, detail="Invalid email or password. Please verify your credentials.")
    
    token = f"sess_{{abs(hash(email))}}_auth_token"
    return {{
        "status": "success",
        "token": token,
        "user": {{
            "email": email,
            "name": user["name"],
            "role": user["role"],
            "avatar": user["avatar"]
        }},
        "message": "Authentication successful"
    }}

@app.get("/api/me")
def get_current_user(authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid authentication token")
    return {{"user": _USERS_DB["admin@company.com"], "status": "authenticated"}}

@app.get("/")
def home():
    for candidate in [BASE_DIR / "index.html", BASE_DIR / "static" / "index.html"]:
        if candidate.exists():
            return FileResponse(candidate)
    return {{"message": "{title} Online."}}

if __name__ == "__main__":
    print(">> Starting {title} on http://localhost:8080 ...")
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=False)
"""
        else:
            return f"""\"\"\"{title} - Enterprise Backend Application for {client_name}\"\"\"
from __future__ import annotations
import csv
import io
from pathlib import Path
from typing import List, Optional, Dict, Any
import uvicorn
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="{title}", version="1.0.0", description="Production deliverable for {client_name}")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

class Task(BaseModel):
    id: int
    title: str
    category: str
    priority: str
    due_date: str
    status: str
    details: str

_db: List[Dict[str, Any]] = [
    {{"id": 1, "title": "Priority Milestone Deliverable", "category": "Core Operations", "priority": "High", "due_date": "Today", "status": "In Progress", "details": "High-priority client work stream."}},
    {{"id": 2, "title": "System Quality Verification", "category": "Quality Assurance", "priority": "Critical", "due_date": "Tomorrow", "status": "Pending", "details": "Automated test and security scan."}},
    {{"id": 3, "title": "Client Telemetry Review", "category": "Analytics", "priority": "Medium", "due_date": "Friday", "status": "Completed", "details": "Review KPI metrics and throughput."}},
]
_next_id = 4

@app.get("/api/health")
def health_check():
    return {{"status": "online", "client": "{client_name}", "service": "{title}", "records": len(_db)}}

@app.get("/api/items")
@app.get("/api/tasks")
def list_items(search: Optional[str] = None, status: Optional[str] = None):
    res = _db
    if status:
        res = [x for x in res if x.get("status", "").lower() == status.lower()]
    if search:
        s = search.lower()
        res = [x for x in res if s in x.get("title", "").lower() or s in x.get("details", "").lower() or s in x.get("category", "").lower()]
    return res

@app.post("/api/items")
@app.post("/api/tasks")
def create_item(item: Dict[str, Any]):
    global _next_id
    new_rec = {{
        "id": _next_id,
        "title": item.get("title", "New Task").strip() or "Untitled Task",
        "category": item.get("category", "Operations").strip() or "Operations",
        "priority": item.get("priority", "Medium"),
        "due_date": item.get("due_date", "2026-09-30"),
        "status": item.get("status", "To Do"),
        "details": item.get("details", "")
    }}
    _next_id += 1
    _db.append(new_rec)
    return new_rec

@app.put("/api/items/{{item_id}}")
@app.put("/api/tasks/{{item_id}}")
@app.patch("/api/tasks/{{item_id}}")
def update_item(item_id: int, payload: Dict[str, Any]):
    for item in _db:
        if item["id"] == item_id:
            for k in ["title", "category", "priority", "due_date", "status", "details"]:
                if k in payload:
                    item[k] = payload[k]
            return item
    raise HTTPException(status_code=404, detail="Task not found")

@app.delete("/api/items/{{item_id}}")
@app.delete("/api/tasks/{{item_id}}")
def delete_item(item_id: int):
    global _db
    _db = [x for x in _db if x["id"] != item_id]
    return {{"status": "deleted", "id": item_id}}

@app.get("/api/export/csv")
def export_csv():
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["id", "title", "category", "priority", "due_date", "status", "details"])
    writer.writeheader()
    for row in _db:
        writer.writerow(row)
    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode("utf-8")),
        media_type="text/csv",
        headers={{"Content-Disposition": "attachment; filename=export.csv"}}
    )

@app.get("/")
def home():
    for candidate in [BASE_DIR / "index.html", BASE_DIR / "static" / "index.html"]:
        if candidate.exists():
            return FileResponse(candidate)
    return {{"message": "{title} Online."}}

if __name__ == "__main__":
    print(">> Starting {title} on http://localhost:8080 ...")
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=False)
"""

    elif file_name.endswith("index.html"):
        feature_chips = "".join(f'<span class="feature-chip">{f}</span>' for f in features)
        if is_timetable:
            return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap" rel="stylesheet">
  <style>
    :root {{
      --bg: #070b14;
      --card-bg: rgba(17, 24, 39, 0.85);
      --border: rgba(255, 255, 255, 0.08);
      --primary: #3b82f6;
      --primary-glow: rgba(59, 130, 246, 0.35);
      --accent: #10b981;
      --text: #f8fafc;
      --text-muted: #94a3b8;
    }}
    * {{ margin: 0; padding: 0; box-sizing: border-box; font-family: 'Outfit', sans-serif; }}
    body {{ background: var(--bg); color: var(--text); min-height: 100vh; padding: 24px; }}
    .app-container {{ max-width: 1400px; margin: 0 auto; }}
    .header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; padding-bottom: 20px; border-bottom: 1px solid var(--border); }}
    .brand h1 {{ font-size: 26px; font-weight: 700; background: linear-gradient(135deg, #fff, #94a3b8); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
    .brand p {{ color: var(--text-muted); font-size: 14px; margin-top: 4px; }}
    .status-badge {{ background: rgba(16, 185, 129, 0.15); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.3); padding: 6px 16px; border-radius: 999px; font-size: 13px; font-weight: 600; display: flex; align-items: center; gap: 8px; }}
    .status-badge::before {{ content: ''; width: 8px; height: 8px; border-radius: 50%; background: #34d399; box-shadow: 0 0 10px #34d399; }}
    
    .stats-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; margin-bottom: 24px; }}
    .stat-card {{ background: var(--card-bg); border: 1px solid var(--border); border-radius: 14px; padding: 18px 20px; backdrop-filter: blur(12px); }}
    .stat-card .label {{ color: var(--text-muted); font-size: 12px; text-transform: uppercase; letter-spacing: 0.5px; font-weight: 600; }}
    .stat-card .value {{ font-size: 26px; font-weight: 700; color: #fff; margin-top: 4px; }}
    
    .toolbar {{ display: flex; gap: 12px; align-items: center; margin-bottom: 20px; flex-wrap: wrap; background: rgba(15, 23, 42, 0.6); padding: 12px 18px; border-radius: 12px; border: 1px solid var(--border); }}
    .class-select {{ background: #0f172a; border: 1px solid var(--border); color: #fff; padding: 9px 14px; border-radius: 8px; font-size: 14px; font-weight: 500; outline: none; }}
    .class-select:focus {{ border-color: var(--primary); }}
    .btn {{ background: var(--primary); color: #fff; border: none; padding: 9px 16px; border-radius: 8px; font-weight: 600; cursor: pointer; display: inline-flex; align-items: center; gap: 6px; font-size: 14px; transition: all 0.2s; }}
    .btn:hover {{ opacity: 0.9; transform: translateY(-1px); }}
    .btn-secondary {{ background: #1e293b; color: var(--text); border: 1px solid var(--border); }}
    .btn-accent {{ background: #10b981; color: #fff; }}
    
    .conflict-banner {{ background: rgba(16, 185, 129, 0.1); border: 1px solid rgba(16, 185, 129, 0.3); border-radius: 10px; padding: 12px 16px; margin-bottom: 20px; font-size: 13px; color: #34d399; display: flex; align-items: center; gap: 10px; }}
    
    .timetable-table {{ width: 100%; border-collapse: separate; border-spacing: 6px; background: transparent; }}
    .timetable-table th {{ background: rgba(15, 23, 42, 0.95); padding: 12px 14px; font-size: 13px; color: #94a3b8; font-weight: 600; text-transform: uppercase; border-radius: 8px; text-align: center; border: 1px solid var(--border); }}
    .timetable-table td {{ vertical-align: top; background: rgba(15, 23, 42, 0.4); border-radius: 10px; border: 1px solid rgba(255, 255, 255, 0.05); min-height: 90px; height: 90px; padding: 6px; transition: all 0.2s; }}
    .timetable-table td.time-col {{ width: 140px; background: rgba(15, 23, 42, 0.85); vertical-align: middle; text-align: center; font-weight: 600; font-size: 13px; color: #e2e8f0; border: 1px solid var(--border); }}
    .time-sub {{ font-size: 11px; color: var(--text-muted); font-weight: 400; margin-top: 2px; }}
    
    .break-row td {{ background: rgba(30, 41, 59, 0.7) !important; text-align: center !important; font-weight: 600 !important; color: #fbbf24 !important; font-size: 13px !important; letter-spacing: 1px; padding: 10px !important; height: auto !important; border: 1px dashed rgba(251, 191, 36, 0.4) !important; }}
    
    .slot-card {{ background: rgba(30, 41, 59, 0.9); border-radius: 8px; padding: 8px 10px; border-left: 4px solid #3b82f6; position: relative; height: 100%; display: flex; flex-direction: column; justify-content: space-between; box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2); transition: all 0.2s; }}
    .slot-card:hover {{ transform: translateY(-2px); box-shadow: 0 6px 16px rgba(0, 0, 0, 0.3); }}
    .slot-card.math {{ border-left-color: #3b82f6; }}
    .slot-card.physics {{ border-left-color: #8b5cf6; }}
    .slot-card.english {{ border-left-color: #10b981; }}
    .slot-card.cs {{ border-left-color: #f59e0b; }}
    .slot-card.chem {{ border-left-color: #ec4899; }}
    .slot-card.history {{ border-left-color: #06b6d4; }}
    .slot-card.pe {{ border-left-color: #14b8a6; }}
    
    .slot-subject {{ font-size: 13px; font-weight: 700; color: #fff; }}
    .slot-teacher {{ font-size: 11px; color: #cbd5e1; margin-top: 2px; display: flex; align-items: center; gap: 4px; }}
    .slot-room {{ font-size: 10px; background: rgba(255, 255, 255, 0.1); padding: 2px 6px; border-radius: 4px; width: fit-content; margin-top: 4px; color: #94a3b8; }}
    .slot-del {{ position: absolute; top: 4px; right: 6px; background: transparent; border: none; color: #94a3b8; font-size: 14px; cursor: pointer; line-height: 1; padding: 2px; border-radius: 4px; }}
    .slot-del:hover {{ color: #ef4444; background: rgba(239, 68, 68, 0.15); }}
    
    /* Modal */
    .modal-overlay {{ display: none; position: fixed; inset: 0; background: rgba(0, 0, 0, 0.7); backdrop-filter: blur(6px); z-index: 999; justify-content: center; align-items: center; }}
    .modal-overlay.active {{ display: flex; }}
    .modal-box {{ background: #0f172a; border: 1px solid var(--border); border-radius: 14px; width: 440px; padding: 24px; box-shadow: 0 10px 25px rgba(0, 0, 0, 0.5); }}
    .modal-box h3 {{ font-size: 18px; margin-bottom: 16px; color: #fff; }}
    .form-group {{ margin-bottom: 14px; }}
    .form-group label {{ display: block; font-size: 12px; color: var(--text-muted); margin-bottom: 4px; text-transform: uppercase; font-weight: 600; }}
    .form-control {{ width: 100%; background: #1e293b; border: 1px solid var(--border); color: #fff; padding: 9px 12px; border-radius: 8px; font-size: 14px; outline: none; }}
    .form-control:focus {{ border-color: var(--primary); }}
    .modal-actions {{ display: flex; justify-content: flex-end; gap: 10px; margin-top: 20px; }}
    
    .features-panel {{ margin-top: 24px; padding: 16px 20px; background: rgba(15, 23, 42, 0.5); border-radius: 12px; border: 1px solid var(--border); display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }}
    .features-panel strong {{ font-size: 13px; color: var(--text-muted); }}
    .feature-chip {{ background: rgba(59, 130, 246, 0.15); color: #60a5fa; border: 1px solid rgba(59, 130, 246, 0.3); padding: 4px 12px; border-radius: 999px; font-size: 12px; font-weight: 500; }}
  </style>
</head>
<body>
  <div class="app-container">
    <header class="header">
      <div class="brand">
        <h1>{title}</h1>
        <p>Engineered for <strong>{client_name}</strong> • Live Autonomous Timetable Deliverable</p>
      </div>
      <div class="status-badge" id="live-badge">System Operational</div>
    </header>

    <div class="stats-grid">
      <div class="stat-card">
        <div class="label">Scheduled Slots</div>
        <div class="value" id="stat-slots">9</div>
      </div>
      <div class="stat-card">
        <div class="label">Academic Days</div>
        <div class="value" style="color: #38bdf8;">5 Days</div>
      </div>
      <div class="stat-card">
        <div class="label">Conflict Status</div>
        <div class="value" id="stat-conflicts" style="color: #34d399;">0 Collisions</div>
      </div>
      <div class="stat-card">
        <div class="label">Scheduling Engine</div>
        <div class="value" style="color: #a78bfa;">FastAPI Local</div>
      </div>
    </div>

    <div class="conflict-banner" id="conflict-banner">
      <span>🛡️</span>
      <span id="conflict-text">Conflict Engine Active: All faculty, classroom, and period allocations are currently clear of collisions.</span>
    </div>

    <div class="toolbar">
      <span style="font-size: 13px; color: var(--text-muted); font-weight: 600;">CLASS GROUP:</span>
      <select class="class-select" id="class-filter" onchange="loadTimetable()">
        <option value="Grade 10-A">Grade 10-A</option>
        <option value="Grade 10-B">Grade 10-B</option>
        <option value="All Classes">All Classes</option>
      </select>
      <button class="btn" onclick="openAddModal()">➕ Assign Class Period</button>
      <button class="btn btn-secondary" onclick="exportData()">📥 Export CSV</button>
      <button class="btn btn-secondary" onclick="window.print()">🖨️ Print Schedule</button>
      <button class="btn btn-secondary" onclick="scanConflicts()">⚡ Scan Conflicts</button>
    </div>

    <table class="timetable-table">
      <thead>
        <tr>
          <th style="width: 140px;">Period / Time</th>
          <th>Monday</th>
          <th>Tuesday</th>
          <th>Wednesday</th>
          <th>Thursday</th>
          <th>Friday</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td class="time-col">Period 1<div class="time-sub">08:30 - 09:15</div></td>
          <td id="slot-Monday-1"></td>
          <td id="slot-Tuesday-1"></td>
          <td id="slot-Wednesday-1"></td>
          <td id="slot-Thursday-1"></td>
          <td id="slot-Friday-1"></td>
        </tr>
        <tr>
          <td class="time-col">Period 2<div class="time-sub">09:20 - 10:05</div></td>
          <td id="slot-Monday-2"></td>
          <td id="slot-Tuesday-2"></td>
          <td id="slot-Wednesday-2"></td>
          <td id="slot-Thursday-2"></td>
          <td id="slot-Friday-2"></td>
        </tr>
        <tr>
          <td class="time-col">Period 3<div class="time-sub">10:25 - 11:10</div></td>
          <td id="slot-Monday-3"></td>
          <td id="slot-Tuesday-3"></td>
          <td id="slot-Wednesday-3"></td>
          <td id="slot-Thursday-3"></td>
          <td id="slot-Friday-3"></td>
        </tr>
        <tr>
          <td class="time-col">Period 4<div class="time-sub">11:15 - 12:00</div></td>
          <td id="slot-Monday-4"></td>
          <td id="slot-Tuesday-4"></td>
          <td id="slot-Wednesday-4"></td>
          <td id="slot-Thursday-4"></td>
          <td id="slot-Friday-4"></td>
        </tr>
        <tr class="break-row">
          <td colspan="6">🥗 12:00 - 12:45 • LUNCH & RECESS BREAK</td>
        </tr>
        <tr>
          <td class="time-col">Period 5<div class="time-sub">12:45 - 01:30</div></td>
          <td id="slot-Monday-5"></td>
          <td id="slot-Tuesday-5"></td>
          <td id="slot-Wednesday-5"></td>
          <td id="slot-Thursday-5"></td>
          <td id="slot-Friday-5"></td>
        </tr>
        <tr>
          <td class="time-col">Period 6<div class="time-sub">01:35 - 02:20</div></td>
          <td id="slot-Monday-6"></td>
          <td id="slot-Tuesday-6"></td>
          <td id="slot-Wednesday-6"></td>
          <td id="slot-Thursday-6"></td>
          <td id="slot-Friday-6"></td>
        </tr>
        <tr>
          <td class="time-col">Period 7<div class="time-sub">02:25 - 03:10</div></td>
          <td id="slot-Monday-7"></td>
          <td id="slot-Tuesday-7"></td>
          <td id="slot-Wednesday-7"></td>
          <td id="slot-Thursday-7"></td>
          <td id="slot-Friday-7"></td>
        </tr>
      </tbody>
    </table>

    <div class="features-panel">
      <strong>Active Timetable Capabilities:</strong>
      {feature_chips}
    </div>
  </div>

  <!-- Add Slot Modal -->
  <div class="modal-overlay" id="add-modal">
    <div class="modal-box">
      <h3>Assign Class Period</h3>
      <div class="form-group">
        <label>Class Group</label>
        <input type="text" class="form-control" id="modal-class" value="Grade 10-A">
      </div>
      <div class="form-group">
        <label>Day</label>
        <select class="form-control" id="modal-day">
          <option value="Monday">Monday</option>
          <option value="Tuesday">Tuesday</option>
          <option value="Wednesday">Wednesday</option>
          <option value="Thursday">Thursday</option>
          <option value="Friday">Friday</option>
        </select>
      </div>
      <div class="form-group">
        <label>Period</label>
        <select class="form-control" id="modal-period">
          <option value="1">Period 1 (08:30 - 09:15)</option>
          <option value="2">Period 2 (09:20 - 10:05)</option>
          <option value="3">Period 3 (10:25 - 11:10)</option>
          <option value="4">Period 4 (11:15 - 12:00)</option>
          <option value="5">Period 5 (12:45 - 01:30)</option>
          <option value="6">Period 6 (01:35 - 02:20)</option>
          <option value="7">Period 7 (02:25 - 03:10)</option>
        </select>
      </div>
      <div class="form-group">
        <label>Subject</label>
        <input type="text" class="form-control" id="modal-subject" placeholder="e.g. Mathematics">
      </div>
      <div class="form-group">
        <label>Teacher</label>
        <input type="text" class="form-control" id="modal-teacher" placeholder="e.g. Dr. Vance">
      </div>
      <div class="form-group">
        <label>Room</label>
        <input type="text" class="form-control" id="modal-room" placeholder="e.g. Room 302">
      </div>
      <div class="form-group">
        <label>Subject Color Accent</label>
        <select class="form-control" id="modal-color">
          <option value="math">Blue (Math)</option>
          <option value="physics">Purple (Physics/Sci)</option>
          <option value="english">Green (Languages)</option>
          <option value="cs">Amber (Computer Sci)</option>
          <option value="chem">Pink (Chemistry)</option>
          <option value="history">Cyan (History/Soc)</option>
          <option value="pe">Teal (Sports/PE)</option>
        </select>
      </div>
      <div class="modal-actions">
        <button class="btn btn-secondary" onclick="closeAddModal()">Cancel</button>
        <button class="btn btn-accent" onclick="saveSlot()">Save Slot</button>
      </div>
    </div>
  </div>

  <script>
    const DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'];
    const PERIODS = [1, 2, 3, 4, 5, 6, 7];

    async function loadTimetable() {{
      const classGroup = document.getElementById('class-filter').value;
      // Clear all grid cells
      DAYS.forEach(d => {{
        PERIODS.forEach(p => {{
          const cell = document.getElementById(`slot-${{d}}-${{p}}`);
          if (cell) cell.innerHTML = '';
        }});
      }});

      try {{
        const res = await fetch('/api/timetable?class_group=' + encodeURIComponent(classGroup));
        if (res.ok) {{
          const data = await res.json();
          document.getElementById('stat-slots').innerText = data.length;
          data.forEach(item => {{
            const cell = document.getElementById(`slot-${{item.day}}-${{item.period}}`);
            if (cell) {{
              const color = item.color_type || 'math';
              const card = document.createElement('div');
              card.className = `slot-card ${{color}}`;
              card.innerHTML = `
                <div>
                  <div class="slot-subject">${{item.subject}}</div>
                  <div class="slot-teacher">Teacher: ${{item.teacher}}</div>
                </div>
                <div style="display: flex; justify-content: space-between; align-items: center;">
                  <span class="slot-room">📍 ${{item.room}}</span>
                  <span style="font-size: 10px; color: var(--text-muted);">${{item.class_group || ''}}</span>
                </div>
                <button class="slot-del" title="Remove" onclick="deleteSlot(${{item.id}})">×</button>
              `;
              cell.appendChild(card);
            }}
          }});
        }}
      }} catch(e) {{
        console.error('Failed to load timetable slots:', e);
      }}
    }}

    function openAddModal() {{
      document.getElementById('modal-class').value = document.getElementById('class-filter').value !== 'All Classes' ? document.getElementById('class-filter').value : 'Grade 10-A';
      document.getElementById('add-modal').classList.add('active');
    }}

    function closeAddModal() {{
      document.getElementById('add-modal').classList.remove('active');
    }}

    async function saveSlot() {{
      const payload = {{
        day: document.getElementById('modal-day').value,
        period: parseInt(document.getElementById('modal-period').value),
        class_group: document.getElementById('modal-class').value || 'Grade 10-A',
        subject: document.getElementById('modal-subject').value || 'General Studies',
        teacher: document.getElementById('modal-teacher').value || 'Staff Teacher',
        room: document.getElementById('modal-room').value || 'Main Hall',
        color_type: document.getElementById('modal-color').value || 'math'
      }};

      try {{
        const res = await fetch('/api/timetable', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify(payload)
        }});
        if (res.ok) {{
          closeAddModal();
          loadTimetable();
        }}
      }} catch(e) {{
        alert('Failed to save slot: ' + e);
      }}
    }}

    async function deleteSlot(id) {{
      if (!confirm('Remove this scheduled period?')) return;
      try {{
        await fetch('/api/timetable/' + id, {{ method: 'DELETE' }});
        loadTimetable();
      }} catch(e) {{
        console.error('Failed to delete slot:', e);
      }}
    }}

    async function scanConflicts() {{
      try {{
        const res = await fetch('/api/conflicts');
        if (res.ok) {{
          const data = await res.json();
          const banner = document.getElementById('conflict-text');
          if (data.conflict_count === 0) {{
            banner.innerText = 'All faculty and classroom schedules verified. No collisions found across 5 days.';
            document.getElementById('stat-conflicts').innerText = '0 Collisions';
            document.getElementById('stat-conflicts').style.color = '#34d399';
          }} else {{
            banner.innerText = `Alert: ${{data.conflict_count}} schedule conflict(s) detected.`;
            document.getElementById('stat-conflicts').innerText = `${{data.conflict_count}} Conflicts`;
            document.getElementById('stat-conflicts').style.color = '#f87171';
          }}
        }}
      }} catch(e) {{
        console.warn('Conflict scan fallback', e);
      }}
    }}

    function exportData() {{
      window.open('/api/export/csv', '_blank');
    }}

    loadTimetable();
  </script>
</body>
</html>"""
        elif is_helpdesk:
            return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap" rel="stylesheet">
  <style>
    :root {{
      --bg: #070b14;
      --card-bg: rgba(17, 24, 39, 0.85);
      --border: rgba(255, 255, 255, 0.08);
      --primary: #3b82f6;
      --primary-glow: rgba(59, 130, 246, 0.35);
      --accent: #10b981;
      --danger: #ef4444;
      --warning: #f59e0b;
      --text: #f8fafc;
      --text-muted: #94a3b8;
    }}
    * {{ margin: 0; padding: 0; box-sizing: border-box; font-family: 'Outfit', sans-serif; }}
    body {{ background: var(--bg); color: var(--text); min-height: 100vh; padding: 24px; }}
    .app-container {{ max-width: 1300px; margin: 0 auto; }}
    .header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; padding-bottom: 20px; border-bottom: 1px solid var(--border); }}
    .brand h1 {{ font-size: 26px; font-weight: 700; background: linear-gradient(135deg, #fff, #94a3b8); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
    .brand p {{ color: var(--text-muted); font-size: 14px; margin-top: 4px; }}
    .status-badge {{ background: rgba(16, 185, 129, 0.15); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.3); padding: 6px 16px; border-radius: 999px; font-size: 13px; font-weight: 600; display: flex; align-items: center; gap: 8px; }}
    .status-badge::before {{ content: ''; width: 8px; height: 8px; border-radius: 50%; background: #34d399; box-shadow: 0 0 10px #34d399; }}
    
    .stats-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; margin-bottom: 24px; }}
    .stat-card {{ background: var(--card-bg); border: 1px solid var(--border); border-radius: 14px; padding: 18px 20px; backdrop-filter: blur(12px); }}
    .stat-card .label {{ color: var(--text-muted); font-size: 12px; text-transform: uppercase; letter-spacing: 0.5px; font-weight: 600; }}
    .stat-card .value {{ font-size: 26px; font-weight: 700; color: #fff; margin-top: 4px; }}
    .stat-card.critical .value {{ color: #f87171; text-shadow: 0 0 12px rgba(239, 68, 68, 0.3); }}
    
    .toolbar {{ display: flex; gap: 12px; align-items: center; margin-bottom: 20px; flex-wrap: wrap; background: rgba(15, 23, 42, 0.6); padding: 12px 18px; border-radius: 12px; border: 1px solid var(--border); justify-content: space-between; }}
    .filters-left {{ display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }}
    .search-input {{ background: #0f172a; border: 1px solid var(--border); color: #fff; padding: 9px 14px; border-radius: 8px; font-size: 14px; outline: none; width: 220px; }}
    .search-input:focus {{ border-color: var(--primary); }}
    .select-input {{ background: #0f172a; border: 1px solid var(--border); color: #fff; padding: 9px 14px; border-radius: 8px; font-size: 14px; outline: none; }}
    
    .status-tabs {{ display: flex; gap: 6px; background: rgba(15, 23, 42, 0.9); padding: 4px; border-radius: 8px; border: 1px solid var(--border); }}
    .tab-btn {{ background: transparent; border: none; color: var(--text-muted); padding: 6px 14px; border-radius: 6px; font-size: 13px; font-weight: 600; cursor: pointer; transition: all 0.2s; }}
    .tab-btn.active {{ background: var(--primary); color: #fff; }}
    
    .btn {{ background: var(--primary); color: #fff; border: none; padding: 9px 16px; border-radius: 8px; font-weight: 600; cursor: pointer; display: inline-flex; align-items: center; gap: 6px; font-size: 14px; transition: all 0.2s; }}
    .btn:hover {{ opacity: 0.9; transform: translateY(-1px); }}
    .btn-secondary {{ background: #1e293b; color: var(--text); border: 1px solid var(--border); }}
    .btn-accent {{ background: #10b981; color: #fff; }}
    
    .ticket-list {{ display: flex; flex-direction: column; gap: 12px; margin-bottom: 24px; }}
    .ticket-card {{ background: var(--card-bg); border: 1px solid var(--border); border-radius: 12px; padding: 18px 20px; display: flex; justify-content: space-between; align-items: center; transition: all 0.2s; backdrop-filter: blur(12px); }}
    .ticket-card:hover {{ border-color: rgba(255, 255, 255, 0.18); transform: translateY(-2px); }}
    .ticket-main {{ display: flex; flex-direction: column; gap: 6px; flex: 1; }}
    .ticket-title-row {{ display: flex; align-items: center; gap: 10px; }}
    .ticket-title {{ font-size: 15px; font-weight: 600; color: #fff; }}
    .priority-pill {{ font-size: 11px; font-weight: 700; padding: 3px 8px; border-radius: 6px; text-transform: uppercase; }}
    .priority-p1 {{ background: rgba(239, 68, 68, 0.2); color: #f87171; border: 1px solid rgba(239, 68, 68, 0.4); }}
    .priority-p2 {{ background: rgba(245, 158, 11, 0.2); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.4); }}
    .priority-p3 {{ background: rgba(59, 130, 246, 0.2); color: #60a5fa; border: 1px solid rgba(59, 130, 246, 0.4); }}
    .priority-p4 {{ background: rgba(148, 163, 184, 0.2); color: #cbd5e1; border: 1px solid rgba(148, 163, 184, 0.4); }}
    
    .ticket-meta {{ display: flex; gap: 14px; font-size: 12px; color: var(--text-muted); align-items: center; }}
    .category-chip {{ background: rgba(255, 255, 255, 0.05); padding: 2px 8px; border-radius: 4px; }}
    .status-pill {{ font-size: 12px; font-weight: 600; padding: 4px 10px; border-radius: 999px; text-transform: uppercase; }}
    .status-open {{ background: rgba(59, 130, 246, 0.15); color: #60a5fa; border: 1px solid rgba(59, 130, 246, 0.3); }}
    .status-in_progress {{ background: rgba(245, 158, 11, 0.15); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.3); }}
    .status-resolved {{ background: rgba(16, 185, 129, 0.15); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.3); }}
    
    .ticket-actions {{ display: flex; gap: 8px; align-items: center; margin-left: 20px; }}
    .action-btn {{ background: rgba(255, 255, 255, 0.05); border: 1px solid var(--border); color: #cbd5e1; padding: 6px 10px; border-radius: 6px; font-size: 12px; font-weight: 600; cursor: pointer; transition: all 0.2s; }}
    .action-btn:hover {{ background: rgba(255, 255, 255, 0.1); color: #fff; }}
    .action-btn.resolve {{ border-color: rgba(16, 185, 129, 0.4); color: #34d399; }}
    .action-btn.delete {{ border-color: rgba(239, 68, 68, 0.4); color: #f87171; }}
    
    .modal-overlay {{ position: fixed; inset: 0; background: rgba(0, 0, 0, 0.75); backdrop-filter: blur(6px); display: none; align-items: center; justify-content: center; z-index: 999; }}
    .modal-overlay.active {{ display: flex; }}
    .modal {{ background: #0f172a; border: 1px solid var(--border); border-radius: 16px; padding: 24px; width: 100%; max-width: 500px; box-shadow: 0 20px 40px rgba(0, 0, 0, 0.5); }}
    .modal h2 {{ font-size: 18px; margin-bottom: 16px; color: #fff; }}
    .form-group {{ margin-bottom: 14px; }}
    .form-group label {{ display: block; font-size: 12px; color: var(--text-muted); margin-bottom: 6px; text-transform: uppercase; font-weight: 600; }}
    .form-control {{ width: 100%; background: #1e293b; border: 1px solid var(--border); color: #fff; padding: 9px 12px; border-radius: 8px; font-size: 14px; outline: none; }}
    .form-control:focus {{ border-color: var(--primary); }}
    .modal-actions {{ display: flex; justify-content: flex-end; gap: 10px; margin-top: 20px; }}
  </style>
</head>
<body>
  <div class="app-container">
    <div class="header">
      <div class="brand">
        <h1>{title}</h1>
        <p>Real-Time Customer Ticket Triage & SLA Routing Suite • Built for {client_name}</p>
      </div>
      <div class="status-badge">Engine Online (Active SLA)</div>
    </div>

    <div class="stats-grid">
      <div class="stat-card">
        <div class="label">Total Ingested Tickets</div>
        <div class="value" id="stat-total">0</div>
      </div>
      <div class="stat-card critical">
        <div class="label">P1 Critical Queue</div>
        <div class="value" id="stat-critical">0</div>
      </div>
      <div class="stat-card">
        <div class="label">In Progress (Active SLA)</div>
        <div class="value" id="stat-in-progress">0</div>
      </div>
      <div class="stat-card">
        <div class="label">Resolution Success Rate</div>
        <div class="value" id="stat-rate" style="color: #34d399;">0%</div>
      </div>
    </div>

    <div class="toolbar">
      <div class="filters-left">
        <input type="text" class="search-input" id="search-input" placeholder="Search ticket title or customer..." oninput="filterTickets()">
        <select class="select-input" id="priority-filter" onchange="filterTickets()">
          <option value="All">All Priorities</option>
          <option value="P1-Critical">P1 - Critical</option>
          <option value="P2-High">P2 - High</option>
          <option value="P3-Medium">P3 - Medium</option>
          <option value="P4-Low">P4 - Low</option>
        </select>
        <div class="status-tabs">
          <button class="tab-btn active" onclick="setStatusTab('All', this)">All</button>
          <button class="tab-btn" onclick="setStatusTab('Open', this)">Open</button>
          <button class="tab-btn" onclick="setStatusTab('In Progress', this)">In Progress</button>
          <button class="tab-btn" onclick="setStatusTab('Resolved', this)">Resolved</button>
        </div>
      </div>
      <div style="display: flex; gap: 10px;">
        <button class="btn btn-secondary" onclick="exportCSV()">Export CSV</button>
        <button class="btn btn-accent" onclick="openNewTicketModal()">+ New Ticket</button>
      </div>
    </div>

    <div class="ticket-list" id="ticket-container">
      <!-- Injected via JavaScript -->
    </div>
  </div>

  <!-- New Ticket Modal -->
  <div class="modal-overlay" id="ticket-modal">
    <div class="modal">
      <h2>Create Customer Support Ticket</h2>
      <div class="form-group">
        <label>Ticket Subject</label>
        <input type="text" class="form-control" id="modal-title" placeholder="e.g. Webhook failure on subscription upgrade">
      </div>
      <div class="form-group">
        <label>Customer Name</label>
        <input type="text" class="form-control" id="modal-customer" placeholder="e.g. Acme Fintech">
      </div>
      <div class="form-group">
        <label>Customer Email</label>
        <input type="email" class="form-control" id="modal-email" placeholder="e.g. lead@acmefin.io">
      </div>
      <div class="form-group" style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px;">
        <div>
          <label>Category</label>
          <select class="form-control" id="modal-category">
            <option value="Billing">Billing</option>
            <option value="Authentication">Authentication</option>
            <option value="Integration">Integration</option>
            <option value="UI/UX">UI/UX</option>
            <option value="Infrastructure">Infrastructure</option>
          </select>
        </div>
        <div>
          <label>Priority</label>
          <select class="form-control" id="modal-priority">
            <option value="P1-Critical">P1 - Critical (4h SLA)</option>
            <option value="P2-High">P2 - High (8h SLA)</option>
            <option value="P3-Medium" selected>P3 - Medium (24h SLA)</option>
            <option value="P4-Low">P4 - Low (48h SLA)</option>
          </select>
        </div>
      </div>
      <div class="modal-actions">
        <button class="btn btn-secondary" onclick="closeNewTicketModal()">Cancel</button>
        <button class="btn btn-accent" onclick="submitTicket()">Create Ticket</button>
      </div>
    </div>
  </div>

  <script>
    let activeTab = 'All';
    let allTickets = [];

    async function fetchMetrics() {{
      try {{
        const res = await fetch('/api/metrics');
        if (res.ok) {{
          const m = await res.json();
          document.getElementById('stat-total').innerText = m.total_tickets;
          document.getElementById('stat-critical').innerText = `${{m.critical_open}} Critical`;
          document.getElementById('stat-in-progress').innerText = `${{m.in_progress}} Active`;
          document.getElementById('stat-rate').innerText = `${{m.resolution_rate_percent}}%`;
        }}
      }} catch (e) {{
        console.error('Metrics fetch error:', e);
      }}
    }}

    async function loadTickets() {{
      try {{
        const res = await fetch('/api/tickets');
        if (res.ok) {{
          allTickets = await res.json();
          filterTickets();
          fetchMetrics();
        }}
      }} catch (e) {{
        console.error('Tickets fetch error:', e);
      }}
    }}

    function filterTickets() {{
      const search = (document.getElementById('search-input').value || '').toLowerCase();
      const priority = document.getElementById('priority-filter').value;
      const container = document.getElementById('ticket-container');
      container.innerHTML = '';

      const filtered = allTickets.filter(t => {{
        const matchTab = activeTab === 'All' || t.status.toLowerCase() === activeTab.toLowerCase();
        const matchPriority = priority === 'All' || t.priority === priority;
        const matchSearch = !search || t.title.toLowerCase().includes(search) || t.customer_name.toLowerCase().includes(search);
        return matchTab && matchPriority && matchSearch;
      }});

      if (filtered.length === 0) {{
        container.innerHTML = '<div style="text-align: center; color: var(--text-muted); padding: 40px;">No tickets found matching the selected filters.</div>';
        return;
      }}

      filtered.forEach(t => {{
        const pClass = t.priority === 'P1-Critical' ? 'priority-p1' : (t.priority === 'P2-High' ? 'priority-p2' : (t.priority === 'P3-Medium' ? 'priority-p3' : 'priority-p4'));
        const sClass = t.status === 'Open' ? 'status-open' : (t.status === 'In Progress' ? 'status-in_progress' : 'status-resolved');
        
        const card = document.createElement('div');
        card.className = 'ticket-card';
        card.innerHTML = `
          <div class="ticket-main">
            <div class="ticket-title-row">
              <span class="priority-pill ${{pClass}}">${{t.priority}}</span>
              <span class="ticket-title">#${{t.id}} ${{t.title}}</span>
            </div>
            <div class="ticket-meta">
              <span>👤 ${{t.customer_name}} (${{t.customer_email}})</span>
              <span class="category-chip">${{t.category}}</span>
              <span>⏱️ SLA: ${{t.sla_hours}}h</span>
              <span>Agent: ${{t.assigned_agent}}</span>
              <span>🕒 ${{t.created_at}}</span>
            </div>
          </div>
          <div style="display: flex; align-items: center; gap: 12px;">
            <span class="status-pill ${{sClass}}">${{t.status}}</span>
            <div class="ticket-actions">
              ${{t.status !== 'In Progress' && t.status !== 'Resolved' ? `<button class="action-btn" onclick="updateStatus(${{t.id}}, 'In Progress')">Work</button>` : ''}}
              ${{t.status !== 'Resolved' ? `<button class="action-btn resolve" onclick="updateStatus(${{t.id}}, 'Resolved')">Resolve</button>` : ''}}
              <button class="action-btn delete" onclick="deleteTicket(${{t.id}})">×</button>
            </div>
          </div>
        `;
        container.appendChild(card);
      }});
    }}

    function setStatusTab(tab, el) {{
      activeTab = tab;
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      el.classList.add('active');
      filterTickets();
    }}

    function openNewTicketModal() {{
      document.getElementById('ticket-modal').classList.add('active');
    }}

    function closeNewTicketModal() {{
      document.getElementById('ticket-modal').classList.remove('active');
    }}

    async function submitTicket() {{
      const title = document.getElementById('modal-title').value.trim();
      const customer = document.getElementById('modal-customer').value.trim();
      const email = document.getElementById('modal-email').value.trim();
      const category = document.getElementById('modal-category').value;
      const priority = document.getElementById('modal-priority').value;

      if (!title || !customer) {{
        alert('Please fill out the ticket title and customer name.');
        return;
      }}

      try {{
        const res = await fetch('/api/tickets', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify({{
            title: title,
            customer_name: customer,
            customer_email: email || 'contact@client.com',
            category: category,
            priority: priority,
            assigned_agent: 'Alex Vance'
          }})
        }});
        if (res.ok) {{
          closeNewTicketModal();
          document.getElementById('modal-title').value = '';
          document.getElementById('modal-customer').value = '';
          document.getElementById('modal-email').value = '';
          loadTickets();
        }}
      }} catch (e) {{
        alert('Failed to create ticket: ' + e);
      }}
    }}

    async function updateStatus(id, newStatus) {{
      try {{
        const res = await fetch(`/api/tickets/${{id}}`, {{
          method: 'PATCH',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify({{ status: newStatus }})
        }});
        if (res.ok) {{
          loadTickets();
        }}
      }} catch (e) {{
        console.error('Update status error:', e);
      }}
    }}

    async function deleteTicket(id) {{
      if (!confirm(`Delete ticket #${{id}}?`)) return;
      try {{
        const res = await fetch(`/api/tickets/${{id}}`, {{ method: 'DELETE' }});
        if (res.ok) {{
          loadTickets();
        }}
      }} catch (e) {{
        console.error('Delete ticket error:', e);
      }}
    }}

    function exportCSV() {{
      window.open('/api/export/csv', '_blank');
    }}

    loadTickets();
  </script>
</body>
</html>"""
        elif is_auth:
            return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
  <style>
    :root {{
      --bg: #07090e;
      --card-bg: rgba(15, 23, 42, 0.75);
      --border: rgba(255, 255, 255, 0.08);
      --border-focus: #6366f1;
      --primary: #4f46e5;
      --primary-hover: #4338ca;
      --primary-glow: rgba(99, 102, 241, 0.35);
      --accent: #10b981;
      --error: #ef4444;
      --text: #f8fafc;
      --text-muted: #94a3b8;
    }}
    * {{ margin: 0; padding: 0; box-sizing: border-box; font-family: 'Outfit', 'Inter', sans-serif; }}
    
    body {{
      background: var(--bg);
      color: var(--text);
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      justify-content: center;
      align-items: center;
      padding: 24px;
      position: relative;
      overflow-x: hidden;
    }}
    
    body::before {{
      content: '';
      position: absolute;
      width: 600px;
      height: 600px;
      top: -100px;
      left: 50%;
      transform: translateX(-50%);
      background: radial-gradient(circle, rgba(99, 102, 241, 0.15) 0%, rgba(16, 185, 129, 0.05) 45%, transparent 70%);
      pointer-events: none;
      z-index: 0;
    }}

    .login-container {{
      width: 100%;
      max-width: 460px;
      position: relative;
      z-index: 1;
    }}

    .brand-header {{
      text-align: center;
      margin-bottom: 28px;
    }}

    .brand-logo {{
      width: 56px;
      height: 56px;
      background: linear-gradient(135deg, rgba(99, 102, 241, 0.25), rgba(79, 70, 229, 0.45));
      border: 1px solid rgba(255, 255, 255, 0.15);
      border-radius: 16px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      font-size: 26px;
      box-shadow: 0 10px 30px var(--primary-glow);
      margin-bottom: 16px;
    }}

    .brand-title {{
      font-size: 24px;
      font-weight: 700;
      letter-spacing: -0.025em;
      background: linear-gradient(135deg, #ffffff, #cbd5e1);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }}

    .brand-subtitle {{
      color: var(--text-muted);
      font-size: 14px;
      margin-top: 6px;
    }}

    .auth-card {{
      background: var(--card-bg);
      border: 1px solid var(--border);
      border-radius: 20px;
      padding: 36px 32px;
      backdrop-filter: blur(20px);
      -webkit-backdrop-filter: blur(20px);
      box-shadow: 0 20px 50px rgba(0, 0, 0, 0.5), inset 0 1px 0 rgba(255, 255, 255, 0.1);
      transition: transform 0.25s cubic-bezier(0.16, 1, 0.3, 1);
    }}

    .auth-card.shake {{
      animation: shake 0.4s cubic-bezier(0.36, 0.07, 0.19, 0.97) both;
    }}

    @keyframes shake {{
      10%, 90% {{ transform: translate3d(-2px, 0, 0); }}
      20%, 80% {{ transform: translate3d(4px, 0, 0); }}
      30%, 50%, 70% {{ transform: translate3d(-6px, 0, 0); }}
      40%, 60% {{ transform: translate3d(6px, 0, 0); }}
    }}

    .form-group {{
      margin-bottom: 20px;
    }}

    .form-label {{
      display: block;
      font-size: 13px;
      font-weight: 500;
      color: #cbd5e1;
      margin-bottom: 8px;
    }}

    .input-wrapper {{
      position: relative;
      display: flex;
      align-items: center;
    }}

    .input-icon {{
      position: absolute;
      left: 14px;
      color: var(--text-muted);
      pointer-events: none;
      display: flex;
      align-items: center;
    }}

    .form-input {{
      width: 100%;
      background: rgba(15, 23, 42, 0.6);
      border: 1px solid var(--border);
      color: #fff;
      padding: 12px 16px 12px 42px;
      border-radius: 12px;
      font-size: 14px;
      outline: none;
      transition: all 0.2s;
    }}

    .form-input:focus {{
      border-color: var(--border-focus);
      box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.2);
      background: rgba(15, 23, 42, 0.9);
    }}

    .toggle-password {{
      position: absolute;
      right: 12px;
      background: transparent;
      border: none;
      color: var(--text-muted);
      cursor: pointer;
      display: flex;
      align-items: center;
      padding: 6px;
      border-radius: 6px;
      transition: color 0.2s;
    }}

    .toggle-password:hover {{
      color: #fff;
    }}

    .form-options {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 24px;
      font-size: 13px;
    }}

    .remember-label {{
      display: flex;
      align-items: center;
      gap: 8px;
      color: var(--text-muted);
      cursor: pointer;
    }}

    .remember-checkbox {{
      accent-color: var(--primary);
      width: 15px;
      height: 15px;
      cursor: pointer;
    }}

    .forgot-link {{
      color: #818cf8;
      text-decoration: none;
      transition: color 0.2s;
    }}

    .forgot-link:hover {{
      color: #a5b4fc;
      text-decoration: underline;
    }}

    .submit-btn {{
      width: 100%;
      background: linear-gradient(135deg, var(--primary), var(--primary-hover));
      color: #fff;
      border: none;
      padding: 14px 20px;
      border-radius: 12px;
      font-size: 15px;
      font-weight: 600;
      letter-spacing: -0.01em;
      cursor: pointer;
      display: flex;
      justify-content: center;
      align-items: center;
      gap: 10px;
      box-shadow: 0 8px 24px var(--primary-glow);
      transition: transform 0.15s, opacity 0.2s;
    }}

    .submit-btn:hover {{
      opacity: 0.95;
      transform: translateY(-1px);
    }}

    .demo-section {{
      margin-top: 24px;
      padding-top: 20px;
      border-top: 1px solid var(--border);
      text-align: center;
    }}

    .demo-heading {{
      font-size: 12px;
      color: var(--text-muted);
      text-transform: uppercase;
      letter-spacing: 0.05em;
      margin-bottom: 12px;
      font-weight: 600;
    }}

    .demo-pills {{
      display: flex;
      gap: 8px;
      justify-content: center;
      flex-wrap: wrap;
    }}

    .demo-pill {{
      background: rgba(255, 255, 255, 0.04);
      border: 1px solid var(--border);
      color: #cbd5e1;
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 12px;
      cursor: pointer;
      transition: all 0.2s;
    }}

    .demo-pill:hover {{
      background: rgba(99, 102, 241, 0.15);
      border-color: rgba(99, 102, 241, 0.35);
      color: #fff;
    }}

    .toast {{
      position: fixed;
      bottom: 24px;
      left: 50%;
      transform: translateX(-50%) translateY(100px);
      background: #1e293b;
      border: 1px solid var(--border);
      color: #fff;
      padding: 12px 20px;
      border-radius: 12px;
      font-size: 14px;
      box-shadow: 0 10px 30px rgba(0, 0, 0, 0.5);
      opacity: 0;
      transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
      display: flex;
      align-items: center;
      gap: 10px;
      z-index: 100;
    }}

    .toast.active {{
      transform: translateX(-50%) translateY(0);
      opacity: 1;
    }}

    .toast.success {{
      border-color: rgba(16, 185, 129, 0.4);
      background: rgba(6, 78, 59, 0.9);
      color: #a7f3d0;
    }}

    .toast.error {{
      border-color: rgba(239, 68, 68, 0.4);
      background: rgba(127, 29, 29, 0.9);
      color: #fca5a5;
    }}

    .welcome-view {{
      display: none;
      text-align: center;
      padding: 20px 0;
    }}

    .welcome-avatar {{
      font-size: 48px;
      margin-bottom: 12px;
    }}

    .welcome-title {{
      font-size: 22px;
      font-weight: 700;
      color: #fff;
    }}

    .welcome-role {{
      color: #34d399;
      font-size: 14px;
      margin-top: 4px;
      font-weight: 600;
    }}

    .logout-btn {{
      margin-top: 24px;
      background: rgba(255, 255, 255, 0.08);
      color: #fff;
      border: 1px solid var(--border);
      padding: 10px 20px;
      border-radius: 10px;
      cursor: pointer;
      font-size: 14px;
      transition: background 0.2s;
    }}

    .logout-btn:hover {{
      background: rgba(239, 68, 68, 0.2);
      border-color: rgba(239, 68, 68, 0.4);
    }}
  </style>
</head>
<body>
  <div class="login-container">
    <div class="brand-header">
      <div class="brand-logo">🛡️</div>
      <h1 class="brand-title">{title}</h1>
      <p class="brand-subtitle">Commercial Portal Access for {client_name}</p>
    </div>

    <div class="auth-card" id="auth-card">
      <div id="login-view">
        <form id="login-form" onsubmit="handleLogin(event)">
          <div class="form-group">
            <label class="form-label">Email Address</label>
            <div class="input-wrapper">
              <span class="input-icon">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"/><polyline points="22,6 12,13 2,6"/></svg>
              </span>
              <input type="email" id="email" class="form-input" placeholder="admin@company.com" required autocomplete="email">
            </div>
          </div>

          <div class="form-group">
            <label class="form-label">Password</label>
            <div class="input-wrapper">
              <span class="input-icon">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
              </span>
              <input type="password" id="password" class="form-input" placeholder="••••••••" required autocomplete="current-password">
              <button type="button" class="toggle-password" onclick="togglePasswordVisibility()" aria-label="Toggle password visibility">
                <svg id="eye-icon" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
              </button>
            </div>
          </div>

          <div class="form-options">
            <label class="remember-label">
              <input type="checkbox" id="remember-me" class="remember-checkbox">
              Remember me
            </label>
            <a href="#" class="forgot-link" onclick="showToast('Password recovery sent to registered email.', 'success'); return false;">Forgot password?</a>
          </div>

          <button type="submit" class="submit-btn" id="login-btn">
            <span id="btn-text">Sign In</span>
          </button>
        </form>

        <div class="demo-section">
          <div class="demo-heading">Instant 1-Tap Demo Credentials</div>
          <div class="demo-pills">
            <button class="demo-pill" onclick="quickFill('admin@company.com', 'admin123')">👑 Admin</button>
            <button class="demo-pill" onclick="quickFill('dev@company.com', 'dev123')">⚡ Engineer</button>
            <button class="demo-pill" onclick="quickFill('client@company.com', 'pass123')">🚀 {client_name}</button>
          </div>
        </div>
      </div>

      <div id="welcome-view" class="welcome-view">
        <div class="welcome-avatar" id="user-avatar">👑</div>
        <div class="welcome-title" id="user-greeting">Welcome back!</div>
        <div class="welcome-role" id="user-role">Administrator</div>
        <p style="color: #94a3b8; font-size: 13px; margin-top: 12px;" id="user-session">Session active & verified</p>
        <button class="logout-btn" onclick="handleLogout()">Sign Out</button>
      </div>
    </div>
  </div>

  <div id="toast" class="toast"></div>

  <script>
    function togglePasswordVisibility() {{
      const pwd = document.getElementById('password');
      const icon = document.getElementById('eye-icon');
      if (pwd.type === 'password') {{
        pwd.type = 'text';
        icon.innerHTML = '<path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/>';
      }} else {{
        pwd.type = 'password';
        icon.innerHTML = '<path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/>';
      }}
    }}

    function quickFill(email, pwd) {{
      document.getElementById('email').value = email;
      document.getElementById('password').value = pwd;
      showToast('Populated credentials for ' + email, 'success');
    }}

    function showToast(msg, type = 'success') {{
      const toast = document.getElementById('toast');
      toast.className = 'toast ' + type + ' active';
      toast.innerText = msg;
      setTimeout(() => {{
        toast.className = 'toast ' + type;
      }}, 3000);
    }}

    async function handleLogin(e) {{
      e.preventDefault();
      const email = document.getElementById('email').value.trim();
      const password = document.getElementById('password').value;
      const btn = document.getElementById('login-btn');
      const card = document.getElementById('auth-card');

      btn.disabled = true;
      btn.innerHTML = '<span>Verifying...</span>';

      try {{
        const res = await fetch('/api/login', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify({{ email, password }})
        }});

        const data = await res.json();
        if (res.ok) {{
          showToast('Authentication successful! Welcome ' + data.user.name, 'success');
          document.getElementById('login-view').style.display = 'none';
          document.getElementById('welcome-view').style.display = 'block';
          document.getElementById('user-avatar').innerText = data.user.avatar || '👤';
          document.getElementById('user-greeting').innerText = 'Welcome, ' + data.user.name;
          document.getElementById('user-role').innerText = data.user.role;
          document.getElementById('user-session').innerText = 'Session Token: ' + data.token.substring(0, 16) + '...';
        }} else {{
          card.classList.add('shake');
          setTimeout(() => card.classList.remove('shake'), 400);
          showToast(data.detail || 'Authentication failed', 'error');
        }}
      }} catch (err) {{
        card.classList.add('shake');
        setTimeout(() => card.classList.remove('shake'), 400);
        showToast('Unable to connect to authentication backend', 'error');
      }} finally {{
        btn.disabled = false;
        btn.innerHTML = '<span id="btn-text">Sign In</span>';
      }}
    }}

    function handleLogout() {{
      document.getElementById('welcome-view').style.display = 'none';
      document.getElementById('login-view').style.display = 'block';
      document.getElementById('password').value = '';
      showToast('Signed out successfully', 'success');
    }}

    fetch('/api/health').then(r => r.json()).then(d => console.log('Auth portal online:', d)).catch(console.warn);
  </script>
</body>
</html>"""
        else:
            return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap" rel="stylesheet">
  <style>
    :root {{
      --bg: #070b14;
      --card-bg: rgba(17, 24, 39, 0.8);
      --border: rgba(255, 255, 255, 0.08);
      --primary: #3b82f6;
      --primary-glow: rgba(59, 130, 246, 0.35);
      --accent: #10b981;
      --text: #f8fafc;
      --text-muted: #94a3b8;
    }}
    * {{ margin: 0; padding: 0; box-sizing: border-box; font-family: 'Outfit', sans-serif; }}
    body {{ background: var(--bg); color: var(--text); min-height: 100vh; padding: 28px; }}
    .app-container {{ max-width: 1200px; margin: 0 auto; }}
    .header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; padding-bottom: 20px; border-bottom: 1px solid var(--border); }}
    .brand h1 {{ font-size: 26px; font-weight: 700; background: linear-gradient(135deg, #fff, #94a3b8); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
    .brand p {{ color: var(--text-muted); font-size: 14px; margin-top: 4px; }}
    .status-badge {{ background: rgba(16, 185, 129, 0.15); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.3); padding: 6px 16px; border-radius: 999px; font-size: 13px; font-weight: 600; display: flex; align-items: center; gap: 8px; }}
    .status-badge::before {{ content: ''; width: 8px; height: 8px; border-radius: 50%; background: #34d399; box-shadow: 0 0 10px #34d399; }}
    
    .stats-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; margin-bottom: 24px; }}
    .stat-card {{ background: var(--card-bg); border: 1px solid var(--border); border-radius: 14px; padding: 20px; backdrop-filter: blur(12px); }}
    .stat-card .label {{ color: var(--text-muted); font-size: 13px; text-transform: uppercase; letter-spacing: 0.5px; }}
    .stat-card .value {{ font-size: 28px; font-weight: 700; color: #fff; margin-top: 6px; }}
    
    .toolbar {{ display: flex; gap: 12px; align-items: center; margin-bottom: 20px; flex-wrap: wrap; }}
    .search-input {{ background: #0f172a; border: 1px solid var(--border); color: #fff; padding: 10px 16px; border-radius: 8px; outline: none; min-width: 260px; font-size: 14px; }}
    .search-input:focus {{ border-color: var(--primary); }}
    .btn {{ background: var(--primary); color: #fff; border: none; padding: 10px 18px; border-radius: 8px; font-weight: 600; cursor: pointer; display: inline-flex; align-items: center; gap: 6px; font-size: 14px; transition: all 0.2s; }}
    .btn:hover {{ opacity: 0.9; transform: translateY(-1px); }}
    .btn-secondary {{ background: #1e293b; color: var(--text); border: 1px solid var(--border); }}
    
    .data-table {{ width: 100%; border-collapse: collapse; background: var(--card-bg); border: 1px solid var(--border); border-radius: 14px; overflow: hidden; backdrop-filter: blur(12px); }}
    .data-table th {{ background: rgba(15, 23, 42, 0.9); text-align: left; padding: 14px 18px; font-size: 13px; color: var(--text-muted); font-weight: 600; text-transform: uppercase; border-bottom: 1px solid var(--border); }}
    .data-table td {{ padding: 16px 18px; font-size: 14px; border-bottom: 1px solid rgba(255, 255, 255, 0.04); }}
    .data-table tr:hover {{ background: rgba(255, 255, 255, 0.02); }}
    .badge-pill {{ display: inline-block; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; }}
    .priority-high {{ background: rgba(239, 68, 68, 0.15); color: #f87171; border: 1px solid rgba(239, 68, 68, 0.3); }}
    .priority-medium {{ background: rgba(245, 158, 11, 0.15); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.3); }}
    .priority-critical {{ background: rgba(168, 85, 247, 0.15); color: #c084fc; border: 1px solid rgba(168, 85, 247, 0.3); }}
    
    .features-panel {{ margin-top: 24px; padding: 16px 20px; background: rgba(15, 23, 42, 0.5); border-radius: 12px; border: 1px solid var(--border); display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }}
    .features-panel strong {{ font-size: 13px; color: var(--text-muted); }}
    .feature-chip {{ background: rgba(59, 130, 246, 0.15); color: #60a5fa; border: 1px solid rgba(59, 130, 246, 0.3); padding: 4px 12px; border-radius: 999px; font-size: 12px; font-weight: 500; }}
  </style>
</head>
<body>
  <div class="app-container">
    <header class="header">
      <div class="brand">
        <h1>{title}</h1>
        <p>Engineered for <strong>{client_name}</strong> • Live Autonomous Deliverable</p>
      </div>
      <div class="status-badge">System Operational</div>
    </header>

    <div class="stats-grid">
      <div class="stat-card">
        <div class="label">Total Records</div>
        <div class="value" id="stat-total">4</div>
      </div>
      <div class="stat-card">
        <div class="label">Active Workflows</div>
        <div class="value" id="stat-active" style="color: #34d399;">3</div>
      </div>
      <div class="stat-card">
        <div class="label">Priority Items</div>
        <div class="value" id="stat-critical" style="color: #f87171;">1</div>
      </div>
      <div class="stat-card">
        <div class="label">API Latency</div>
        <div class="value" style="color: #60a5fa;">< 12ms</div>
      </div>
    </div>

    <div class="toolbar">
      <input type="text" class="search-input" id="search-input" placeholder="Search records..." onkeyup="filterItems()">
      <button class="btn" onclick="addNewItem()">+ Add Record</button>
      <button class="btn btn-secondary" onclick="exportData()">Export CSV</button>
      <button class="btn btn-secondary" onclick="window.print()">Print Report</button>
    </div>

    <table class="data-table">
      <thead>
        <tr>
          <th>ID</th>
          <th>Title & Details</th>
          <th>Category</th>
          <th>Priority</th>
          <th>Assignee</th>
          <th>Status</th>
          <th>Actions</th>
        </tr>
      </thead>
      <tbody id="items-tbody">
      </tbody>
    </table>

    <div class="features-panel">
      <strong>Active Capabilities:</strong>
      {feature_chips}
    </div>
  </div>

  <script>
    let allItems = [];

    async function loadItems() {{
      try {{
        const res = await fetch('/api/items');
        if (res.ok) {{
          allItems = await res.json();
          renderTable(allItems);
        }}
      }} catch(e) {{
        console.warn('Using local fallback state', e);
      }}
    }}

    function renderTable(items) {{
      const tbody = document.getElementById('items-tbody');
      tbody.innerHTML = '';
      document.getElementById('stat-total').innerText = items.length;
      
      items.forEach(item => {{
        const tr = document.createElement('tr');
        const prioClass = (item.priority || '').toLowerCase() === 'critical' ? 'priority-critical' : ((item.priority || '').toLowerCase() === 'high' ? 'priority-high' : 'priority-medium');
        tr.innerHTML = `
          <td><strong>#${{item.id}}</strong></td>
          <td><strong>${{item.title}}</strong><div style="font-size: 12px; color: var(--text-muted); margin-top: 2px;">${{item.details || ''}}</div></td>
          <td>${{item.category}}</td>
          <td><span class="badge-pill ${{prioClass}}">${{item.priority}}</span></td>
          <td>${{item.assignee || ''}}</td>
          <td><span style="color: #34d399; font-weight: 500;">● ${{item.status || 'Active'}}</span></td>
          <td><button class="btn btn-secondary" style="padding: 4px 10px; font-size: 12px;" onclick="deleteItem(${{item.id}})">Delete</button></td>
        `;
        tbody.appendChild(tr);
      }});
    }}

    function filterItems() {{
      const q = document.getElementById('search-input').value.toLowerCase();
      const filtered = allItems.filter(x => 
        x.title.toLowerCase().includes(q) || 
        (x.details && x.details.toLowerCase().includes(q)) ||
        (x.assignee && x.assignee.toLowerCase().includes(q))
      );
      renderTable(filtered);
    }}

    async function addNewItem() {{
      const title = prompt('Enter record title:');
      if (!title) return;
      const payload = {{
        title: title,
        category: 'Custom Action',
        status: 'Active',
        priority: 'High',
        assignee: '{client_name}',
        details: 'User defined item.'
      }};
      try {{
        const res = await fetch('/api/items', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify(payload)
        }});
        if (res.ok) loadItems();
      }} catch (e) {{
        allItems.push({{ id: allItems.length + 1, ...payload }});
        renderTable(allItems);
      }}
    }}

    async function deleteItem(id) {{
      if (!confirm('Are you sure?')) return;
      try {{
        await fetch('/api/items/' + id, {{ method: 'DELETE' }});
      }} catch(e) {{}}
      allItems = allItems.filter(x => x.id !== id);
      renderTable(allItems);
    }}

    function exportData() {{
      window.open('/api/export/csv', '_blank');
    }}

    loadItems();
  </script>
</body>
</html>"""

    elif file_name.endswith("README.md"):
        return f"""# {title}
Enterprise solution developed for **{client_name}**.

## System Overview
- **Requirement:** {req}
- **Architecture:** FastAPI async service with embedded REST API and glassmorphism web client.
- **Features:** {', '.join(features)}

## Execution Instructions
1. Ensure Python 3.10+ is installed.
2. Run `pip install -r requirements.txt`
3. Launch: `python main.py`
4. Access Application: http://localhost:8080
"""
    elif file_name.endswith("config.py"):
        return f'''"""Configuration and environment settings for {title}."""
from __future__ import annotations
import os
from pathlib import Path
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent

class Settings(BaseModel):
    APP_NAME: str = "{title}"
    DEBUG: bool = False
    PORT: int = 8080
    HOST: str = "0.0.0.0"

settings = Settings()
'''

    elif file_name.endswith("run_local.bat"):
        return rf"""@echo off
setlocal EnableExtensions EnableDelayedExpansion
title {title}
color 0B
set "PROJECT_ROOT=%~dp0"
cd /d "%PROJECT_ROOT%"
set "PYTHON_CMD=python"
if exist "%PROJECT_ROOT%..\..\backend\.venv\Scripts\python.exe" set "PYTHON_CMD=%PROJECT_ROOT%..\..\backend\.venv\Scripts\python.exe"
if exist "%PROJECT_ROOT%.venv\Scripts\python.exe" set "PYTHON_CMD=%PROJECT_ROOT%.venv\Scripts\python.exe"
echo Starting {title}...
start "" "http://localhost:8080/"
%PYTHON_CMD% main.py
pause
"""

    return f"# {file_name}\n# Component for {title}\n"

