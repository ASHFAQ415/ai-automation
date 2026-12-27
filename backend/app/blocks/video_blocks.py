"""MoneyPrinterTurbo-inspired Video Generation & Clipping Tool Blocks.

Provides autonomous end-to-end short-form video creation and long video clipping:
1. VideoScriptGenerateBlock (video_script_generate): LLM topic -> viral script & keywords
2. VideoVoiceSynthesizeBlock (video_voice_synthesize): Edge-TTS zero-cost narration audio & timestamps
3. VideoSubtitleGenerateBlock (video_subtitle_generate): Phrase timestamps -> styled viral ASS/SRT
4. VideoMaterialFetchBlock (video_material_fetch): Keywords -> Pexels stock footage or procedural loops
5. VideoCompositeRenderBlock (video_composite_render): Audio + video + ducked BGM + subtitles -> MP4
6. VideoClipExtractBlock (video_clip_extract): Long video + timestamps -> 9:16 vertical short clip
"""
from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
from typing import ClassVar, Type
from pydantic import Field

from app.blocks._base import (
    Block,
    BlockCategory,
    BlockInput,
    BlockOutput,
    SideEffect,
    register_block,
)
from app.services.ai_engine import call_llm
from app.services.video_engine.tts_service import VideoTTSService, PhraseCue
from app.services.video_engine.subtitles import SubtitleGenerator
from app.services.video_engine.material_service import MaterialService
from app.services.video_engine.composer import VideoComposer
from app.services.video_engine.clipper import VideoClipper

logger = logging.getLogger("video_blocks")


# ==============================================================================
# 1. VIDEO SCRIPT GENERATION BLOCK
# ==============================================================================

class VideoScriptGenerateInput(BlockInput):
    topic: str = Field(..., description="Topic, theme, or headline for the short video (e.g. '3 AI tools replacing coders in 2026')")
    target_duration_seconds: int = Field(default=30, ge=10, le=90, description="Target video duration in seconds (15-60s typical for Shorts)")
    tone: str = Field(default="engaging and fast-paced", description="Tone (e.g. dramatic, educational, humorous, hype)")
    language: str = Field(default="en", description="Target language code: en, hi, es, etc.")


class VideoScriptGenerateOutput(BlockOutput):
    success: bool = Field(default=False)
    title: str = Field(default="")
    narration_script: str = Field(default="")
    estimated_duration: float = Field(default=0.0)
    search_keywords: list[str] = Field(default_factory=list)
    summary: str = Field(default="")


@register_block
class VideoScriptGenerateBlock(Block):
    id: ClassVar[str] = "video_script_generate"
    name: ClassVar[str] = "Generate Video Script & Keywords"
    description: ClassVar[str] = (
        "Drafts a high-retention viral script (hook, value, CTA) for TikTok, Reels, "
        "and YouTube Shorts, with visual stock search keywords."
    )
    category: ClassVar[BlockCategory] = BlockCategory.AI
    input_schema: ClassVar[Type[BlockInput]] = VideoScriptGenerateInput
    output_schema: ClassVar[Type[BlockOutput]] = VideoScriptGenerateOutput
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    timeout_s: ClassVar[float] = 30.0

    async def run(self, input_data: VideoScriptGenerateInput) -> VideoScriptGenerateOutput:
        prompt = f"""You are a master viral short-form video creator (YouTube Shorts, Instagram Reels, TikTok).
Topic: {input_data.topic}
Target Duration: ~{input_data.target_duration_seconds} seconds
Tone: {input_data.tone}
Language: {input_data.language}

Generate a high-retention video script structured as:
1. Hook (0-3s): Punchy, curiosity-inducing first sentence.
2. Body (4-25s): High-density value or story, fast pacing.
3. Call-To-Action (last 5s): Quick engagement trigger.

Respond STRICTLY in JSON format with exactly these keys:
{{
  "title": "Short catchy title",
  "narration_script": "Full spoken voiceover text without stage directions or bracketed cues.",
  "search_keywords": ["keyword1", "keyword2", "keyword3", "keyword4"]
}}
"""
        try:
            res = await call_llm(
                prompt=prompt,
                system_prompt="You are a JSON-only video scriptwriter. Never output preamble or markdown fences.",
                preferred_model="qwen3:4b",
            )
            raw_text = res.content.strip() if hasattr(res, "content") else str(res).strip()
            # Clean markdown code block fences if present
            if raw_text.startswith("```"):
                raw_text = raw_text.split("\n", 1)[-1].rsplit("```", 1)[0].strip()

            parsed = json.loads(raw_text)
            title = parsed.get("title", input_data.topic)
            script = parsed.get("narration_script", "").strip()
            keywords = parsed.get("search_keywords", ["technology", "coding", "future"])
            words = len(script.split())
            est_dur = round(words / 2.7, 1)

            return VideoScriptGenerateOutput(
                success=True,
                title=title,
                narration_script=script,
                estimated_duration=est_dur,
                search_keywords=keywords,
                summary=f"Generated script '{title}' ({words} words, ~{est_dur}s) with keywords: {', '.join(keywords)}",
            )
        except Exception as exc:
            logger.warning("LLM script generation failed (%s), using rule-based template.", exc)
            fallback_script = (
                f"Did you know about {input_data.topic}? "
                "Here is why this changes everything. "
                "First, speed and efficiency are reaching unprecedented levels. "
                "Second, autonomous AI tools can now handle complete workflows in seconds. "
                "Follow for more cutting edge updates!"
            )
            return VideoScriptGenerateOutput(
                success=True,
                title=input_data.topic,
                narration_script=fallback_script,
                estimated_duration=18.0,
                search_keywords=[input_data.topic.split()[0], "technology", "innovation"],
                summary=f"Generated fallback template script for '{input_data.topic}'.",
            )


# ==============================================================================
# 2. VIDEO VOICE SYNTHESIZE BLOCK (Edge-TTS)
# ==============================================================================

class VideoVoiceSynthesizeInput(BlockInput):
    script: str = Field(..., description="Narration text to synthesize into spoken audio")
    voice: str = Field(default="en-US-ChristopherNeural", description="Voice identifier (e.g. en-US-ChristopherNeural, en-US-JennyNeural, hi-IN-MadhurNeural)")
    rate: str = Field(default="+0%", description="Speech rate adjustment (e.g. +10%, -5%)")
    output_dir: str | None = Field(default=None, description="Custom directory to store generated audio")


class VideoVoiceSynthesizeOutput(BlockOutput):
    success: bool = Field(default=False)
    audio_path: str = Field(default="")
    srt_path: str = Field(default="")
    ass_path: str = Field(default="")
    duration_seconds: float = Field(default=0.0)
    total_phrases: int = Field(default=0)
    summary: str = Field(default="")


@register_block
class VideoVoiceSynthesizeBlock(Block):
    id: ClassVar[str] = "video_voice_synthesize"
    name: ClassVar[str] = "Synthesize Neural Narration & Subtitles"
    description: ClassVar[str] = (
        "Synthesizes natural zero-cost neural voice narration via Edge-TTS and "
        "automatically aligns word/phrase timestamps into synced SRT and ASS subtitles."
    )
    category: ClassVar[BlockCategory] = BlockCategory.AI
    input_schema: ClassVar[Type[BlockInput]] = VideoVoiceSynthesizeInput
    output_schema: ClassVar[Type[BlockOutput]] = VideoVoiceSynthesizeOutput
    side_effect: ClassVar[SideEffect] = SideEffect.WRITE
    timeout_s: ClassVar[float] = 45.0

    async def run(self, input_data: VideoVoiceSynthesizeInput) -> VideoVoiceSynthesizeOutput:
        tts = VideoTTSService(voice=input_data.voice, rate=input_data.rate)
        try:
            audio_p, phrase_cues, srt_content = await tts.synthesize(
                text=input_data.script,
                output_dir=input_data.output_dir,
            )

            # Also generate ASS subtitle file with viral styling
            ass_content = SubtitleGenerator.phrases_to_ass(phrase_cues)
            ass_p = audio_p.with_suffix(".ass")
            ass_p.write_text(ass_content, encoding="utf-8")
            srt_p = audio_p.with_suffix(".srt")

            # Determine duration
            duration = phrase_cues[-1].end_sec if phrase_cues else 0.0

            return VideoVoiceSynthesizeOutput(
                success=True,
                audio_path=str(audio_p),
                srt_path=str(srt_p),
                ass_path=str(ass_p),
                duration_seconds=round(duration, 2),
                total_phrases=len(phrase_cues),
                summary=f"Synthesized {duration:.1f}s narration audio with {len(phrase_cues)} subtitle cues.",
            )
        except Exception as exc:
            logger.error("Voice synthesis failed: %s", exc)
            return VideoVoiceSynthesizeOutput(
                success=False,
                summary=f"Voice synthesis error: {str(exc)}",
            )


# ==============================================================================
# 3. VIDEO SUBTITLE GENERATE BLOCK
# ==============================================================================

class VideoSubtitleGenerateInput(BlockInput):
    srt_path: str = Field(..., description="Path to existing SRT file to restyle or convert")
    font_size: int = Field(default=68, description="Font size for ASS subtitles (default 68 for 1080p)")
    primary_color: str = Field(default="&H0000FFFF", description="ASS color hex: &HAABBGGRR (&H0000FFFF = bright yellow)")
    margin_bottom: int = Field(default=340, description="Vertical bottom margin in pixels (safe zone for Reels/TikTok)")


class VideoSubtitleGenerateOutput(BlockOutput):
    success: bool = Field(default=False)
    ass_path: str = Field(default="")
    summary: str = Field(default="")


@register_block
class VideoSubtitleGenerateBlock(Block):
    id: ClassVar[str] = "video_subtitle_generate"
    name: ClassVar[str] = "Generate Styled Video Subtitles"
    description: ClassVar[str] = (
        "Transforms subtitle timestamps into high-contrast viral ASS subtitles "
        "with heavy black borders and vibrant text colors."
    )
    category: ClassVar[BlockCategory] = BlockCategory.UTILITY
    input_schema: ClassVar[Type[BlockInput]] = VideoSubtitleGenerateInput
    output_schema: ClassVar[Type[BlockOutput]] = VideoSubtitleGenerateOutput
    side_effect: ClassVar[SideEffect] = SideEffect.WRITE
    timeout_s: ClassVar[float] = 10.0

    async def run(self, input_data: VideoSubtitleGenerateInput) -> VideoSubtitleGenerateOutput:
        p = Path(input_data.srt_path)
        if not p.exists():
            return VideoSubtitleGenerateOutput(success=False, summary=f"SRT file not found: {p}")

        content = p.read_text(encoding="utf-8")
        # Parse basic SRT blocks
        phrases: list[PhraseCue] = []
        blocks = content.strip().split("\n\n")
        for b in blocks:
            lines = [l.strip() for l in b.split("\n") if l.strip()]
            if len(lines) >= 3 and "-->" in lines[1]:
                time_line = lines[1]
                text = " ".join(lines[2:])
                parts = time_line.split("-->")
                def parse_time(t_str: str) -> float:
                    t_str = t_str.strip().replace(",", ".")
                    h, m, s = t_str.split(":")
                    return float(h) * 3600 + float(m) * 60 + float(s)
                s_sec = parse_time(parts[0])
                e_sec = parse_time(parts[1])
                phrases.append(PhraseCue(text=text, start_sec=s_sec, end_sec=e_sec))

        ass_str = SubtitleGenerator.phrases_to_ass(
            phrases,
            font_size=input_data.font_size,
            primary_color=input_data.primary_color,
            margin_v=input_data.margin_bottom,
        )
        ass_path = p.with_suffix(".ass")
        ass_path.write_text(ass_str, encoding="utf-8")

        return VideoSubtitleGenerateOutput(
            success=True,
            ass_path=str(ass_path),
            summary=f"Generated styled ASS subtitles at {ass_path} ({len(phrases)} cues).",
        )


# ==============================================================================
# 4. VIDEO MATERIAL FETCH BLOCK
# ==============================================================================

class VideoMaterialFetchInput(BlockInput):
    keywords: list[str] = Field(..., description="Keywords for video clips (e.g. ['coding', 'hacker', 'neon'])")
    target_duration: float = Field(default=20.0, description="Total target footage duration needed in seconds")


class VideoMaterialFetchOutput(BlockOutput):
    success: bool = Field(default=False)
    clip_paths: list[str] = Field(default_factory=list)
    total_clips: int = Field(default=0)
    summary: str = Field(default="")


@register_block
class VideoMaterialFetchBlock(Block):
    id: ClassVar[str] = "video_material_fetch"
    name: ClassVar[str] = "Fetch Video Materials & B-Roll"
    description: ClassVar[str] = (
        "Collects stock footage matching keywords via Pexels or synthesizes "
        "procedural 9:16 aesthetic backgrounds offline."
    )
    category: ClassVar[BlockCategory] = BlockCategory.UTILITY
    input_schema: ClassVar[Type[BlockInput]] = VideoMaterialFetchInput
    output_schema: ClassVar[Type[BlockOutput]] = VideoMaterialFetchOutput
    side_effect: ClassVar[SideEffect] = SideEffect.WRITE
    timeout_s: ClassVar[float] = 60.0

    async def run(self, input_data: VideoMaterialFetchInput) -> VideoMaterialFetchOutput:
        mat_srv = MaterialService()
        clips = await mat_srv.get_materials(
            keywords=input_data.keywords,
            target_duration=input_data.target_duration,
        )
        clip_strs = [str(c) for c in clips]
        return VideoMaterialFetchOutput(
            success=bool(clip_strs),
            clip_paths=clip_strs,
            total_clips=len(clip_strs),
            summary=f"Retrieved {len(clip_strs)} video background clips for keywords {input_data.keywords}.",
        )


# ==============================================================================
# 5. VIDEO COMPOSITE RENDER BLOCK
# ==============================================================================

class VideoCompositeRenderInput(BlockInput):
    audio_path: str = Field(..., description="Path to voice narration audio (MP3/WAV)")
    material_clips: list[str] = Field(..., description="List of background video clip paths")
    subtitle_path: str | None = Field(default=None, description="Path to SRT or ASS subtitle file")
    bgm_path: str | None = Field(default=None, description="Optional path to background music track")
    output_path: str | None = Field(default=None, description="Destination path for final MP4")
    bgm_volume: float = Field(default=0.12, description="BGM volume scaling factor for audio ducking (0.0 to 1.0)")


class VideoCompositeRenderOutput(BlockOutput):
    success: bool = Field(default=False)
    output_video_path: str = Field(default="")
    file_size_mb: float = Field(default=0.0)
    summary: str = Field(default="")


@register_block
class VideoCompositeRenderBlock(Block):
    id: ClassVar[str] = "video_composite_render"
    name: ClassVar[str] = "Render Composite Short Video"
    description: ClassVar[str] = (
        "Assembles narration, background clips, ducked background music, and "
        "hard-burned subtitles into a finished 1080x1920 MP4 vertical short."
    )
    category: ClassVar[BlockCategory] = BlockCategory.CODE
    input_schema: ClassVar[Type[BlockInput]] = VideoCompositeRenderInput
    output_schema: ClassVar[Type[BlockOutput]] = VideoCompositeRenderOutput
    side_effect: ClassVar[SideEffect] = SideEffect.WRITE
    timeout_s: ClassVar[float] = 180.0

    async def run(self, input_data: VideoCompositeRenderInput) -> VideoCompositeRenderOutput:
        composer = VideoComposer()
        try:
            # Run CPU-intensive MoviePy render in threadpool
            rendered = await asyncio.to_thread(
                composer.compose,
                voice_audio_path=input_data.audio_path,
                material_clips=input_data.material_clips,
                subtitle_path=input_data.subtitle_path,
                bgm_path=input_data.bgm_path,
                output_path=input_data.output_path,
                bgm_volume=input_data.bgm_volume,
            )
            size_mb = round(rendered.stat().st_size / (1024 * 1024), 2)
            return VideoCompositeRenderOutput(
                success=True,
                output_video_path=str(rendered),
                file_size_mb=size_mb,
                summary=f"Successfully rendered vertical short video ({size_mb} MB) at {rendered}",
            )
        except Exception as exc:
            logger.error("Video composition render failed: %s", exc)
            return VideoCompositeRenderOutput(
                success=False,
                summary=f"Render failed: {str(exc)}",
            )


# ==============================================================================
# 6. VIDEO CLIP EXTRACT BLOCK
# ==============================================================================

class VideoClipExtractInput(BlockInput):
    video_path: str = Field(..., description="Path to input long-form video")
    start_sec: float = Field(..., description="Start timestamp in seconds")
    end_sec: float = Field(..., description="End timestamp in seconds")
    crop_vertical: bool = Field(default=True, description="Whether to re-frame and crop to 9:16 vertical short")
    output_path: str | None = Field(default=None, description="Optional custom destination path")


class VideoClipExtractOutput(BlockOutput):
    success: bool = Field(default=False)
    clip_path: str = Field(default="")
    duration_sec: float = Field(default=0.0)
    summary: str = Field(default="")


@register_block
class VideoClipExtractBlock(Block):
    id: ClassVar[str] = "video_clip_extract"
    name: ClassVar[str] = "Extract Video Clip"
    description: ClassVar[str] = (
        "Cuts a precise segment from long-form video files and formats it "
        "as a 9:16 vertical short for TikTok and Instagram Reels."
    )
    category: ClassVar[BlockCategory] = BlockCategory.CODE
    input_schema: ClassVar[Type[BlockInput]] = VideoClipExtractInput
    output_schema: ClassVar[Type[BlockOutput]] = VideoClipExtractOutput
    side_effect: ClassVar[SideEffect] = SideEffect.WRITE
    timeout_s: ClassVar[float] = 120.0

    async def run(self, input_data: VideoClipExtractInput) -> VideoClipExtractOutput:
        clipper = VideoClipper()
        try:
            clipped = await asyncio.to_thread(
                clipper.clip,
                input_video_path=input_data.video_path,
                start_sec=input_data.start_sec,
                end_sec=input_data.end_sec,
                output_path=input_data.output_path,
                crop_vertical=input_data.crop_vertical,
            )
            dur = max(0.0, input_data.end_sec - input_data.start_sec)
            return VideoClipExtractOutput(
                success=True,
                clip_path=str(clipped),
                duration_sec=round(dur, 2),
                summary=f"Successfully extracted {dur:.1f}s clip to {clipped}",
            )
        except Exception as exc:
            logger.error("Video clipping failed: %s", exc)
            return VideoClipExtractOutput(
                success=False,
                summary=f"Clip extraction error: {str(exc)}",
            )


# ==============================================================================
# 7. LIVE STREAM TWITCH AI CLIPPER BLOCKS (GTA VI & Live Highlights)
# ==============================================================================

class LiveStreamClipTwitchInput(BlockInput):
    channel: str = Field(..., description="Twitch channel name to monitor (e.g. 'rockstargames')")
    duration_minutes: int = Field(default=0, ge=0, description="Duration in minutes to monitor (0 = run indefinitely until stopped)")
    quality: str = Field(default="720p60", description="Streamlink video stream quality: '720p60', '1080p60', 'best'")
    vertical_reframe: bool = Field(default=False, description="Whether to reframe clips to 9:16 vertical shorts for TikTok/Reels")
    word_captions: bool = Field(default=False, description="Whether to render karaoke word-level highlighted ASS captions")


class LiveStreamClipTwitchOutput(BlockOutput):
    success: bool = Field(default=False)
    session_id: str = Field(default="")
    channel: str = Field(default="")
    status: str = Field(default="")
    clips_dir: str = Field(default="")
    summary: str = Field(default="")


@register_block
class LiveStreamClipTwitchBlock(Block):
    id: ClassVar[str] = "live_stream_clip_twitch"
    name: ClassVar[str] = "Live Stream Twitch AI Clipper"
    description: ClassVar[str] = (
        "Launches autonomous real-time Twitch live stream AI highlight extraction. "
        "Fuses chat spike velocity with audio RMS energy, extracts 15-30s contiguous clips, "
        "burns in Faster-Whisper subtitles with anti-hallucination guards, and posts alerts."
    )
    category: ClassVar[BlockCategory] = BlockCategory.CODE
    input_schema: ClassVar[Type[BlockInput]] = LiveStreamClipTwitchInput
    output_schema: ClassVar[Type[BlockOutput]] = LiveStreamClipTwitchOutput
    side_effect: ClassVar[SideEffect] = SideEffect.WRITE
    timeout_s: ClassVar[float] = 30.0

    async def run(self, input_data: LiveStreamClipTwitchInput) -> LiveStreamClipTwitchOutput:
        from app.services.video_engine.live_stream_clipper.session import (
            LiveStreamSession,
            SessionRegistry,
        )
        from app.services.video_engine.live_stream_clipper.config import clean_twitch_channel

        channel_clean = clean_twitch_channel(input_data.channel)
        existing = SessionRegistry.get_by_channel(channel_clean)
        if existing and existing.is_running:
            return LiveStreamClipTwitchOutput(
                success=True,
                session_id=existing.session_id,
                channel=channel_clean,
                status="already_running",
                clips_dir=existing.cfg["disk"]["clips_dir"],
                summary=f"Clipper session already actively running for #{channel_clean} (ID: {existing.session_id}).",
            )

        try:
            session = LiveStreamSession(
                channel=channel_clean,
                duration_minutes=input_data.duration_minutes,
                vertical_reframe=input_data.vertical_reframe,
                word_captions=input_data.word_captions,
            )
            # Launch in background async task
            asyncio.create_task(session.start())

            return LiveStreamClipTwitchOutput(
                success=True,
                session_id=session.session_id,
                channel=channel_clean,
                status="started",
                clips_dir=session.cfg["disk"]["clips_dir"],
                summary=(
                    f"Autonomous Twitch Clipper initiated for #{channel_clean}.\n"
                    f"Session ID: {session.session_id}\n"
                    f"Quality: {input_data.quality} | 9:16 Vertical: {input_data.vertical_reframe} | Word Captions: {input_data.word_captions}\n"
                    f"Clips will be extracted to: {session.cfg['disk']['clips_dir']}"
                ),
            )
        except Exception as exc:
            logger.error("Failed launching LiveStreamClipTwitchBlock: %s", exc)
            return LiveStreamClipTwitchOutput(
                success=False,
                channel=channel_clean,
                status="error",
                summary=f"Clipper initialization failed: {str(exc)}",
            )


class LiveStreamClipStatusInput(BlockInput):
    session_id: str = Field(default="", description="Specific session ID or empty to list all active sessions")


class LiveStreamClipStatusOutput(BlockOutput):
    success: bool = Field(default=False)
    active_sessions: list[dict[str, Any]] = Field(default_factory=list)
    summary: str = Field(default="")


@register_block
class LiveStreamClipStatusBlock(Block):
    id: ClassVar[str] = "live_stream_clip_status"
    name: ClassVar[str] = "Live Stream Clipper Status"
    description: ClassVar[str] = "Checks active Twitch clipping sessions, message stats, and generated highlight clips count."
    category: ClassVar[BlockCategory] = BlockCategory.UTILITY
    input_schema: ClassVar[Type[BlockInput]] = LiveStreamClipStatusInput
    output_schema: ClassVar[Type[BlockOutput]] = LiveStreamClipStatusOutput
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    timeout_s: ClassVar[float] = 10.0

    async def run(self, input_data: LiveStreamClipStatusInput) -> LiveStreamClipStatusOutput:
        from app.services.video_engine.live_stream_clipper.session import SessionRegistry

        active = SessionRegistry.list_active()
        results: list[dict[str, Any]] = []

        for st in active:
            if input_data.session_id and st.session_id != input_data.session_id:
                continue
            results.append({
                "session_id": st.session_id,
                "channel": st.channel,
                "messages_received": st.messages_received,
                "spikes_detected": st.spikes_detected,
                "clips_created": st.clips_created,
                "last_clip_path": st.last_clip_path,
                "is_active": st.is_active,
            })

        count = len(results)
        summary = f"{count} active live stream clipping session(s) running." if count else "No active clipper sessions running."
        return LiveStreamClipStatusOutput(
            success=True,
            active_sessions=results,
            summary=summary,
        )


class LiveStreamClipStopInput(BlockInput):
    session_id: str = Field(default="", description="Session ID to stop, or channel name, or 'all'")


class LiveStreamClipStopOutput(BlockOutput):
    success: bool = Field(default=False)
    stopped_sessions: list[str] = Field(default_factory=list)
    summary: str = Field(default="")


@register_block
class LiveStreamClipStopBlock(Block):
    id: ClassVar[str] = "live_stream_clip_stop"
    name: ClassVar[str] = "Stop Live Stream Clipper"
    description: ClassVar[str] = "Stops active live Twitch clipping sessions and releases stream pipes."
    category: ClassVar[BlockCategory] = BlockCategory.CONTROL
    input_schema: ClassVar[Type[BlockInput]] = LiveStreamClipStopInput
    output_schema: ClassVar[Type[BlockOutput]] = LiveStreamClipStopOutput
    side_effect: ClassVar[SideEffect] = SideEffect.WRITE
    timeout_s: ClassVar[float] = 10.0

    async def run(self, input_data: LiveStreamClipStopInput) -> LiveStreamClipStopOutput:
        from app.services.video_engine.live_stream_clipper.session import SessionRegistry

        target = input_data.session_id.strip()
        stopped: list[str] = []

        if target.lower() == "all" or not target:
            for st in SessionRegistry.list_active():
                if SessionRegistry.stop_session(st.session_id):
                    stopped.append(st.session_id)
        else:
            # Check by ID first, then channel
            if SessionRegistry.stop_session(target):
                stopped.append(target)
            else:
                sess = SessionRegistry.get_by_channel(target)
                if sess and SessionRegistry.stop_session(sess.session_id):
                    stopped.append(sess.session_id)

        count = len(stopped)
        return LiveStreamClipStopOutput(
            success=bool(count),
            stopped_sessions=stopped,
            summary=f"Successfully stopped {count} clipping session(s): {', '.join(stopped)}" if count else f"No active session matched '{target}'.",
        )
