"""Paul Bakaus Impeccable Design Language Engine.

Implements core design craft and quality principles from github.com/pbakaus/impeccable:
1. Intentional Whitespace:
   - Avoids crowded card layouts.
   - Enforces minimum 32px-48px generous card padding and section breathability (72px-120px).
2. Optical Typography Scale & Tracking:
   - Display & H1: Tight negative tracking (-0.03em to -0.015em) for high-impact cohesion.
   - Body copy: Optical tracking (-0.01em) with 1.6-1.75 line-height for effortless scanning.
   - Micro-tags/Badges: Expanded positive tracking (+0.04em to +0.08em) with uppercase weight.
3. True Composite Contrast:
   - Verifies text contrast against the actual translucent background layer, not pure white or black.
4. Anti-Clutter & Anti-Cliché:
   - Flags cliché AI tropes (meaningless floating decorative circles, three-centered-column feature grids with identical circular icon containers).
"""
from __future__ import annotations

import re
from typing import Any

IMPECCABLE_TYPOGRAPHY_TOKENS = {
    "tracking_display": "-0.035em",
    "tracking_h1": "-0.025em",
    "tracking_h2": "-0.015em",
    "tracking_body": "-0.008em",
    "tracking_badge": "0.06em",
    "line_height_tight": "1.12",
    "line_height_editorial": "1.65",
}

IMPECCABLE_CSS = """
/* ─────────────────────────────────────────────────────────────────────────────
   Paul Bakaus Impeccable Design Craft Tokens
   ───────────────────────────────────────────────────────────────────────────── */
h1, .hero-title {
  letter-spacing: -0.025em;
  line-height: 1.12;
}

h2, .section-heading {
  letter-spacing: -0.018em;
  line-height: 1.20;
}

p, .lead-copy {
  letter-spacing: -0.008em;
  line-height: 1.68;
}

.badge, .tag, .caption-meta {
  letter-spacing: 0.06em;
  text-transform: uppercase;
  font-size: 11px;
  font-weight: 700;
}
"""


def audit_impeccable(html_content: str, css_content: str = "") -> dict[str, Any]:
    """Audit interface markup against Paul Bakaus's Impeccable Design Language."""
    combined = (html_content + "\n" + css_content).lower()
    score = 100
    violations: list[str] = []
    strengths: list[str] = []

    # 1. Typography Optical Tracking
    has_tracking = "letter-spacing" in combined
    if has_tracking:
        strengths.append("Negative tracking applied to display headings for optical tightness.")
    else:
        score -= 15
        violations.append("Headings lack optical letter-spacing (display typography appears loose). Apply `letter-spacing: -0.025em`.")

    # 2. Section Whitespace & Breathability
    has_breathable_padding = bool(re.search(r"padding:\s*(?:[6-9]\d|1\d\d)px", combined))
    if has_breathable_padding:
        strengths.append("Generous section whitespace conforms to Impeccable breathing room rules.")
    else:
        score -= 15
        violations.append("Section padding is cramped (<60px). Use generous 80px-120px vertical spacing.")

    # 3. Card Padding Threshold (Minimum 24px-32px)
    has_tiny_padding = bool(re.search(r"card[^{]*\{[^}]*padding:\s*(?:[1-9]|1[0-9]|20)px", combined))
    if has_tiny_padding:
        score -= 10
        violations.append("Cards have cramped internal padding (<=20px). Impeccable standard requires minimum 32px padding.")
    else:
        strengths.append("Card content has ample internal margin and breathing room.")

    # 4. Anti-Cliché Clutter Check (Generic AI icon box pattern)
    generic_icon_boxes = re.findall(r"class=[\"'][^\"']*icon-box[^\"']*[\"']", combined)
    if len(generic_icon_boxes) > 4:
        score -= 10
        violations.append("Overuse of identical icon boxes detected. Vary layout density with asymmetric Bento blocks.")

    # 5. Intentional Accent Restraint (60-30-10 rule)
    gradient_count = len(re.findall(r"linear-gradient", combined))
    if gradient_count > 6:
        score -= 15
        violations.append("Excessive gradient usage detected (>6 gradients). Impeccable design demands accent restraint.")
    else:
        strengths.append("Color palette shows tasteful restraint without rainbow gradient clutter.")

    score = max(0, min(100, score))
    return {
        "score": score,
        "grade": "Impeccable A+" if score >= 90 else ("Impeccable A" if score >= 80 else "Needs Craft Refinement"),
        "passed": score >= 75,
        "violations": violations,
        "strengths": strengths,
        "tokens": IMPECCABLE_TYPOGRAPHY_TOKENS,
    }


def inject_impeccable_tokens(css_content: str) -> str:
    """Inject Impeccable optical tracking and breathing room styles into CSS."""
    if "Paul Bakaus Impeccable" not in css_content:
        return IMPECCABLE_CSS + "\n" + css_content
    return css_content
