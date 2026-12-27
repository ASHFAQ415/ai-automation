"""Twitch Helix Clips API fetcher for ground-truth highlight evaluation."""
from __future__ import annotations

import logging
import os
from typing import Any

import httpx

logger = logging.getLogger(__name__)


def get_top_clips(
    broadcaster_id: str,
    client_id: str | None = None,
    first: int = 100,
) -> list[dict[str, Any]]:
    """Fetch top Twitch-clipped moments for a broadcaster using Helix public endpoints.

    Client-ID can be obtained freely from dev.twitch.tv with zero payment or credit card.
    """
    cid = client_id or os.environ.get("TWITCH_CLIENT_ID", "")
    if not cid:
        logger.warning("TWITCH_CLIENT_ID not found in environment.")
        return []

    url = "https://api.twitch.tv/helix/clips"
    headers = {"Client-Id": cid}
    params = {"broadcaster_id": broadcaster_id, "first": min(100, first)}

    with httpx.Client(timeout=15.0) as client:
        r = client.get(url, headers=headers, params=params)
        if r.status_code != 200:
            logger.error("Helix clips API error: %d %s", r.status_code, r.text)
            return []
        data = r.json().get("data", [])
        return data
