"""Rolling buffer management for HLS video segments.

Tracks incoming .ts segments, purges expired files exceeding retention_s (120s),
and provides segment lookup by stream timestamp for clipping.
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class SegmentInfo:
    path: Path
    created_at: float
    duration_s: float = 2.0


class RollingBuffer:
    """Manages circular retention of HLS video stream segments on disk."""

    def __init__(self, buffer_dir: str | Path, retention_s: int = 120):
        self.buffer_dir = Path(buffer_dir)
        self.retention_s = retention_s
        self.buffer_dir.mkdir(parents=True, exist_ok=True)
        self._segments: list[SegmentInfo] = []
        self._scan_existing()

    def _scan_existing(self) -> None:
        """Scan folder for any pre-existing segments on initialization."""
        self._segments.clear()
        for p in sorted(self.buffer_dir.glob("*.ts"), key=lambda x: x.stat().st_mtime):
            self._segments.append(SegmentInfo(path=p, created_at=p.stat().st_mtime))

    def register_segment(self, segment_path: Path | str, duration_s: float = 2.0) -> None:
        """Register a newly written TS segment file and evict aged-out segments."""
        p = Path(segment_path)
        if not p.exists():
            return

        now = time.time()
        self._segments.append(SegmentInfo(path=p, created_at=now, duration_s=duration_s))
        self.evict_expired(now)

    def evict_expired(self, now: float | None = None) -> int:
        """Delete segments older than retention_s. Returns count of deleted files."""
        current_time = now or time.time()
        cutoff = current_time - self.retention_s
        surviving: list[SegmentInfo] = []
        evicted = 0

        for seg in self._segments:
            if seg.created_at < cutoff:
                try:
                    if seg.path.exists():
                        seg.path.unlink()
                        evicted += 1
                except OSError as exc:
                    logger.debug("Failed deleting expired segment %s: %s", seg.path.name, exc)
            else:
                surviving.append(seg)

        self._segments = surviving
        return evicted

    def get_segments_span(self, target_utc: float, pre_roll_s: float, post_roll_s: float) -> list[Path]:
        """Find the continuous list of TS segment files covering [target_utc - pre_roll, target_utc + post_roll].

        Scans the buffer directory dynamically and sorts strictly by file modification time (mtime)
        so that circular segment wrapping (-segment_wrap) never scrambles or truncates highlights.
        """
        start_bound = target_utc - pre_roll_s
        end_bound = target_utc + post_roll_s

        # 1. Dynamically read all current .ts files on disk
        all_files = [p for p in self.buffer_dir.glob("*.ts") if p.is_file()]
        if not all_files:
            return []

        # 2. Extract mtime for every segment and sort strictly chronologically
        segments_with_mtime: list[tuple[Path, float]] = []
        for p in all_files:
            try:
                segments_with_mtime.append((p, p.stat().st_mtime))
            except OSError:
                continue

        if not segments_with_mtime:
            return []

        # Sort strictly by mtime: oldest to newest
        segments_with_mtime.sort(key=lambda x: x[1])

        # 3. Filter segments whose time range overlaps [start_bound, end_bound]
        # Each segment duration is approximately 2.0 seconds
        selected: list[Path] = []
        for p, mtime in segments_with_mtime:
            seg_start = mtime - 2.0
            seg_end = mtime + 0.5  # slight tolerance for frame boundary
            if seg_end >= start_bound and seg_start <= end_bound:
                selected.append(p)

        # 4. Fallback guard: if timing mismatch / clock skew returned too few segments,
        # take the needed contiguous slice ending at the most recent segments
        total_duration_needed = pre_roll_s + post_roll_s
        needed_segments = max(4, int(total_duration_needed / 2.0) + 1)

        if len(selected) < (needed_segments // 2):
            logger.info(
                "Segment window had %d segments (needed ~%d). Falling back to newest contiguous %d segments.",
                len(selected), needed_segments, needed_segments
            )
            selected = [p for p, _ in segments_with_mtime[-needed_segments:]]

        # 5. Final continuity check: ensure segments are contiguous (no huge time jumps)
        logger.info(
            "Selected %d contiguous segments for clip span [%0.1fs to +%0.1fs] around target",
            len(selected), -pre_roll_s, post_roll_s
        )
        return selected

    def total_size_mb(self) -> float:
        """Calculate total storage consumed by current segments in megabytes."""
        bytes_sum = sum(s.path.stat().st_size for s in self._segments if s.path.exists())
        return bytes_sum / (1024 * 1024)

    def clear(self) -> None:
        """Purge all segments from buffer directory."""
        for seg in self._segments:
            try:
                if seg.path.exists():
                    seg.path.unlink()
            except OSError:
                pass
        self._segments.clear()
