"""Video Clipper Service.

Extracts viral clips, highlights, and segments from long video files,
with optional 9:16 vertical re-framing for TikTok and Instagram Reels.
"""
from __future__ import annotations

import logging
from pathlib import Path
import subprocess
import tempfile
from typing import Any

import imageio_ffmpeg
from moviepy import VideoFileClip

logger = logging.getLogger("video_engine.clipper")


class VideoClipper:
    """Fast video cutter and vertical re-framer for long-form content."""

    def __init__(self):
        self.ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    def clip(
        self,
        input_video_path: Path | str,
        start_sec: float,
        end_sec: float,
        output_path: Path | str | None = None,
        crop_vertical: bool = True,
        target_width: int = 1080,
        target_height: int = 1920,
    ) -> Path:
        """Cut a segment from input_video and format as a vertical short."""
        inp = Path(input_video_path)
        if not inp.exists():
            raise FileNotFoundError(f"Input video not found: {inp}")

        out_file = (
            Path(output_path)
            if output_path
            else Path(tempfile.gettempdir()) / "video_engine" / f"clip_{int(start_sec)}_{int(end_sec)}_{inp.name}"
        )
        out_file.parent.mkdir(parents=True, exist_ok=True)
        duration = max(0.5, end_sec - start_sec)

        if not crop_vertical:
            # Fast stream cut without re-encoding
            cmd = [
                self.ffmpeg_exe,
                "-y",
                "-ss",
                str(start_sec),
                "-i",
                str(inp),
                "-t",
                str(duration),
                "-c",
                "copy",
                str(out_file),
            ]
        else:
            # 9:16 blurred background layout or center crop
            # We crop center to 9:16 aspect ratio:
            filtergraph = (
                f"crop=ih*9/16:ih:(iw-ow)/2:0,scale={target_width}:{target_height}"
            )
            cmd = [
                self.ffmpeg_exe,
                "-y",
                "-ss",
                str(start_sec),
                "-i",
                str(inp),
                "-t",
                str(duration),
                "-vf",
                filtergraph,
                "-c:v",
                "libx264",
                "-c:a",
                "aac",
                "-preset",
                "faster",
                str(out_file),
            ]

        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300)
        if res.returncode != 0:
            raise RuntimeError(f"FFmpeg clipping failed: {res.stderr.decode('utf-8', errors='ignore')}")

        return out_file

    def auto_segment(
        self,
        input_video_path: Path | str,
        segment_duration: float = 30.0,
        max_segments: int = 3,
        crop_vertical: bool = True,
    ) -> list[Path]:
        """Auto-divide a long video into N short clips."""
        inp = Path(input_video_path)
        with VideoFileClip(str(inp)) as vc:
            total_dur = vc.duration

        segments: list[Path] = []
        cur_start = 0.0
        idx = 1

        while cur_start < total_dur and len(segments) < max_segments:
            cur_end = min(cur_start + segment_duration, total_dur)
            if cur_end - cur_start < 5.0:
                break
            out_p = inp.parent / f"{inp.stem}_part{idx}.mp4"
            clipped = self.clip(
                inp,
                start_sec=cur_start,
                end_sec=cur_end,
                output_path=out_p,
                crop_vertical=crop_vertical,
            )
            segments.append(clipped)
            cur_start = cur_end
            idx += 1

        return segments
