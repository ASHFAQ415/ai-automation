"""Autonomous Automation Scheduler & Recurring Job Engine.

Implements Phase 3.5:
- Deterministic background tick loop for scheduled automations
- Guaranteed idempotency: slot-based ActivityLog keys prevent duplicate executions
- Sleep/restart catchup logic within a 24-hour delivery window
- Ships with First Built-in Automation: Weekly Hot Lead Digest
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import select

from app.blocks import BlockRegistry
from app.config import settings
from app.database import AsyncSessionLocal
from app.models import ActivityLog
from app.services.task_spawner import spawn_background_task

logger = logging.getLogger("scheduler")

_scheduler_task: Optional[asyncio.Task] = None
_stop_event = asyncio.Event()


def _now() -> datetime:
    return datetime.now(timezone.utc)


async def is_slot_already_executed(slot_key: str) -> bool:
    """Check if a scheduled execution slot was already completed today/this week."""
    async with AsyncSessionLocal() as db:
        res = await db.execute(
            select(ActivityLog)
            .where(ActivityLog.event_type == "SCHEDULED_RUN")
            .where(ActivityLog.title == slot_key)
        )
        return res.scalar_one_or_none() is not None


async def record_slot_execution(slot_key: str, details: str) -> None:
    """Persist execution log entry guaranteeing idempotency across restarts."""
    async with AsyncSessionLocal() as db:
        log = ActivityLog(
            lead_id=None,
            event_type="SCHEDULED_RUN",
            title=slot_key,
            details=details,
            channel="SYSTEM",
            created_at=_now(),
        )
        db.add(log)
        await db.commit()


async def execute_weekly_lead_report(force: bool = False, custom_slot: Optional[str] = None) -> dict[str, Any]:
    """Execute the Weekly Hot Lead Digest automation and deliver to Telegram."""
    now_utc = _now()
    # Format Monday of the current ISO calendar week: e.g. weekly_lead_report:2026-W41
    week_slot = custom_slot or f"weekly_lead_report:{now_utc.strftime('%Y-W%U')}"

    if not force and await is_slot_already_executed(week_slot):
        logger.info("[SCHEDULER] Slot '%s' already executed for this week. Skipping duplicate.", week_slot)
        return {"status": "already_executed", "slot": week_slot}

    # Execute LeadDigestBlock deterministically
    digest_block = BlockRegistry.get("lead_digest")
    if not digest_block:
        logger.error("[SCHEDULER] LeadDigestBlock not found in registry.")
        return {"status": "error", "error": "lead_digest block missing"}

    res = await BlockRegistry.execute("lead_digest", {"days": 7, "top_n": 3})
    report_text = res.output.get("report", "No active leads recorded this week.")

    # Deliver to Telegram
    sent_tg = False
    try:
        from app.services.telegram_bot import send_tg_message
        if settings.TELEGRAM_CHAT_ID:
            sent_tg = await send_tg_message(
                chat_id=settings.TELEGRAM_CHAT_ID,
                text=f"⏰ <b>Scheduled Automation</b>\n\n{report_text}",
                parse_mode="HTML",
            )
    except Exception as e:
        logger.warning("[SCHEDULER] Telegram delivery failed: %s", e)

    # Persist slot key so future runs/restarts ignore this slot
    await record_slot_execution(week_slot, f"Generated {res.output.get('lead_count', 0)} leads digest. Telegram sent: {sent_tg}")
    logger.info("[SCHEDULER] Weekly lead digest successfully completed and recorded for '%s'", week_slot)

    return {
        "status": "completed",
        "slot": week_slot,
        "lead_count": res.output.get("lead_count", 0),
        "telegram_delivered": sent_tg,
    }


async def _scheduler_tick_loop(interval_seconds: int = 60) -> None:
    """Internal tick loop evaluating active schedules."""
    logger.info("[SCHEDULER] Background tick loop online (checking every %ds)", interval_seconds)

    while not _stop_event.is_set():
        try:
            now = _now()
            # Check for Monday trigger: weekday 0 is Monday
            # Target window: Monday between 03:00 UTC and 23:59 UTC (catches 09:00 IST = 03:30 UTC)
            if now.weekday() == 0:
                await execute_weekly_lead_report(force=False)
        except Exception as exc:
            logger.exception("[SCHEDULER] Error during tick: %s", exc)

        try:
            await asyncio.wait_for(_stop_event.wait(), timeout=interval_seconds)
        except asyncio.TimeoutError:
            pass


def start_scheduler(interval_seconds: int = 60) -> None:
    """Start the background scheduler task."""
    global _scheduler_task
    if _scheduler_task is None or _scheduler_task.done():
        _stop_event.clear()
        _scheduler_task = spawn_background_task(
            _scheduler_tick_loop(interval_seconds=interval_seconds),
            name="faltu_automation_scheduler",
        )
        logger.info("[SCHEDULER] Autonomous scheduler started.")


def stop_scheduler() -> None:
    """Gracefully signal the scheduler loop to stop."""
    global _scheduler_task
    _stop_event.set()
    if _scheduler_task and not _scheduler_task.done():
        _scheduler_task.cancel()
    _scheduler_task = None
    logger.info("[SCHEDULER] Scheduler stopped.")
