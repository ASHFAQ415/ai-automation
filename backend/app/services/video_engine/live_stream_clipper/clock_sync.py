"""HLS Program-Date-Time (PDT) Clock Synchronization.

Measures the offset between real-time UTC wall-clock and the HLS video stream
latency on Twitch, allowing accurate mapping from chat spike timestamps to
positions in the rolling video buffer.
"""
from __future__ import annotations

import logging
import re
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
import yaml

from .config import get_streamlink_exe

logger = logging.getLogger(__name__)

PDT_PATTERN = re.compile(r"#EXT-X-PROGRAM-DATE-TIME:(.+)")


def fetch_hls_pdt(channel: str) -> float | None:
    """Fetch live M3U8 playlist for Twitch channel and calculate wall-clock latency.

    Returns:
        (local_fetch_time - pdt_timestamp) in seconds, or None if tag absent or stream offline.
    """
    streamlink_exe = get_streamlink_exe()
    try:
        res = subprocess.run(
            [streamlink_exe, "--stream-url", f"https://twitch.tv/{channel}", "best"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        hls_url = res.stdout.strip()
        if not hls_url or "error:" in hls_url.lower() or not hls_url.startswith("http"):
            logger.warning("Streamlink could not resolve HLS URL for %s: %s", channel, res.stderr)
            return None

        fetch_wall = time.time()
        with httpx.Client(timeout=10.0) as client:
            r = client.get(hls_url)
            r.raise_for_status()

        for line in r.text.splitlines():
            m = PDT_PATTERN.match(line.strip())
            if m:
                raw_dt = m.group(1).strip()
                # ISO 8601 parsing, normalizing 'Z' to '+00:00'
                if raw_dt.endswith("Z"):
                    raw_dt = raw_dt[:-1] + "+00:00"
                pdt_dt = datetime.fromisoformat(raw_dt)
                pdt_unix = pdt_dt.timestamp()
                offset = fetch_wall - pdt_unix
                return offset

        logger.info("No #EXT-X-PROGRAM-DATE-TIME found in playlist for %s", channel)
        return None
    except Exception as exc:
        logger.error("Error fetching HLS PDT for %s: %s", channel, exc)
        return None


def measure_clock_offset(channel: str, cfg: dict[str, Any]) -> float:
    """Measure or fallback clock offset for a channel and clamp to configured bounds."""
    cs = cfg.get("clock_sync", {})
    fallback_mode = cs.get("pdt_fallback", "pdt")
    offset = None

    if fallback_mode == "pdt":
        offset = fetch_hls_pdt(channel)

    if offset is None:
        offset = float(cs.get("manual_offset_seconds", 5.0))
        logger.warning(
            "Clock sync: PDT measurement unavailable for '%s', using fallback %0.2fs",
            channel,
            offset,
        )
    else:
        logger.info("Clock sync: PDT measured offset for '%s': %0.2fs", channel, offset)

    min_val = float(cs.get("offset_min", 2.0))
    max_val = float(cs.get("offset_max", 15.0))
    clamped_offset = max(min_val, min(max_val, offset))

    cs["offset_seconds"] = clamped_offset
    _persist_offset(channel, clamped_offset, cfg)
    return clamped_offset


def _persist_offset(channel: str, offset: float, cfg: dict[str, Any]) -> None:
    """Persist the measured offset to clock_offsets.yaml."""
    try:
        log_path_str = cfg.get("logging", {}).get("clock_offset_log")
        if not log_path_str:
            base = Path(cfg.get("_base_dir", "."))
            log_path = base / "logs" / "clock_offsets.yaml"
        else:
            log_path = Path(log_path_str)

        log_path.parent.mkdir(parents=True, exist_ok=True)
        data: dict[str, Any] = {}
        if log_path.exists():
            try:
                data = yaml.safe_load(log_path.read_text(encoding="utf-8")) or {}
            except Exception:
                data = {}

        data[channel.lower()] = {
            "offset_seconds": round(offset, 3),
            "measured_at": datetime.now(timezone.utc).isoformat(),
        }
        log_path.write_text(yaml.dump(data, sort_keys=True), encoding="utf-8")
    except Exception as exc:
        logger.warning("Could not persist clock offset for %s: %s", channel, exc)


def map_trigger_to_video_buffer(trigger_utc: float, offset_s: float) -> float:
    """Map a real-time chat spike UTC timestamp to the corresponding video stream timestamp.

    Args:
        trigger_utc: Unix timestamp when the chat spike was flagged.
        offset_s: Measured HLS stream latency in seconds.

    Returns:
        The estimated video time (in UTC seconds) corresponding to that moment.
    """
    return trigger_utc - offset_s
