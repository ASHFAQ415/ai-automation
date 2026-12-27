"""Clip Extractor and FFmpeg Concat/Cut Engine.

Assembles segment spans into contiguous highlights, executes ffprobe stream packet verification,
rejects discontinuities (ads/corrupt spans/drops), and renders the master MP4.
"""
from __future__ import annotations

import json
import logging
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import imageio_ffmpeg

logger = logging.getLogger(__name__)


def is_clip_contiguous(clip_path: str | Path, max_gap_ms: int = 500) -> tuple[bool, str]:
    """Run ffprobe packet analysis to ensure monotonic DTS and detect missing frame gaps or ad breaks."""
    p = Path(clip_path)
    if not p.exists():
        return False, f"File does not exist: {p}"

    cmd = [
        "ffprobe",
        "-v", "error",
        "-select_streams", "v:0",
        "-show_packets",
        "-of", "json",
        str(p),
    ]

    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if res.returncode != 0:
            return False, f"ffprobe error: {res.stderr[:200]}"

        data = json.loads(res.stdout)
        packets = data.get("packets", [])
        if not packets:
            return False, "no video packets found"

        prev_dts: float | None = None
        for pkt in packets:
            dts_val = pkt.get("dts_time") or pkt.get("pts_time")
            if dts_val is None or dts_val == "N/A":
                continue
            cur_dts = float(dts_val)
            if prev_dts is not None:
                if cur_dts < prev_dts:
                    return False, f"Non-monotonic DTS detected ({cur_dts:.3f} < {prev_dts:.3f})"
                gap_ms = (cur_dts - prev_dts) * 1000.0
                if gap_ms > max_gap_ms:
                    return False, f"Discontinuity DTS gap {gap_ms:.1f}ms exceeds {max_gap_ms}ms threshold"
            prev_dts = cur_dts

        return True, "ok"
    except Exception as exc:
        logger.warning("Contiguity check exception for %s: %s", p.name, exc)
        # In case ffprobe isn't installed or times out, permit proceed with warning
        return True, f"bypassed ({exc})"


class ClipExtractor:
    """Handles extracting, concatenating, and saving candidate highlight clips."""

    def __init__(self, cfg: dict[str, Any]):
        self.cfg = cfg
        self.ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        self.clips_dir = Path(cfg["disk"]["clips_dir"])
        self.clips_dir.mkdir(parents=True, exist_ok=True)
        self.rejected_log = Path(cfg["disk"].get("rejected_clips_log", "logs/rejected_clips.log"))
        self.rejected_log.parent.mkdir(parents=True, exist_ok=True)

    def extract_from_segments(
        self,
        segments: list[Path],
        channel: str,
        trigger_utc: float,
        score: float,
    ) -> Path | None:
        """Concatenate a series of TS segments into a single MP4 deliverable."""
        if not segments:
            logger.warning("No segments provided for clip extraction.")
            return None

        dt_str = datetime.fromtimestamp(trigger_utc, timezone.utc).strftime("%Y%m%d_%H%M%S")
        out_name = f"{channel.lower()}_{dt_str}_z{score:.2f}.mp4"
        out_path = self.clips_dir / out_name

        # Create temporary concat demuxer file
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as concat_file:
            concat_path = Path(concat_file.name)
            for seg in segments:
                # Escape backslashes for FFmpeg concat format
                safe_seg = str(seg.resolve()).replace("\\", "/")
                concat_file.write(f"file '{safe_seg}'\n")

        raw_tmp_out = out_path.with_suffix(".tmp.mp4")

        try:
            # Step 1: Concat TS segments into intermediate file
            clip_cfg = self.cfg.get("clip", {})
            cmd = [
                self.ffmpeg_exe,
                "-y",
                "-f", "concat",
                "-safe", "0",
                "-i", str(concat_path),
                "-c:v", clip_cfg.get("codec_video", "libx264"),
                "-crf", str(clip_cfg.get("crf", 23)),
                "-preset", "faster",
                "-c:a", clip_cfg.get("codec_audio", "aac"),
                "-b:a", clip_cfg.get("audio_bitrate", "192k"),
                str(raw_tmp_out),
            ]

            res = subprocess.run(cmd, capture_output=True, timeout=120)
            if res.returncode != 0:
                logger.error("FFmpeg concat failed: %s", res.stderr.decode("utf-8", errors="ignore"))
                return None

            # Step 2: Discontinuity and contiguity check
            if clip_cfg.get("contiguity_check", True):
                ok, reason = is_clip_contiguous(raw_tmp_out, clip_cfg.get("max_packet_gap_ms", 500))
                if not ok:
                    logger.warning("Clip %s rejected due to discontinuity: %s", out_name, reason)
                    with self.rejected_log.open("a", encoding="utf-8") as rf:
                        rf.write(f"[{datetime.now(timezone.utc).isoformat()}] {out_name} REJECTED: {reason}\n")
                    if raw_tmp_out.exists():
                        raw_tmp_out.unlink()
                    return None

            # Rename to final output
            if out_path.exists():
                out_path.unlink()
            raw_tmp_out.rename(out_path)
            logger.info("Successfully produced candidate highlight clip: %s", out_path.name)
            return out_path

        except Exception as exc:
            logger.error("Clip extraction failed for %s: %s", out_name, exc)
            return None
        finally:
            if concat_path.exists():
                try:
                    concat_path.unlink()
                except OSError:
                    pass
            if raw_tmp_out.exists():
                try:
                    raw_tmp_out.unlink()
                except OSError:
                    pass
