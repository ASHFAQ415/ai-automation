"""Disk manager — free-space guard and clip retention sweep."""
from __future__ import annotations

import logging
import shutil
import time
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def check_free_space(cfg: dict[str, Any]) -> None:
    """Raise RuntimeError if free disk space is below minimum_free_gb."""
    base = Path(cfg["_base_dir"])
    total, used, free = shutil.disk_usage(base)
    free_gb = free / (1024 ** 3)
    min_gb: float = cfg["disk"].get("minimum_free_gb", 15.0)
    if free_gb < min_gb:
        raise RuntimeError(
            f"INSUFFICIENT_DISK: only {free_gb:.1f} GB free, "
            f"need {min_gb:.1f} GB. Free up space and retry."
        )
    logger.info("Disk OK: %.1f GB free (min %.1f GB)", free_gb, min_gb)


def retention_sweep(cfg: dict[str, Any]) -> int:
    """Delete clips older than retention_policy_days and enforce max_clips_dir_gb.

    Returns the number of clips deleted.
    """
    clips_dir = Path(cfg["disk"]["clips_dir"])
    if not clips_dir.exists():
        return 0

    retention_days: int = cfg["disk"].get("retention_policy_days", 7)
    max_gb: float = cfg["disk"].get("max_clips_dir_gb", 10.0)
    cutoff = time.time() - retention_days * 86400
    deleted = 0

    # 1. Delete clips older than retention window
    for f in clips_dir.glob("*.mp4"):
        if f.stat().st_mtime < cutoff:
            try:
                f.unlink()
                deleted += 1
                logger.info("Retention: deleted old clip %s", f.name)
            except OSError as e:
                logger.warning("Could not delete %s: %s", f.name, e)

    # 2. Enforce hard cap (purge oldest first if dir exceeds max_gb)
    clips = sorted(clips_dir.glob("*.mp4"), key=lambda p: p.stat().st_mtime)
    while _dir_size_gb(clips_dir) > max_gb and clips:
        oldest = clips.pop(0)
        try:
            oldest.unlink()
            deleted += 1
            logger.info("Cap purge: deleted %s", oldest.name)
        except OSError as e:
            logger.warning("Could not delete %s: %s", oldest.name, e)

    if deleted:
        logger.info("Retention sweep: removed %d clip(s)", deleted)
    return deleted


def sweep_buffer(cfg: dict[str, Any]) -> int:
    """Remove TS segments older than retention_s from the rolling buffer dir."""
    buf_dir = Path(cfg["disk"]["buffer_dir"])
    if not buf_dir.exists():
        return 0
    retention_s: int = cfg["buffer"].get("retention_s", 120)
    cutoff = time.time() - retention_s
    deleted = 0
    for f in buf_dir.glob("*.ts"):
        if f.stat().st_mtime < cutoff:
            try:
                f.unlink()
                deleted += 1
            except OSError:
                pass
    return deleted


def _dir_size_gb(directory: Path) -> float:
    return sum(f.stat().st_size for f in directory.rglob("*") if f.is_file()) / (1024 ** 3)
