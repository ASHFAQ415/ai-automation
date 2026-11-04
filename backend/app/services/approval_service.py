"""Approval validation service for Stage 1/2 project gates (Phase 5).

Provides database verification of approvals required before
Stage 1/2 project gates proceed.
"""
from __future__ import annotations

import logging
from typing import Optional

from sqlalchemy import desc, select

logger = logging.getLogger("approval_service")


async def is_approval_valid(approval_id: Optional[str]) -> bool:
    """Return True if approval_id represents a valid, approved record from database.

    Checked against:
    1. Database: ProjectGoalPlan records where approval_status == 'APPROVED'.
    2. Database: Lead records where status in ('PLAN_APPROVED', 'STAGE_1_APPROVED', 'BUILDING', 'DELIVERED').

    May not approve anything it has not verified.
    """
    if not approval_id or not isinstance(approval_id, str):
        return False

    clean_id = approval_id.strip()
    if not clean_id:
        return False

    lead_id_str = clean_id.lower().replace("lead_", "").replace("lead-", "").strip()
    if lead_id_str.isdigit():
        try:
            from app.database import AsyncSessionLocal
            from app.models import Lead, ProjectGoalPlan

            async with AsyncSessionLocal() as db:
                lead_int = int(lead_id_str)
                # Check plan status
                plan_query = (
                    select(ProjectGoalPlan)
                    .where(ProjectGoalPlan.lead_id == lead_int)
                    .order_by(desc(ProjectGoalPlan.id))
                    .limit(1)
                )
                res = await db.execute(plan_query)
                plan = res.scalar_one_or_none()
                if plan and plan.approval_status == "APPROVED":
                    return True

                # Check lead status
                lead_query = select(Lead).where(Lead.id == lead_int)
                lead_res = await db.execute(lead_query)
                lead = lead_res.scalar_one_or_none()
                if lead and lead.status in ("PLAN_APPROVED", "STAGE_1_APPROVED", "BUILDING", "DELIVERED"):
                    return True
        except Exception as exc:
            logger.warning("Error checking approval for lead %s: %s", lead_id_str, exc)

    return False
