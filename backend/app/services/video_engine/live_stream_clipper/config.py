"""Config loader for live_stream_clipper.

Loads settings.yaml from the module directory (or a custom path),
validates all required keys, and returns a plain dict.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger(__name__)

_BASE = Path(__file__).parent

REQUIRED_KEYS = [
    "channel",
    "clock_sync",
    "capture",
    "buffer",
    "chat_source",
    "spike_detector",
    "audio",
    "clip",
    "whisper",
    "output",
    "disk",
    "logging",
]

_DEFAULTS: dict[str, Any] = {
    "telegram": {"enabled": False, "notify_on_clip": True,
                 "notify_on_session_start": True, "notify_on_error": True},
    "tuning": {
        "vod_chat_dir": "tuning/vod_chat",
        "audio_rms_log_dir": "tuning/audio_rms",
        "ground_truth_clips_dir": "tuning/ground_truth",
        "offline_sweep_output": "tuning/precision_recall_sweep.csv",
        "twitchdownloader_exe": "tools/TwitchDownloaderCLI.exe",
    },
}


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    """Load and validate the clipper settings.yaml.

    Args:
        path: Path to settings.yaml. Defaults to the file in this package dir.

    Returns:
        Validated config dict with all required keys present.

    Raises:
        FileNotFoundError: If the config file does not exist.
        ValueError: If required keys are missing.
    """
    cfg_path = Path(path) if path else _BASE / "settings.yaml"
    if not cfg_path.exists():
        raise FileNotFoundError(f"Config not found: {cfg_path}")

    with cfg_path.open("r", encoding="utf-8") as f:
        cfg: dict[str, Any] = yaml.safe_load(f) or {}

    # Apply defaults for optional sections
    for key, default in _DEFAULTS.items():
        if key not in cfg:
            cfg[key] = default

    # Validate required keys
    missing = [k for k in REQUIRED_KEYS if k not in cfg]
    if missing:
        raise ValueError(f"settings.yaml missing required sections: {missing}")

    # Resolve paths relative to this module directory
    cfg["_base_dir"] = str(_BASE)
    for section_key, field in [("disk", "buffer_dir"), ("disk", "clips_dir")]:
        raw = cfg[section_key].get(field, field)
        cfg[section_key][field] = str(_BASE / raw)

    for field in ["log_file", "caption_skip_log", "clock_offset_log"]:
        raw = cfg["logging"].get(field, f"logs/{field}")
        cfg["logging"][field] = str(_BASE / raw)

    # Ensure log dir exists
    Path(cfg["logging"]["log_file"]).parent.mkdir(parents=True, exist_ok=True)

    logger.info("Config loaded from %s", cfg_path)
    return cfg


def clean_twitch_channel(channel_or_url: str) -> str:
    """Extract clean Twitch channel username from URL, handle, or raw string.

    Examples:
        'https://www.twitch.tv/rockstargames' -> 'rockstargames'
        'https://twitch.tv/shroud/' -> 'shroud'
        'twitch.tv/xqc' -> 'xqc'
        '#rockstargames' -> 'rockstargames'
        '@rockstargames' -> 'rockstargames'
    """
    import re
    s = channel_or_url.strip()
    # Remove protocol
    s = re.sub(r"^https?://", "", s, flags=re.I)
    # Remove twitch.tv domain
    s = re.sub(r"^(?:www\.|m\.)?twitch\.tv/", "", s, flags=re.I)
    # Extract the first path segment (the username)
    clean = s.strip("/").split("/")[0].split("?")[0].lstrip("@#").strip().lower()
    return clean


def is_channel_authorized(channel: str, cfg: dict) -> bool:
    """Check if a channel is in the authorized_channels.txt allowlist.

    Supports '*' wildcard to authorize all channels.
    """
    clean = clean_twitch_channel(channel)
    allowlist_path = _BASE / cfg["channel"].get("authorized_channels_file",
                                                "authorized_channels.txt")
    if not allowlist_path.exists():
        logger.warning("authorized_channels.txt not found — allowing all channels by default")
        return True

    allowed = {
        clean_twitch_channel(line)
        for line in allowlist_path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    }

    if "*" in allowed or clean in allowed:
        return True

    return False


def get_streamlink_exe() -> str:
    """Find streamlink binary path reliably in venv or system PATH."""
    import sys
    import shutil
    venv_bin = Path(sys.executable).parent / "streamlink.exe"
    if venv_bin.exists():
        return str(venv_bin)
    found = shutil.which("streamlink")
    if found:
        return found
    return "streamlink"
