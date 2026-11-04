"""Verification Test Suite for Autonomous InstagramDot and Blocks.

Verifies:
1. InstagramDot specification & registration in DOTS
2. All 6 Instagram blocks registered in BlockRegistry with proper schemas
3. Fast-path routing accuracy for Instagram queries
4. Deterministic engine tools:
   - Hook scoring & ranking (hookscore)
   - Script beat timing & pacing analysis (beats)
   - Caption linting & feed truncation preview (caption)
   - Copy humanization & slop removal (humanize & slop.json)
   - Profile rubric scoring out of 100 points
5. End-to-end execution of InstagramDot via execute_dot
"""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, patch

from app.blocks._base import BlockRegistry
from app.blocks.instagram_blocks import (
    IGHumanizeTextBlock,
    IGHumanizeTextInput,
    IGLintCaptionBlock,
    IGLintCaptionInput,
    IGScoreHookBlock,
    IGScoreHookInput,
    IGScoreProfileBlock,
    IGScoreProfileInput,
    IGScriptBeatsBlock,
    IGScriptBeatsInput,
)
from app.database import init_db
from app.services.dots_engine import (
    DOTS,
    classify_intent,
    execute_dot,
)


def test_instagram_dot_specification():
    """Verify InstagramDot is properly registered in DOTS with required block permissions."""
    assert "instagram" in DOTS, "InstagramDot must be registered in DOTS"
    dot = DOTS["instagram"]
    assert "InstagramDot" in dot.title
    assert len(dot.persona) > 50
    assert dot.name == "instagram"

    expected_blocks = [
        "ig_score_hook",
        "ig_script_beats",
        "ig_lint_caption",
        "ig_humanize_text",
        "ig_score_profile",
        "ig_generate_content",
    ]
    for b_id in expected_blocks:
        assert b_id in dot.block_ids, f"Block {b_id} must be in InstagramDot block_ids"
        assert BlockRegistry.get(b_id) is not None, f"Block {b_id} must be in BlockRegistry"


@pytest.mark.asyncio
async def test_instagram_fast_path_routing():
    """Verify natural language user prompts route directly to InstagramDot."""
    test_prompts = [
        ("Score these three reel hooks for my Instagram account", "instagram"),
        ("Calculate the beat sheet timecodes for this 30s reel script", "instagram"),
        ("Lint my Instagram caption and check the 125 char feed limit", "instagram"),
        ("Write a 10 slide carousel for an agency owner", "instagram"),
        ("Audit my Instagram bio and profile rubric", "instagram"),
        ("Send an ig_reel idea about Python automation", "instagram"),
    ]
    for prompt, expected in test_prompts:
        matched = await classify_intent(prompt)
        assert matched == expected, f"Prompt '{prompt}' classified as '{matched}', expected '{expected}'"


@pytest.mark.asyncio
async def test_ig_score_hook_block():
    """Test hook scoring block against strong hooks and dealbreaker hooks."""
    block = IGScoreHookBlock()
    hooks = [
        "I lost $18,000 because of one missing contract clause.",
        "Stop scrolling if you want to grow on Instagram 🔥",
        "Hey guys, today I want to share some automation tips.",
    ]
    out = await block.run(IGScoreHookInput(hooks=hooks))
    assert out.best_hook != ""
    assert out.best_score > 70.0
    assert len(out.ranked_hooks) == 3

    # The first hook has numbers and tension ($18,000 lost), should be #1
    assert "18,000" in out.best_hook

    # Check dealbreakers flagged
    weak_hooks = [h for h in out.ranked_hooks if "Stop scrolling" in h["hook"]]
    assert len(weak_hooks) == 1
    assert len(weak_hooks[0]["flags"]) > 0


@pytest.mark.asyncio
async def test_ig_script_beats_block():
    """Test script beats calculator for timecodes and pacing warnings."""
    block = IGScriptBeatsBlock()
    script = (
        "I lost $18,000 because of one missing contract clause.\n"
        "Here is the exact line I put in every agreement now.\n"
        "Section 4: Payment on delivery, not on client approval.\n"
        "Approval is a feeling. Delivery is a calendar date.\n"
        "That one word change saved me $18,000 this year."
    )
    out = await block.run(IGScriptBeatsInput(script=script, target_seconds=25.0, wpm=165))
    assert out.total_words > 20
    assert out.total_duration_seconds > 0.0
    assert len(out.beats) == 5
    assert out.beats[0]["role"] == "HOOK"
    assert out.beats[-1]["role"] == "CTA"
    assert out.has_loop is True  # repeats $18,000 in CTA


@pytest.mark.asyncio
async def test_ig_lint_caption_block():
    """Test caption linter for 125 char preview and hashtag compliance."""
    block = IGLintCaptionBlock()
    valid_caption = (
        "Most agencies lose $20k a year on manual lead follow-ups. Here is the n8n system we use to fix it.\n\n"
        "Comment SYSTEM and I will DM you the template.\n\n"
        "#aiautomation #n8n #agencygrowth #b2b #workflow"
    )
    out = await block.run(IGLintCaptionInput(caption=valid_caption, keywords=["n8n"]))
    assert out.character_count > 0
    assert out.hashtag_count == 5
    assert out.hashtag_compliant is True
    assert "comment a keyword" in out.asks_detected
    assert len(out.feed_preview_125) <= 125

    # Test failure case: 7 hashtags and filler tag
    bad_caption = valid_caption + " #viral #fyp"
    out_bad = await block.run(IGLintCaptionInput(caption=bad_caption))
    assert out_bad.hashtag_compliant is False
    assert len(out_bad.issues) > 0


@pytest.mark.asyncio
async def test_ig_humanize_text_block():
    """Test humanizer removes em dashes, invisible tags, and slop vocabulary."""
    block = IGHumanizeTextBlock()
    slop_text = (
        "In a world where automation is a game-changer—we can unlock unprecedented growth. "
        "Let us dive deep into the tapestry of AI."
    )
    out = await block.run(IGHumanizeTextInput(text=slop_text))
    # Em dash should be normalized
    assert "—" not in out.cleaned_text
    # Slop words replaced or flagged
    assert len(out.structural_tells) > 0


@pytest.mark.asyncio
async def test_ig_score_profile_block():
    """Test profile rubric scoring out of 100 points."""
    block = IGScoreProfileBlock()
    out = await block.run(
        IGScoreProfileInput(
            name_field="Mohd Ashfaq | AI Automation",
            handle="ashfaq_ai",
            bio="We build custom AI agents that eliminate manual operations for B2B founders.\n$1M+ client revenue automated.\nBook a scoping call below 👇",
            link="https://faltu.agency",
            highlights_count=5,
            has_pinned_three=True,
        )
    )
    assert out.overall_score >= 80
    assert out.grade in ["A", "B"]


@pytest.mark.asyncio
async def test_execute_instagram_dot_react():
    """Verify InstagramDot executes inside the ReAct agent runner with memory isolation."""
    await init_db()

    with patch("app.services.dots_engine.run_react_agent", new=AsyncMock(return_value="Reel hook score is 85.6 STRONG.")) as mock_agent:
        title, resp = await execute_dot(
            dot_name="instagram",
            base_session_id="tg_test_ig",
            user_message="Score this reel hook: I lost $18,000 on one missing contract.",
        )
        assert "InstagramDot" in title
        assert "85.6 STRONG" in resp
        assert mock_agent.called
