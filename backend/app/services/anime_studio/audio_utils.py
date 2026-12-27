"""
Audio utilities for voice cloning and format conversion.
Supports converting MP4/M4A/MP3/FLAC/OGG clips into 16-bit PCM WAV for XTTS v2.
"""
from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Optional, Tuple

logger = logging.getLogger("anime.voice.audio_utils")


def convert_to_wav(
    src: str | Path,
    dest: str | Path,
    sample_rate: int = 22050,
) -> bool:
    """
    Convert any audio or video file to a mono 16-bit PCM WAV reference using imageio-ffmpeg.
    
    Args:
        src: Path to input audio/video file (e.g. .mp4, .m4a, .mp3, .ogg, .wav).
        dest: Destination path for output .wav.
        sample_rate: Sample rate in Hz (default 22050 Hz, optimal for TTS speaker references).
    
    Returns:
        True if conversion succeeded, False otherwise.
    """
    src = Path(src)
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)

    if not src.exists():
        logger.error("Source file not found: %s", src)
        return False

    try:
        import imageio_ffmpeg
        import subprocess

        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        cmd = [
            ffmpeg_exe,
            "-y",                   # Overwrite output without prompting
            "-i", str(src),         # Input media file
            "-vn",                  # Strip video track
            "-ac", "1",             # Mono audio
            "-ar", str(sample_rate),# Sample rate
            "-acodec", "pcm_s16le", # 16-bit PCM WAV
            str(dest),
        ]

        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode == 0 and dest.exists() and dest.stat().st_size > 0:
            logger.info("Successfully converted %s -> %s (%d bytes)", src.name, dest.name, dest.stat().st_size)
            return True
        else:
            logger.error("FFmpeg conversion failed: %s", res.stderr[-500:] if res.stderr else "Unknown error")
            return False

    except ImportError:
        logger.error("imageio-ffmpeg is not installed. Install with: pip install imageio-ffmpeg")
        return False
    except Exception as exc:
        logger.error("Error during audio conversion: %s", exc)
        return False


def get_audio_info(filepath: str | Path) -> Optional[dict]:
    """
    Inspect an audio file and return metadata: duration, sample_rate, channels, format.
    """
    path = Path(filepath)
    if not path.exists():
        return None

    try:
        import soundfile as sf
        info = sf.info(str(path))
        return {
            "path": str(path),
            "duration_seconds": info.duration,
            "sample_rate": info.samplerate,
            "channels": info.channels,
            "format": info.format,
            "subtype": info.subtype,
        }
    except Exception as exc:
        logger.warning("Could not inspect audio via soundfile: %s", exc)
        return {
            "path": str(path),
            "size_bytes": path.stat().st_size,
        }
