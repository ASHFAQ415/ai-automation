import pytest
from sqlalchemy import select

from app.database import AsyncSessionLocal, init_db
from app.models import Lead, ProjectBuild, ProjectGoalPlan
from app.services.project_builder import execute_autonomous_build, get_build_authorization


async def _create_lead_and_plan(*, approval_status="APPROVED", payment_status="UNPAID", advance_amount=250000):
    async with AsyncSessionLocal() as db:
        lead = Lead(
            name="Build Authorization Test",
            requirement="Build an approved internal workflow tool",
            status="PLAN_APPROVED" if approval_status == "APPROVED" else "PLAN_PENDING",
            payment_status=payment_status,
            advance_amount=advance_amount,
        )
        db.add(lead)
        await db.flush()
        plan = ProjectGoalPlan(
            lead_id=lead.id,
            title="Authorization Test Project",
            approval_status=approval_status,
        )
        db.add(plan)
        await db.commit()
        return lead.id


@pytest.mark.asyncio
async def test_build_requires_explicit_plan_approval():
    await init_db()
    lead_id = await _create_lead_and_plan(approval_status="PENDING", payment_status="ADVANCE_PAID")

    async with AsyncSessionLocal() as db:
        with pytest.raises(ValueError, match="explicitly approved plan"):
            await get_build_authorization(lead_id, db)


@pytest.mark.asyncio
async def test_build_requires_verified_advance_payment():
    await init_db()
    lead_id = await _create_lead_and_plan(approval_status="APPROVED", payment_status="ADVANCE_PENDING")

    async with AsyncSessionLocal() as db:
        with pytest.raises(ValueError, match="verified advance payment"):
            await get_build_authorization(lead_id, db)


@pytest.mark.asyncio
async def test_build_authorization_allows_approved_and_paid_lead():
    await init_db()
    lead_id = await _create_lead_and_plan(approval_status="APPROVED", payment_status="ADVANCE_PAID")

    async with AsyncSessionLocal() as db:
        lead, plan = await get_build_authorization(lead_id, db)

    assert lead.id == lead_id
    assert plan.lead_id == lead_id
    assert plan.approval_status == "APPROVED"


@pytest.mark.asyncio
async def test_builder_returns_existing_active_build_without_creating_another(monkeypatch, tmp_path):
    await init_db()
    monkeypatch.setattr("app.services.project_builder.settings.PROJECTS_DIR", tmp_path)
    lead_id = await _create_lead_and_plan(approval_status="APPROVED", payment_status="ADVANCE_PAID")

    async with AsyncSessionLocal() as db:
        active = ProjectBuild(
            lead_id=lead_id,
            project_name="Existing Build",
            project_path=str(tmp_path / "existing"),
            status="GENERATING_CODE",
        )
        db.add(active)
        await db.commit()
        await db.refresh(active)
        active_id = active.id

    async with AsyncSessionLocal() as db:
        result = await execute_autonomous_build(lead_id, db)

    assert result.id == active_id
    async with AsyncSessionLocal() as db:
        builds = (await db.execute(select(ProjectBuild).where(ProjectBuild.lead_id == lead_id))).scalars().all()
    assert len(builds) == 1
