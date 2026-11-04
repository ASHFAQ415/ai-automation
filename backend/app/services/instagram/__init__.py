"""Instagram Growth & Content Engine based on instagram-agent-skill.

Provides deterministic tools for:
- Hook scoring & formula matching (hookscore & hooks.json)
- Reel beat pacing & timing (beats)
- Feed caption linting (125-char limit & hashtag check)
- Copy humanization & slop removal (humanize & slop.json)
- Profile & bio scoring (12-factor rubric)
"""
from app.services.instagram.engine import (
    score_hooks,
    calculate_beats,
    lint_caption,
    humanize_copy,
    detect_ai_markers,
    score_profile,
    get_hook_formulas,
)

__all__ = [
    "score_hooks",
    "calculate_beats",
    "lint_caption",
    "humanize_copy",
    "detect_ai_markers",
    "score_profile",
    "get_hook_formulas",
]
