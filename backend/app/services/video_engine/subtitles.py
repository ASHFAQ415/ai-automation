"""Video Subtitles Service.

Generates beautifully formatted, high-contrast, viral-styled ASS and SRT subtitles
for TikTok, Instagram Reels, and YouTube Shorts (9:16 vertical video layout).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any
import re

from app.services.video_engine.tts_service import PhraseCue


class SubtitleGenerator:
    """Generates styled ASS and SRT subtitles optimized for vertical short-form video."""

    @staticmethod
    def phrases_to_srt(phrases: list[PhraseCue]) -> str:
        """Standard SRT formatting."""
        lines = []
        for idx, phrase in enumerate(phrases, start=1):
            s_hours, s_rem = divmod(phrase.start_sec, 3600)
            s_mins, s_secs = divmod(s_rem, 60)
            s_milli = int((s_secs - int(s_secs)) * 1000)

            e_hours, e_rem = divmod(phrase.end_sec, 3600)
            e_mins, e_secs = divmod(e_rem, 60)
            e_milli = int((e_secs - int(e_secs)) * 1000)

            start_str = f"{int(s_hours):02d}:{int(s_mins):02d}:{int(s_secs):02d},{s_milli:03d}"
            end_str = f"{int(e_hours):02d}:{int(e_mins):02d}:{int(e_secs):02d},{e_milli:03d}"

            lines.append(f"{idx}\n{start_str} --> {end_str}\n{phrase.text}\n")
        return "\n".join(lines)

    @staticmethod
    def phrases_to_ass(
        phrases: list[PhraseCue],
        width: int = 1080,
        height: int = 1920,
        font_name: str = "Arial",
        font_size: int = 68,
        primary_color: str = "&H0000FFFF",  # Bright Yellow (&HAABBGGRR in ASS format)
        outline_color: str = "&H00000000",  # Black outline
        back_color: str = "&H80000000",     # Semi-transparent shadow
        margin_v: int = 340,               # Margin from bottom for TikTok/Reels UI overlay
    ) -> str:
        """Generate high-contrast Advanced SubStation Alpha (ASS) subtitles with thick borders."""
        header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: ViralStyle,{font_name},{font_size},{primary_color},&H000000FF,{outline_color},{back_color},-1,0,0,0,100,100,1,0,1,5.0,2.0,2,60,60,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
        dialogue_lines = []
        for phrase in phrases:
            s_hours, s_rem = divmod(phrase.start_sec, 3600)
            s_mins, s_secs = divmod(s_rem, 60)
            s_centis = int((s_secs - int(s_secs)) * 100)

            e_hours, e_rem = divmod(phrase.end_sec, 3600)
            e_mins, e_secs = divmod(e_rem, 60)
            e_centis = int((e_secs - int(e_secs)) * 100)

            start_str = f"{int(s_hours):d}:{int(s_mins):02d}:{int(s_secs):02d}.{s_centis:02d}"
            end_str = f"{int(e_hours):d}:{int(e_mins):02d}:{int(e_secs):02d}.{e_centis:02d}"

            # Escape backslashes and curlies for ASS syntax
            clean_text = phrase.text.replace("\\", "").replace("{", "").replace("}", "")
            # Uppercase for viral punchy TikTok aesthetic
            clean_text = clean_text.upper()

            dialogue_lines.append(
                f"Dialogue: 0,{start_str},{end_str},ViralStyle,,0,0,0,,{clean_text}"
            )

        return header + "\n".join(dialogue_lines) + "\n"

    @staticmethod
    def escape_path_for_ffmpeg(path: Path | str) -> str:
        """Escape Windows file paths for FFmpeg filtergraph syntax.

        In FFmpeg filter arguments:
        - Backslashes must be forward slashes or double escaped
        - Colons in drive letters (e.g. C:) must be escaped as C\\:
        - Single quotes must be escaped
        """
        p_str = str(Path(path).resolve().as_posix())
        # Replace drive colon e.g. D:/ -> D\:/
        if len(p_str) > 1 and p_str[1] == ":":
            p_str = p_str[0] + "\\:" + p_str[2:]
        return p_str
