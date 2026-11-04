"""Deep Ingress Dispatcher Module (codebase-design Seam Pattern).

Encapsulates all inbound lead ingestion, database persistence, dashboard broadcasting,
and background graph DAG triggering behind a single, cohesive deep interface.
"""
from __future__ import annotations

import logging
from typing import Any, Optional

from fastapi import BackgroundTasks
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.graph.engine import workflow_graph
from app.models import Lead
from app.schemas import LeadCreate
from app.services.notifier import broadcast_ws

logger = logging.getLogger("ingress_dispatcher")


class IngressDispatcher:
    """Deep module for unified inbound lead intake across all channels."""

    async def ingest_lead(
        self,
        db: AsyncSession,
        payload: LeadCreate | dict[str, Any],
        background_tasks: Optional[BackgroundTasks] = None,
    ) -> Lead:
        """Process inbound lead intake across web, WhatsApp, Telegram, or webhook.

        - Instantiates and validates domain Lead model
        - Commits & refreshes in DB
        - Emits live WebSocket broadcast to dashboard
        - Dispatches unified Graph DAG pipeline asynchronously
        """
        if isinstance(payload, dict):
            data = payload
        else:
            data = payload.model_dump()

        lead = Lead(
            name=data.get("name") or "Anonymous Prospect",
            company=data.get("company"),
            email=data.get("email"),
            phone=data.get("phone"),
            source=data.get("source") or "website",
            requirement=data.get("requirement") or "General Inquiry",
            budget=data.get("budget") or "Flexible",
            timeline=data.get("timeline") or "Immediate",
            status="NEW",
        )
        db.add(lead)
        await db.commit()
        await db.refresh(lead)

        # 1. Real-time Dashboard Notification
        try:
            await broadcast_ws("LEAD_RECEIVED", {
                "lead_id": lead.id,
                "name": lead.name,
                "source": lead.source,
                "budget": lead.budget,
            })
        except Exception as ws_err:
            logger.warning("[Ingress] WebSocket broadcast failed: %s", ws_err)

        # 2. Trigger Graph DAG Pipeline in background
        if background_tasks is not None:
            background_tasks.add_task(workflow_graph.run_pipeline_for_lead_bg, lead.id)
        else:
            # Fallback direct async background launch if BackgroundTasks not supplied
            import asyncio
            asyncio.create_task(workflow_graph.run_pipeline_for_lead_bg(lead.id))

        # Re-fetch with loaded relationships for safe serialization
        q = await db.execute(select(Lead).where(Lead.id == lead.id))
        return q.scalar_one()


ingress_dispatcher = IngressDispatcher()

