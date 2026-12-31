"""Hermes Telegram Interactive Bot: Command router, inline approvals, and AI work chat."""
from __future__ import annotations

import asyncio
import json
import logging
import re
from datetime import datetime, timezone
from typing import Any

import httpx
from sqlalchemy import desc, select

from app.config import settings
from app.database import AsyncSessionLocal
from app.models import ActivityLog, Lead, ProjectBuild, ProjectGoalPlan
from app.services.dots_engine import route_and_execute
from app.services.notifier import broadcast_ws
from app.services.project_builder import execute_autonomous_build
from app.services.task_spawner import spawn_background_task

logger = logging.getLogger("telegram_bot")

_polling_task: asyncio.Task | None = None
_stop_event = asyncio.Event()


def get_telegram_api_url(method: str) -> str:
    return f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/{method}"


async def send_tg_message(
    chat_id: str | int,
    text: str,
    parse_mode: str | None = "Markdown",
    reply_markup: dict[str, Any] | None = None
) -> bool:
    """Send a message to a specific chat with markdown fallback and automatic length chunking."""
    url = get_telegram_api_url("sendMessage")

    # If text exceeds Telegram 4096 character limit, break into safe chunks
    if len(text) > 4000:
        chunks = [text[i : i + 3950] for i in range(0, len(text), 3950)]
        success = True
        for idx, chunk in enumerate(chunks[:4]):  # Cap at 4 chunks to avoid flood
            markup = reply_markup if idx == len(chunks[:4]) - 1 else None
            ok = await _send_single_tg_message(url, chat_id, chunk, parse_mode, markup)
            if not ok:
                success = False
        return success

    return await _send_single_tg_message(url, chat_id, text, parse_mode, reply_markup)


async def _send_single_tg_message(
    url: str,
    chat_id: str | int,
    text: str,
    parse_mode: str | None = "Markdown",
    reply_markup: dict[str, Any] | None = None,
) -> bool:
    payload: dict[str, Any] = {
        "chat_id": chat_id,
        "text": text,
    }
    if parse_mode:
        payload["parse_mode"] = parse_mode
    if reply_markup:
        payload["reply_markup"] = reply_markup

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code == 200:
                return True
            # If markdown parse error (HTTP 400), retry as raw plain text
            if resp.status_code == 400 and parse_mode:
                payload.pop("parse_mode", None)
                resp2 = await client.post(url, json=payload)
                return resp2.status_code == 200
            logger.warning("Telegram sendMessage error: %s", resp.text)
            return False
    except Exception as e:
        logger.error("Failed to send Telegram message: %s", e)
        return False


async def send_typing_action(chat_id: str | int):
    """Send 'typing' action so user sees Hermes thinking."""
    url = get_telegram_api_url("sendChatAction")
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.post(url, json={"chat_id": chat_id, "action": "typing"})
    except Exception:
        pass


async def answer_callback_query(callback_query_id: str, text: str | None = None):
    """Acknowledge a Telegram button callback."""
    url = get_telegram_api_url("answerCallbackQuery")
    try:
        payload = {"callback_query_id": callback_query_id}
        if text:
            payload["text"] = text
        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.post(url, json=payload)
    except Exception as e:
        logger.warning("Failed to answer callback query: %s", e)


# ---------------------------------------------------------------------------
# Command Handlers
# ---------------------------------------------------------------------------

def _now() -> datetime:
    return datetime.now(timezone.utc)


async def handle_start_or_help(chat_id: int):
    text = (
        "👋 *Greetings, Ashfaq! I am FALTU.*\n"
        "Your autonomous AI Engineering Director & Lead Project Architect.\n\n"
        "I monitor high-value business leads, architect technical implementation plans, "
        "and build production-grade applications autonomously using local *Qwen 3 (4B)*.\n\n"
        "⚡ *Executive Command Center:*\n"
        "• `/pipeline` — Review pending plans & trigger builds\n"
        "• `/approve <lead_id>` — Approve Stage 1 architecture plan\n"
        "• `/reject <lead_id>` — Reject implementation plan\n"
        "• `/build <lead_id>` — Authorize Stage 2 autonomous build\n"
        "• `/rebuild <lead_id>` — Force clean domain-faithful rebuild of a project\n"
        "• `/cancel [build_id]` — Cancel an active project build\n"
        "• `/audit <lead_id>` — Detailed AI scoring breakdown for a lead\n"
        "• `/daily` — Today's business intelligence digest\n"
        "• `/leads` — List qualified enterprise leads\n"
        "• `/scale` — Scalability diagnostics, concurrency hotspots & fix rates\n"
        "• `/status` — System telemetry & local Ollama health\n\n"
        "🧬 *Autonomous Self-Improvement:* Report any bug, error, or unexpected behavior directly in chat. "
        "SelfImprovingDot will diagnose, patch, test, and permanently record lessons in FALTU memory!\n\n"
        "💬 *Chat with me:* You can also send me any message to discuss code, "
        "review architecture, or check pipeline status!"
    )
    keyboard = {
        "inline_keyboard": [
            [{"text": "📋 View Pipeline", "callback_data": "pipeline"}, {"text": "📊 System Status", "callback_data": "status"}],
            [{"text": "📁 Built Projects", "callback_data": "projects"}, {"text": "👥 Active Leads", "callback_data": "leads"}]
        ]
    }
    await send_tg_message(chat_id, text, reply_markup=keyboard)


async def handle_status(chat_id: int):
    from sqlalchemy import func
    async with AsyncSessionLocal() as db:
        # BUG #16 FIX: Use scalar COUNT queries instead of loading all rows into memory.
        # Original code did len(rows.all()) which is O(N) memory at scale.
        lead_count = (await db.execute(select(func.count(Lead.id)))).scalar() or 0
        approved_plans = (await db.execute(
            select(func.count(ProjectGoalPlan.id)).where(ProjectGoalPlan.approval_status == "APPROVED")
        )).scalar() or 0
        active_builds = (await db.execute(
            select(func.count(ProjectBuild.id)).where(
                ProjectBuild.status.in_(["SCAFFOLDING", "GENERATING_CODE", "COMPILING", "BUILDING"])
            )
        )).scalar() or 0
        completed_builds = (await db.execute(
            select(func.count(ProjectBuild.id)).where(ProjectBuild.status == "COMPLETED")
        )).scalar() or 0

    text = (
        "📊 *FALTU SYSTEM STATUS & TELEMETRY*\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🤖 *Active Model:* `{settings.OLLAMA_MODEL}` (Local Ollama)\n"
        f"🚀 *Inference Engine:* NVIDIA RTX 3050 (Port 11434)\n"
        f"👥 *Total Leads:* {lead_count}\n"
        f"📝 *Approved Plans:* {approved_plans}\n"
        f"⚙️ *Active Builds:* {active_builds}\n"
        f"✅ *Completed Deliverables:* {completed_builds}\n"
        f"🌐 *Dashboard:* `http://localhost:8000`\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "All autonomous agents operating normally."
    )
    keyboard = {
        "inline_keyboard": [
            [{"text": "📋 View Pipeline", "callback_data": "pipeline"}],
            [{"text": "📁 Explore Projects", "callback_data": "projects"}]
        ]
    }
    await send_tg_message(chat_id, text, reply_markup=keyboard)


async def handle_leads(chat_id: int):
    async with AsyncSessionLocal() as db:
        leads = (await db.execute(select(Lead).order_by(desc(Lead.created_at)).limit(10))).scalars().all()

    if not leads:
        await send_tg_message(chat_id, "ℹ️ No leads currently in the database.")
        return

    lines = ["👥 *RECENT ENTERPRISE LEADS*\n━━━━━━━━━━━━━━━━━━━━━━━━━━"]
    inline_buttons = []

    for l in leads:
        company_tag = f" ({l.company})" if l.company else ""
        temp_emoji = "🔥" if l.temperature == "HOT" else ("⚡" if l.temperature == "WARM" else "❄️")
        lines.append(
            f"• *#{l.id}* {temp_emoji} *{l.name}*{company_tag}\n"
            f"  Score: *{l.score}/100* | Status: `{l.status}`\n"
            f"  Budget: {l.budget or 'Flexible'} | Req: _{l.requirement[:80]}..._\n"
        )
        if l.status in ["PLAN_PENDING", "SCORED", "NEW"]:
            inline_buttons.append([
                {"text": f"✓ Approve #{l.id}", "callback_data": f"approve:{l.id}"},
                {"text": f"🚀 Build #{l.id}", "callback_data": f"build:{l.id}"}
            ])
        elif l.status == "PLAN_APPROVED":
            inline_buttons.append([
                {"text": f"🚀 Start Build for Lead #{l.id}", "callback_data": f"build:{l.id}"}
            ])

    reply_markup = {"inline_keyboard": inline_buttons} if inline_buttons else None
    await send_tg_message(chat_id, "\n".join(lines), reply_markup=reply_markup)


async def handle_pipeline(chat_id: int):
    """List leads awaiting Stage 1 plan approval or Stage 2 build trigger."""
    async with AsyncSessionLocal() as db:
        leads = (await db.execute(select(Lead).order_by(Lead.id))).scalars().all()
        plans = (await db.execute(select(ProjectGoalPlan))).scalars().all()
        plan_by_lead = {p.lead_id: p for p in plans}

    pending_approval = []
    ready_to_build = []
    building = []

    for l in leads:
        p = plan_by_lead.get(l.id)
        if l.status in ["NEW", "SCORED", "PLAN_PENDING"] or (p and p.approval_status == "PENDING"):
            pending_approval.append((l, p))
        elif l.status == "PLAN_APPROVED" or (p and p.approval_status == "APPROVED" and l.status != "BUILDING" and l.status != "BUILT"):
            ready_to_build.append((l, p))
        elif l.status == "BUILDING":
            building.append((l, p))

    if not pending_approval and not ready_to_build and not building:
        await send_tg_message(
            chat_id,
            "✨ *Pipeline is clear!* No pending plans or pending builds.\n"
            "Submit a new lead on the dashboard (`http://localhost:8000`) or ask me to generate one."
        )
        return

    msg = ["📋 *FALTU APPROVAL & BUILD PIPELINE*\n━━━━━━━━━━━━━━━━━━━━━━━━━━"]
    inline_buttons = []

    if pending_approval:
        msg.append("\n⏳ *Stage 1: Pending Plan Approval*")
        for l, p in pending_approval:
            title = p.title if p else "Implementation Plan"
            msg.append(f"• *Lead #{l.id}:* {title}\n  Client: {l.name} | Score: {l.score}/100")
            inline_buttons.append([
                {"text": f"✓ Approve #{l.id}", "callback_data": f"approve:{l.id}"},
                {"text": f"✕ Reject #{l.id}", "callback_data": f"reject:{l.id}"}
            ])

    if ready_to_build:
        msg.append("\n🚀 *Stage 2: Approved & Ready to Build*")
        for l, p in ready_to_build:
            title = p.title if p else "Project Plan"
            msg.append(f"• *Lead #{l.id}:* {title}\n  Ready for autonomous generation.")
            inline_buttons.append([
                {"text": f"🚀 Launch Autonomous Build #{l.id}", "callback_data": f"build:{l.id}"}
            ])

    if building:
        msg.append("\n⚙️ *Active Builds in Progress*")
        for l, p in building:
            title = p.title if p else "Project"
            msg.append(f"• *Lead #{l.id}:* {title} (Compiling...)")
            inline_buttons.append([
                {"text": f"⏹ Cancel Build #{l.id}", "callback_data": f"cancel:{l.id}"}
            ])

    reply_markup = {"inline_keyboard": inline_buttons} if inline_buttons else None
    await send_tg_message(chat_id, "\n".join(msg), reply_markup=reply_markup)


async def handle_projects(chat_id: int):
    async with AsyncSessionLocal() as db:
        builds = (await db.execute(select(ProjectBuild).order_by(desc(ProjectBuild.created_at)).limit(10))).scalars().all()

    if not builds:
        await send_tg_message(chat_id, "ℹ️ No projects built yet. Use `/build <lead_id>` to generate one!")
        return

    msg = ["📁 *AUTONOMOUS PROJECTS & BUILDS*\n━━━━━━━━━━━━━━━━━━━━━━━━━━"]
    inline_buttons = []

    for b in builds:
        status_emoji = "✅" if b.status == "COMPLETED" else ("⚙️" if "BUILD" in b.status or "GEN" in b.status or "SCAFFOLD" in b.status else "❌")
        files_count = len(json.loads(b.generated_files)) if b.generated_files else 0
        msg.append(
            f"{status_emoji} *Project #{b.id}:* {b.project_name}\n"
            f"  Status: `{b.status}` ({b.progress_percent}%)\n"
            f"  Files: {files_count} generated\n"
            f"  Path: `{b.project_path}`\n"
        )
        if b.status in ["SCAFFOLDING", "GENERATING_CODE", "COMPILING", "BUILDING"]:
            inline_buttons.append([{"text": f"⏹ Cancel Build #{b.id}", "callback_data": f"cancel:{b.id}"}])

    reply_markup = {"inline_keyboard": inline_buttons} if inline_buttons else None
    await send_tg_message(chat_id, "\n".join(msg), reply_markup=reply_markup)


async def execute_approve_lead(lead_id: int, chat_id: int):
    """Execute Stage 1 plan approval."""
    async with AsyncSessionLocal() as db:
        lead_query = await db.execute(select(Lead).where(Lead.id == lead_id))
        lead = lead_query.scalar_one_or_none()
        if not lead:
            await send_tg_message(chat_id, f"❌ Lead #{lead_id} not found.")
            return

        # BUG #4 FIX: Use .scalars().first() with ORDER BY — scalar_one_or_none() raises
        # MultipleResultsFound when multiple plans exist after a /rebuild.
        plan_query = await db.execute(
            select(ProjectGoalPlan)
            .where(ProjectGoalPlan.lead_id == lead_id)
            .order_by(ProjectGoalPlan.id.desc())
        )
        plan = plan_query.scalars().first()
        if not plan:
            await send_tg_message(chat_id, f"❌ No implementation plan found for Lead #{lead_id}.")
            return

        plan.approval_status = "APPROVED"
        plan.approved_at = _now()
        lead.status = "PLAN_APPROVED"

        log = ActivityLog(
            lead_id=lead.id,
            event_type="PLAN_REVIEWED",
            title=f"Plan for {lead.name} APPROVED via Telegram",
            details="Approved by Ashfaq via @Preetikaa_bot",
            channel="TELEGRAM"
        )
        db.add(log)
        await db.commit()

    await broadcast_ws("PLAN_REVIEWED", {"lead_id": lead_id, "decision": "APPROVED"})

    text = (
        f"✅ *STAGE 1 PLAN APPROVED!*\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"🎯 *Project:* {plan.title}\n"
        f"👤 *Client:* {lead.name}\n"
        f"📦 *Deliverable:* {plan.target_deliverable}\n\n"
        f"Ready for Stage 2 autonomous code generation!"
    )
    keyboard = {
        "inline_keyboard": [
            [{"text": f"🚀 Launch Autonomous Build #{lead_id}", "callback_data": f"build:{lead_id}"}]
        ]
    }
    await send_tg_message(chat_id, text, reply_markup=keyboard)


async def execute_reject_lead(lead_id: int, chat_id: int):
    """Execute Stage 1 plan rejection."""
    async with AsyncSessionLocal() as db:
        lead_query = await db.execute(select(Lead).where(Lead.id == lead_id))
        lead = lead_query.scalar_one_or_none()
        if not lead:
            await send_tg_message(chat_id, f"❌ Lead #{lead_id} not found.")
            return

        # BUG #4 FIX (reject): Use .scalars().first() with ORDER BY
        plan_query = await db.execute(
            select(ProjectGoalPlan)
            .where(ProjectGoalPlan.lead_id == lead_id)
            .order_by(ProjectGoalPlan.id.desc())
        )
        plan = plan_query.scalars().first()
        if plan:
            plan.approval_status = "REJECTED"
        lead.status = "REJECTED"

        log = ActivityLog(
            lead_id=lead.id,
            event_type="PLAN_REVIEWED",
            title=f"Plan for {lead.name} REJECTED via Telegram",
            details="Rejected by Ashfaq via @Preetikaa_bot",
            channel="TELEGRAM"
        )
        db.add(log)
        await db.commit()

    await broadcast_ws("PLAN_REVIEWED", {"lead_id": lead_id, "decision": "REJECTED"})
    await send_tg_message(chat_id, f"❌ Project plan for Lead #{lead_id} marked as REJECTED.")


async def execute_build_lead(lead_id: int, chat_id: int):
    """Execute Stage 2 autonomous build."""
    from app.services.project_builder import execute_autonomous_build

    async with AsyncSessionLocal() as db:
        lead_query = await db.execute(select(Lead).where(Lead.id == lead_id))
        lead = lead_query.scalar_one_or_none()
        if not lead:
            await send_tg_message(chat_id, f"❌ Lead #{lead_id} not found.")
            return

        # BUG #4 FIX (build): Use .scalars().first() with ORDER BY
        plan_query = await db.execute(
            select(ProjectGoalPlan)
            .where(ProjectGoalPlan.lead_id == lead_id)
            .order_by(ProjectGoalPlan.id.desc())
        )
        plan = plan_query.scalars().first()
        if not plan:
            await send_tg_message(chat_id, f"❌ Cannot build: no plan found for Lead #{lead_id}.")
            return

        if plan.approval_status != "APPROVED":
            await send_tg_message(chat_id, f"❌ Cannot build Lead #{lead_id}: the plan needs explicit approval first.")
            return
        if lead.payment_status not in ("ADVANCE_PAID", "FULLY_PAID") or not lead.advance_amount:
            await send_tg_message(chat_id, f"❌ Cannot build Lead #{lead_id}: verified advance payment is required first.")
            return

    # Launch build in background task
    async def _run():
        async with AsyncSessionLocal() as db_session:
            try:
                await execute_autonomous_build(lead_id, db_session)
            except Exception as e:
                logger.error("Build failed in background: %s", e)
                await send_tg_message(chat_id, f"⚠️ Build error for Lead #{lead_id}: {str(e)[:200]}")

    spawn_background_task(_run())

    text = (
        f"🚀 *AUTONOMOUS BUILD INITIATED!*\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"📦 *Project:* {plan.title}\n"
        f"👤 *Client:* {lead.name}\n"
        f"🤖 *Compiler:* FALTU Local `{settings.OLLAMA_MODEL}`\n\n"
        f"FALTU is scaffolding files, writing production code, and running compilation checks.\n"
        f"You will receive live milestone updates as code is created."
    )
    keyboard = {
        "inline_keyboard": [
            [{"text": "⏹ Cancel Build", "callback_data": f"cancel:{lead_id}"}],
            [{"text": "📊 Live Status", "callback_data": "status"}]
        ]
    }
    await send_tg_message(chat_id, text, reply_markup=keyboard)


async def execute_rebuild_lead(lead_id: int, chat_id: int):
    """Rebuild from the already approved plan after rechecking payment authorization."""
    async with AsyncSessionLocal() as db:
        lead_query = await db.execute(select(Lead).where(Lead.id == lead_id))
        lead = lead_query.scalar_one_or_none()
        if not lead:
            await send_tg_message(chat_id, f"❌ Lead #{lead_id} not found.")
            return

        # BUG #4 FIX (rebuild): Use .scalars().first() with ORDER BY
        plan_query = await db.execute(
            select(ProjectGoalPlan)
            .where(ProjectGoalPlan.lead_id == lead_id)
            .order_by(ProjectGoalPlan.id.desc())
        )
        plan = plan_query.scalars().first()
        if not plan or plan.approval_status != "APPROVED":
            await send_tg_message(chat_id, f"❌ Cannot rebuild Lead #{lead_id}: an explicitly approved plan is required.")
            return
        if lead.payment_status not in ("ADVANCE_PAID", "FULLY_PAID") or not lead.advance_amount:
            await send_tg_message(chat_id, f"❌ Cannot rebuild Lead #{lead_id}: verified advance payment is required.")
            return

        plan_title = plan.title
        target_del = plan.target_deliverable
        client_name = lead.name

    async def _run():
        async with AsyncSessionLocal() as db_session:
            try:
                await execute_autonomous_build(lead_id, db_session)
            except Exception as e:
                logger.error("Rebuild failed in background: %s", e)
                await send_tg_message(chat_id, f"⚠️ Rebuild error for Lead #{lead_id}: {str(e)[:200]}")

    # BUG #10 FIX: asyncio.get_event_loop() is deprecated in Python 3.10+ inside
    # async contexts and raises RuntimeError in Python 3.12+. Use asyncio.create_task() directly.
    spawn_background_task(_run())

    text = (
        f"⚡ *AUTONOMOUS REBUILD INITIATED!*\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"📦 *Project:* {plan_title}\n"
        f"👤 *Client:* {client_name}\n"
        f"🎯 *Deliverable:* {target_del}\n"
        f"🤖 *Compiler:* FALTU Local `{settings.OLLAMA_MODEL}` on NVIDIA RTX 3050\n\n"
        f"FALTU is executing a clean domain-accurate rebuild. All data structures and UI components are locked to the specific client requirement."
    )
    keyboard = {
        "inline_keyboard": [
            [{"text": "⏹ Cancel Rebuild", "callback_data": f"cancel:{lead_id}"}],
            [{"text": "📊 Live Status", "callback_data": "status"}]
        ]
    }
    await send_tg_message(chat_id, text, reply_markup=keyboard)


async def execute_cancel_build(identifier: int | None, chat_id: int):
    """Cancel an active project build by build_id or lead_id."""
    async with AsyncSessionLocal() as db:
        build = None
        if identifier:
            # Check by build ID first
            b_query = await db.execute(select(ProjectBuild).where(ProjectBuild.id == identifier))
            build = b_query.scalar_one_or_none()
            if not build:
                # Check by lead ID
                b_query2 = await db.execute(select(ProjectBuild).where(ProjectBuild.lead_id == identifier).order_by(desc(ProjectBuild.id)))
                build = b_query2.scalar_one_or_none()
        else:
            # Find latest active build
            b_query3 = await db.execute(
                select(ProjectBuild).where(ProjectBuild.status.in_(["SCAFFOLDING", "GENERATING_CODE", "COMPILING", "BUILDING"]))
                .order_by(desc(ProjectBuild.id))
            )
            build = b_query3.scalar_one_or_none()

        if not build:
            await send_tg_message(chat_id, "ℹ️ No active builds found to cancel.")
            return

        build.status = "CANCELLED"
        build.build_logs = (build.build_logs or "") + f"[{_now().isoformat()}] ✕ Cancelled via Telegram by Ashfaq.\n"

        lead_query = await db.execute(select(Lead).where(Lead.id == build.lead_id))
        lead = lead_query.scalar_one_or_none()
        if lead:
            lead.status = "PLAN_APPROVED"

        await db.commit()
        await broadcast_ws("BUILD_CANCELLED", {"build_id": build.id})

    text = (
        f"⏹ *BUILD CANCELLED*\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"Project: *{build.project_name}* (Build #{build.id})\n"
        f"Lead status reverted to `PLAN_APPROVED`. You can re-run with `/build {build.lead_id}`."
    )
    await send_tg_message(chat_id, text)


# ---------------------------------------------------------------------------
# Lead Scoring Audit Agent (/audit <lead_id>)
# ---------------------------------------------------------------------------

async def handle_audit(lead_id: int, chat_id: int):
    """Show detailed AI scoring breakdown for a lead — LeadScoringAuditAgent."""
    import json
    async with AsyncSessionLocal() as db:
        q = await db.execute(select(Lead).where(Lead.id == lead_id))
        lead = q.scalar_one_or_none()
        if not lead:
            await send_tg_message(chat_id, f"❌ Lead #{lead_id} not found.")
            return

        analysis = json.loads(lead.ai_analysis) if lead.ai_analysis else {}

    score = lead.score or analysis.get("score", 0)
    temperature = lead.temperature or analysis.get("temperature", "WARM")
    reasons = analysis.get("qualification_reasons", [])
    risks = analysis.get("risks", [])
    strengths = analysis.get("strengths", [])
    budget_quality = analysis.get("budget_quality", "Unknown")

    reasons_text = "\n".join(f"  • {r}" for r in reasons[:5]) or "  • No detailed reasoning available"
    strengths_text = "\n".join(f"  ✅ {s}" for s in strengths[:3]) or "  • N/A"
    risks_text = "\n".join(f"  ⚠️ {r}" for r in risks[:3]) or "  • None identified"

    temp_emoji = {"HOT": "🔥", "WARM": "☀️", "COLD": "🧊"}.get(temperature, "📊")
    text = (
        f"🔍 *LEAD #{lead_id} — AI SCORING AUDIT*\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"👤 *Client:* {lead.name}\n"
        f"🏢 *Company:* {lead.company or 'N/A'}\n"
        f"📧 *Email:* {lead.email or 'N/A'}\n"
        f"📞 *Phone:* {lead.phone or 'N/A'}\n\n"
        f"📊 *Score:* {score}/100 {temp_emoji} `{temperature}`\n"
        f"💰 *Budget Quality:* {budget_quality}\n"
        f"⏱ *Timeline:* {lead.timeline or 'N/A'}\n\n"
        f"*Why this score:*\n{reasons_text}\n\n"
        f"*Strengths detected:*\n{strengths_text}\n\n"
        f"*Risks identified:*\n{risks_text}\n\n"
        f"📝 *Requirement:* {(lead.requirement or '')[:200]}"
    )
    keyboard = {
        "inline_keyboard": [
            [{"text": f"✓ Approve Plan #{lead_id}", "callback_data": f"approve:{lead_id}"},
             {"text": f"🚀 Build #{lead_id}", "callback_data": f"build:{lead_id}"}],
            [{"text": "📋 All Leads", "callback_data": "leads"}],
        ]
    }
    await send_tg_message(chat_id, text, reply_markup=keyboard)


# ---------------------------------------------------------------------------
# Daily Digest Agent (/daily)
# ---------------------------------------------------------------------------

async def handle_daily_digest(chat_id: int):
    """Send today's business intelligence digest — DailyDigestAgent."""
    today = _now().replace(hour=0, minute=0, second=0, microsecond=0)

    async with AsyncSessionLocal() as db:
        all_leads_q = await db.execute(select(Lead))
        all_leads = all_leads_q.scalars().all()
        today_leads = [l for l in all_leads if l.created_at and l.created_at >= today]
        hot_count = sum(1 for l in all_leads if l.temperature == "HOT")
        warm_count = sum(1 for l in all_leads if l.temperature == "WARM")
        pending = sum(1 for l in all_leads if l.status in ("PLAN_PENDING", "PLAN_APPROVED"))
        building = sum(1 for l in all_leads if l.status == "BUILDING")

        builds_q = await db.execute(
            select(ProjectBuild).where(ProjectBuild.status == "COMPLETED").order_by(desc(ProjectBuild.created_at)).limit(3)
        )
        recent_builds = builds_q.scalars().all()

    builds_text = "\n".join(
        f"  ✅ `{b.project_name}` (Lead #{b.lead_id})" for b in recent_builds
    ) or "  None today"

    text = (
        f"📅 *FALTU DAILY INTELLIGENCE DIGEST*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🗓 {_now().strftime('%A, %d %B %Y %H:%M')} IST\n\n"
        f"*📊 Lead Pipeline:*\n"
        f"  🔥 HOT Deals: `{hot_count}`\n"
        f"  ☀️ WARM Leads: `{warm_count}`\n"
        f"  🆕 New Today: `{len(today_leads)}`\n"
        f"  ⏳ Pending Approval: `{pending}`\n"
        f"  🔨 Building: `{building}`\n\n"
        f"*🏗 Recent Builds:*\n{builds_text}\n\n"
        f"*🤖 Engine Status:*\n"
        f"  Local AI: `{settings.OLLAMA_MODEL}` on RTX 3050\n"
        f"  Fallback: Groq Cloud Active\n\n"
        f"All systems nominal. Type any message to discuss work with FALTU."
    )
    keyboard = {
        "inline_keyboard": [
            [{"text": "📋 Pipeline", "callback_data": "pipeline"},
             {"text": "📦 Projects", "callback_data": "projects"}],
            [{"text": "📊 Leads", "callback_data": "leads"}],
        ]
    }
    await send_tg_message(chat_id, text, reply_markup=keyboard)


async def handle_design_command(user_prompt: str, chat_id: int):
    """Generate modern web design deliverable via WebDesignDot."""
    from app.services.web_design.engine import audit_web_design, generate_landing_page
    await send_typing_action(chat_id)

    prompt = user_prompt.strip() or "Modern AI Automation Agency Platform"
    business_name = prompt.split()[0].capitalize() if prompt else "Apex"

    page = generate_landing_page(
        business_name=f"{business_name} Systems",
        niche="Autonomous Software Engineering",
        value_proposition=f"State-of-the-art web and automation systems: {prompt}",
        theme="dark_glassmorphic",
    )
    audit = audit_web_design(page["html"])

    designs_dir = settings.PROJECTS_DIR / "designs"
    designs_dir.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", business_name.lower())[:20]
    out_file = designs_dir / f"design_{slug}_{int(datetime.now().timestamp())}.html"
    out_file.write_text(page["html"], encoding="utf-8")

    text = (
        f"🎨 *WEBDESIGNDOT — DESIGN SYNTHESIS COMPLETE*\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"🌐 *Theme:* Dark Glassmorphism\n"
        f"📊 *UX/UI Rubric Score:* {audit['score']}/100 (Grade: {audit['grade']})\n"
        f"✨ *Design Highlights:*\n"
        f"  • Translucent acrylic cards with backdrop blur\n"
        f"  • Responsive Bento Grid feature showcase\n"
        f"  • Google Fonts typography hierarchy\n"
        f"  • Smooth micro-interactions & zero-bloat vanilla JS/CSS\n\n"
        f"📁 *Saved Deliverable:* `{out_file.name}`\n"
        f"Path: `{out_file.as_posix()}`\n\n"
        f"Open the file directly in your browser to preview live!"
    )
    await send_tg_message(chat_id, text)


# ---------------------------------------------------------------------------
# Conversational Work Chat Engine (Autonomous ReAct Agent)
# ---------------------------------------------------------------------------

async def handle_work_chat(user_msg: str, chat_id: int):
    """Handle natural language conversation via the autonomous ReAct agent."""
    lower_msg = user_msg.lower().strip()

    # 1. Fast conversational pleasantry & greeting interceptor (<50ms response)
    casual_pattern = re.compile(
        r"^(hi|hello|hey|greetings|hola|nice|cool|awesome|great|good|ok|okay|thanks|thank you|thx|yo|sup|help|who are you|what can you do)[\s!.]*$",
        re.I,
    )
    if casual_pattern.match(lower_msg):
        help_text = (
            "👋 *Hermes Autonomous Swarm is online on RTX 3050!*\n\n"
            "I am your multi-agent autonomous engineering engine. Here are my specialized agents:\n\n"
            "• 🧬 *SelfImprovingDot*: Master Autonomous Self-Healing, Bug Fixing & Scalability Agent\n"
            "  _Try: 'Solve issues in repo', 'Heal auth bug', 'Refactor test utils', 'Improve scalability'_\n"
            "• 🛠 *GitDevDot*: Autonomous Git version control & PR workflows\n"
            "  _Try: 'Check git status', 'Create branch feat-x', 'Commit changes'_\n"
            "• 🔍 *InvestigatorDot*: Deep codebase symbol tracing & search\n"
            "  _Try: 'Search codebase for BlockRegistry', 'Trace route_and_execute'_\n"
            "• 🧪 *TestingDot*: Autonomous pytest test runner & QA suites\n"
            "  _Try: 'Run automated tests', 'Run pytest on test_developer_dots'_\n"
            "• 🎨 *WebDesignDot*: Autonomous UX/UI Architect & Modern Webpage Builder\n"
            "  _Try: '/design Luxury AI agency landing page' or 'Design glassmorphic portfolio'_\n"
            "• 📸 *InstagramDot*: Autonomous Instagram Growth, Hooks, Reels & DM Engine\n"
            "  _Try: 'Score reel hooks', 'Audit instagram bio', 'Write 10-slide carousel'_\n"
            "• 💼 *LeadDot / BuildDot / SalesDot / OpsDot*: CRM leads, project builds, billing, telemetry\n\n"
            "💬 *Send me any command or prompt to start building!*"
        )
        await send_tg_message(chat_id, help_text)
        return

    await send_typing_action(chat_id)

    # 2. Check for direct rebuild intent shortcut
    if "rebuild" in lower_msg:
        m = re.search(r"rebuild\s+(?:lead\s+|project\s+)?(\d+)", lower_msg)
        if m:
            lead_id = int(m.group(1))
            await execute_rebuild_lead(lead_id, chat_id)
            return

    # 3. Direct Scalability Report Shortcut
    scalability_query_pattern = re.compile(
        r"^(scalability|scale|hotspots?|scaling\s+status|scalability\s+report|system\s+scale)[\s?!.]*$",
        re.I,
    )
    if scalability_query_pattern.match(lower_msg):
        from app.services.self_improving_hub import get_scalability_report
        report = await get_scalability_report()
        await send_tg_message(chat_id, f"📈 *FALTU Scalability & Hotspot Intelligence*\n━━━━━━━━━━━━━━━━━━━\n```\n{report}\n```")
        return

    async def _on_status(status_msg: str):
        await send_typing_action(chat_id)
        logger.info("Bot ReAct Status [%s]: %s", chat_id, status_msg)

    session_id = f"tg_{chat_id}"

    # 4. Direct Autonomous Self-Healing on Reported Errors / Wrong Behavior
    report_issue_pattern = re.compile(
        r"\b(wrong|bug\w*|error\w*|exception\w*|fail\w*|broken|broke\b|crash\w*|traceback|not\s+working|problem\w*|heal|repair)\b",
        re.I,
    )
    if report_issue_pattern.search(lower_msg) and not lower_msg.startswith("/"):
        from app.services.self_improving_hub import handle_telegram_report
        await _on_status("🧬 SelfImprovingDot activated: diagnosing reported issue...")
        try:
            reply = await handle_telegram_report(
                message_text=user_msg,
                session_id=session_id,
                on_status=_on_status,
            )
            formatted_reply = f"🧬 *SelfImprovingDot (Self-Healing)*\n━━━━━━━━━━━━━━━━━━━\n{reply}"
            await send_tg_message(chat_id, formatted_reply)
            return
        except Exception as e:
            logger.warning("handle_telegram_report failed, falling back to route_and_execute: %s", e)

    dot_title = "Hermes Agent"
    try:
        dot_title, reply = await route_and_execute(
            base_session_id=session_id,
            user_message=user_msg,
            on_status=_on_status,
        )
    except Exception as e:
        logger.exception("Hermes Dot routing work chat failed: %s", e)
        reply = f"❌ Encountered an agent execution error: {str(e)[:200]}"

    formatted_reply = f"🤖 *{dot_title}*\n━━━━━━━━━━━━━━━━━━━\n{reply}"
    await send_tg_message(chat_id, formatted_reply)



# ---------------------------------------------------------------------------
# Message Dispatcher & Update Processor
# ---------------------------------------------------------------------------

def is_authorized(user_id: int | str) -> bool:
    """Verify update is from configured authorized user (fails closed if unset)."""
    auth_id = str(settings.TELEGRAM_CHAT_ID or "").strip()
    if not auth_id:
        return False
    return str(user_id or "").strip() == auth_id


async def handle_memory_command(arg_text: str, chat_id: int):
    """View or delete local memory entries via /memory [delete <id>]."""
    from pathlib import Path
    import sys

    repo_root = Path(__file__).resolve().parents[3]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))
    from computer_use.memory import LocalMemoryStore

    store = LocalMemoryStore(repo_root / "logs" / "dev" / "cu_memory.sqlite")
    parts = (arg_text or "").split()
    if len(parts) == 2 and parts[0].lower() == "delete":
        ok = store.delete_entry(parts[1])
        await send_tg_message(chat_id, f"Deleted: `{ok}`" if ok else "Entry not found.")
        return
    entries = store.list_entries()[:15]
    if not entries:
        await send_tg_message(chat_id, "Local memory is empty.")
        return
    lines = ["*Local Memory (latest 15):*"]
    for e in entries:
        lines.append(f"- `{e.id[:8]}` [{e.kind}] *{e.key}*: {e.value[:120]}")
    await send_tg_message(chat_id, "\n".join(lines))


_PENDING_TG_APPROVALS: dict[str, dict[str, Any]] = {}
TG_APPROVAL_TIMEOUT_S = 120.0


def resolve_tg_approval(approval_id: str, *, approved: bool) -> bool:
    """Single-use resolver for a pending Telegram /do approval card."""
    entry = _PENDING_TG_APPROVALS.pop(str(approval_id or ""), None)
    if entry is None:
        return False
    entry["approved"] = bool(approved)
    ev = entry.get("event")
    if ev is not None:
        ev.set()
    return True


def _make_tg_approval_callback(*, chat_id: int, loop, stop, secret: bytes):
    """Build a worker-thread approval callback sending a plain-text inline Approve/Deny card."""
    import hashlib
    import threading
    import time
    import uuid
    from computer_use.auth import issue_approval_token

    def _cb(act, preview_text: str) -> str | None:
        if stop.is_stopped():
            return None
        approval_id = uuid.uuid4().hex[:16]
        preview_raw = str(preview_text or "")
        sha16 = hashlib.sha256(preview_raw.encode("utf-8")).hexdigest()[:16]
        text = (
            f"APPROVAL REQUIRED\n"
            f"Tool: {getattr(act, 'action_type', '')}\n"
            f"Target: {getattr(act, 'target_app', '')}\n"
            f"SHA-256: {sha16}\n"
            f"---\n{preview_raw[:3200]}"
        )
        markup = {
            "inline_keyboard": [[
                {"text": "Approve", "callback_data": f"cu_approve:{approval_id}"},
                {"text": "Deny", "callback_data": f"cu_deny:{approval_id}"},
            ]]
        }
        entry = {"event": threading.Event(), "approved": False}
        _PENDING_TG_APPROVALS[approval_id] = entry
        try:
            fut = asyncio.run_coroutine_threadsafe(
                send_tg_message(chat_id, text, parse_mode=None, reply_markup=markup),
                loop,
            )
            if not fut.result(timeout=15.0):
                _PENDING_TG_APPROVALS.pop(approval_id, None)
                return None
            deadline = time.monotonic() + float(TG_APPROVAL_TIMEOUT_S)
            while time.monotonic() < deadline:
                if stop.is_stopped():
                    _PENDING_TG_APPROVALS.pop(approval_id, None)
                    return None
                if entry["event"].wait(timeout=0.05):
                    break
            else:
                _PENDING_TG_APPROVALS.pop(approval_id, None)
                return None
            if not entry.get("approved") or stop.is_stopped():
                return None
            return issue_approval_token(act, secret=secret, ttl_seconds=120)
        except Exception:
            _PENDING_TG_APPROVALS.pop(approval_id, None)
            return None

    return _cb


async def handle_do_command(task_text: str, chat_id: int):
    """Route /do <task> through the canonical F.A.L.T.U pipeline.

    Default is read-only (approval_callback=None). Set TELEGRAM_DO_INLINE_APPROVAL=1
    to enable single-use plain-text inline Approve/Deny buttons.
    """
    if not task_text:
        await send_tg_message(chat_id, "Usage: `/do <task>` (read-only by default)")
        return
    try:
        import os
        from pathlib import Path
        import sys

        repo_root = Path(__file__).resolve().parents[3]
        if str(repo_root) not in sys.path:
            sys.path.insert(0, str(repo_root))
        from computer_use.auth import get_or_create_secret
        from computer_use.memory import LocalMemoryStore
        from computer_use.pipeline import PipelineRequest, run_pipeline
        from computer_use.stop_signal import StopSignal

        req = PipelineRequest(
            source="telegram",
            text=task_text,
            user_id=str(chat_id),
            allowed_roots=[repo_root],
            db_path=repo_root / "logs" / "dev" / "cu_telegram_state.sqlite",
        )
        stop = StopSignal(flag_file=repo_root / "logs" / "dev" / "STOP.flag")
        mem_store = LocalMemoryStore(repo_root / "logs" / "dev" / "cu_memory.sqlite")
        inline_on = os.getenv("TELEGRAM_DO_INLINE_APPROVAL", "").strip().lower() in ("1", "true", "yes")
        if inline_on:
            loop = asyncio.get_running_loop()
            secret = get_or_create_secret()
            cb = _make_tg_approval_callback(chat_id=chat_id, loop=loop, stop=stop, secret=secret)
            res = await asyncio.to_thread(
                run_pipeline, req, stop_signal=stop, approval_callback=cb, hmac_secret=secret, memory_store=mem_store
            )
        else:
            res = run_pipeline(req, stop_signal=stop, approval_callback=None, memory_store=mem_store)
        parts = [f"*{res.status}*: {res.summary}"]
        if res.did:
            parts.append("Did: " + ", ".join(res.did))
        if res.cant_do:
            parts.append("Can't do / blocked: " + "; ".join(res.cant_do[:5]))
        await send_tg_message(chat_id, "\n".join(parts))
    except Exception as exc:
        logger.exception("Telegram /do pipeline error")
        await send_tg_message(chat_id, f"⚠️ Pipeline error: {str(exc)[:200]}")


async def process_update(update: dict[str, Any]):
    """Process an incoming Telegram update (message or callback_query)."""
    # 1. Handle Inline Keyboard Button clicks
    if "callback_query" in update:
        cb = update["callback_query"]
        cb_id = cb.get("id")
        data = cb.get("data", "")
        sender_id = cb.get("from", {}).get("id")
        chat_id = cb.get("message", {}).get("chat", {}).get("id", sender_id)

        if not (is_authorized(sender_id) and is_authorized(chat_id)):
            await answer_callback_query(cb_id, "Access Denied: Private Hermes Instance")
            return

        await answer_callback_query(cb_id, "Processing...")

        if data.startswith("cu_approve:"):
            resolve_tg_approval(data.split(":", 1)[1], approved=True)
            return
        if data.startswith("cu_deny:"):
            resolve_tg_approval(data.split(":", 1)[1], approved=False)
            return

        if data.startswith("approve:"):
            lead_id = int(data.split(":")[1])
            await execute_approve_lead(lead_id, chat_id)
        elif data.startswith("build:"):
            lead_id = int(data.split(":")[1])
            await execute_build_lead(lead_id, chat_id)
        elif data.startswith("reject:"):
            lead_id = int(data.split(":")[1])
            await execute_reject_lead(lead_id, chat_id)
        elif data.startswith("cancel:"):
            bid = int(data.split(":")[1])
            await execute_cancel_build(bid, chat_id)
        elif data == "pipeline":
            await handle_pipeline(chat_id)
        elif data == "projects":
            await handle_projects(chat_id)
        elif data == "leads":
            await handle_leads(chat_id)
        elif data == "status":
            await handle_status(chat_id)
        return

    # 2. Handle Text Messages
    if "message" in update:
        msg = update["message"]
        sender_id = msg.get("from", {}).get("id")
        chat_id = msg.get("chat", {}).get("id", sender_id)
        text = msg.get("text", "").strip()

        if not text:
            return

        if not (is_authorized(sender_id) and is_authorized(chat_id)):
            logger.warning("Unauthorized access attempt from Telegram ID: %s (chat %s)", sender_id, chat_id)
            await send_tg_message(chat_id, "🔒 *Access Denied.*\nThis Hermes Bot instance is private to Ashfaq.")
            return

        # Slash Command Routing
        lower_text = text.lower()
        if lower_text in ["/start", "/help"]:
            await handle_start_or_help(chat_id)
        elif lower_text == "/pipeline":
            await handle_pipeline(chat_id)
        elif lower_text == "/leads":
            await handle_leads(chat_id)
        elif lower_text == "/projects":
            await handle_projects(chat_id)
        elif lower_text == "/status":
            await handle_status(chat_id)
        elif lower_text.startswith("/approve"):
            parts = text.split()
            if len(parts) > 1 and parts[1].isdigit():
                await execute_approve_lead(int(parts[1]), chat_id)
            else:
                await send_tg_message(chat_id, "Usage: `/approve <lead_id>` (e.g., `/approve 1`)")
        elif lower_text.startswith("/reject"):
            parts = text.split()
            if len(parts) > 1 and parts[1].isdigit():
                await execute_reject_lead(int(parts[1]), chat_id)
            else:
                await send_tg_message(chat_id, "Usage: `/reject <lead_id>` (e.g., `/reject 1`)")
        elif lower_text.startswith("/build"):
            parts = text.split()
            if len(parts) > 1 and parts[1].isdigit():
                await execute_build_lead(int(parts[1]), chat_id)
            else:
                await send_tg_message(chat_id, "Usage: `/build <lead_id>` (e.g., `/build 1`)")
        elif lower_text.startswith("/rebuild"):
            parts = text.split()
            if len(parts) > 1 and parts[1].isdigit():
                await execute_rebuild_lead(int(parts[1]), chat_id)
            else:
                await send_tg_message(chat_id, "Usage: `/rebuild <lead_id>` (e.g., `/rebuild 2`)")
        elif lower_text.startswith("/cancel"):
            parts = text.split()
            target_id = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None
            await execute_cancel_build(target_id, chat_id)
        elif lower_text.startswith("/audit"):
            parts = text.split()
            if len(parts) > 1 and parts[1].isdigit():
                await handle_audit(int(parts[1]), chat_id)
            else:
                await send_tg_message(chat_id, "Usage: `/audit <lead_id>` — shows AI scoring breakdown")
        elif lower_text == "/daily":
            await handle_daily_digest(chat_id)
        elif lower_text in ["/scale", "/hotspots"]:
            from app.services.self_improving_hub import get_scalability_report
            report = await get_scalability_report()
            await send_tg_message(chat_id, f"📈 *FALTU Scalability & Hotspot Intelligence*\n━━━━━━━━━━━━━━━━━━━\n```\n{report}\n```")
        elif lower_text.startswith("/design"):
            prompt = text[7:].strip()
            await handle_design_command(prompt, chat_id)
        elif lower_text == "/do" or lower_text.startswith("/do "):
            await handle_do_command(text[3:].strip(), chat_id)
        elif lower_text == "/memory" or lower_text.startswith("/memory "):
            await handle_memory_command(text[7:].strip(), chat_id)
        else:
            # Conversational Chat about work with Hermes
            await handle_work_chat(text, chat_id)


# ---------------------------------------------------------------------------
# Long Polling Loop
# ---------------------------------------------------------------------------

async def _poll_loop():
    """Continuous long-polling loop for Telegram Bot updates."""
    offset = 0
    token = settings.TELEGRAM_BOT_TOKEN
    if not token:
        logger.warning("Telegram polling disabled: No TELEGRAM_BOT_TOKEN provided.")
        return

    logger.info("Hermes Telegram Bot Polling started for token: %s...", token[:12])
    
    # Send a startup notification to Ashfaq
    try:
        if settings.TELEGRAM_CHAT_ID:
            await send_tg_message(
                settings.TELEGRAM_CHAT_ID,
                "⚡ *HERMES BOT ONLINE & CONNECTED*\n"
                f"Local Engine: `{settings.OLLAMA_MODEL}` on RTX 3050.\n"
                "I am listening for your commands and work inquiries!\n"
                "Type `/pipeline`, `/status`, or send any message to chat."
            )
    except Exception as e:
        logger.warning("Could not send startup greeting: %s", e)

    while not _stop_event.is_set():
        url = f"https://api.telegram.org/bot{token}/getUpdates"
        params = {"offset": offset, "timeout": 20}
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.get(url, params=params)
                if resp.status_code == 200:
                    data = resp.json()
                    for update in data.get("result", []):
                        update_id = update["update_id"]
                        offset = max(offset, update_id + 1)
                        try:
                            await process_update(update)
                        except Exception as ex:
                            logger.error("Error processing Telegram update: %s", ex, exc_info=True)
                elif resp.status_code == 409:
                    logger.warning("Telegram conflict (another instance polling). Waiting 10s...")
                    await asyncio.sleep(10)
                else:
                    await asyncio.sleep(2)
        except (httpx.RequestError, httpx.TimeoutException):
            await asyncio.sleep(2)
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error("Telegram polling error: %s", e)
            await asyncio.sleep(3)


def start_telegram_bot():
    """Launch the Telegram bot poller task."""
    global _polling_task
    _stop_event.clear()
    if _polling_task is None or _polling_task.done():
        _polling_task = asyncio.create_task(_poll_loop())
        logger.info("Hermes Telegram Bot background task launched.")


async def stop_telegram_bot():
    """Stop the Telegram bot poller gracefully."""
    global _polling_task
    _stop_event.set()
    if _polling_task:
        _polling_task.cancel()
        try:
            await _polling_task
        except asyncio.CancelledError:
            pass
        _polling_task = None
        logger.info("Hermes Telegram Bot stopped.")
