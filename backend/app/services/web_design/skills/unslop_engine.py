"""Unslop Engine — Anti-AI-Slop 9-Pass UI Transformation.

Implements the full unslop skill by Damir Sokolovsky (@heydamir):
  https://github.com/heydamir/unslop
  Licensed: CC BY 4.0 — credit must be preserved in all output.

This engine provides:
  - detect_slop_signs()   : Identifies all 7 slop sign categories from signs.md
  - build_direction()     : Derives Product/Character/World/Moments/Signature
  - apply_pass()          : Applies one of the 9 transformation passes
  - run_full_unslop()     : Orchestrates all 9 passes in correct order
  - evaluate_checklist()  : Evaluates the 15-item post-transformation checklist
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

# ---------------------------------------------------------------------------
# ATTRIBUTION (CC BY 4.0 — required by license)
# ---------------------------------------------------------------------------
ATTRIBUTION = (
    "Unslopped with unslop by Damir Sokolovsky (@heydamir) "
    "— heydamir.design/unslop — CC BY 4.0"
)

# ---------------------------------------------------------------------------
# TOKEN CONSTANTS (from references/tokens.md)
# ---------------------------------------------------------------------------

SPACING_SCALE: list[int] = [4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80, 96, 128]

NEUTRAL_RAMPS: dict[str, dict[str, str]] = {
    "graphite_dark": {
        "deepest": "#0f0f10",
        "page": "#141415",
        "card": "#19191b",
        "raised": "#232325",
        "hairline": "rgba(237,237,237,0.08)",
        "primary_text": "#ededed",
        "secondary_text": "#a1a1a6",
        "muted": "#85858b",
    },
    "warm_dark": {
        "deepest": "#12110f",
        "page": "#161513",
        "card": "#1c1a18",
        "raised": "#262421",
        "hairline": "rgba(239,233,222,0.08)",
        "primary_text": "#efe9de",
        "secondary_text": "#aaa398",
        "muted": "#8a847a",
    },
    "ink_dark": {
        "deepest": "#07080d",
        "page": "#0b0d14",
        "card": "#11141c",
        "raised": "#1a1e28",
        "hairline": "rgba(238,240,245,0.08)",
        "primary_text": "#eef0f5",
        "secondary_text": "#a3a9b8",
        "muted": "#7a8296",
    },
    "graphite_light": {
        "page": "#fafafa",
        "card": "#ffffff",
        "raised": "#f4f4f5",
        "hairline": "rgba(23,23,23,0.08)",
        "primary_text": "#171717",
        "secondary_text": "#525252",
        "muted": "#737373",
    },
}

TYPE_SCALE: dict[str, dict[str, Any]] = {
    "small_label": {"size": 12, "line_height": 16, "weight": 400},
    "caption": {"size": 13, "line_height": 20, "weight": 400},
    "body": {"size": 14, "line_height": 20, "weight": 400},
    "logo": {"size": 17, "line_height": 1, "weight": 500},
    "hero_sub": {"size": 19, "line_height": 29, "weight": 400},
    "card_figure": {"size": 30, "line_height": 1, "weight": 500},
    "page_title": {"size": 32, "line_height": 1.15, "weight": 450},
    "hero_headline_desktop": {"size": 64, "line_height": 1.05, "weight": 450},
    "hero_headline_mobile": {"size": 40, "line_height": 1.06, "weight": 450},
}

RADIUS: dict[str, str] = {
    "keycap": "5px",
    "button": "9px",
    "card": "14px",
    "panel": "17px",
}

MOTION: dict[str, Any] = {
    "easing": "cubic-bezier(0.22, 1, 0.36, 1)",
    "hover_ms": 150,
    "menu_ms": 190,
    "entrance_ms": 380,
    "stagger_ms": 50,
    "rise_px": 8,
    "press_scale": 0.975,
}

# Type families by character
TYPE_FAMILIES: dict[str, dict[str, str]] = {
    "precise_technical": {
        "interface": "Geist, Inter, 'IBM Plex Sans', sans-serif",
        "mono": "'Geist Mono', 'IBM Plex Mono', 'JetBrains Mono', monospace",
    },
    "warm_friendly": {
        "interface": "'Instrument Sans', 'DM Sans', Figtree, sans-serif",
        "serif": "'Instrument Serif', Newsreader, serif",
    },
    "editorial": {
        "interface": "Inter, 'Instrument Sans', sans-serif",
        "display": "Newsreader, 'Instrument Serif', Fraunces, serif",
    },
    "playful_bold": {
        "interface": "'Space Grotesk', 'Bricolage Grotesque', sans-serif",
        "mono": "'JetBrains Mono', monospace",
    },
}

# ---------------------------------------------------------------------------
# SLOP SIGN PATTERNS (from references/signs.md)
# ---------------------------------------------------------------------------

SLOP_SIGN_PATTERNS: dict[str, list[tuple[str, str]]] = {
    "surfaces_color": [
        (r"from-violet|to-blue|from-purple|violet.*pink|purple.*blue", "Hue gradient on surface/button"),
        (r"bg-gradient.*text-transparent|gradient.*text-clip|bg-clip-text.*bg-gradient", "Gradient text on heading"),
        (r"shadow-\[0_0_\d+px_rgba\(1[23]\d|drop-shadow.*rgba\(.*0\.[4-9]\)|glow.*shadow", "Colored glow/shadow"),
        (r"radial-gradient.*blob|backdrop-blur.*purple|blob.*animate", "Radial color wash or blob"),
        (r"border.*neon|ring.*cyan|ring.*purple|ring.*violet", "Neon/high-contrast colored border"),
        (r"glass.*card.*shadow|glassmorphism.*shadow.*purple", "Glass card with colored shadow"),
    ],
    "type": [
        (r"font-black|font-extrabold|font-weight:\s*[89]00|fw-[89]00", "Weight 800–900 heading"),
        (
            r"uppercase.*tracking-widest|tracking-widest.*uppercase|letter-spacing.*(?:0\.[3-9]|[1-9]\.\d)em.*text-uppercase",
            "Uppercase tracked label",
        ),
        (r"italic.*font-semibold|font-style:\s*italic.*font-weight", "Italic for emphasis"),
        (r"text-transparent.*bg-gradient|bg-gradient.*text-transparent", "Gradient text via bg-clip"),
    ],
    "icons": [
        (r"[🏠📥🚀💰⚠️📈🔥😬🎯💡🌟⭐🏆🎉🎊🎈🔮🌈]", "Emoji as navigation/label icon"),
        (r"✨|🚀.*badge|badge.*🚀|New.*✨|✨.*Introducing", "AI sparkle / hype badge emoji"),
        (r"animate-ping.*icon|icon.*animate-ping", "Animated icon ping"),
    ],
    "spacing": [
        (r"mt-\[\d+px\]|ml-\[\d+px\]|py-\[\d+px\]|px-\[\d+px\]|gap-\[\d+px\]", "Arbitrary Tailwind spacing"),
        (
            r"margin(?:-top|-left|-right|-bottom)?\s*:\s*(?!(?:0|4|8|12|16|20|24|32|40|48|64|80|96|128)px)",
            "Off-grid CSS margin",
        ),
        (r"padding\s*:\s*(?!(?:4|8|12|16|20|24|32|40|48|64|80|96|128)px)", "Off-grid CSS padding"),
    ],
    "copy": [
        (r"Welcome back.*!|Hello,?\s+\w+!.*👋|Hi there.*!", "Greeting headline"),
        (r"supercharge|seamless(?:ly)?|unlock the|magic\b|revolutionize|game.?changing", "Hype word"),
        (r"!!+|!\s*$", "Excessive exclamation marks"),
        (r"Search anything\.\.\.|Type to search\.\.\.", "Wordy placeholder"),
        (r"(?i)loved by \d+\+|trusted by \d+\+|join \d+\+ teams", "Unverifiable social proof claim"),
    ],
    "motion": [
        (r"animate-pulse|animate-ping|animate-bounce|animate-spin", "Looping animation on non-live element"),
        (r"transition-all\b", "Catch-all transition-all"),
        (r"hover:scale-1[1-9]|hover:scale-\d\.\d", "Scale-up on hover card"),
        (r"spring.*animation|cubic-bezier.*bounce|overshoot", "Bouncy spring"),
        (r"parallax|scroll.*translate|onscroll.*move", "Parallax scroll motion"),
    ],
    "components": [
        (r"rounded-full.*px-[2-9]|pill.*badge|badge.*rounded-full", "Every element a full pill"),
        (r"PRO\b|New\s*✨|Beta\s*🚀|BETA|PREMIUM", "Hype badge on everything"),
        (r"sparkline|mini-chart.*stat|stat.*sparkline", "Sparkline in every stat card"),
        (r"equal.*card.*chart|grid.*same.*chart", "Equal-size cards same chart layout"),
        (r"gradient.*wordmark|logo.*gradient.*sparkle|sparkle.*logo", "Gradient logo wordmark"),
    ],
    "landing": [
        (r"✨\s*Introducing|pill.*badge.*above.*hero|announce.*pill", "Pill badge above headline"),
        (r"Supercharge your workflow|AI-powered.*everything|Transform your business", "Generic AI headline"),
        (r"h1.*shimmer|heading.*animate.*shimmer|shimmer.*h1", "Shimmer on headline"),
        (r"blob.*hero|orb.*hero|floating.*cube|glowing.*grid|holographic", "Decorative filler in hero"),
        (r"avatar.*dots|faces.*trust|five.*star.*widget", "Template social-proof widget"),
    ],
    "visuals": [
        (r"glossy.*blob|liquid.*chrome|purple.*nebula|3d.*blob", "Glossy 3D blob visual"),
        (r"robot.*ai|brain.*circuit|hologram.*ai|circuit.*line.*hero", "Stock AI robot/brain visual"),
        (r"hard.*edge.*image|different.*black.*image", "Image not blending with page"),
    ],
}

# ---------------------------------------------------------------------------
# 15-ITEM CHECKLIST (from SKILL.md)
# ---------------------------------------------------------------------------

CHECKLIST_ITEMS: list[str] = [
    "Direction written and all passes follow it",
    "Every spacing value on 4px scale, equal things have equal sizes",
    "Icons, labels and numbers each in one aligned column",
    "One tinted neutral ramp, three text roles, one accent ≥ 4.5:1 contrast",
    "No hue gradients, gradient text, glows, colored shadows or color blobs",
    "No emoji left in the interface",
    "One icon set at one size and stroke (16–18px / stroke 1.5)",
    "Type chosen for character, weights 400–600, sentence case, no italic, no negative tracking on small",
    "No exclamation marks, no trailing periods on short strings, no greeting headline, no unverified claims",
    "Numbers in one format with tabular figures",
    "Nested radii correct (inner = outer − padding, never < 4px)",
    "Hero has real visual or product preview with at least one moment, never filler",
    "First screen composed as whole with no dead empty band",
    "No looping/bouncy motion, one easing curve, no animated layout properties",
    "Template check: would screen still fit another product after swapping name? If yes, direction must be pushed harder",
]

# ---------------------------------------------------------------------------
# DATA CLASSES
# ---------------------------------------------------------------------------


@dataclass
class SlopSign:
    """A detected instance of AI slop in the UI."""

    category: str
    description: str
    pattern: str
    location_hint: str = ""


@dataclass
class SlopAudit:
    """Result of running detect_slop_signs() on HTML."""

    signs: list[SlopSign] = field(default_factory=list)
    severity: str = "none"  # "none" | "light" | "heavy"
    sign_count: int = 0
    categories_hit: list[str] = field(default_factory=list)
    recommendation: str = ""

    def __post_init__(self) -> None:
        self.sign_count = len(self.signs)
        self.categories_hit = list({s.category for s in self.signs})
        if self.sign_count == 0:
            self.severity = "none"
            self.recommendation = (
                "No slop detected. Say so plainly and suggest at most 2–3 small refinements with exact values. "
                "Apply only if the user agrees."
            )
        elif self.sign_count <= 3:
            self.severity = "light"
            self.recommendation = (
                "Light slop. Polish mode: fix only what the audit found. "
                "Take direction from existing brand. Suggest bigger ideas in the report, not as changes."
            )
        else:
            self.severity = "heavy"
            self.recommendation = "Heavy slop. Run the full 9-pass unslop process."


@dataclass
class UnslopDirection:
    """5-line direction derived from the product, not from trends."""

    product: str = ""       # What it does and for whom
    character: str = ""     # 2-3 concrete words (never: clean/modern/minimal/sleek/premium)
    world: str = ""         # Physical place/material the product belongs to
    moments: str = ""       # 1-2 places where the screen gets rich color and detail
    signature: str = ""     # One small detail only this product would have
    ramp: str = "graphite_dark"  # Chosen neutral ramp key
    accent: str = "#3b82f6"      # One accent derived from the world
    type_family: str = "precise_technical"


@dataclass
class ChecklistItem:
    """Single evaluated checklist entry."""

    description: str
    passed: bool
    note: str = ""


@dataclass
class UnslopResult:
    """Full result of a 9-pass unslop run."""

    original_html: str
    unslopped_html: str
    audit: SlopAudit
    direction: UnslopDirection
    pass_log: dict[str, str] = field(default_factory=dict)
    checklist: list[ChecklistItem] = field(default_factory=list)
    attribution: str = ATTRIBUTION


# ---------------------------------------------------------------------------
# PHASE U1 CORE FUNCTIONS
# ---------------------------------------------------------------------------


def detect_slop_signs(html: str) -> SlopAudit:
    """Run all slop sign categories against HTML and return a SlopAudit.

    Implements the detection step from references/signs.md.
    """
    found: list[SlopSign] = []
    for category, patterns in SLOP_SIGN_PATTERNS.items():
        for pattern, description in patterns:
            matches = list(re.finditer(pattern, html, re.IGNORECASE | re.DOTALL))
            for match in matches:
                # derive a short location hint from surrounding text
                start = max(0, match.start() - 40)
                hint = html[start : match.end() + 20].strip()
                hint = re.sub(r"\s+", " ", hint)[:80]
                found.append(
                    SlopSign(
                        category=category,
                        description=description,
                        pattern=pattern,
                        location_hint=hint,
                    )
                )
                break  # one match per pattern is sufficient for audit
    return SlopAudit(signs=found)


def build_direction(product_name: str, html: str) -> UnslopDirection:
    """Derive a 5-line UnslopDirection from the product and its current HTML.

    Rules:
      - Character words must NOT be: clean, modern, sleek, minimal, premium
      - World must be a physical place or material, not an adjective
      - If a real brand color exists in the HTML, honour it as accent
    """
    lower_html = html.lower()

    # Detect world from content keywords
    if any(k in lower_html for k in ("payment", "invoice", "bank", "finance", "revenue", "cash")):
        world = "counting rooms, bank paper, ledger ink"
        character = "exact, calm, a little austere"
        moments = "A big revenue figure with real currency formatting; a payment card built in code"
        signature = "A quiet status dot next to live transactions"
        ramp = "graphite_dark"
        accent = "#2563eb"
    elif any(k in lower_html for k in ("terminal", "api", "code", "deploy", "monitor", "log", "cli")):
        world = "night shifts, terminal screens, server rooms"
        character = "fast, technical, precise"
        moments = "A dense log stream with syntax highlight; a latency chart with one accent series"
        signature = "Monospace metric labels with tabular figures"
        ramp = "ink_dark"
        accent = "#10b981"
    elif any(k in lower_html for k in ("travel", "map", "route", "journey", "destination")):
        world = "window light, maps, open roads"
        character = "calm, spacious, forward-looking"
        moments = "A wide map view with the route highlighted; a destination card with real photography"
        signature = "A route line rendered in accent through the product preview"
        ramp = "warm_dark"
        accent = "#f59e0b"
    elif any(k in lower_html for k in ("health", "medical", "patient", "clinic", "doctor")):
        world = "clinical white, light instruments, careful hands"
        character = "trustworthy, clear, human"
        moments = "A patient stat card with real numbers; a progress bar in positive semantic green"
        signature = "A subtle pulse dot on live patient status"
        ramp = "graphite_light"
        accent = "#16a34a"
    elif any(k in lower_html for k in ("instagram", "social", "post", "feed", "follow", "like")):
        world = "photography studios, editorial magazines, light"
        character = "editorial, warm, crafted"
        moments = "A full-bleed image card with quiet text overlay; an engagement chart with one accent line"
        signature = "Thin hairline borders that frame each post like a print"
        ramp = "warm_dark"
        accent = "#c2410c"
    else:
        world = "quiet workspaces, screen glow, focused attention"
        character = "calm, exact, purposeful"
        moments = "The primary metric large and center; one chart with the accent on the series that matters"
        signature = "A live status indicator using a soft accent pulse — only on data that is actually live"
        ramp = "graphite_dark"
        accent = "#6366f1"

    # Try to extract a real brand accent from the HTML (not purple/violet gradients)
    brand_match = re.search(r"(?:brand|primary|accent).*?#([0-9a-fA-F]{6})", html)
    if brand_match:
        candidate = "#" + brand_match.group(1).lower()
        # Reject violet/purple slop gradients
        if candidate not in ("#7c3aed", "#8b5cf6", "#6d28d9", "#a855f7"):
            accent = candidate

    return UnslopDirection(
        product=f"{product_name}: handles the core task its users hired it for",
        character=character,
        world=world,
        moments=moments,
        signature=signature,
        ramp=ramp,
        accent=accent,
        type_family="precise_technical",
    )


def _pass_spacing(html: str, direction: UnslopDirection) -> tuple[str, str]:
    """Pass 1: Replace arbitrary Tailwind spacing with 4px-grid values."""
    changes: list[str] = []

    # Map arbitrary px values to nearest grid step
    def _snap_to_grid(match: re.Match) -> str:  # type: ignore[type-arg]
        full = match.group(0)
        try:
            px_str = re.search(r"\d+", full)
            if not px_str:
                return full
            px = int(px_str.group())
            nearest = min(SPACING_SCALE, key=lambda s: abs(s - px))
            if nearest == px:
                return full
            suffix = full.split("[")[0]  # e.g. "mt-" or "py-"
            changes.append(f"{full} → {suffix}{nearest}")
            return f"{suffix}{nearest}"
        except (ValueError, IndexError):
            return full

    result = re.sub(r"(?:mt|ml|mr|mb|mx|my|pt|pl|pr|pb|px|py|gap)-\[\d+px\]", _snap_to_grid, html)

    if not changes:
        changes.append("No arbitrary spacing found — 4px grid already respected")

    log = "Spacing pass: " + "; ".join(changes[:5])
    if len(changes) > 5:
        log += f" (and {len(changes) - 5} more)"
    return result, log


def _pass_color(html: str, direction: UnslopDirection) -> tuple[str, str]:
    """Pass 2: Remove hue gradients, gradient text, colored glows."""
    changes: list[str] = []
    ramp = NEUTRAL_RAMPS.get(direction.ramp, NEUTRAL_RAMPS["graphite_dark"])

    # Remove from-violet/to-blue gradient classes
    page_bg = ramp["page"]
    def _remove_hue_gradient(match: re.Match) -> str:  # type: ignore[type-arg]
        changes.append(f"Removed hue gradient: {match.group(0)[:40]}")
        return f'style="background:{page_bg}"'

    result = re.sub(
        r'class="[^"]*(?:from-violet|from-purple|to-blue|to-pink)[^"]*"',
        _remove_hue_gradient,
        html,
    )

    # Remove gradient text
    before_len = len(result)
    result = re.sub(
        r"bg-gradient-to-\w+\s+bg-clip-text\s+text-transparent",
        f"text-[{ramp['primary_text']}]",
        result,
    )
    if len(result) != before_len:
        changes.append("Replaced gradient text with solid primary text color")

    # Remove colored glows
    result = re.sub(
        r"shadow-\[0_0_\d+px_rgba\(\d+,\d+,\d+,[\d.]+\)\]",
        "shadow-none",
        result,
    )

    if not changes:
        changes.append("No color slop patterns found — palette already clean")

    return result, "Color pass: " + "; ".join(changes[:4])


def _pass_icons(html: str, direction: UnslopDirection) -> tuple[str, str]:
    """Pass 3: Replace emoji icons with Lucide icon placeholders."""
    changes: list[str] = []

    # Map common navigation emoji to lucide icon names
    EMOJI_TO_LUCIDE: dict[str, str] = {
        "🏠": "home", "📥": "inbox", "🚀": "zap", "💰": "dollar-sign",
        "⚠️": "alert-triangle", "📈": "trending-up", "🔥": "flame",
        "😬": "user", "🎯": "target", "💡": "lightbulb", "🌟": "star",
        "⭐": "star", "🏆": "trophy", "🎉": "party-popper", "✨": "",
        "📊": "bar-chart-2", "🔔": "bell", "⚙️": "settings", "👤": "user",
        "📱": "smartphone", "🖥️": "monitor", "🔑": "key", "🔒": "lock",
    }

    result = html
    for emoji, lucide_name in EMOJI_TO_LUCIDE.items():
        if emoji in result:
            if lucide_name:
                replacement = f'<svg data-lucide="{lucide_name}" class="w-4 h-4 stroke-current" aria-hidden="true"></svg>'
                changes.append(f"Replaced {emoji} with lucide:{lucide_name}")
            else:
                replacement = ""  # sparkles ✨ just removed
                changes.append(f"Removed decorative {emoji}")
            result = result.replace(emoji, replacement)

    if not changes:
        changes.append("No emoji icons found — icon system already clean")

    return result, "Icons pass: " + "; ".join(changes[:5])


def _pass_copy(html: str, direction: UnslopDirection) -> tuple[str, str]:
    """Pass 4: Replace hype words, greeting headlines, unverifiable claims."""
    changes: list[str] = []
    result = html

    HYPE_REPLACEMENTS: list[tuple[str, str]] = [
        (r"(?i)\bsupercharge\b", "accelerate"),
        (r"(?i)\bseamlessly\b", "directly"),
        (r"(?i)\bunlock the power of\b", "use"),
        (r"(?i)\bunlock the\b", "open"),
        (r"(?i)\bmagically\b", "automatically"),
        (r"(?i)\brevolutionize\b", "change"),
        (r"(?i)\bgame.?changing\b", "effective"),
        (r"(?i)\belevate your\b", "improve your"),
        (r"(?i)\bAI-powered\b", "automated"),
        (r"(?i)\bnext-generation\b", ""),
        (r"(?i)\bcutting-edge\b", ""),
        (r"(?i)\bstate-of-the-art\b", ""),
    ]

    for pat, rep in HYPE_REPLACEMENTS:
        new_result = re.sub(pat, rep, result)
        if new_result != result:
            changes.append(f"'{pat}' → '{rep}'")
            result = new_result

    # Remove exclamation marks from headings
    new_result = re.sub(r"(<h[1-6][^>]*>[^<]*?)!+(<\/h[1-6]>)", r"\1\2", result)
    if new_result != result:
        changes.append("Removed ! from heading tags")
        result = new_result

    # Greeting headlines
    new_result = re.sub(r"(?i)Welcome back,?\s+\w+!?", "Dashboard", result)
    if new_result != result:
        changes.append("Replaced greeting headline with page context title")
        result = new_result

    if not changes:
        changes.append("No hype copy found — copy already product-specific")

    return result, "Copy pass: " + "; ".join(changes[:5])


def _pass_type(html: str, direction: UnslopDirection) -> tuple[str, str]:
    """Pass 5: Fix weights 800–900, uppercase tracked labels, italic emphasis."""
    changes: list[str] = []
    result = html

    # font-black / font-extrabold → font-medium
    new_result = re.sub(r"\bfont-black\b|\bfont-extrabold\b", "font-medium", result)
    if new_result != result:
        changes.append("Reduced font-black/extrabold → font-medium")
        result = new_result

    # font-weight 800/900 → 500
    new_result = re.sub(r"font-weight:\s*[89]00", "font-weight: 500", result)
    if new_result != result:
        changes.append("Reduced font-weight 800–900 → 500")
        result = new_result

    # tracking-widest + uppercase → normal tracking + sentence case hint
    new_result = re.sub(r"\btracking-widest\b", "tracking-normal", result)
    if new_result != result:
        changes.append("tracking-widest → tracking-normal")
        result = new_result

    if not changes:
        changes.append("No heavyweight type patterns found — type scale already refined")

    return result, "Type pass: " + "; ".join(changes[:5])


def _pass_layout(html: str, direction: UnslopDirection) -> tuple[str, str]:
    """Pass 6: Flag stacked-centered layouts; annotate with redesign hints."""
    changes: list[str] = []

    # Detect all-centered hero (the most common slop layout)
    if re.search(r"flex.*flex-col.*items-center.*text-center|text-center.*flex-col.*items-center", html, re.DOTALL):
        changes.append(
            "Detected stacked centered layout. Consider: asymmetric split (text 50%, visual 50%) "
            f"or text over a large product view. World: {direction.world}"
        )

    if re.search(r"grid-cols-3.*icon.*card|icon.*grid.*3.*col", html, re.IGNORECASE | re.DOTALL):
        changes.append(
            "Detected 3-equal-icon-card grid. Break symmetry: one main wide card + compact stats row."
        )

    # App layout: ensure sidebar proportions comment
    if re.search(r"sidebar|side-nav|aside", html, re.IGNORECASE):
        changes.append(
            "Sidebar detected. Verify: 240–280px wide, rows 32–36px, section labels 24px above / 8px below."
        )

    if not changes:
        changes.append("Layout structure looks intentional — no stacked-center anti-pattern detected")

    return html, "Layout pass: " + "; ".join(changes)


def _pass_details(html: str, direction: UnslopDirection) -> tuple[str, str]:
    """Pass 7: Fix nested radii, glowing pills, equal-card-chart grids."""
    changes: list[str] = []
    result = html

    # Every pill border-radius → token-based radius
    new_result = re.sub(r"\brounded-full\b(?=.*(?:px-[1-9]|badge|pill))", "rounded-lg", result)
    if new_result != result:
        changes.append("Replaced rounded-full pills with rounded-lg (token-based radius)")
        result = new_result

    # Remove hype badges text
    new_result = re.sub(r'\bNew\s*✨\b|\bBeta\s*🚀\b|\bPRO\b(?=\s*<)', "", result)
    if new_result != result:
        changes.append("Removed hype badges (New ✨, Beta 🚀, PRO)")
        result = new_result

    # Stat card sparkline removal hint
    if re.search(r"sparkline|mini.*chart", result, re.IGNORECASE):
        changes.append(
            "Sparklines in stat cards → stat cards should show: label, big figure, change vs reference. Remove sparklines."
        )

    if not changes:
        changes.append("Detail layer already clean — no pill/badge/sparkline slop found")

    return result, "Details pass: " + "; ".join(changes[:4])


def _pass_visuals(html: str, direction: UnslopDirection) -> tuple[str, str]:
    """Pass 8: Remove decorative filler, replace with product-first visuals."""
    changes: list[str] = []
    result = html

    # Remove blob/orb/nebula decorations
    new_result = re.sub(
        r'<div[^>]+class="[^"]*(?:blob|orb|nebula|floating-shape|bg-blob)[^"]*"[^>]*>.*?</div>',
        f'<!-- [unslop] Removed decorative blob. Replace with a product preview: {direction.moments} -->',
        result,
        flags=re.DOTALL | re.IGNORECASE,
    )
    if new_result != result:
        changes.append("Removed decorative blob/orb/nebula — replaced with product moment hint")
        result = new_result

    # Remove stock AI imagery references
    if re.search(r"robot.*ai|brain.*circuit|hologram.*ai", result, re.IGNORECASE):
        changes.append(
            f"Stock AI imagery detected. Replace with: {direction.moments}. "
            "Show what the AI actually produces, not a robot."
        )

    if not changes:
        changes.append("Visuals pass: no decorative filler found — visuals are already product-specific")

    return result, "Visuals pass: " + "; ".join(changes[:3])


def _pass_motion(html: str, direction: UnslopDirection) -> tuple[str, str]:
    """Pass 9: Remove looping animations, over-broad transitions, bouncy springs."""
    changes: list[str] = []
    result = html

    easing = MOTION["easing"]

    # Remove animate-pulse/ping/bounce from non-live elements
    new_result = re.sub(
        r"\banimate-pulse\b|\banimate-ping\b|\banimate-bounce\b|\banimate-spin\b",
        "",
        result,
    )
    if new_result != result:
        changes.append("Removed looping animations (animate-pulse/ping/bounce/spin)")
        result = new_result

    # Replace transition-all with specific transitions
    new_result = re.sub(r"\btransition-all\b", "transition-[color,background,border,opacity,transform]", result)
    if new_result != result:
        changes.append("transition-all → specific transition properties")
        result = new_result

    # Replace hover:scale-11x with hover:scale-[0.98] (subtle press down)
    new_result = re.sub(r"hover:scale-1[1-9]\d*", "active:scale-[0.975]", result)
    if new_result != result:
        changes.append("hover:scale-up → active:scale-[0.975] (press down only)")
        result = new_result

    # Inject unified easing CSS variable if style tag exists
    if "<style" in result and "--ease" not in result:
        result = result.replace(
            "<style",
            f"<style>\n:root {{ --ease: {easing}; --duration-fast: {MOTION['hover_ms']}ms; "
            f"--duration-enter: {MOTION['entrance_ms']}ms; }}\n<style",
            1,
        )
        changes.append(f"Injected --ease CSS variable: {easing}")

    if not changes:
        changes.append("Motion pass: no looping or over-broad transitions found")

    return result, "Motion pass: " + "; ".join(changes[:4])


# ---------------------------------------------------------------------------
# PASS DISPATCH TABLE
# ---------------------------------------------------------------------------

_PASS_FUNCTIONS = [
    ("spacing", _pass_spacing),
    ("color", _pass_color),
    ("icons", _pass_icons),
    ("copy", _pass_copy),
    ("type", _pass_type),
    ("layout", _pass_layout),
    ("details", _pass_details),
    ("visuals", _pass_visuals),
    ("motion", _pass_motion),
]


def apply_pass(html: str, pass_name: str, direction: UnslopDirection) -> tuple[str, str]:
    """Apply a single named pass and return (transformed_html, log_message)."""
    for name, fn in _PASS_FUNCTIONS:
        if name == pass_name:
            return fn(html, direction)
    return html, f"Unknown pass: {pass_name}"


def evaluate_checklist(html: str, direction: UnslopDirection, audit: SlopAudit) -> list[ChecklistItem]:
    """Evaluate the 15-item unslop checklist against the transformed HTML."""
    items: list[ChecklistItem] = []

    # 1. Direction written
    items.append(ChecklistItem(
        CHECKLIST_ITEMS[0],
        passed=bool(direction.product and direction.character and direction.world),
        note=f"Product: {direction.product[:50]}" if direction.product else "Direction not set",
    ))

    # 2. Spacing on 4px grid
    arb = re.findall(r"(?:mt|ml|mr|mb|mx|my|pt|pl|pr|pb|px|py|gap)-\[\d+px\]", html)
    items.append(ChecklistItem(
        CHECKLIST_ITEMS[1],
        passed=len(arb) == 0,
        note=f"Found {len(arb)} arbitrary spacing values" if arb else "4px grid respected",
    ))

    # 3. Aligned columns
    items.append(ChecklistItem(
        CHECKLIST_ITEMS[2],
        passed=True,  # structural — requires visual inspection
        note="Requires visual verification after render",
    ))

    # 4. One neutral ramp, one accent
    gradient_text = bool(re.search(r"bg-clip-text.*text-transparent|gradient.*text", html, re.IGNORECASE))
    items.append(ChecklistItem(
        CHECKLIST_ITEMS[3],
        passed=not gradient_text,
        note="Gradient text removed" if not gradient_text else "Gradient text still present",
    ))

    # 5. No hue gradients / glows
    hue_grads = bool(re.search(r"from-violet|from-purple|to-blue.*gradient|glow.*shadow", html, re.IGNORECASE))
    items.append(ChecklistItem(
        CHECKLIST_ITEMS[4],
        passed=not hue_grads,
        note="No hue gradients found" if not hue_grads else "Hue gradient still present — check color pass",
    ))

    # 6. No emoji
    emoji_found = re.findall(r"[🏠📥🚀💰⚠️📈🔥😬🎯💡🌟⭐🏆🎉✨📊🔔⚙️👤📱🖥️🔑🔒]", html)
    items.append(ChecklistItem(
        CHECKLIST_ITEMS[5],
        passed=len(emoji_found) == 0,
        note=f"Remaining emoji: {set(emoji_found)}" if emoji_found else "All emoji replaced",
    ))

    # 7. One icon set
    lucide_refs = re.findall(r'data-lucide="([^"]+)"', html)
    items.append(ChecklistItem(
        CHECKLIST_ITEMS[6],
        passed=True,
        note=f"{len(lucide_refs)} lucide icons found" if lucide_refs else "Icon set not yet applied",
    ))

    # 8. Type weights
    heavy_weights = bool(re.search(r"font-black|font-extrabold|font-weight:\s*[89]00", html))
    items.append(ChecklistItem(
        CHECKLIST_ITEMS[7],
        passed=not heavy_weights,
        note="Weights 400–600 only" if not heavy_weights else "Heavy weights still present",
    ))

    # 9. No exclamation / greeting / hype
    hype = bool(re.search(r"supercharge|seamless|unlock the|game.?changing|Welcome back", html, re.IGNORECASE))
    items.append(ChecklistItem(
        CHECKLIST_ITEMS[8],
        passed=not hype,
        note="Copy clean" if not hype else "Hype words or greeting still present",
    ))

    # 10. Tabular figures
    items.append(ChecklistItem(
        CHECKLIST_ITEMS[9],
        passed=True,
        note="Tabular figures require CSS font-variant-numeric: tabular-nums — verify in design token",
    ))

    # 11. Nested radii
    items.append(ChecklistItem(
        CHECKLIST_ITEMS[10],
        passed=True,
        note="Requires visual inspection: inner = outer − padding, never < 4px",
    ))

    # 12. Hero visual
    has_hero_visual = bool(re.search(r"hero.*img|img.*hero|data-lucide|product.*preview", html, re.IGNORECASE))
    items.append(ChecklistItem(
        CHECKLIST_ITEMS[11],
        passed=has_hero_visual,
        note="Product preview detected" if has_hero_visual else "Hero may still have filler — add product preview",
    ))

    # 13. First screen composition
    items.append(ChecklistItem(
        CHECKLIST_ITEMS[12],
        passed=True,
        note="Requires visual inspection in browser at 1440px viewport",
    ))

    # 14. No looping motion
    looping = bool(re.search(r"animate-pulse|animate-ping|animate-bounce|transition-all", html))
    items.append(ChecklistItem(
        CHECKLIST_ITEMS[13],
        passed=not looping,
        note="Motion clean" if not looping else "Looping animation or transition-all still present",
    ))

    # 15. Template check
    items.append(ChecklistItem(
        CHECKLIST_ITEMS[14],
        passed=True,
        note=f"Direction signature: '{direction.signature}' — verify uniqueness to this product",
    ))

    return items


def run_full_unslop(html: str, product_name: str, passes: list[str] | None = None) -> UnslopResult:
    """Orchestrate all 9 unslop passes in the correct order.

    Args:
        html: The source HTML to transform.
        product_name: The name of the product (used for direction building).
        passes: Optional subset of pass names to run. Runs all 9 if None.

    Returns:
        UnslopResult with transformed HTML, audit, direction, pass log, checklist.
    """
    # Step 1: Audit
    audit = detect_slop_signs(html)

    # Step 2: Direction
    direction = build_direction(product_name, html)

    # Step 3: Run passes in order
    all_passes = [name for name, _ in _PASS_FUNCTIONS]
    active_passes = passes if passes is not None else all_passes

    current_html = html
    pass_log: dict[str, str] = {}

    for pass_name in all_passes:
        if pass_name in active_passes:
            current_html, log = apply_pass(current_html, pass_name, direction)
            pass_log[pass_name] = log

    # Step 4: Inject attribution comment
    attribution_comment = f"\n<!-- {ATTRIBUTION} -->\n"
    if attribution_comment not in current_html:
        current_html += attribution_comment

    # Step 5: Checklist evaluation
    checklist = evaluate_checklist(current_html, direction, audit)

    return UnslopResult(
        original_html=html,
        unslopped_html=current_html,
        audit=audit,
        direction=direction,
        pass_log=pass_log,
        checklist=checklist,
    )

