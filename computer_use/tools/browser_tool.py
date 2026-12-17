"""Phase 6 Agent-Owned Playwright Browser — isolated profile + strict domain allowlist."""
from __future__ import annotations

import urllib.parse
from pathlib import Path

ALLOWED_BROWSER_DOMAINS = frozenset(
    {
        "youtube.com",
        "www.youtube.com",
        "google.com",
        "www.google.com",
        "en.wikipedia.org",
        "wikipedia.org",
        "github.com",
        "docs.python.org",
    }
)


def is_allowed_browser_url(url: str) -> tuple[bool, str]:
    """Allow only HTTPS URLs whose hostname is on ALLOWED_BROWSER_DOMAINS."""
    try:
        parsed = urllib.parse.urlparse((url or "").strip())
    except Exception:
        return False, "Malformed URL."
    if parsed.scheme != "https":
        return False, f"Only HTTPS URLs allowed (got '{parsed.scheme}')."
    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_BROWSER_DOMAINS:
        return False, f"Domain '{host}' is not in ALLOWED_BROWSER_DOMAINS."
    return True, "ok"


def run_playwright_isolated_browse(
    url: str,
    profile_dir: Path,
    timeout_ms: int = 15000,
) -> dict:
    """Open an allowlisted HTTPS page in an isolated agent-owned Playwright Chromium profile."""
    ok, reason = is_allowed_browser_url(url)
    if not ok:
        return {"ok": False, "reason": reason, "url": url}

    profile_dir.mkdir(parents=True, exist_ok=True)
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            headless=True,
        )
        try:
            page = ctx.new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
            title = page.title()
            text_preview = (page.inner_text("body") or "")[:500]
            return {
                "ok": True,
                "url": page.url,
                "title": title,
                "preview": text_preview,
                "profile_dir": str(profile_dir),
            }
        finally:
            ctx.close()
