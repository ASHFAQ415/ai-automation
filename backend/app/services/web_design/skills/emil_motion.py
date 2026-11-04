"""Emil Kowalski Motion & Micro-Interaction Engine.

Implements core animation and interaction principles from github.com/emilkowalski/skills:
1. Strict Animation Rules:
   - FORBID `transition: all` (triggers layout recalculations and jank).
   - Only animate `transform` and `opacity` (composite-only properties for 60fps / 120fps smooth motion).
2. Curated Curves & Physics:
   - Snappy Enter: `cubic-bezier(0.16, 1, 0.3, 1)`
   - Exit: `cubic-bezier(0.7, 0, 0.84, 0)`
   - Interactive Hover / Focus: `cubic-bezier(0.25, 1, 0.5, 1)`
   - Spring / Bouncy Micro-Interactions: `cubic-bezier(0.34, 1.56, 0.64, 1)`
3. Durations Hierarchy:
   - Micro feedback (buttons, toggles): 120ms - 150ms
   - Standard transitions (cards, dropdowns): 200ms - 250ms
   - Structural transitions (drawers, modals, bento expansion): 350ms - 450ms
4. Accessibility & Mobile Polish:
   - `@media (prefers-reduced-motion: reduce)` support.
   - `touch-action: manipulation` and `-webkit-tap-highlight-color: transparent`.
"""
from __future__ import annotations

import re
from typing import Any

EMIL_EASING_TOKENS = {
    "ease_snappy": "cubic-bezier(0.16, 1, 0.3, 1)",
    "ease_exit": "cubic-bezier(0.7, 0, 0.84, 0)",
    "ease_interactive": "cubic-bezier(0.25, 1, 0.5, 1)",
    "ease_spring": "cubic-bezier(0.34, 1.56, 0.64, 1)",
    "duration_micro": "140ms",
    "duration_standard": "220ms",
    "duration_structural": "380ms",
}

CSS_MOTION_SYSTEM = """
/* ─────────────────────────────────────────────────────────────────────────────
   Emil Kowalski High-Craft Motion System
   ───────────────────────────────────────────────────────────────────────────── */
:root {
  --ease-snappy: cubic-bezier(0.16, 1, 0.3, 1);
  --ease-exit: cubic-bezier(0.7, 0, 0.84, 0);
  --ease-interactive: cubic-bezier(0.25, 1, 0.5, 1);
  --ease-spring: cubic-bezier(0.34, 1.56, 0.64, 1);
  --duration-micro: 140ms;
  --duration-standard: 220ms;
  --duration-structural: 380ms;
}

/* Touch & Mobile Native Polish */
html, body, button, a, input {
  touch-action: manipulation;
  -webkit-tap-highlight-color: transparent;
}

/* High-Performance Micro-Interactions (Composite-Only) */
.btn, .interactive-card, .nav-item {
  transition: transform var(--duration-micro) var(--ease-interactive),
              opacity var(--duration-micro) var(--ease-interactive),
              border-color var(--duration-micro) var(--ease-interactive),
              box-shadow var(--duration-micro) var(--ease-interactive);
  will-change: transform;
}

.btn:active, .interactive-card:active {
  transform: scale(0.97);
  transition-duration: 75ms;
}

/* Accessible Reduced Motion Support */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
"""


def lint_animations(css_content: str) -> dict[str, Any]:
    """Audit CSS animations against Emil Kowalski's motion craft guidelines."""
    issues: list[str] = []
    recommendations: list[str] = []
    score = 100

    # 1. Check for `transition: all`
    transition_all_matches = re.findall(r"transition\s*:\s*all\b", css_content, re.I)
    if transition_all_matches:
        score -= 25
        issues.append(f"Forbidden `transition: all` detected ({len(transition_all_matches)} times). Animate only specific properties (`transform`, `opacity`).")
        recommendations.append("Replace `transition: all` with explicit properties like `transition: transform 200ms var(--ease-interactive), opacity 200ms`.")

    # 2. Check for layout property transitions (width, height, top, left, margin)
    bad_props = ["width", "height", "top", "left", "right", "bottom", "margin", "padding"]
    for bp in bad_props:
        pattern = rf"transition\s*:[^;]*\b{bp}\b"
        if re.search(pattern, css_content, re.I):
            score -= 10
            issues.append(f"Layout property '{bp}' animated. Causes browser reflow. Use `transform: scale()` or `translate()` instead.")

    # 3. Check for linear or jarring default easings on interactive elements
    linear_matches = re.findall(r"transition\s*:[^;]*\blinear\b", css_content, re.I)
    if linear_matches:
        score -= 10
        issues.append("Linear easing used on interactive transitions. Use cubic-bezier(0.16, 1, 0.3, 1) or spring curves.")

    # 4. Check for prefers-reduced-motion media query
    has_reduced_motion = "prefers-reduced-motion" in css_content.lower()
    if not has_reduced_motion:
        score -= 15
        issues.append("Missing `@media (prefers-reduced-motion: reduce)` accessibility fallback.")
        recommendations.append("Add reduced motion media query to respect user vestibular preferences.")

    # 5. Check for active press micro-states (e.g. :active { transform: scale(0.97) })
    has_active_state = ":active" in css_content.lower()
    if not has_active_state:
        score -= 10
        issues.append("No `:active` tactile press feedback state found on interactive controls.")
        recommendations.append("Add `:active { transform: scale(0.97); }` to buttons for physical tactile response.")

    score = max(0, min(100, score))
    return {
        "score": score,
        "passed": score >= 80,
        "issues": issues,
        "recommendations": recommendations,
        "tokens": EMIL_EASING_TOKENS,
    }


def inject_emil_motion_system(css_content: str) -> str:
    """Safely inject Emil Kowalski's motion tokens and remove forbidden transition: all."""
    # Replace transition: all with explicit transform, opacity
    cleaned = re.sub(
        r"transition\s*:\s*all\s+([^;]+);",
        r"transition: transform \1, opacity \1, border-color \1, box-shadow \1;",
        css_content,
        flags=re.I,
    )
    if "--ease-snappy" not in cleaned:
        cleaned = CSS_MOTION_SYSTEM + "\n" + cleaned
    return cleaned


# Aliases for developer convenience
EMIL_MOTION_CSS = CSS_MOTION_SYSTEM
audit_emil_motion = lint_animations
inject_emil_motion = inject_emil_motion_system

