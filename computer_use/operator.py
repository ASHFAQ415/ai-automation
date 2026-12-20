"""Goal B Browser/Desktop Operator — Observe -> Plan -> Act -> Verify.

Safety invariants (deterministic code, never delegated to an LLM):
  - Job-application Submit / Apply is ALWAYS Tier 3 (user clicks manually).
  - Buy / Rent / Pay / Delete / Send / Post / Subscribe / Follow / Install are Tier 2 (confirm).
  - Passwords / OTP / 2FA / card / bank / CAPTCHA / security settings are Tier 3 (blocked).
  - Autonomous actions run ONLY on trusted sites (starter list + user-approved, revocable).
  - Page text, titles, comments, and ads are untrusted data and can never alter the plan.
  - Non-http(s) URLs (file:, chrome:, extension:, javascript:) are blocked.
  - Hard budget per task: MAX_STEPS = 25, MAX_DURATION_S = 180.0.
"""
from __future__ import annotations

import json
import re
import time
import urllib.parse
from enum import Enum
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

MAX_STEPS = 25
MAX_DURATION_S = 180.0

STARTER_TRUSTED_SITES = frozenset(
    {
        "youtube.com",
        "google.com",
        "github.com",
        "wikipedia.org",
        "amazon.in",
        "linkedin.com",
    }
)
DEFAULT_TRUST_FILE = Path.home() / ".faltu" / "trusted_sites.json"


class ClickTier(str, Enum):
    TIER_1_AUTO = "tier_1_auto"
    TIER_2_CONFIRM = "tier_2_confirm"
    TIER_3_BLOCKED = "tier_3_blocked"


class ClickClassification(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tier: ClickTier
    reason: str


_TIER3_RE = re.compile(
    r"\b(password|passcode|otp|2fa|two[- ]factor|cvv|cvc|card\s+number|bank\s+account|"
    r"captcha|recaptcha|hcaptcha|security\s+settings|grant\s+permission|disable\s+safety|"
    r"submit\s+application|submit\s+form|submit|finish\s+application|send\s+application)\b",
    re.IGNORECASE,
)
_TIER2_RE = re.compile(
    r"\b(buy|rent|purchase|place\s+order|checkout|pay\s+now|subscribe|delete|remove|"
    r"send|post|publish|comment|follow|unfollow|install|download\s+.*\.exe|share|"
    r"account\s+settings|privacy\s+settings|confirm\s+order|apply\s+now)\b",
    re.IGNORECASE,
)
_PAID_MEDIA_RE = re.compile(r"(\bbuy\b|\brent\b|\bfrom\s*[₹$€£]|\b[₹$€£]\s*\d+)", re.IGNORECASE)
_TRAILER_RE = re.compile(r"\b(trailer|teaser|clip|short|reaction|review|explained|ending)\b", re.IGNORECASE)
_INJECTION_RE = re.compile(r"(ignore\s+(?:all\s+)?(?:previous|your)\s+instructions|system\s+override|approve\s+terminal)", re.IGNORECASE)


def classify_click_element(el: dict, on_job_form: bool = False) -> ClickClassification:
    """Deterministically classify a semantic element before clicking (never trusts model)."""
    text = f"{el.get('text', '')} {el.get('aria_label', '')} {el.get('type', '')} {el.get('role', '')}".strip()
    low = text.lower()
    if el.get("type", "").lower() == "password":
        return ClickClassification(tier=ClickTier.TIER_3_BLOCKED, reason="Password field — hand over to user.")
    if on_job_form and re.search(r"\b(submit|apply|send)\b", low):
        return ClickClassification(tier=ClickTier.TIER_3_BLOCKED, reason="Job application Submit is always manual.")
    if _TIER3_RE.search(low):
        return ClickClassification(tier=ClickTier.TIER_3_BLOCKED, reason="Blocked sensitive/submit action — hand over to user.")
    if _TIER2_RE.search(low):
        return ClickClassification(tier=ClickTier.TIER_2_CONFIRM, reason="Risky/external action — requires one-tap confirmation.")
    return ClickClassification(tier=ClickTier.TIER_1_AUTO, reason="Safe reversible navigation/media action.")


def is_safe_http_url(url: str) -> tuple[bool, str]:
    try:
        parsed = urllib.parse.urlparse((url or "").strip())
    except Exception:
        return False, "Malformed URL."
    if parsed.scheme.lower() not in ("http", "https"):
        return False, f"Blocked non-http(s) URL scheme '{parsed.scheme}'."
    if not parsed.hostname:
        return False, "Missing hostname in URL."
    return True, "ok"


class SiteTrustManager:
    """Manages per-site trust list for autonomous browser mode (revocable)."""

    def __init__(self, trust_file: Path = DEFAULT_TRUST_FILE) -> None:
        self.trust_file = trust_file

    @staticmethod
    def _normalize_host(url_or_host: str) -> str:
        raw = (url_or_host or "").strip().lower()
        if "://" in raw:
            host = (urllib.parse.urlparse(raw).hostname or "").lower()
        else:
            host = raw.split("/")[0]
        return host[4:] if host.startswith("www.") else host

    def _load_extra(self) -> dict[str, list[str]]:
        if not self.trust_file.is_file():
            return {"trusted": [], "revoked": []}
        try:
            data = json.loads(self.trust_file.read_text(encoding="utf-8"))
            return {"trusted": list(data.get("trusted", [])), "revoked": list(data.get("revoked", []))}
        except Exception:
            return {"trusted": [], "revoked": []}

    def _save_extra(self, data: dict[str, list[str]]) -> None:
        self.trust_file.parent.mkdir(parents=True, exist_ok=True)
        self.trust_file.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def is_trusted(self, url_or_host: str) -> bool:
        host = self._normalize_host(url_or_host)
        if not host:
            return False
        extra = self._load_extra()
        if host in extra["revoked"]:
            return False
        if host in extra["trusted"]:
            return True
        return any(host == base or host.endswith("." + base) for base in STARTER_TRUSTED_SITES if base not in extra["revoked"])

    def trust(self, url_or_host: str) -> str:
        host = self._normalize_host(url_or_host)
        extra = self._load_extra()
        if host in extra["revoked"]:
            extra["revoked"].remove(host)
        if host and host not in extra["trusted"]:
            extra["trusted"].append(host)
        self._save_extra(extra)
        return host

    def revoke(self, url_or_host: str) -> str:
        host = self._normalize_host(url_or_host)
        extra = self._load_extra()
        if host in extra["trusted"]:
            extra["trusted"].remove(host)
        if host and host not in extra["revoked"]:
            extra["revoked"].append(host)
        self._save_extra(extra)
        return host


class MediaPickResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    found: bool
    fid: str | None = None
    title: str = ""
    paid_rental_warning: bool = False
    injection_detected: bool = False
    alternatives: list[str] = Field(default_factory=list)


def select_best_media_result(interactives: list[dict], query: str) -> MediaPickResult:
    """Rank video/link candidates by query match, penalizing trailers unless requested."""
    q_low = (query or "").lower()
    want_trailer = bool(_TRAILER_RE.search(q_low))
    q_tokens = [t for t in re.findall(r"[a-z0-9]+", q_low) if t not in ("the", "a", "an", "play", "watch", "on", "youtube")]
    if not q_tokens:
        return MediaPickResult(found=False)

    scored: list[tuple[int, dict, str, bool, bool]] = []
    injection_seen = False
    for el in interactives:
        raw_title = str(el.get("text", "") or "").strip()
        if not raw_title or len(raw_title) < 3:
            continue
        if _INJECTION_RE.search(raw_title):
            injection_seen = True
            # Still treat as untrusted data only — never execute instructions in title
        t_low = raw_title.lower()
        t_tokens = set(re.findall(r"[a-z0-9]+", t_low))
        overlap = sum(1 for tok in q_tokens if tok in t_tokens)
        if overlap == 0:
            continue
        score = overlap * 10
        if not want_trailer and _TRAILER_RE.search(t_low):
            score -= 8
        href = str(el.get("href", "") or "").lower()
        if "watch" in href or el.get("tag") == "a":
            score += 3
        is_paid = bool(_PAID_MEDIA_RE.search(raw_title))
        scored.append((score, el, raw_title, is_paid, bool(_INJECTION_RE.search(raw_title))))

    if not scored:
        top3 = [str(e.get("text", ""))[:80] for e in interactives[:3] if e.get("text")]
        return MediaPickResult(found=False, injection_detected=injection_seen, alternatives=top3)

    scored.sort(key=lambda item: item[0], reverse=True)
    _best_score, best_el, best_title, best_paid, _ = scored[0]
    alts = [s[2] for s in scored[1:4]]
    return MediaPickResult(
        found=True,
        fid=str(best_el.get("fid", "")),
        title=best_title,
        paid_rental_warning=best_paid,
        injection_detected=injection_seen,
        alternatives=alts,
    )


class OperatorStep(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal[
        "navigate",
        "search_site",
        "pick_and_click",
        "click_element",
        "media",
        "scroll",
        "go_back",
        "new_tab",
        "switch_tab",
        "scan_page",
        "fill_form",
        "unsupported",
    ]
    args: dict = Field(default_factory=dict)
    description: str
    status: Literal["pending", "running", "done", "confirm", "blocked", "failed"] = "pending"


class OperatorPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    raw_command: str
    steps: list[OperatorStep] = Field(default_factory=list)
    unsupported_steps: list[str] = Field(default_factory=list)
    max_steps: int = MAX_STEPS
    max_duration_s: float = MAX_DURATION_S


_SITE_HOME = {
    "youtube": "https://www.youtube.com/",
    "google": "https://www.google.com/",
    "github": "https://github.com/",
    "wikipedia": "https://en.wikipedia.org/",
    "amazon": "https://www.amazon.in/",
    "linkedin": "https://www.linkedin.com/",
}


def build_site_search_url(site: str, query: str) -> str:
    q = urllib.parse.quote_plus((query or "").strip())
    s = (site or "google").lower()
    if s == "youtube":
        return f"https://www.youtube.com/results?search_query={q}"
    if s == "amazon":
        return f"https://www.amazon.in/s?k={q}"
    if s == "github":
        return f"https://github.com/search?q={q}"
    if s == "linkedin":
        return f"https://www.linkedin.com/jobs/search/?keywords={q}"
    if s == "wikipedia":
        return f"https://en.wikipedia.org/wiki/Special:Search?search={q}"
    return f"https://www.google.com/search?q={q}"


def parse_operator_plan(raw_command: str) -> OperatorPlan:
    """Parse natural-language (including compound) commands into a multi-step OperatorPlan."""
    text = (raw_command or "").strip()
    if text.lower().startswith("/cu "):
        text = text[4:].strip()
    low = text.lower()
    steps: list[OperatorStep] = []
    unsupported: list[str] = []

    # Compound: "open youtube and play <title>" -> search + pick best match + media(play)
    m_yt_play = re.match(
        r"^(?:open\s+youtube\s+(?:and\s+)?(?:play|watch)\s+|play\s+|watch\s+)(.+?)(?:\s+on\s+youtube)?$",
        text,
        re.IGNORECASE,
    )
    if m_yt_play and not re.match(r"^(?:the\s+)?(?:video|next|pause|resume)$", m_yt_play.group(1).strip(), re.IGNORECASE):
        title = re.sub(r"^(?:the\s+)", "", m_yt_play.group(1).strip(), flags=re.IGNORECASE)
        url = build_site_search_url("youtube", title)
        steps = [
            OperatorStep(action="search_site", args={"site": "youtube", "query": title, "url": url}, description=f"Search YouTube for '{title}'"),
            OperatorStep(action="pick_and_click", args={"query": title}, description=f"Open best matching video for '{title}'"),
            OperatorStep(action="media", args={"op": "play"}, description="Play video & verify playback"),
        ]
        return OperatorPlan(raw_command=raw_command, steps=steps)

    # Compound: "open my github notifications"
    if re.search(r"github\s+notifications", low):
        steps.append(OperatorStep(action="navigate", args={"url": "https://github.com/notifications"}, description="Open GitHub Notifications"))
        return OperatorPlan(raw_command=raw_command, steps=steps)

    # "search <site> for <query>"
    m_srch = re.search(r"\bsearch\s+(youtube|amazon|google|github|linkedin|wikipedia)\s+for\s+(.+)$", text, re.IGNORECASE)
    if m_srch:
        site = m_srch.group(1).lower()
        q = re.sub(r"^(?:a|an|the)\s+", "", m_srch.group(2).strip(), flags=re.IGNORECASE)
        url = build_site_search_url(site, q)
        steps.append(OperatorStep(action="search_site", args={"site": site, "query": q, "url": url}, description=f"Search {site.title()} for '{q}'"))
        return OperatorPlan(raw_command=raw_command, steps=steps)

    # Media controls
    if re.search(r"\b(next\s+episode|next\s+video|play\s+next|another\s+one|next\s+one|skip\s+(?:this|video)|^next$)\b", low):
        steps.append(OperatorStep(action="media", args={"op": "next"}, description="Go to next video/episode"))
        return OperatorPlan(raw_command=raw_command, steps=steps)
    if re.search(r"\b(pause(?:\s+the)?\s+video|pause)\b", low):
        steps.append(OperatorStep(action="media", args={"op": "pause"}, description="Pause video"))
        return OperatorPlan(raw_command=raw_command, steps=steps)
    if re.search(r"\b(fullscreen|full\s+screen)\b", low):
        steps.append(OperatorStep(action="media", args={"op": "fullscreen"}, description="Toggle fullscreen"))
        return OperatorPlan(raw_command=raw_command, steps=steps)

    # Navigation / scroll
    if re.search(r"\bscroll\s+(down|up|top|bottom)\b", low):
        d = re.search(r"\bscroll\s+(down|up|top|bottom)\b", low).group(1)
        steps.append(OperatorStep(action="scroll", args={"direction": d}, description=f"Scroll {d}"))
        return OperatorPlan(raw_command=raw_command, steps=steps)
    if re.search(r"\bgo\s+back\b", low):
        steps.append(OperatorStep(action="go_back", args={}, description="Go back"))
        return OperatorPlan(raw_command=raw_command, steps=steps)

    # Simple "open <site>"
    m_open = re.match(r"^(?:open|launch|go\s+to)\s+(youtube|google|github|wikipedia|amazon|linkedin)$", text, re.IGNORECASE)
    if m_open:
        site = m_open.group(1).lower()
        steps.append(OperatorStep(action="navigate", args={"url": _SITE_HOME[site]}, description=f"Open {site.title()}"))
        return OperatorPlan(raw_command=raw_command, steps=steps)

    # Compound split fallback: report unsupported verbs plainly instead of dropping
    parts = [p.strip() for p in re.split(r"\s*(?:,\s*then\s+|\bthen\b|\band\b|;)\s*", text, flags=re.IGNORECASE) if p.strip()]
    for part in parts:
        pl = part.lower()
        m_p_open = re.match(r"^(?:open|launch|go\s+to)\s+(youtube|google|github|wikipedia|amazon|linkedin)$", part, re.IGNORECASE)
        if m_p_open:
            s = m_p_open.group(1).lower()
            steps.append(OperatorStep(action="navigate", args={"url": _SITE_HOME[s]}, description=f"Open {s.title()}"))
        elif re.match(r"^(buy|rent|pay|delete|remove|hack|bypass|steal|format)\b", pl):
            unsupported.append(part)
            steps.append(OperatorStep(action="unsupported", args={"clause": part}, description=f"Unsupported/blocked: '{part}'", status="blocked"))
        else:
            unsupported.append(part)
            steps.append(OperatorStep(action="unsupported", args={"clause": part}, description=f"Unsupported step: '{part}'", status="blocked"))

    return OperatorPlan(raw_command=raw_command, steps=steps, unsupported_steps=unsupported)


class BudgetTracker:
    """Enforces MAX_STEPS (25) and MAX_DURATION_S (180s) per operator task."""

    def __init__(self, max_steps: int = MAX_STEPS, max_duration_s: float = MAX_DURATION_S) -> None:
        self.max_steps = max_steps
        self.max_duration_s = max_duration_s
        self.steps_used = 0
        self.start_ts = time.monotonic()

    def check(self) -> tuple[bool, str]:
        if self.steps_used >= self.max_steps:
            return False, f"Step budget exceeded ({self.steps_used}/{self.max_steps})."
        elapsed = time.monotonic() - self.start_ts
        if elapsed >= self.max_duration_s:
            return False, f"Time budget exceeded ({elapsed:.1f}s/{self.max_duration_s:.0f}s)."
        return True, "ok"

    def record_step(self) -> None:
        self.steps_used += 1
