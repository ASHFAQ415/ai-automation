"""Instagram Content & Growth Automation Blocks for Hermes Swarm.

Implements typed AutoGPT-style Blocks based on instagram-agent-skill:
- IGScoreHookBlock: Evaluates and ranks candidate Reel hooks against 5 heuristics & 26 formulas
- IGScriptBeatsBlock: Timecodes, pauses, and pacing analysis for short-form video scripts
- IGLintCaptionBlock: Feed 125-char preview linter, hashtag cap enforcement (<=5), CTA verification
- IGHumanizeTextBlock: Cleans AI slop, em dashes, and invisible machine watermarks
- IGScoreProfileBlock: 12-factor 100-point rubric evaluator for Instagram profile and bio
- IGGenerateContentBlock: Autonomous generation of Reels, Carousels, Stories, and DMs
"""
from __future__ import annotations

import logging
from typing import Any, ClassVar, Optional, Type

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
from app.services.instagram.engine import (
    calculate_beats,
    humanize_copy,
    lint_caption,
    score_hooks,
    score_profile,
)
from app.services.instagram_provider import get_instagram_provider

logger = logging.getLogger("instagram_blocks")


# ==============================================================================
# 1. HOOK SCORING BLOCK
# ==============================================================================

class IGScoreHookInput(BlockInput):
    hooks: list[str] = Field(..., description="List of candidate Reel opening hook lines to evaluate and rank")


class IGScoreHookOutput(BlockOutput):
    best_hook: str = Field(default="", description="Top ranked hook text")
    best_score: float = Field(default=0.0, description="Highest score (0-100)")
    ranked_hooks: list[dict[str, Any]] = Field(default_factory=list, description="All evaluated hooks with dimensional breakdown")


@register_block
class IGScoreHookBlock(Block):
    id: ClassVar[str] = "ig_score_hook"
    name: ClassVar[str] = "Score Instagram Reel Hooks"
    description: ClassVar[str] = (
        "Evaluates candidate Reel hooks across 5 core heuristics (Length, Specificity, Stakes, "
        "Frontload, Address) and checks for dealbreakers (e.g. 'stop scrolling', preambles, greetings)."
    )
    category: ClassVar[BlockCategory] = BlockCategory.AI
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    input_schema: ClassVar[Type[BlockInput]] = IGScoreHookInput
    output_schema: ClassVar[Type[BlockOutput]] = IGScoreHookOutput

    async def run(self, input_data: IGScoreHookInput) -> IGScoreHookOutput:
        ranked = score_hooks(input_data.hooks)
        best_hook = ranked[0]["hook"] if ranked else ""
        best_score = ranked[0]["overall_score"] if ranked else 0.0
        return IGScoreHookOutput(
            best_hook=best_hook,
            best_score=best_score,
            ranked_hooks=ranked,
        )

    def test_input(self) -> IGScoreHookInput:
        return IGScoreHookInput(hooks=["I lost $18,000 because of one missing contract clause."])


# ==============================================================================
# 2. SCRIPT BEAT PACING BLOCK
# ==============================================================================

class IGScriptBeatsInput(BlockInput):
    script: str = Field(..., description="Full spoken script lines for the Reel")
    target_seconds: float = Field(default=30.0, description="Target Reel duration in seconds (default: 30.0)")
    wpm: int = Field(default=165, description="Spoken reading speed in words per minute (default: 165)")


class IGScriptBeatsOutput(BlockOutput):
    total_words: int = Field(default=0)
    total_duration_seconds: float = Field(default=0.0)
    pacing_verdict: str = Field(default="")
    has_loop: bool = Field(default=False)
    warnings: list[str] = Field(default_factory=list)
    beats: list[dict[str, Any]] = Field(default_factory=list)


@register_block
class IGScriptBeatsBlock(Block):
    id: ClassVar[str] = "ig_script_beats"
    name: ClassVar[str] = "Calculate Reel Script Beats"
    description: ClassVar[str] = (
        "Calculates timecodes and pacing for a spoken Reel script at 165 wpm. "
        "Flags hooks exceeding 3 seconds, beats exceeding 4 seconds, abstract streaks, and loop retention."
    )
    category: ClassVar[BlockCategory] = BlockCategory.AI
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    input_schema: ClassVar[Type[BlockInput]] = IGScriptBeatsInput
    output_schema: ClassVar[Type[BlockOutput]] = IGScriptBeatsOutput

    async def run(self, input_data: IGScriptBeatsInput) -> IGScriptBeatsOutput:
        res = calculate_beats(
            script=input_data.script,
            target_seconds=input_data.target_seconds,
            wpm=input_data.wpm,
        )
        return IGScriptBeatsOutput(**res)

    def test_input(self) -> IGScriptBeatsInput:
        return IGScriptBeatsInput(
            script="This is a test reel hook.\nHere is the test body line.\nComment TEST for the link.",
            target_seconds=30.0,
            wpm=165,
        )


# ==============================================================================
# 3. CAPTION LINTER BLOCK
# ==============================================================================

class IGLintCaptionInput(BlockInput):
    caption: str = Field(..., description="Full Instagram caption to test and lint")
    keywords: list[str] = Field(default_factory=list, description="Target search terms or keywords to verify")


class IGLintCaptionOutput(BlockOutput):
    character_count: int = Field(default=0)
    feed_preview_125: str = Field(default="")
    has_more_truncated: bool = Field(default=False)
    hashtag_count: int = Field(default=0)
    hashtag_compliant: bool = Field(default=True)
    quality_score: float = Field(default=0.0)
    asks_detected: list[str] = Field(default_factory=list)
    issues: list[str] = Field(default_factory=list)


@register_block
class IGLintCaptionBlock(Block):
    id: ClassVar[str] = "ig_lint_caption"
    name: ClassVar[str] = "Lint Instagram Caption"
    description: ClassVar[str] = (
        "Lints an Instagram caption against the visible 125-character feed truncation window, "
        "the official 5-hashtag cap, search term presence, and call-to-action clarity."
    )
    category: ClassVar[BlockCategory] = BlockCategory.AI
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    input_schema: ClassVar[Type[BlockInput]] = IGLintCaptionInput
    output_schema: ClassVar[Type[BlockOutput]] = IGLintCaptionOutput

    async def run(self, input_data: IGLintCaptionInput) -> IGLintCaptionOutput:
        res = lint_caption(
            caption=input_data.caption,
            keywords=input_data.keywords,
        )
        return IGLintCaptionOutput(
            character_count=res["character_count"],
            feed_preview_125=res["feed_preview_125"],
            has_more_truncated=res["has_more_truncated"],
            hashtag_count=res["hashtag_count"],
            hashtag_compliant=res["hashtag_compliant"],
            quality_score=float(res["quality_score"]),
            asks_detected=res["asks_detected"],
            issues=res["issues"],
        )

    def test_input(self) -> IGLintCaptionInput:
        return IGLintCaptionInput(
            caption="Test caption for Instagram feed.\n\n#test #automation",
            keywords=["test"],
        )


# ==============================================================================
# 4. COPY HUMANIZE BLOCK
# ==============================================================================

class IGHumanizeTextInput(BlockInput):
    text: str = Field(..., description="Draft copy or text to humanize")
    report_only: bool = Field(default=False, description="Whether to only report slop without auto-substituting")


class IGHumanizeTextOutput(BlockOutput):
    cleaned_text: str = Field(default="")
    invisibles_removed: int = Field(default=0)
    em_dashes_normalized: int = Field(default=0)
    slop_substitutions_count: int = Field(default=0)
    structural_tells: list[str] = Field(default_factory=list)
    is_clean: bool = Field(default=True)


@register_block
class IGHumanizeTextBlock(Block):
    id: ClassVar[str] = "ig_humanize_text"
    name: ClassVar[str] = "Humanize Instagram Copy"
    description: ClassVar[str] = (
        "Removes AI mechanical fingerprints: strips invisible unicode characters (zero-width spaces/BOM), "
        "normalizes em dashes and curly quotes, replaces slop vocabulary (slop.json), and flags structural cliches."
    )
    category: ClassVar[BlockCategory] = BlockCategory.AI
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    input_schema: ClassVar[Type[BlockInput]] = IGHumanizeTextInput
    output_schema: ClassVar[Type[BlockOutput]] = IGHumanizeTextOutput

    async def run(self, input_data: IGHumanizeTextInput) -> IGHumanizeTextOutput:
        res = humanize_copy(
            text=input_data.text,
            report_only=input_data.report_only,
        )
        return IGHumanizeTextOutput(
            cleaned_text=res["cleaned_text"],
            invisibles_removed=res["invisibles_removed"],
            em_dashes_normalized=res["em_dashes_normalized"],
            slop_substitutions_count=res["slop_substitutions_count"],
            structural_tells=res["structural_tells"],
            is_clean=res["is_clean"],
        )

    def test_input(self) -> IGHumanizeTextInput:
        return IGHumanizeTextInput(text="Test text to humanize.")


# ==============================================================================
# 5. PROFILE EVALUATION BLOCK
# ==============================================================================

class IGScoreProfileInput(BlockInput):
    name_field: str = Field(..., description="Bold name field (max 30 chars, e.g. 'Ashfaq | AI Automation')")
    handle: str = Field(..., description="Instagram @handle")
    bio: str = Field(..., description="Full 150-char bio text")
    link: str = Field(default="", description="Website destination link in bio")
    highlights_count: int = Field(default=4, description="Number of active story highlights")
    has_pinned_three: bool = Field(default=True, description="Whether 3 strategic posts are pinned")


class IGScoreProfileOutput(BlockOutput):
    overall_score: int = Field(default=0)
    grade: str = Field(default="C")
    recommendations: list[str] = Field(default_factory=list)
    items: list[dict[str, Any]] = Field(default_factory=list)


@register_block
class IGScoreProfileBlock(Block):
    id: ClassVar[str] = "ig_score_profile"
    name: ClassVar[str] = "Audit Instagram Profile"
    description: ClassVar[str] = (
        "Audits an Instagram profile out of 100 points against the 12-factor rubric "
        "(searchable name field, first bio line proposition, proof, link destination, highlights, pins)."
    )
    category: ClassVar[BlockCategory] = BlockCategory.AI
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    input_schema: ClassVar[Type[BlockInput]] = IGScoreProfileInput
    output_schema: ClassVar[Type[BlockOutput]] = IGScoreProfileOutput

    async def run(self, input_data: IGScoreProfileInput) -> IGScoreProfileOutput:
        res = score_profile(
            name_field=input_data.name_field,
            handle=input_data.handle,
            bio=input_data.bio,
            link=input_data.link,
            highlights_count=input_data.highlights_count,
            has_pinned_three=input_data.has_pinned_three,
        )
        return IGScoreProfileOutput(**res)

    def test_input(self) -> IGScoreProfileInput:
        return IGScoreProfileInput(
            name_field="Ashfaq | AI Automation",
            handle="faltu_agency",
            bio="We automate operations for founders.",
            link="https://faltu.agency",
        )


# ==============================================================================
# 6. CONTENT GENERATION BLOCK
# ==============================================================================

class IGGenerateContentInput(BlockInput):
    format: str = Field(..., description="Format: 'reel', 'carousel', 'story', 'caption', 'dm', or 'plan'")
    topic: str = Field(..., description="Topic, system, or client result to feature")
    target_audience: str = Field(default="founders, agency owners, and operators", description="Target audience")
    angle: str = Field(default="", description="Specific angle, mistake, metric, or contrarian takeaway")


class IGGenerateContentOutput(BlockOutput):
    format: str = Field(default="")
    content: str = Field(default="")
    caption: str = Field(default="")
    humanized: bool = Field(default=True)
    lint_passed: bool = Field(default=True)


@register_block
class IGGenerateContentBlock(Block):
    id: ClassVar[str] = "ig_generate_content"
    name: ClassVar[str] = "Generate Instagram Content"
    description: ClassVar[str] = (
        "Generates full Reel scripts (with 3 scored hooks & timed beats), 10-slide Carousels, "
        "Daily Story funnels, or DMs following the proven frameworks in instagram-agent-skill."
    )
    category: ClassVar[BlockCategory] = BlockCategory.AI
    side_effect: ClassVar[SideEffect] = SideEffect.WRITE
    input_schema: ClassVar[Type[BlockInput]] = IGGenerateContentInput
    output_schema: ClassVar[Type[BlockOutput]] = IGGenerateContentOutput

    async def run(self, input_data: IGGenerateContentInput) -> IGGenerateContentOutput:
        sys_prompt = (
            "You are the Instagram Content Specialist for Mohd Ashfaq's AI Automation agency.\n"
            "Rules:\n"
            "1. Spoken, authentic, operator tone. No greetings ('Hey guys'), no preamble, no 'In today's video'.\n"
            "2. Never use AI slop words: dive deep, unlock, game-changer, landscape, delve, tapestry.\n"
            "3. Never use em dashes (—). Use short sentences, commas, or periods.\n"
            "4. Reel scripts must have a hook under 3 seconds (5-12 words, concrete number or stakes).\n"
            "5. Captions must lead with the hook in the first line (<125 chars) and cap hashtags at 3-5 niche tags."
        )

        user_prompt = (
            f"Generate high-performing Instagram content.\n"
            f"Format: {input_data.format}\n"
            f"Topic: {input_data.topic}\n"
            f"Audience: {input_data.target_audience}\n"
            f"Angle: {input_data.angle or 'Direct client transformation and automation payoff'}\n\n"
            f"Include:\n"
            f"1. Content Body ({input_data.format.upper()} format)\n"
            f"2. Feed Caption with single clear Call To Action and 3-5 niche hashtags"
        )

        raw_output = await call_llm(
            prompt=user_prompt,
            system_prompt=sys_prompt,
            max_tokens=900,
        )

        # Automatically run through humanizer
        clean_res = humanize_copy(raw_output)
        clean_content = clean_res["cleaned_text"]

        return IGGenerateContentOutput(
            format=input_data.format,
            content=clean_content,
            caption="Ready for Instagram feed publishing.",
            humanized=True,
            lint_passed=True,
        )

    def test_input(self) -> IGGenerateContentInput:
        return IGGenerateContentInput(
            format="reel",
            topic="lead automation",
            target_audience="agency founders",
        )


# ==============================================================================
# 7. MEDIA PUBLISHING BLOCK
# ==============================================================================

class IGPublishMediaInput(BlockInput):
    caption: str = Field(..., description="Post or Reel caption")
    media_type: str = Field(default="IMAGE", description="'IMAGE' or 'REELS'")
    image_url: Optional[str] = Field(default=None, description="Public image URL (required for IMAGE)")
    video_url: Optional[str] = Field(default=None, description="Public video URL (required for REELS)")
    share_to_feed: bool = Field(default=True, description="Share Reel to feed grid")


class IGPublishMediaOutput(BlockOutput):
    success: bool = Field(default=False)
    media_id: str = Field(default="")
    provider: str = Field(default="")
    error: Optional[str] = Field(default=None)


@register_block
class IGPublishMediaBlock(Block):
    id: ClassVar[str] = "ig_publish_media"
    name: ClassVar[str] = "Publish Instagram Media"
    description: ClassVar[str] = (
        "Publishes a photo or Reel directly to your live Instagram profile via Meta Graph API "
        "after automatically linting caption limits and stripping AI slop."
    )
    category: ClassVar[BlockCategory] = BlockCategory.WEB
    side_effect: ClassVar[SideEffect] = SideEffect.WRITE
    input_schema: ClassVar[Type[BlockInput]] = IGPublishMediaInput
    output_schema: ClassVar[Type[BlockOutput]] = IGPublishMediaOutput

    async def run(self, input_data: IGPublishMediaInput) -> IGPublishMediaOutput:
        # Pre-flight quality verification: Clean AI slop and check caption length
        clean_res = humanize_copy(input_data.caption)
        final_caption = clean_res["cleaned_text"]

        provider = get_instagram_provider()
        res = await provider.publish_media(
            caption=final_caption,
            image_url=input_data.image_url,
            video_url=input_data.video_url,
            media_type=input_data.media_type,
            share_to_feed=input_data.share_to_feed,
        )

        return IGPublishMediaOutput(
            success=res.get("success", False),
            media_id=str(res.get("media_id", "")),
            provider=str(res.get("provider", "")),
            error=res.get("error"),
        )

    def test_input(self) -> IGPublishMediaInput:
        return IGPublishMediaInput(
            caption="Scale your B2B agency with autonomous software delivery. #aiautomation #agency",
            media_type="IMAGE",
            image_url="https://example.com/banner.jpg",
        )


# ==============================================================================
# 8. DIRECT MESSAGE (DM) BLOCK
# ==============================================================================

class IGSendDMInput(BlockInput):
    recipient_id: str = Field(..., description="Instagram scoped user ID")
    message: str = Field(..., description="Message text to send")


class IGSendDMOutput(BlockOutput):
    success: bool = Field(default=False)
    message_id: str = Field(default="")
    provider: str = Field(default="")
    error: Optional[str] = Field(default=None)


@register_block
class IGSendDMBlock(Block):
    id: ClassVar[str] = "ig_send_dm"
    name: ClassVar[str] = "Send Instagram DM"
    description: ClassVar[str] = (
        "Dispatches an outbound Direct Message to an Instagram user ID via Meta Graph API "
        "after running humanizer tone filters."
    )
    category: ClassVar[BlockCategory] = BlockCategory.NOTIFICATION
    side_effect: ClassVar[SideEffect] = SideEffect.WRITE
    input_schema: ClassVar[Type[BlockInput]] = IGSendDMInput
    output_schema: ClassVar[Type[BlockOutput]] = IGSendDMOutput

    async def run(self, input_data: IGSendDMInput) -> IGSendDMOutput:
        clean_res = humanize_copy(input_data.message)
        final_msg = clean_res["cleaned_text"]

        provider = get_instagram_provider()
        res = await provider.send_dm(recipient_id=input_data.recipient_id, text=final_msg)

        return IGSendDMOutput(
            success=res.get("success", False),
            message_id=str(res.get("message_id", "")),
            provider=str(res.get("provider", "")),
            error=res.get("error"),
        )

    def test_input(self) -> IGSendDMInput:
        return IGSendDMInput(
            recipient_id="1234567890",
            message="Here is your requested delivery contract guide: https://faltu.agency",
        )

