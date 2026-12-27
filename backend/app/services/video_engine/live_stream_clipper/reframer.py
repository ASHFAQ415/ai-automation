"""Vertical 9:16 Video Reframing Engine (TikTok / Shorts / Reels).

Performs centered pillarbox blur or scaled vertical reframing using FFmpeg.
"""
from __future__ import annotations

import logging
import subprocess
from pathlib import Path
from typing import Any

import imageio_ffmpeg

logger = logging.getLogger(__name__)


def reframe_to_vertical(
    src_video: str | Path,
    dst_video: str | Path,
    cfg: dict[str, Any],
) -> Path:
    """Transform horizontal 16:9 video to 9:16 vertical video with blurred background padding.

    Filtergraph:
    [0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=15:2[bg];
    [0:v]scale=1080:-1[fg];
    [bg][fg]overlay=(W-w)/2:(H-h)/2[out]
    """
    src = Path(src_video)
    dst = Path(dst_video)
    if not src.exists():
        raise FileNotFoundError(f"Source video not found: {src}")

    dst.parent.mkdir(parents=True, exist_ok=True)
    out_cfg = cfg.get("output", {})
    w = out_cfg.get("vertical_width", 1080)
    h = out_cfg.get("vertical_height", 1920)
    blur_radius = out_cfg.get("blur_background_radius", 15)

    filtergraph = (
        f"[0:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},boxblur={blur_radius}:2[bg];"
        f"[0:v]scale={w}:-1[fg];"
        f"[bg][fg]overlay=(W-w)/2:(H-h)/2"
    )

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg_exe,
        "-y",
        "-i", str(src),
        "-vf", filtergraph,
        "-c:v", "libx264",
        "-crf", "22",
        "-preset", "faster",
        "-c:a", "copy",
        str(dst),
    ]

    res = subprocess.run(cmd, capture_output=True, timeout=180)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg vertical reframing failed: {res.stderr.decode('utf-8', errors='ignore')}")

    logger.info("Vertical 9:16 reframing complete: %s", dst.name)
    return dst
