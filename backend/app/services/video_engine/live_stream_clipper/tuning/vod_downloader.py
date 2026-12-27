"""TwitchDownloaderCLI wrapper for VOD chat download and extraction."""
from __future__ import annotations

import logging
import subprocess
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def download_vod_chat(
    vod_id: str,
    output_path: str | Path,
    cfg: dict[str, Any],
) -> Path:
    """Download chat history for a VOD using TwitchDownloaderCLI.

    Args:
        vod_id: Twitch VOD numerical ID or full URL.
        output_path: Path where the output JSON will be written.
        cfg: Configuration dictionary containing paths.
    """
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    tool_path = cfg.get("tuning", {}).get("twitchdownloader_exe", "tools/TwitchDownloaderCLI.exe")
    clean_id = vod_id.strip().split("/")[-1].split("?")[0]

    cmd = [
        tool_path,
        "chatdownload",
        "--id", clean_id,
        "--output", str(out),
        "--timestamp-format", "Relative",
    ]

    logger.info("Executing TwitchDownloaderCLI for VOD %s...", clean_id)
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if res.returncode != 0:
        raise RuntimeError(f"TwitchDownloaderCLI chat download failed: {res.stderr}")

    return out
