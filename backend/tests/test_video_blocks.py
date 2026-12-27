"""Unit tests for ClipDot & MoneyPrinterTurbo video generation blocks."""
from __future__ import annotations

from pathlib import Path
import tempfile
import pytest

from unittest.mock import patch, AsyncMock
from app.blocks._base import BlockRegistry
from app.blocks.video_blocks import (
    VideoScriptGenerateBlock,
    VideoScriptGenerateInput,
    VideoVoiceSynthesizeBlock,
    VideoVoiceSynthesizeInput,
    VideoSubtitleGenerateBlock,
    VideoSubtitleGenerateInput,
    VideoMaterialFetchBlock,
    VideoMaterialFetchInput,
    VideoCompositeRenderBlock,
    VideoCompositeRenderInput,
    VideoClipExtractBlock,
    VideoClipExtractInput,
)
from app.services.dots_engine import classify_intent, DOTS
from app.services.video_engine.subtitles import SubtitleGenerator
from app.services.video_engine.tts_service import PhraseCue


@pytest.mark.asyncio
async def test_video_blocks_registered():
    """Verify all 6 video blocks are properly registered in BlockRegistry."""
    expected_ids = [
        "video_script_generate",
        "video_voice_synthesize",
        "video_subtitle_generate",
        "video_material_fetch",
        "video_composite_render",
        "video_clip_extract",
    ]
    for b_id in expected_ids:
        block = BlockRegistry.get(b_id)
        assert block is not None, f"Block {b_id} not registered"


@pytest.mark.asyncio
async def test_video_script_generate_mock_llm():
    """Test script generation parses JSON LLM response into hook, script, and keywords."""
    block = VideoScriptGenerateBlock()
    mock_json = '{"title": "5 Python Secrets", "narration_script": "Did you know Python has secret features? Here is the truth.", "search_keywords": ["python", "code"]}'
    with patch("app.blocks.video_blocks.call_llm", new=AsyncMock(return_value=mock_json)):
        inp = VideoScriptGenerateInput(
            topic="5 Python Secrets",
            target_duration_seconds=15,
        )
        out = await block.run(inp)
        assert out.success is True
        assert out.title == "5 Python Secrets"
        assert "secret features" in out.narration_script
        assert "python" in out.search_keywords
        assert out.estimated_duration > 0.0


@pytest.mark.asyncio
async def test_video_script_generate_fallback():
    """Test script generation fallback produces structured hook, script, and keywords on LLM error."""
    block = VideoScriptGenerateBlock()
    with patch("app.blocks.video_blocks.call_llm", side_effect=RuntimeError("Ollama offline")):
        inp = VideoScriptGenerateInput(
            topic="5 reasons to learn Python in 2026",
            target_duration_seconds=20,
        )
        out = await block.run(inp)
        assert out.success is True
        assert len(out.narration_script) > 10
        assert len(out.search_keywords) >= 1
        assert out.estimated_duration > 0.0


@pytest.mark.asyncio
async def test_video_voice_synthesis_and_subtitles():
    """Test procedural/Edge-TTS speech synthesis outputs valid audio and timed subtitles."""
    block = VideoVoiceSynthesizeBlock()
    with tempfile.TemporaryDirectory() as tmp_dir:
        inp = VideoVoiceSynthesizeInput(
            script="Welcome to autonomous video automation. This short is generated end to end.",
            output_dir=tmp_dir,
        )
        out = await block.run(inp)
        assert out.success is True
        assert Path(out.audio_path).exists()
        assert Path(out.srt_path).exists()
        assert Path(out.ass_path).exists()
        assert out.duration_seconds > 0.0
        assert out.total_phrases >= 1


def test_subtitle_ass_generation():
    """Test ASS format styling conforms to high-contrast viral standards."""
    phrases = [
        PhraseCue(text="THIS IS A TEST", start_sec=0.0, end_sec=1.5),
        PhraseCue(text="VIRAL REEL SHORT", start_sec=1.5, end_sec=3.0),
    ]
    ass_text = SubtitleGenerator.phrases_to_ass(phrases, font_size=60)
    assert "[Script Info]" in ass_text
    assert "Style: ViralStyle" in ass_text
    assert "THIS IS A TEST" in ass_text
    assert "VIRAL REEL SHORT" in ass_text


@pytest.mark.asyncio
async def test_material_fetch_procedural_background():
    """Test procedural background generator produces a valid 9:16 MP4 video loop."""
    block = VideoMaterialFetchBlock()
    inp = VideoMaterialFetchInput(
        keywords=["cyberpunk", "neon"],
        target_duration=1.0,
    )
    out = await block.run(inp)
    assert out.success is True
    assert len(out.clip_paths) >= 1
    clip_p = Path(out.clip_paths[0])
    assert clip_p.exists()
    assert clip_p.stat().st_size > 0


@pytest.mark.asyncio
async def test_dot_routing_to_clip():
    """Verify intent routing directs video generation and clipping tasks to ClipDot."""
    assert await classify_intent("/clip make a reel on AI") == "clip"
    assert await classify_intent("/video 3 tools for developers") == "clip"
    assert await classify_intent("/moneyprinter") == "clip"
    assert await classify_intent("can you generate a short video on python?") == "clip"
    assert await classify_intent("cut this video into clips") == "clip"
    assert "clip" in DOTS
    assert "video_script_generate" in DOTS["clip"].block_ids
