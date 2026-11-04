"""Instagram Webhook & Account Automation Router.

Handles:
1. Meta Webhook Verification (GET /api/webhooks/instagram):
   - Verifies hub.mode == "subscribe" and hub.verify_token == settings.INSTAGRAM_VERIFY_TOKEN
   - Returns hub.challenge
2. Inbound Webhook Events (POST /api/webhooks/instagram):
   - Validates X-Hub-Signature-256 HMAC
   - Ingests Inbound DMs -> Auto-creates Lead (source='instagram') & triggers Hermes DAG pipeline
   - Automated Keyword-to-DM triggers (e.g., 'CLAUSE' -> sends legal delivery contract template)
   - Comment-to-DM automated replies
3. Direct Operational APIs:
   - POST /api/instagram/publish (Publish image or Reel)
   - POST /api/instagram/dm (Send outbound direct message)
   - GET /api/instagram/status (Connection health & credentials check)
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from app.config import settings
from app.database import AsyncSessionLocal
from app.services.instagram_provider import get_instagram_provider
from app.services.notifier import send_telegram

logger = logging.getLogger("instagram_router")
router = APIRouter(tags=["Instagram"])


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ------------------------------------------------------------------------------
# Pydantic Schemas
# ------------------------------------------------------------------------------

class PublishMediaRequest(BaseModel):
    caption: str = Field(..., description="Post caption (automatically linted & humanized)")
    media_type: str = Field(default="IMAGE", description="'IMAGE' or 'REELS'")
    image_url: Optional[str] = Field(default=None, description="Publicly accessible image URL")
    video_url: Optional[str] = Field(default=None, description="Publicly accessible video URL for Reel")
    share_to_feed: bool = Field(default=True, description="Share Reel to main feed profile grid")


class SendDMRequest(BaseModel):
    recipient_id: str = Field(..., description="Instagram-scoped User ID (IGSID)")
    message: str = Field(..., description="Message text to deliver")


# ------------------------------------------------------------------------------
# 1. Meta Webhook Verification (GET)
# ------------------------------------------------------------------------------

@router.get("/api/webhooks/instagram")
async def verify_instagram_webhook(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
    hub_verify_token: str = Query(None, alias="hub.verify_token"),
):
    """Meta Webhook challenge handshake."""
    expected_token = getattr(settings, "INSTAGRAM_VERIFY_TOKEN", "faltu_ig_verify_token")

    if hub_mode == "subscribe" and hub_verify_token == expected_token:
        logger.info("Instagram Webhook verified successfully (hub.challenge responded).")
        return PlainTextResponse(content=hub_challenge or "")

    logger.warning("Instagram Webhook challenge failed. Mode: %s, Token: %s", hub_mode, hub_verify_token)
    raise HTTPException(status_code=403, detail="Verification token mismatch")


# ------------------------------------------------------------------------------
# 2. Inbound Webhook Handler (POST)
# ------------------------------------------------------------------------------

@router.post("/api/webhooks/instagram")
async def handle_instagram_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_hub_signature_256: Optional[str] = Header(None, alias="X-Hub-Signature-256"),
):
    """Receive live Instagram events (DMs, comment triggers, story replies)."""
    if not getattr(settings, "INSTAGRAM_ENABLED", True):
        raise HTTPException(status_code=503, detail="Instagram integration disabled")

    raw_body = await request.body()
    provider = get_instagram_provider()

    # Validate HMAC signature if configured
    if not provider.verify_webhook(raw_body, x_hub_signature_256):
        logger.warning("[Instagram] Rejected webhook: invalid X-Hub-Signature-256")
        raise HTTPException(status_code=401, detail="Unauthorized Meta signature")

    try:
        body: dict[str, Any] = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON body")

    obj_type = body.get("object", "")
    if obj_type != "instagram":
        return {"status": "ignored", "reason": f"unsupported object type '{obj_type}'"}

    entries = body.get("entry", [])
    processed_events = 0

    for entry in entries:
        # 1. Process Direct Messages (messaging events)
        messaging_events = entry.get("messaging", [])
        for event in messaging_events:
            sender_id = event.get("sender", {}).get("id")
            message_obj = event.get("message", {})
            message_text = (message_obj.get("text") or "").strip()

            if not sender_id or not message_text:
                continue

            # Skip echo messages (messages sent by the bot itself)
            if message_obj.get("is_echo", False):
                continue

            processed_events += 1
            logger.info("[Instagram] Inbound DM from %s: %s", sender_id, message_text[:80])

            # Keyword auto-trigger (e.g. "CLAUSE", "AUDIT", "LEAD")
            upper_msg = message_text.upper()
            if "CLAUSE" in upper_msg:
                background_tasks.add_task(
                    provider.send_dm,
                    sender_id,
                    "Here is the autonomous client delivery clause template: "
                    "Section 4: Payment is triggered upon software delivery, not client approval. "
                    "Full guide: https://faltu.agency/templates/delivery-clause"
                )

            # Ingest as a Lead into Hermes DAG Pipeline via Deep Ingress Dispatcher
            from app.services.ingress_dispatcher import ingress_dispatcher
            async with AsyncSessionLocal() as db:
                lead = await ingress_dispatcher.ingest_lead(
                    db=db,
                    payload={
                        "name": f"IG User @{sender_id[-6:]}",
                        "source": "instagram",
                        "requirement": message_text[:2000],
                    },
                    background_tasks=background_tasks,
                )
                lead_id = lead.id

            # Dispatch notification
            tg_msg = (
                f"📸 *INSTAGRAM INQUIRY RECEIVED*\n"
                f"━━━━━━━━━━━━━━━━━━━\n"
                f"👤 *Sender ID:* `{sender_id}`\n"
                f"💬 *Message:* {message_text[:300]}\n\n"
                f"🔄 Queued in Hermes Autonomous Pipeline (Lead #{lead_id})"
            )
            background_tasks.add_task(send_telegram, tg_msg)

        # 2. Process Feed Comments (changes events)
        changes = entry.get("changes", [])
        for ch in changes:
            field = ch.get("field")
            if field == "comments":
                val = ch.get("value", {})
                comment_id = val.get("id")
                comment_text = (val.get("text") or "").strip()
                from_user = val.get("from", {})
                commenter_id = from_user.get("id")
                username = from_user.get("username", "user")

                if comment_id and comment_text:
                    processed_events += 1
                    logger.info("[Instagram] Inbound comment by @%s (%s): %s", username, comment_id, comment_text)

                    # Trigger Comment Auto-Reply
                    if "CLAUSE" in comment_text.upper():
                        background_tasks.add_task(
                            provider.reply_to_comment,
                            comment_id,
                            f"@{username} Check your DMs! Just dispatched the complete autonomous template 🚀",
                        )
                        if commenter_id:
                            background_tasks.add_task(
                                provider.send_dm,
                                commenter_id,
                                "Hey! Thanks for commenting CLAUSE. Here is the contract template: "
                                "https://faltu.agency/templates/delivery-clause"
                            )

    return {"status": "success", "processed_events": processed_events}


# ------------------------------------------------------------------------------
# 3. Direct Operational APIs
# ------------------------------------------------------------------------------

@router.get("/api/instagram/status")
async def get_instagram_status():
    """Check Instagram connection and configuration state."""
    account_id = getattr(settings, "INSTAGRAM_ACCOUNT_ID", "")
    token = getattr(settings, "INSTAGRAM_ACCESS_TOKEN", "")
    is_live = bool(account_id and token and not settings.TEST_MODE)

    return {
        "enabled": getattr(settings, "INSTAGRAM_ENABLED", True),
        "mode": "LIVE_GRAPH_API" if is_live else "MOCK_SANDBOX",
        "account_id_configured": bool(account_id),
        "access_token_configured": bool(token),
        "app_secret_configured": bool(getattr(settings, "INSTAGRAM_APP_SECRET", "")),
        "account_id_masked": f"{account_id[:4]}...{account_id[-4:]}" if len(account_id) > 8 else (account_id or None),
    }


@router.post("/api/instagram/publish")
async def publish_instagram_media(req: PublishMediaRequest):
    """Publish a post or Reel directly to Instagram."""
    provider = get_instagram_provider()
    res = await provider.publish_media(
        caption=req.caption,
        image_url=req.image_url,
        video_url=req.video_url,
        media_type=req.media_type,
        share_to_feed=req.share_to_feed,
    )
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res)
    return res


@router.post("/api/instagram/dm")
async def send_instagram_dm(req: SendDMRequest):
    """Send an outbound direct message to an Instagram user."""
    provider = get_instagram_provider()
    res = await provider.send_dm(recipient_id=req.recipient_id, text=req.message)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res)
    return res
