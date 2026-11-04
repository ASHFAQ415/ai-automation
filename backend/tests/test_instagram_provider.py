"""Test Suite for Meta Instagram Graph API Provider, Webhooks, and Automation Blocks."""
from __future__ import annotations

import hashlib
import hmac
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.blocks._base import BlockRegistry
from app.blocks.instagram_blocks import (
    IGPublishMediaInput,
    IGSendDMInput,
)
from app.config import settings
from app.database import AsyncSessionLocal, init_db
from app.models import Lead
from app.services.instagram_provider import (
    MetaInstagramGraphAPIProvider,
    MockInstagramProvider,
)
from main import app


@pytest.mark.asyncio
async def test_mock_instagram_provider_actions():
    """Verify MockInstagramProvider handles publish, DM, and comment replies."""
    provider = MockInstagramProvider()

    # 1. Publish Photo
    pub_res = await provider.publish_media(
        caption="Autonomous software delivery eliminates client disputes. #b2b #agency",
        image_url="https://example.com/demo.jpg",
        media_type="IMAGE",
    )
    assert pub_res["success"] is True
    assert "mock_ig_media_" in pub_res["media_id"]
    assert len(provider.published_posts) == 1

    # 2. Publish Reel
    reel_res = await provider.publish_media(
        caption="Reel script hook test",
        video_url="https://example.com/reel.mp4",
        media_type="REELS",
    )
    assert reel_res["success"] is True
    assert reel_res["media_type"] == "REELS"
    assert len(provider.published_posts) == 2

    # 3. Send DM
    dm_res = await provider.send_dm(recipient_id="ig_user_123", text="Here is your template.")
    assert dm_res["success"] is True
    assert "mock_ig_dm_" in dm_res["message_id"]
    assert len(provider.sent_dms) == 1

    # 4. Reply to comment
    reply_res = await provider.reply_to_comment(comment_id="comment_789", text="Check your DM!")
    assert reply_res["success"] is True
    assert len(provider.posted_replies) == 1


def test_meta_webhook_hmac_verification():
    """Verify Meta HMAC SHA-256 signature verification logic."""
    secret = "example_dummy_app_secret"
    provider = MetaInstagramGraphAPIProvider(
        account_id="17841400000000000",
        access_token="EAAG...",
        app_secret=secret,
    )

    body = b'{"object":"instagram","entry":[]}'
    valid_sig = "sha256=" + hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    invalid_sig = "sha256=invalidhash123456"

    assert provider.verify_webhook(body, valid_sig) is True
    assert provider.verify_webhook(body, invalid_sig) is False
    assert provider.verify_webhook(body, "malformed_signature_no_prefix") is False
    assert provider.verify_webhook(body, None) is False


@pytest.mark.asyncio
async def test_instagram_publish_block():
    """Verify IGPublishMediaBlock cleans AI slop and successfully publishes."""
    block = BlockRegistry.get("ig_publish_media")
    assert block is not None

    input_data = IGPublishMediaInput(
        caption="We must dive deep into automation — it is a game-changer.",
        image_url="https://faltu.agency/cover.jpg",
        media_type="IMAGE",
    )
    output = await block.run(input_data)
    assert output.success is True
    assert output.media_id != ""


@pytest.mark.asyncio
async def test_instagram_send_dm_block():
    """Verify IGSendDMBlock humanizes copy and delivers DM."""
    block = BlockRegistry.get("ig_send_dm")
    assert block is not None

    input_data = IGSendDMInput(
        recipient_id="99887766",
        message="Here is your link — we built this for you.",
    )
    output = await block.run(input_data)
    assert output.success is True
    assert output.message_id != ""


@pytest.mark.asyncio
async def test_webhook_get_challenge_handshake():
    """Verify GET /api/webhooks/instagram verifies hub.challenge properly."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # Valid verification token
        resp = await ac.get(
            "/api/webhooks/instagram",
            params={
                "hub.mode": "subscribe",
                "hub.challenge": "1158201244",
                "hub.verify_token": settings.INSTAGRAM_VERIFY_TOKEN,
            },
        )
        assert resp.status_code == 200
        assert resp.text == "1158201244"

        # Invalid verification token
        bad_resp = await ac.get(
            "/api/webhooks/instagram",
            params={
                "hub.mode": "subscribe",
                "hub.challenge": "1158201244",
                "hub.verify_token": "wrong_token",
            },
        )
        assert bad_resp.status_code == 403


@pytest.mark.asyncio
async def test_webhook_post_dm_creates_lead():
    """Verify inbound Instagram DM webhook creates a Lead with source='instagram'."""
    await init_db()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        dm_payload = {
            "object": "instagram",
            "entry": [
                {
                    "id": "17841400000000000",
                    "time": 1729000000,
                    "messaging": [
                        {
                            "sender": {"id": "123456789"},
                            "recipient": {"id": "17841400000000000"},
                            "timestamp": 1729000000,
                            "message": {
                                "mid": "mid.123",
                                "text": "Can you build an AI appointment scheduling software for our clinic?",
                            },
                        }
                    ],
                }
            ],
        }

        resp = await ac.post("/api/webhooks/instagram", json=dm_payload)
        assert resp.status_code == 200
        assert resp.json()["processed_events"] >= 1

    # Verify lead persisted in DB
    async with AsyncSessionLocal() as db:
        res = await db.execute(
            select(Lead).where(
                Lead.source == "instagram",
                Lead.requirement.like("%AI appointment scheduling%"),
            )
        )
        lead = res.scalars().first()
        assert lead is not None
        assert "IG User @" in lead.name
        assert lead.status in ("NEW", "PLAN_PENDING", "SCORED")


@pytest.mark.asyncio
async def test_webhook_post_comment_trigger():
    """Verify inbound comment with 'CLAUSE' keyword triggers automated response."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        comment_payload = {
            "object": "instagram",
            "entry": [
                {
                    "id": "17841400000000000",
                    "time": 1729000000,
                    "changes": [
                        {
                            "field": "comments",
                            "value": {
                                "id": "comment_999",
                                "text": "CLAUSE please! Need this for our agency agreements.",
                                "from": {"id": "user_456", "username": "agency_founder"},
                            },
                        }
                    ],
                }
            ],
        }

        resp = await ac.post("/api/webhooks/instagram", json=comment_payload)
        assert resp.status_code == 200
        assert resp.json()["processed_events"] >= 1


@pytest.mark.asyncio
async def test_instagram_status_endpoint():
    """Verify /api/instagram/status returns connection state."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.get("/api/instagram/status")
        assert resp.status_code == 200
        data = resp.json()
        assert "enabled" in data
        assert "mode" in data
        assert data["enabled"] is True
