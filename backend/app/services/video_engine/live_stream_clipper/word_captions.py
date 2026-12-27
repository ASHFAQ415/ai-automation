"""Word-Level Karaoke-Style Highlighted Captions Generator.

Generates ASS (Advanced SubStation Alpha) subtitle files with karaoke tags (\\k),
allowing word-by-word synchronized highlighting popular in short-form viral videos.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def seconds_to_ass_time(sec: float) -> str:
    """Format seconds into ASS timestamp h:mm:ss.cc."""
    sec = max(0.0, sec)
    hrs = int(sec // 3600)
    mins = int((sec % 3600) // 60)
    secs = int(sec % 60)
    centis = int(round((sec - int(sec)) * 100))
    return f"{hrs}:{mins:02d}:{secs:02d}.{centis:02d}"


def words_to_ass(segments: list[dict[str, Any]], out_ass: Path, cfg: dict[str, Any]) -> Path:
    """Convert segmented Whisper words into an ASS karaoke file."""
    out_cfg = cfg.get("output", {})
    highlight_color = out_cfg.get("word_highlight_color", "&H0000FFFF&")  # Yellow in BGR hex

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial Black,48,&H00FFFFFF,{highlight_color},&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,2,40,40,250,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events: list[str] = []

    for seg in segments:
        words = seg.get("words", [])
        if not words:
            # Fallback for segment without word breakdown
            start_ts = seconds_to_ass_time(seg["start"])
            end_ts = seconds_to_ass_time(seg["end"])
            events.append(f"Dialogue: 0,{start_ts},{end_ts},Default,,0,0,0,,{seg['text']}")
            continue

        seg_start = seconds_to_ass_time(seg["start"])
        seg_end = seconds_to_ass_time(seg["end"])

        # Format with karaoke tags: {\k<duration_in_centiseconds>}word
        karaoke_text = ""
        for w in words:
            word_str = w.get("word", "").strip()
            if not word_str:
                continue
            dur_centis = max(1, int(round((w.get("end", 0) - w.get("start", 0)) * 100)))
            karaoke_text += f"{{\\k{dur_centis}}}{word_str} "

        events.append(f"Dialogue: 0,{seg_start},{seg_end},Default,,0,0,0,,{karaoke_text.strip()}")

    out_ass.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    logger.info("Generated word-highlight ASS subtitles: %s", out_ass.name)
    return out_ass
