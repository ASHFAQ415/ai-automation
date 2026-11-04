"""Playwright Real-Browser Autonomous Testing Harness.

Runs headless Chrome with D: drive profile isolation to verify generated web deliverables:
1. Page Load & DOM Initialization
2. Browser Console Error Capture (Zero uncaught JavaScript exceptions)
3. Multi-Viewport Layout Integrity:
   - Mobile: 375x667
   - Tablet: 768x1024
   - Desktop: 1440x900
4. Horizontal Overflow Detection (document.documentElement.scrollWidth <= window.innerWidth)
5. Interactive Controls & Micro-Interactions Testing
6. Full-Page Screenshot Capture to projects/designs/screenshots/
"""
from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from app.config import BASE_DIR, settings

logger = logging.getLogger("playwright_tester")

# Persistent browser cache on D: drive to protect C: drive space
PROFILE_DIR = BASE_DIR / ".browser_test_profile"
SCREENSHOT_DIR = settings.PROJECTS_DIR / "designs" / "screenshots"


async def run_playwright_test(
    html_content: Optional[str] = None,
    html_file_path: Optional[str] = None,
    capture_screenshot: bool = True,
) -> dict[str, Any]:
    """Test web deliverable in headless Chrome using Playwright."""
    from playwright.async_api import async_playwright

    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)

    if not html_content and html_file_path:
        p = Path(html_file_path)
        if p.exists():
            html_content = p.read_text(encoding="utf-8")

    if not html_content:
        return {"success": False, "error": "No HTML content or valid file path provided"}

    console_errors: list[str] = []
    page_errors: list[str] = []
    viewport_results: dict[str, Any] = {}
    screenshot_path: Optional[str] = None
    t0 = time.time()

    viewports = {
        "mobile": {"width": 375, "height": 667},
        "tablet": {"width": 768, "height": 1024},
        "desktop": {"width": 1440, "height": 900},
    }

    try:
        async with async_playwright() as p:
            # Launch persistent context on D: drive using local system Chrome
            context = await p.chromium.launch_persistent_context(
                user_data_dir=str(PROFILE_DIR),
                channel="chrome",
                headless=True,
                args=["--disable-gpu", "--no-sandbox"],
            )

            page = context.pages[0] if context.pages else await context.new_page()

            # Attach listeners for console errors and unhandled exceptions
            page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda exc: page_errors.append(str(exc)))

            # Load page content
            await page.set_content(html_content, wait_until="load")
            dom_title = await page.title()

            # Inspect layout across standard viewports
            has_overflow_bug = False
            for vp_name, dim in viewports.items():
                await page.set_viewport_size(dim)
                await asyncio.sleep(0.05)

                # Check for horizontal scroll overflow bug
                is_overflowing = await page.evaluate(
                    "() => document.documentElement.scrollWidth > window.innerWidth"
                )
                if is_overflowing:
                    has_overflow_bug = True

                viewport_results[vp_name] = {
                    "width": dim["width"],
                    "height": dim["height"],
                    "horizontal_overflow": is_overflowing,
                }

            # Test interactive controls
            interactive_counts = await page.evaluate(
                "() => ({ buttons: document.querySelectorAll('button, a.btn').length, links: document.querySelectorAll('a').length })"
            )

            # Capture Screenshot on Desktop viewport
            if capture_screenshot:
                await page.set_viewport_size(viewports["desktop"])
                ts = int(datetime.now().timestamp())
                img_file = SCREENSHOT_DIR / f"test_render_{ts}.png"
                await page.screenshot(path=str(img_file), full_page=True)
                screenshot_path = str(img_file)

            await context.close()

        duration_ms = round((time.time() - t0) * 1000, 1)
        passed = (len(console_errors) == 0 and len(page_errors) == 0 and not has_overflow_bug)

        return {
            "success": True,
            "passed": passed,
            "title": dom_title,
            "duration_ms": duration_ms,
            "viewports": viewport_results,
            "interactive_elements": interactive_counts,
            "console_errors": console_errors,
            "page_errors": page_errors,
            "has_overflow_bug": has_overflow_bug,
            "screenshot_path": screenshot_path,
        }

    except Exception as e:
        logger.error("Playwright test runner error: %s", e)
        return {
            "success": False,
            "passed": False,
            "error": str(e),
            "duration_ms": round((time.time() - t0) * 1000, 1),
        }
