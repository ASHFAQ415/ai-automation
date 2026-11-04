"""Instagram Provider Abstraction & Meta Graph API Adapter.

Implements Instagram account automation for Hermes / FALTU:
- Publishing Photos and Reels directly to Instagram Business/Creator accounts
- Sending Direct Messages (DMs) to Instagram user IDs
- Replying to Instagram comments (comment-to-DM triggers)
- Validating Meta Webhook HMAC-SHA256 signatures
- MockInstagramProvider for CI and local sandbox testing
"""
from __future__ import annotations

import hashlib
import hmac
import logging
from abc import ABC, abstractmethod
from typing import Any
import httpx

from app.config import settings

logger = logging.getLogger("instagram_provider")


class BaseInstagramProvider(ABC):
    """Abstract interface for Instagram Graph API interactions."""

    @abstractmethod
    async def publish_media(
        self,
        caption: str,
        image_url: str | None = None,
        video_url: str | None = None,
        media_type: str = "IMAGE",
        share_to_feed: bool = True,
    ) -> dict[str, Any]:
        """Publish a photo or Reel to Instagram."""
        pass

    @abstractmethod
    async def send_dm(self, recipient_id: str, text: str) -> dict[str, Any]:
        """Send a direct message to an Instagram scoped user ID."""
        pass

    @abstractmethod
    async def reply_to_comment(self, comment_id: str, text: str) -> dict[str, Any]:
        """Reply to a user comment on a post or reel."""
        pass

    @abstractmethod
    def verify_webhook(self, raw_body: bytes, signature_header: str | None) -> bool:
        """Verify Meta Webhook X-Hub-Signature-256 header."""
        pass


class MetaInstagramGraphAPIProvider(BaseInstagramProvider):
    """Official Meta Instagram Graph API (v19.0+)."""

    def __init__(
        self,
        account_id: str,
        access_token: str,
        app_secret: str | None = None,
        api_version: str = "v19.0",
    ):
        self.account_id = account_id.strip()
        self.access_token = access_token.strip()
        self.app_secret = app_secret.strip() if app_secret else None
        self.api_version = api_version
        self.base_url = f"https://graph.facebook.com/{self.api_version}"

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
        }

    async def publish_media(
        self,
        caption: str,
        image_url: str | None = None,
        video_url: str | None = None,
        media_type: str = "IMAGE",
        share_to_feed: bool = True,
    ) -> dict[str, Any]:
        """Publish an image or Reel to Instagram via two-step Container flow.

        Step 1: POST /{ig-user-id}/media -> returns container ID
        Step 2: POST /{ig-user-id}/media_publish -> publishes live
        """
        container_url = f"{self.base_url}/{self.account_id}/media"
        publish_url = f"{self.base_url}/{self.account_id}/media_publish"

        normalized_type = media_type.upper()
        payload: dict[str, Any] = {"caption": caption}

        if normalized_type in ("REELS", "VIDEO"):
            if not video_url:
                return {"success": False, "error": "video_url is required for Reel publishing"}
            payload.update({
                "media_type": "REELS",
                "video_url": video_url,
                "share_to_feed": share_to_feed,
            })
        else:
            if not image_url:
                return {"success": False, "error": "image_url is required for image publishing"}
            payload.update({"image_url": image_url})

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                # Step 1: Create media container
                c_resp = await client.post(container_url, headers=self._headers(), json=payload)
                if c_resp.status_code not in (200, 201):
                    logger.error("Meta Graph API container creation failed (%d): %s", c_resp.status_code, c_resp.text)
                    return {"success": False, "error": c_resp.text, "status_code": c_resp.status_code}

                container_data = c_resp.json()
                creation_id = container_data.get("id")
                if not creation_id:
                    return {"success": False, "error": "Missing creation_id from Meta response", "data": container_data}

                logger.info("Instagram container created: %s. Publishing...", creation_id)

                # Step 2: Publish media container
                p_resp = await client.post(publish_url, headers=self._headers(), json={"creation_id": creation_id})
                if p_resp.status_code not in (200, 201):
                    logger.error("Meta Graph API media publish failed (%d): %s", p_resp.status_code, p_resp.text)
                    return {"success": False, "error": p_resp.text, "status_code": p_resp.status_code}

                publish_data = p_resp.json()
                media_id = publish_data.get("id", creation_id)
                logger.info("Successfully published Instagram post %s (media_id: %s)", normalized_type, media_id)
                return {
                    "success": True,
                    "provider": "META_GRAPH_API",
                    "media_id": media_id,
                    "media_type": normalized_type,
                }
        except Exception as e:
            logger.error("Instagram publish exception: %s", e)
            return {"success": False, "error": str(e)}

    async def send_dm(self, recipient_id: str, text: str) -> dict[str, Any]:
        """Send a Direct Message via Instagram Graph API."""
        url = f"{self.base_url}/{self.account_id}/messages"
        payload = {
            "recipient": {"id": recipient_id},
            "message": {"text": text},
        }

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(url, headers=self._headers(), json=payload)
                if resp.status_code in (200, 201):
                    data = resp.json()
                    message_id = data.get("message_id", "ig_msg_id")
                    logger.info("Instagram DM dispatched to %s (message_id: %s)", recipient_id, message_id)
                    return {"success": True, "provider": "META_GRAPH_API", "message_id": message_id}
                else:
                    logger.error("Instagram DM dispatch failed (%d): %s", resp.status_code, resp.text)
                    return {"success": False, "error": resp.text, "status_code": resp.status_code}
        except Exception as e:
            logger.error("Instagram DM exception: %s", e)
            return {"success": False, "error": str(e)}

    async def reply_to_comment(self, comment_id: str, text: str) -> dict[str, Any]:
        """Reply to an Instagram comment."""
        url = f"{self.base_url}/{comment_id}/replies"
        payload = {"message": text}

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(url, headers=self._headers(), json=payload)
                if resp.status_code in (200, 201):
                    data = resp.json()
                    reply_id = data.get("id", "comment_reply_id")
                    logger.info("Instagram comment reply posted to %s (id: %s)", comment_id, reply_id)
                    return {"success": True, "provider": "META_GRAPH_API", "reply_id": reply_id}
                else:
                    logger.error("Instagram comment reply failed (%d): %s", resp.status_code, resp.text)
                    return {"success": False, "error": resp.text, "status_code": resp.status_code}
        except Exception as e:
            logger.error("Instagram comment reply exception: %s", e)
            return {"success": False, "error": str(e)}

    def verify_webhook(self, raw_body: bytes, signature_header: str | None) -> bool:
        """Validate Meta X-Hub-Signature-256."""
        if not self.app_secret:
            # If no app secret is set, log warning and allow for development if explicitly test mode
            if settings.TEST_MODE:
                return True
            logger.warning("INSTAGRAM_APP_SECRET not configured; webhook verification rejected.")
            return False

        if not signature_header:
            return False

        try:
            expected_prefix = "sha256="
            if not signature_header.startswith(expected_prefix):
                return False
            sig = signature_header[len(expected_prefix):]

            expected_sig = hmac.new(
                self.app_secret.encode("utf-8"),
                msg=raw_body,
                digestmod=hashlib.sha256,
            ).hexdigest()

            return hmac.compare_digest(sig, expected_sig)
        except Exception as e:
            logger.warning("Error verifying Instagram webhook signature: %s", e)
            return False


class MockInstagramProvider(BaseInstagramProvider):
    """Deterministic Mock Provider for CI, testing, and sandbox operation."""

    def __init__(self):
        self.published_posts: list[dict[str, Any]] = []
        self.sent_dms: list[dict[str, Any]] = []
        self.posted_replies: list[dict[str, Any]] = []

    async def publish_media(
        self,
        caption: str,
        image_url: str | None = None,
        video_url: str | None = None,
        media_type: str = "IMAGE",
        share_to_feed: bool = True,
    ) -> dict[str, Any]:
        entry = {
            "success": True,
            "provider": "MOCK_INSTAGRAM",
            "media_id": f"mock_ig_media_{len(self.published_posts) + 1}",
            "caption": caption,
            "media_type": media_type.upper(),
            "image_url": image_url,
            "video_url": video_url,
            "share_to_feed": share_to_feed,
        }
        self.published_posts.append(entry)
        logger.info("[MOCK-IG] Published %s with caption: %r", media_type, caption[:60])
        return entry

    async def send_dm(self, recipient_id: str, text: str) -> dict[str, Any]:
        entry = {
            "success": True,
            "provider": "MOCK_INSTAGRAM",
            "message_id": f"mock_ig_dm_{len(self.sent_dms) + 1}",
            "recipient_id": recipient_id,
            "text": text,
        }
        self.sent_dms.append(entry)
        logger.info("[MOCK-IG] Sent DM to %s: %r", recipient_id, text[:60])
        return entry

    async def reply_to_comment(self, comment_id: str, text: str) -> dict[str, Any]:
        entry = {
            "success": True,
            "provider": "MOCK_INSTAGRAM",
            "reply_id": f"mock_ig_reply_{len(self.posted_replies) + 1}",
            "comment_id": comment_id,
            "text": text,
        }
        self.posted_replies.append(entry)
        logger.info("[MOCK-IG] Replied to comment %s: %r", comment_id, text[:60])
        return entry

    def verify_webhook(self, raw_body: bytes, signature_header: str | None) -> bool:
        return True


def get_instagram_provider() -> BaseInstagramProvider:
    """Factory returns active Instagram provider based on environment and settings."""
    if settings.TEST_MODE:
        return MockInstagramProvider()

    account_id = getattr(settings, "INSTAGRAM_ACCOUNT_ID", "").strip()
    access_token = getattr(settings, "INSTAGRAM_ACCESS_TOKEN", "").strip()

    if account_id and access_token:
        app_secret = getattr(settings, "INSTAGRAM_APP_SECRET", "").strip() or getattr(settings, "WHATSAPP_APP_SECRET", "").strip()
        return MetaInstagramGraphAPIProvider(
            account_id=account_id,
            access_token=access_token,
            app_secret=app_secret,
        )

    return MockInstagramProvider()
