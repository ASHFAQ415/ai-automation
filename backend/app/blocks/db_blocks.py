"""Database Blocks — Lead, Project, Invoice operations.

Migrates all agent_tools.py functions into typed, verified AutoGPT-style Blocks.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Optional, Union

from pydantic import Field
from sqlalchemy import desc, func, or_, select

from app.blocks._base import (
    Block,
    BlockCategory,
    BlockInput,
    BlockOutput,
    BlockRegistry,
    SideEffect,
)
from app.config import settings

logger = logging.getLogger("blocks.db")


# ---------------------------------------------------------------------------
# Shared output schemas
# ---------------------------------------------------------------------------

class StatusOutput(BlockOutput):
    success: bool = True
    message: str = ""


# ---------------------------------------------------------------------------
# 1. Query Leads Block
# ---------------------------------------------------------------------------

class QueryLeadsInput(BlockInput):
    status: Optional[str] = Field(None, description="Filter by lead status (e.g. NEW, PLAN_PENDING, PLAN_APPROVED)")
    temperature: Optional[str] = Field(None, description="Filter by temperature (HOT, WARM, COLD)")
    search: Optional[str] = Field(None, description="Keyword search in name, company, requirement")
    limit: int = Field(5, description="Max number of leads to return (max 20)")


class QueryLeadsOutput(BlockOutput):
    count: int
    leads: list[dict[str, Any]]


class QueryLeadsBlock(Block):
    id = "query_leads"
    name = "Query Leads"
    description = "Search and filter inbound leads from the CRM database"
    category = BlockCategory.DATABASE
    side_effect = SideEffect.READ
    input_schema = QueryLeadsInput
    output_schema = QueryLeadsOutput

    async def run(self, input_data: QueryLeadsInput) -> QueryLeadsOutput:
        from app.database import AsyncSessionLocal
        from app.models import Lead

        async with AsyncSessionLocal() as db:
            stmt = select(Lead)
            if input_data.status:
                stmt = stmt.where(Lead.status == input_data.status.upper())
            if input_data.temperature:
                stmt = stmt.where(Lead.temperature == input_data.temperature.upper())
            if input_data.search:
                kw = f"%{input_data.search}%"
                stmt = stmt.where(
                    or_(Lead.name.ilike(kw), Lead.requirement.ilike(kw), Lead.company.ilike(kw))
                )
            stmt = stmt.order_by(desc(Lead.created_at)).limit(min(input_data.limit, 20))
            result = await db.execute(stmt)
            leads = result.scalars().all()

        return QueryLeadsOutput(
            count=len(leads),
            leads=[
                {
                    "id": l.id,
                    "name": l.name,
                    "company": l.company or "N/A",
                    "status": l.status,
                    "temperature": l.temperature,
                    "requirement": (l.requirement or "")[:100],
                    "budget": l.budget,
                }
                for l in leads
            ],
        )

    def test_input(self) -> QueryLeadsInput:
        return QueryLeadsInput(limit=3)


# ---------------------------------------------------------------------------
# 2. Get Lead Detail Block
# ---------------------------------------------------------------------------

class GetLeadDetailInput(BlockInput):
    lead_id: int = Field(..., description="Unique lead ID")


class GetLeadDetailOutput(BlockOutput):
    found: bool
    lead: Optional[dict[str, Any]] = None


class GetLeadDetailBlock(Block):
    id = "get_lead_detail"
    name = "Get Lead Detail"
    description = "Retrieve full detail for a specific lead by ID"
    category = BlockCategory.DATABASE
    side_effect = SideEffect.READ
    input_schema = GetLeadDetailInput
    output_schema = GetLeadDetailOutput

    async def run(self, input_data: GetLeadDetailInput) -> GetLeadDetailOutput:
        from app.database import AsyncSessionLocal
        from app.models import Lead

        async with AsyncSessionLocal() as db:
            result = await db.execute(select(Lead).where(Lead.id == input_data.lead_id))
            lead = result.scalar_one_or_none()

        if not lead:
            return GetLeadDetailOutput(found=False)

        return GetLeadDetailOutput(
            found=True,
            lead={
                "id": lead.id,
                "name": lead.name,
                "email": lead.email,
                "phone": lead.phone,
                "company": lead.company,
                "requirement": lead.requirement,
                "budget": lead.budget,
                "status": lead.status,
                "temperature": lead.temperature,
                "source": lead.source,
                "created_at": str(lead.created_at),
            },
        )

    def test_input(self) -> GetLeadDetailInput:
        return GetLeadDetailInput(lead_id=1)


# ---------------------------------------------------------------------------
# 3. Create Lead Block
# ---------------------------------------------------------------------------

class CreateLeadInput(BlockInput):
    name: str = Field(..., description="Lead's full name")
    requirement: str = Field(..., description="What they need built")
    email: Optional[str] = Field(None, description="Email address")
    phone: Optional[str] = Field(None, description="Phone number")
    company: Optional[str] = Field(None, description="Company name")
    budget: Optional[Union[str, float, int]] = Field(None, description="Budget in INR or descriptive string")
    source: Optional[str] = Field("telegram", description="Lead source channel")


class CreateLeadOutput(BlockOutput):
    success: bool
    lead_id: int = 0
    message: str = ""


class CreateLeadBlock(Block):
    id = "create_lead"
    name = "Create Lead"
    description = "Add a new lead to the CRM database"
    category = BlockCategory.DATABASE
    side_effect = SideEffect.WRITE
    input_schema = CreateLeadInput
    output_schema = CreateLeadOutput

    async def run(self, input_data: CreateLeadInput) -> CreateLeadOutput:
        from app.database import AsyncSessionLocal
        from app.models import Lead
        from app.services.task_spawner import spawn_background_task
        from app.graph.engine import workflow_graph

        budget_str = str(input_data.budget) if input_data.budget is not None else "Flexible"

        async with AsyncSessionLocal() as db:
            lead = Lead(
                name=input_data.name,
                requirement=input_data.requirement,
                email=input_data.email,
                phone=input_data.phone,
                company=input_data.company,
                budget=budget_str,
                source=input_data.source or "telegram",
                status="NEW",
                temperature="WARM",
                created_at=datetime.now(timezone.utc),
            )
            db.add(lead)
            await db.commit()
            await db.refresh(lead)

        # Trigger autonomous scoring pipeline in background safely
        try:
            spawn_background_task(workflow_graph.run_pipeline_for_lead_bg(lead.id))
        except Exception as e:
            logger.warning("Could not launch background pipeline for lead #%d: %s", lead.id, e)

        return CreateLeadOutput(
            success=True,
            lead_id=lead.id,
            message=f"Lead #{lead.id} created for {input_data.name}",
        )

    def test_input(self) -> CreateLeadInput:
        return CreateLeadInput(name="Smoke Test Lead", requirement="Automated QA workflow", company="Internal QA")


# ---------------------------------------------------------------------------
# 4. Update Lead Status Block
# ---------------------------------------------------------------------------

class UpdateLeadStatusInput(BlockInput):
    lead_id: int = Field(..., description="Lead ID to update")
    status: str = Field(..., description="New status (NEW, SCORED, PLAN_PENDING, PLAN_APPROVED, BUILDING, DEMO_READY, CLOSED_WON, CLOSED_LOST, REJECTED)")
    temperature: Optional[str] = Field(None, description="New temperature (HOT, WARM, COLD)")
    notes: Optional[str] = Field(None, description="Notes to record in activity log")


class UpdateLeadStatusBlock(Block):
    id = "update_lead_status"
    name = "Update Lead Status"
    description = "Change the status or temperature of a lead in the CRM"
    category = BlockCategory.DATABASE
    side_effect = SideEffect.WRITE
    input_schema = UpdateLeadStatusInput
    output_schema = StatusOutput

    VALID_STATUSES = {
        "NEW", "DUPLICATE", "SCORED", "PLAN_PENDING", "PLAN_APPROVED",
        "BUILDING", "BUILT", "DEMO_READY", "CLOSED_WON", "CLOSED_LOST", "REJECTED"
    }

    async def run(self, input_data: UpdateLeadStatusInput) -> StatusOutput:
        from app.database import AsyncSessionLocal
        from app.models import ActivityLog, Lead

        status_norm = input_data.status.upper()
        if status_norm not in self.VALID_STATUSES:
            return StatusOutput(
                success=False,
                message=f"Invalid status '{input_data.status}'. Allowed: {', '.join(sorted(self.VALID_STATUSES))}"
            )

        async with AsyncSessionLocal() as db:
            result = await db.execute(select(Lead).where(Lead.id == input_data.lead_id))
            lead = result.scalar_one_or_none()
            if not lead:
                return StatusOutput(success=False, message=f"Lead #{input_data.lead_id} not found")

            lead.status = status_norm
            if input_data.temperature:
                lead.temperature = input_data.temperature.upper()

            if input_data.notes:
                log = ActivityLog(
                    lead_id=lead.id,
                    event_type="NOTE_ADDED",
                    title="Status Update Note",
                    details=input_data.notes,
                    channel="INTERNAL",
                )
                db.add(log)

            await db.commit()

        return StatusOutput(success=True, message=f"Lead #{input_data.lead_id} updated to {status_norm}")

    def test_input(self) -> UpdateLeadStatusInput:
        return UpdateLeadStatusInput(lead_id=1, status="PLAN_PENDING")


# ---------------------------------------------------------------------------
# 5. Approve Plan Block
# ---------------------------------------------------------------------------

class ApprovePlanInput(BlockInput):
    lead_id: int = Field(..., description="Lead ID to approve a project plan for")


class ApprovePlanOutput(BlockOutput):
    success: bool
    plan_id: int = 0
    title: str = ""
    summary: str = ""


class ApprovePlanBlock(Block):
    id = "approve_plan"
    name = "Approve Project Plan"
    description = "Approve or generate a project goal plan for a lead"
    category = BlockCategory.DATABASE
    side_effect = SideEffect.IRREVERSIBLE
    input_schema = ApprovePlanInput
    output_schema = ApprovePlanOutput

    async def run(self, input_data: ApprovePlanInput) -> ApprovePlanOutput:
        from app.database import AsyncSessionLocal
        from app.models import Lead, ProjectGoalPlan

        async with AsyncSessionLocal() as db:
            result = await db.execute(select(Lead).where(Lead.id == input_data.lead_id))
            lead = result.scalar_one_or_none()
            if not lead:
                return ApprovePlanOutput(success=False, summary=f"Lead #{input_data.lead_id} not found")

            # Check if plan already exists
            plan_res = await db.execute(
                select(ProjectGoalPlan)
                .where(ProjectGoalPlan.lead_id == lead.id)
                .order_by(ProjectGoalPlan.id.desc())
            )
            plan = plan_res.scalars().first()

            now = datetime.now(timezone.utc)
            if plan:
                plan.approval_status = "APPROVED"
                plan.approved_at = now
            else:
                title = f"{lead.company or lead.name} Automation Solution"
                plan = ProjectGoalPlan(
                    lead_id=lead.id,
                    title=title,
                    target_deliverable="Full-Stack Web & Automation Application",
                    architecture_overview=f"Automated deliverable built for: {(lead.requirement or '')[:200]}",
                    approval_status="APPROVED",
                    approved_at=now,
                )
                db.add(plan)

            lead.status = "PLAN_APPROVED"
            await db.commit()
            await db.refresh(plan)

        return ApprovePlanOutput(
            success=True,
            plan_id=plan.id,
            title=plan.title,
            summary=f"Project plan #{plan.id} '{plan.title}' marked APPROVED for lead #{lead.id}",
        )

    def test_input(self) -> ApprovePlanInput:
        return ApprovePlanInput(lead_id=1)


# ---------------------------------------------------------------------------
# 6. Trigger Build Block
# ---------------------------------------------------------------------------

class TriggerBuildInput(BlockInput):
    lead_id: int = Field(..., description="Lead ID to trigger a project build for")
    custom_instructions: Optional[str] = Field(None, description="Optional custom instructions for code builder")


class TriggerBuildOutput(BlockOutput):
    success: bool
    build_id: int = 0
    project_dir: str = ""
    message: str = ""


class TriggerBuildBlock(Block):
    id = "trigger_build"
    name = "Trigger Project Build"
    description = "Start an autonomous project build for an approved lead"
    category = BlockCategory.DATABASE
    side_effect = SideEffect.IRREVERSIBLE
    timeout_s = 180.0
    input_schema = TriggerBuildInput
    output_schema = TriggerBuildOutput

    async def run(self, input_data: TriggerBuildInput) -> TriggerBuildOutput:
        try:
            from app.database import AsyncSessionLocal
            from app.services.project_builder import execute_autonomous_build

            async with AsyncSessionLocal() as db:
                build_rec = await execute_autonomous_build(
                    lead_id=input_data.lead_id,
                    db=db,
                    custom_instructions=input_data.custom_instructions,
                )

            return TriggerBuildOutput(
                success=bool(build_rec.gate_passed or build_rec.status in ("COMPLETED", "VERIFIED")),
                build_id=build_rec.id,
                project_dir=build_rec.project_path,
                message=f"Build #{build_rec.id} ended with status: {build_rec.status}",
            )
        except Exception as exc:
            logger.exception("TriggerBuildBlock failed for lead #%d: %s", input_data.lead_id, exc)
            return TriggerBuildOutput(success=False, message=str(exc))

    def test_input(self) -> TriggerBuildInput:
        return TriggerBuildInput(lead_id=1)


# ---------------------------------------------------------------------------
# 7. Get Telemetry Block
# ---------------------------------------------------------------------------

class GetTelemetryInput(BlockInput):
    period_days: int = Field(7, description="Number of days to include in telemetry report")


class GetTelemetryOutput(BlockOutput):
    total_leads: int = 0
    new_leads: int = 0
    hot_leads: int = 0
    builds_completed: int = 0
    revenue_total: float = 0.0
    period_days: int = 7


class GetTelemetryBlock(Block):
    id = "get_telemetry"
    name = "Get System Telemetry"
    description = "Retrieve key metrics: lead counts, builds, and revenue (INR)"
    category = BlockCategory.DATABASE
    side_effect = SideEffect.READ
    input_schema = GetTelemetryInput
    output_schema = GetTelemetryOutput

    async def run(self, input_data: GetTelemetryInput) -> GetTelemetryOutput:
        from app.database import AsyncSessionLocal
        from app.models import Lead, PaymentRecord, ProjectBuild

        cutoff = datetime.now(timezone.utc) - timedelta(days=input_data.period_days)

        async with AsyncSessionLocal() as db:
            total_leads = (await db.execute(select(func.count(Lead.id)))).scalar_one() or 0
            new_leads = (
                await db.execute(
                    select(func.count(Lead.id)).where(Lead.created_at >= cutoff)
                )
            ).scalar_one() or 0
            hot_leads = (
                await db.execute(
                    select(func.count(Lead.id)).where(Lead.temperature == "HOT")
                )
            ).scalar_one() or 0
            builds_completed = (
                await db.execute(
                    select(func.count(ProjectBuild.id)).where(
                        ProjectBuild.status.in_(["COMPLETED", "VERIFIED"])
                    )
                )
            ).scalar_one() or 0
            revenue_paise = (
                await db.execute(select(func.sum(PaymentRecord.amount)))
            ).scalar_one() or 0.0

        # Convert paise to INR
        revenue_inr = float(revenue_paise) / 100.0

        return GetTelemetryOutput(
            total_leads=total_leads,
            new_leads=new_leads,
            hot_leads=hot_leads,
            builds_completed=builds_completed,
            revenue_total=revenue_inr,
            period_days=input_data.period_days,
        )

    def test_input(self) -> GetTelemetryInput:
        return GetTelemetryInput(period_days=7)


# ---------------------------------------------------------------------------
# 8. Generate Invoice Block
# ---------------------------------------------------------------------------

class GenerateInvoiceInput(BlockInput):
    lead_id: int = Field(..., description="Lead ID to generate invoice for")
    amount: float = Field(..., description="Invoice amount in INR")
    description: Optional[str] = Field(None, description="Invoice line-item description")


class GenerateInvoiceOutput(BlockOutput):
    success: bool
    invoice_number: str = ""
    pdf_path: str = ""
    message: str = ""


class GenerateInvoiceBlock(Block):
    id = "generate_invoice"
    name = "Generate Invoice"
    description = "Create a professional PDF invoice for a lead/project"
    category = BlockCategory.DATABASE
    side_effect = SideEffect.WRITE
    input_schema = GenerateInvoiceInput
    output_schema = GenerateInvoiceOutput

    async def run(self, input_data: GenerateInvoiceInput) -> GenerateInvoiceOutput:
        try:
            from app.database import AsyncSessionLocal
            from app.models import Lead
            from app.services.invoice_service import (
                create_invoice_pdf,
                generate_invoice_number,
            )

            async with AsyncSessionLocal() as db:
                result = await db.execute(select(Lead).where(Lead.id == input_data.lead_id))
                lead = result.scalar_one_or_none()

            if not lead:
                return GenerateInvoiceOutput(success=False, message=f"Lead #{input_data.lead_id} not found")

            inv_num = generate_invoice_number(lead_id=lead.id)
            desc_text = input_data.description or lead.requirement or "Autonomous Engineering Deliverable"

            line_items = [
                {
                    "description": desc_text,
                    "quantity": 1,
                    "unit_price": input_data.amount,
                }
            ]

            pdf_bytes = create_invoice_pdf(
                doc_number=inv_num,
                client_name=lead.name,
                client_email=lead.email or "client@internal.dev",
                client_company=lead.company,
                line_items=line_items,
            )

            out_dir = settings.PROJECTS_DIR / "invoices"
            out_dir.mkdir(parents=True, exist_ok=True)
            out_path = out_dir / f"{inv_num}.pdf"
            out_path.write_bytes(pdf_bytes)

            return GenerateInvoiceOutput(
                success=True,
                invoice_number=inv_num,
                pdf_path=str(out_path),
                message=f"Invoice {inv_num} generated for {lead.name}",
            )
        except Exception as exc:
            logger.exception("GenerateInvoiceBlock failed: %s", exc)
            return GenerateInvoiceOutput(success=False, message=str(exc))

    def test_input(self) -> GenerateInvoiceInput:
        return GenerateInvoiceInput(lead_id=1, amount=25000.0, description="Autonomous Project Delivery")


# ---------------------------------------------------------------------------
# 9. Get Build Status Block (New)
# ---------------------------------------------------------------------------

class GetBuildStatusInput(BlockInput):
    lead_id: Optional[int] = Field(None, description="Lead ID to check build for")
    build_id: Optional[int] = Field(None, description="Specific build ID")


class GetBuildStatusOutput(BlockOutput):
    found: bool
    status: str = "NOT_FOUND"
    progress: int = 0
    project_path: str = ""
    gate_passed: bool = False
    details: str = ""


class GetBuildStatusBlock(Block):
    id = "get_build_status"
    name = "Get Build Status"
    description = "Check progress, verification gates, and files of a project build"
    category = BlockCategory.DATABASE
    side_effect = SideEffect.READ
    input_schema = GetBuildStatusInput
    output_schema = GetBuildStatusOutput

    async def run(self, input_data: GetBuildStatusInput) -> GetBuildStatusOutput:
        from app.database import AsyncSessionLocal
        from app.models import ProjectBuild

        async with AsyncSessionLocal() as db:
            stmt = select(ProjectBuild)
            if input_data.build_id:
                stmt = stmt.where(ProjectBuild.id == input_data.build_id)
            elif input_data.lead_id:
                stmt = stmt.where(ProjectBuild.lead_id == input_data.lead_id).order_by(ProjectBuild.id.desc())
            else:
                stmt = stmt.order_by(ProjectBuild.id.desc())

            res = await db.execute(stmt)
            build = res.scalars().first()

        if not build:
            return GetBuildStatusOutput(found=False, details="No build record found")

        return GetBuildStatusOutput(
            found=True,
            status=build.status,
            progress=build.progress_percent,
            project_path=build.project_path,
            gate_passed=bool(build.gate_passed),
            details=f"Build #{build.id} for lead #{build.lead_id} (Version {build.version})",
        )

    def test_input(self) -> GetBuildStatusInput:
        return GetBuildStatusInput(lead_id=1)


# ---------------------------------------------------------------------------
# 10. Get Revenue Summary Block (New)
# ---------------------------------------------------------------------------

class GetRevenueSummaryInput(BlockInput):
    pass


class GetRevenueSummaryOutput(BlockOutput):
    total_inr: float = 0.0
    paid_count: int = 0
    recent_transactions: list[dict[str, Any]] = []


class GetRevenueSummaryBlock(Block):
    id = "get_revenue_summary"
    name = "Get Revenue Summary"
    description = "Retrieve financial performance and payment records in INR"
    category = BlockCategory.DATABASE
    side_effect = SideEffect.READ
    input_schema = GetRevenueSummaryInput
    output_schema = GetRevenueSummaryOutput

    async def run(self, input_data: GetRevenueSummaryInput) -> GetRevenueSummaryOutput:
        from app.database import AsyncSessionLocal
        from app.models import PaymentRecord

        async with AsyncSessionLocal() as db:
            total_paise = (await db.execute(select(func.sum(PaymentRecord.amount)))).scalar_one() or 0.0
            paid_count = (await db.execute(select(func.count(PaymentRecord.id)))).scalar_one() or 0
            records_res = await db.execute(
                select(PaymentRecord).order_by(desc(PaymentRecord.created_at)).limit(5)
            )
            records = records_res.scalars().all()

        return GetRevenueSummaryOutput(
            total_inr=float(total_paise) / 100.0,
            paid_count=paid_count,
            recent_transactions=[
                {
                    "id": r.id,
                    "lead_id": r.lead_id,
                    "amount_inr": r.amount / 100.0,
                    "provider": r.provider,
                    "date": str(r.created_at)[:10] if r.created_at else "",
                }
                for r in records
            ],
        )

    def test_input(self) -> GetRevenueSummaryInput:
        return GetRevenueSummaryInput()


# ---------------------------------------------------------------------------
# 11. Get Daily Brief Block (New)
# ---------------------------------------------------------------------------

class GetDailyBriefInput(BlockInput):
    pass


class GetDailyBriefOutput(BlockOutput):
    summary: str
    new_leads_24h: int
    pending_approvals: int
    completed_builds: int


class GetDailyBriefBlock(Block):
    id = "get_daily_brief"
    name = "Get Daily Brief"
    description = "Generate an executive operations overview of leads, pipeline, and builds"
    category = BlockCategory.DATABASE
    side_effect = SideEffect.READ
    input_schema = GetDailyBriefInput
    output_schema = GetDailyBriefOutput

    async def run(self, input_data: GetDailyBriefInput) -> GetDailyBriefOutput:
        from app.database import AsyncSessionLocal
        from app.models import Lead, ProjectBuild

        since = datetime.now(timezone.utc) - timedelta(hours=24)

        async with AsyncSessionLocal() as db:
            new_leads = (
                await db.execute(select(func.count(Lead.id)).where(Lead.created_at >= since))
            ).scalar_one() or 0
            pending = (
                await db.execute(
                    select(func.count(Lead.id)).where(Lead.status.in_(["PLAN_PENDING", "PLAN_APPROVED"]))
                )
            ).scalar_one() or 0
            completed = (
                await db.execute(
                    select(func.count(ProjectBuild.id)).where(
                        ProjectBuild.status.in_(["COMPLETED", "VERIFIED"])
                    )
                )
            ).scalar_one() or 0

        summary = (
            f"Daily Operations Brief: {new_leads} new leads in last 24h, "
            f"{pending} pending approvals, {completed} completed software builds."
        )

        return GetDailyBriefOutput(
            summary=summary,
            new_leads_24h=new_leads,
            pending_approvals=pending,
            completed_builds=completed,
        )

    def test_input(self) -> GetDailyBriefInput:
        return GetDailyBriefInput()


# ---------------------------------------------------------------------------
# 12. Lead Digest Block (New - Deterministic Report)
# ---------------------------------------------------------------------------

class LeadDigestInput(BlockInput):
    days: int = Field(7, description="Number of past days to inspect")
    top_n: int = Field(3, description="Number of top priority leads to return")


class LeadDigestOutput(BlockOutput):
    report: str
    lead_count: int
    top_leads: list[dict[str, Any]]


class LeadDigestBlock(Block):
    id = "lead_digest"
    name = "Lead Digest"
    description = "Generate a formatted weekly/daily lead report ready for Telegram"
    category = BlockCategory.DATABASE
    side_effect = SideEffect.READ
    input_schema = LeadDigestInput
    output_schema = LeadDigestOutput

    async def run(self, input_data: LeadDigestInput) -> LeadDigestOutput:
        from app.database import AsyncSessionLocal
        from app.models import Lead

        since = datetime.now(timezone.utc) - timedelta(days=input_data.days)

        async with AsyncSessionLocal() as db:
            res = await db.execute(
                select(Lead)
                .where(Lead.created_at >= since)
                .order_by(desc(Lead.score), desc(Lead.created_at))
                .limit(input_data.top_n)
            )
            leads = res.scalars().all()

        lines = [f"📊 <b>Lead Digest (Past {input_data.days} Days)</b>"]
        top_list = []
        for l in leads:
            top_list.append({
                "id": l.id,
                "name": l.name,
                "company": l.company or "N/A",
                "score": l.score,
                "temperature": l.temperature,
                "requirement": (l.requirement or "")[:80],
            })
            lines.append(
                f"• <b>#{l.id} {l.name}</b> ({l.temperature} | Score: {l.score})\n"
                f"  <i>Req:</i> {(l.requirement or '')[:80]}...\n"
                f"  <i>Status:</i> {l.status}"
            )

        if not leads:
            lines.append("No active leads recorded in this period.")

        return LeadDigestOutput(
            report="\n".join(lines),
            lead_count=len(leads),
            top_leads=top_list,
        )

    def test_input(self) -> LeadDigestInput:
        return LeadDigestInput(days=7, top_n=3)


# ---------------------------------------------------------------------------
# Auto-register all DB blocks and backward-compatible aliases
# ---------------------------------------------------------------------------

_DB_BLOCKS: list[Block] = [
    QueryLeadsBlock(),
    GetLeadDetailBlock(),
    CreateLeadBlock(),
    UpdateLeadStatusBlock(),
    ApprovePlanBlock(),
    TriggerBuildBlock(),
    GetTelemetryBlock(),
    GenerateInvoiceBlock(),
    GetBuildStatusBlock(),
    GetRevenueSummaryBlock(),
    GetDailyBriefBlock(),
    LeadDigestBlock(),
]

for _block in _DB_BLOCKS:
    BlockRegistry.register(_block)

# Register aliases for legacy agent_tools names
_ALIASES = {
    "get_lead_details": "get_lead_detail",
    "get_lead_info": "get_lead_detail",
    "trigger_autonomous_build": "trigger_build",
    "system_telemetry": "get_telemetry",
}

for alias, canonical in _ALIASES.items():
    BlockRegistry.register_alias(alias, canonical)
