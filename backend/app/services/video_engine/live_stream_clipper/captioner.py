"""Faster-Whisper AI Subtitle & Speech Guard Engine.

Features:
- VAD filtering to reject silence and ambient noise
- condition_on_previous_text=False to prevent hallucination looping
- no_speech_threshold guard (filters out pure game music/explosions)
- Hallucination phrase blacklist with automatic fallback to uncaptioned deliverable
- Burn-in subtitle rendering onto MP4 using FFmpeg
"""
from __future__ import annotations

import logging
import subprocess
from pathlib import Path
from typing import Any

import imageio_ffmpeg

logger = logging.getLogger(__name__)

# Global model instance cache to preserve RTX 3050 VRAM and startup latency
_WHISPER_MODEL: Any = None


def get_whisper_model(cfg: dict[str, Any]) -> Any:
    global _WHISPER_MODEL
    if _WHISPER_MODEL is None:
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            raise ImportError("faster-whisper is not installed in the environment.")

        w_cfg = cfg.get("whisper", {})
        model_size = w_cfg.get("model_size", "medium")
        device = w_cfg.get("device", "cuda")
        compute_type = w_cfg.get("compute_type", "float16")

        logger.info("Initializing Faster-Whisper model (%s, device=%s, compute=%s)...", model_size, device, compute_type)
        try:
            _WHISPER_MODEL = WhisperModel(model_size, device=device, compute_type=compute_type)
        except Exception as exc:
            logger.warning("Failed to initialize on GPU (%s). Falling back to CPU int8.", exc)
            _WHISPER_MODEL = WhisperModel(model_size, device="cpu", compute_type="int8")

    return _WHISPER_MODEL


def seconds_to_srt_time(sec: float) -> str:
    """Format seconds into SRT timestamp 00:00:00,000."""
    sec = max(0.0, sec)
    hrs = int(sec // 3600)
    mins = int((sec % 3600) // 60)
    secs = int(sec % 60)
    millis = int(round((sec - int(sec)) * 1000))
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{millis:03d}"


def transcribe_clip(audio_or_video_path: str | Path, cfg: dict[str, Any]) -> list[dict[str, Any]] | None:
    """Transcribe audio with Faster-Whisper applying strict guards against hallucinations.

    Returns:
        List of segment dicts with start, end, text, and words, OR None if uncaptionable.
    """
    p = Path(audio_or_video_path)
    if not p.exists():
        return None

    w_cfg = cfg.get("whisper", {})
    hallucination_phrases = [
        phrase.lower().strip()
        for phrase in w_cfg.get("hallucination_phrases", [])
    ]

    try:
        model = get_whisper_model(cfg)
        segments_iter, info = model.transcribe(
            str(p),
            language=w_cfg.get("language", "en"),
            vad_filter=w_cfg.get("vad_filter", True),
            vad_parameters={"min_speech_duration_ms": w_cfg.get("vad_min_speech_duration_ms", 500)},
            condition_on_previous_text=w_cfg.get("condition_on_previous_text", False),
            no_speech_threshold=w_cfg.get("no_speech_threshold", 0.60),
            compression_ratio_threshold=w_cfg.get("compression_ratio_threshold", 2.4),
            word_timestamps=w_cfg.get("word_timestamps", True),
        )

        # Check overall file-level no_speech_prob if provided
        if hasattr(info, "no_speech_prob") and info.no_speech_prob > w_cfg.get("no_speech_threshold", 0.60):
            logger.info("Whisper guard: whole-clip no_speech_prob %.2f > threshold. Skipping captions.", info.no_speech_prob)
            return None

        clean_segments: list[dict[str, Any]] = []
        for seg in segments_iter:
            text = seg.text.strip()
            if not text:
                continue

            # Hallucination blacklist inspection
            lower_text = text.lower()
            if any(hallu in lower_text for hallu in hallucination_phrases):
                logger.warning("Whisper guard: hallucination blacklist hit '%s'. Discarding captions.", text)
                return None

            words_data = []
            if seg.words:
                for w in seg.words:
                    words_data.append({"word": w.word, "start": w.start, "end": w.end})

            clean_segments.append({
                "start": seg.start,
                "end": seg.end,
                "text": text,
                "words": words_data,
            })

        if not clean_segments:
            logger.info("Whisper guard: 0 valid spoken segments detected (likely pure game audio/music).")
            return None

        return clean_segments

    except Exception as exc:
        logger.error("Whisper transcription error: %s", exc)
        return None


def generate_srt_file(segments: list[dict[str, Any]], out_srt: Path) -> Path:
    """Generate standard SRT subtitle file."""
    lines: list[str] = []
    for idx, seg in enumerate(segments, start=1):
        start_ts = seconds_to_srt_time(seg["start"])
        end_ts = seconds_to_srt_time(seg["end"])
        text = seg["text"].replace("\n", " ").strip()
        lines.append(f"{idx}\n{start_ts} --> {end_ts}\n{text}\n")

    out_srt.write_text("\n".join(lines), encoding="utf-8")
    return out_srt


def burn_subtitles_to_video(
    video_path: Path,
    subtitle_path: Path,
    output_path: Path,
) -> Path:
    """Hard-burn subtitles directly onto the MP4 file using FFmpeg."""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    # Normalize path backslashes for FFmpeg filter parsing
    escaped_sub = str(subtitle_path.resolve()).replace("\\", "/").replace(":", "\\:")

    filter_expr = f"subtitles='{escaped_sub}':force_style='FontSize=20,PrimaryColour=&H00FFFFFF,OutlineColour=&H000000,BorderStyle=3,Outline=2,Alignment=2,MarginV=30'"

    cmd = [
        ffmpeg_exe,
        "-y",
        "-i", str(video_path),
        "-vf", filter_expr,
        "-c:v", "libx264",
        "-crf", "22",
        "-preset", "faster",
        "-c:a", "copy",
        str(output_path),
    ]

    res = subprocess.run(cmd, capture_output=True, timeout=120)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg subtitle burn failed: {res.stderr.decode('utf-8', errors='ignore')}")

    return output_path
