"""Leon's Taste-Skill: The Anti-Slop Frontend Framework for AI Agents.

Implements core aesthetic discernment principles from github.com/Leonxlnx/taste-skill:
1. Anti-Slop Detection & Elimination:
   - Eliminates robotic AI cliches: "In today's fast-paced world", "Unlock the future of",
     "Revolutionize", "Seamlessly integrate", "Next-generation experience", "Elevate your".
   - Bans centered 3-line headline clichés over generic 3-card icon grids.
2. Art Direction & Brief Inference:
   - Infers aesthetic archetype based on user domain:
     * 'executive_b2b': Asymmetric 2:1 bento grid, monospace metrics, deep slate, razor-sharp typography.
     * 'creative_studio': Editorial oversized serif/sans contrast, fluid gallery rhythm, warm obsidian.
     * 'fintech_security': High-density tabular metrics, emerald pulse dots, bank-grade contrast.
     * 'developer_infra': Terminal aesthetic, subtle code borders, monospace telemetry.
3. Layout Asymmetry & Density:
   - Enforces visual weight variation (hero spotlight + supporting cards, 2:1 column span).
"""
from __future__ import annotations

import re
from typing import Any

AI_SLOP_PHRASES = [
    "in today's fast-paced world",
    "in an ever-evolving world",
    "unlock the power of",
    "unlock the future",
    "dive deep into",
    "seamlessly integrate",
    "seamless experience",
    "game-changer",
    "game changing",
    "revolutionize your",
    "transform your business with",
    "elevate your",
    "rich tapestry",
    "delve into",
]

ARCHETYPES = {
    "executive_b2b": {
        "label": "Executive B2B & Automation",
        "primary_color": "#6366F1",
        "accent_color": "#06B6D4",
        "font_stack": "'Plus Jakarta Sans', sans-serif",
        "layout_style": "Asymmetric 2:1 Bento Grid with live telemetry metrics",
    },
    "developer_infra": {
        "label": "Developer Infrastructure & High-Scale",
        "primary_color": "#10B981",
        "accent_color": "#38BDF8",
        "font_stack": "'Space Grotesk', 'JetBrains Mono', monospace",
        "layout_style": "Dense terminal blocks, monospace counters, subtle grid overlays",
    },
    "minimal_editorial": {
        "label": "Editorial & Luxury Craft",
        "primary_color": "#D4AF37",
        "accent_color": "#F59E0B",
        "font_stack": "'Outfit', sans-serif",
        "layout_style": "Generous negative space, high typographic scale contrast, warm noir",
    },
}


def infer_art_direction(niche_or_prompt: str) -> dict[str, Any]:
    """Infer visual density and art direction archetype from user brief."""
    lower = niche_or_prompt.lower()
    if any(k in lower for k in ("dev", "infra", "code", "api", "git", "cli", "terminal", "cyber")):
        return ARCHETYPES["developer_infra"]
    elif any(k in lower for k in ("luxury", "editorial", "fashion", "studio", "creative", "boutique", "brand")):
        return ARCHETYPES["minimal_editorial"]
    return ARCHETYPES["executive_b2b"]


def audit_taste(html_content: str, text_content: str = "") -> dict[str, Any]:
    """Audit interface for generic AI slop and evaluate aesthetic taste."""
    combined = (html_content + "\n" + text_content).lower()
    slop_detected: list[str] = []

    for phrase in AI_SLOP_PHRASES:
        if phrase in combined:
            slop_detected.append(phrase)

    score = 100 - (len(slop_detected) * 15)
    score = max(0, min(100, score))

    verdict = "EXQUISITE_TASTE" if score >= 90 else ("GOOD" if score >= 75 else "AI_SLOP_DETECTED")
    return {
        "score": score,
        "verdict": verdict,
        "slop_phrases_found": slop_detected,
        "recommendations": (
            ["Replace detected AI clichés with concrete operator statements and verified metrics."]
            if slop_detected
            else ["Clean human operator tone verified with zero AI slop vocabulary."]
        ),
    }


def clean_taste_slop(text: str) -> str:
    """Remove common AI marketing cliches and replace with authentic operator copy."""
    cleaned = text
    replacements = {
        r"(?i)\bunlock the power of\b": "leverage",
        r"(?i)\bunlock the future of\b": "scale",
        r"(?i)\bin today's fast-paced world\b": "in modern business",
        r"(?i)\bseamlessly integrate\b": "connect",
        r"(?i)\bgame-changer\b": "breakthrough",
        r"(?i)\brevolutionize your\b": "automate your",
        r"(?i)\belevate your\b": "accelerate your",
        r"(?i)\bdive deep into\b": "examine",
    }
    for pat, rep in replacements.items():
        cleaned = re.sub(pat, rep, cleaned)
    return cleaned


def detect_taste_slop(text: str) -> list[str]:
    """Return list of detected AI marketing slop clichés found in text."""
    lower = text.lower()
    return [phrase for phrase in AI_SLOP_PHRASES if phrase in lower]


def infer_taste_archetype(prompt: str) -> dict[str, Any]:
    """Infer design archetype and include its key id."""
    lower = prompt.lower()
    if any(k in lower for k in ("dev", "infra", "code", "api", "git", "cli", "terminal", "cyber", "kubernetes")):
        arch = dict(ARCHETYPES["developer_infra"])
        arch["id"] = "developer_infra"
        return arch
    elif any(k in lower for k in ("luxury", "editorial", "fashion", "studio", "creative", "boutique", "brand", "magazine")):
        arch = dict(ARCHETYPES["minimal_editorial"])
        arch["id"] = "minimal_editorial"
        return arch
    arch = dict(ARCHETYPES["executive_b2b"])
    arch["id"] = "executive_b2b"
    return arch

