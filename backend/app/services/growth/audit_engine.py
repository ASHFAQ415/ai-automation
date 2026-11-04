"""Comprehensive Lighthouse, DOM, Broken Link, Form & Button Quality Auditor."""
from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

logger = logging.getLogger("growth.audit_engine")


def audit_project_html(project_path: Path) -> dict[str, Any]:
    """Perform a deep static DOM audit on HTML, CSS, and JS files in the project."""
    index_html = project_path / "index.html"
    if not index_html.exists():
        return {
            "overall_score": 0,
            "status": "FAIL",
            "error": f"index.html not found in {project_path}",
        }

    html_content = index_html.read_text(encoding="utf-8", errors="replace")

    # Read accompanying CSS & JS files
    css_content = ""
    for css_file in project_path.glob("**/*.css"):
        css_content += "\n" + css_file.read_text(encoding="utf-8", errors="replace")

    js_content = ""
    for js_file in project_path.glob("**/*.js"):
        js_content += "\n" + js_file.read_text(encoding="utf-8", errors="replace")

    combined_code = html_content + "\n" + js_content

    # ── 1. Mobile Responsiveness Check ───────────────────────────────────────
    mobile_issues: list[str] = []
    mobile_score = 100

    viewport_match = re.search(r'<meta\s+name=["\']viewport["\'][^>]*content=["\']([^"\']+)["\']', html_content, re.I)
    if not viewport_match:
        mobile_issues.append("Missing <meta name='viewport'> tag (critical for mobile rendering)")
        mobile_score -= 40
    else:
        vp_val = viewport_match.group(1).lower()
        if "width=device-width" not in vp_val:
            mobile_issues.append("Viewport missing 'width=device-width'")
            mobile_score -= 20
        if "initial-scale" not in vp_val:
            mobile_issues.append("Viewport missing 'initial-scale=1'")
            mobile_score -= 10

    has_media_queries = bool(re.search(r"@media\s*\([^\)]*max-width", html_content + css_content, re.I))
    has_flex_or_grid = bool(re.search(r"(display:\s*(flex|grid)|class=[\"'][^\"']*(flex|grid|col-))", html_content + css_content, re.I))
    if not has_media_queries and not has_flex_or_grid:
        mobile_issues.append("No responsive media queries (@media) or flexible grid/flexbox layouts detected")
        mobile_score -= 25

    mobile_score = max(0, mobile_score)

    # ── 2. Broken & Placeholder Links Check ──────────────────────────────────
    link_issues: list[str] = []
    link_score = 100
    all_links = re.findall(r'<a\s+[^>]*href=["\']([^"\']*)["\']', html_content, re.I)

    dead_anchor_count = 0
    empty_link_count = 0
    missing_local_files: list[str] = []

    for href in all_links:
        h = href.strip()
        if not h:
            empty_link_count += 1
        elif h == "#":
            dead_anchor_count += 1
        elif not h.startswith(("http://", "https://", "mailto:", "tel:", "javascript:", "#")):
            # Local file reference
            target_clean = h.split("#")[0].split("?")[0]
            if target_clean and not (project_path / target_clean).exists():
                missing_local_files.append(target_clean)

    if empty_link_count > 0:
        link_issues.append(f"Found {empty_link_count} empty link(s) (href='')")
        link_score -= min(30, empty_link_count * 10)

    if dead_anchor_count > 0:
        link_issues.append(f"Found {dead_anchor_count} unhandled placeholder anchor(s) (href='#')")
        link_score -= min(30, dead_anchor_count * 5)

    if missing_local_files:
        link_issues.append(f"Found {len(missing_local_files)} broken local link(s) targeting non-existent files: {missing_local_files[:3]}")
        link_score -= min(40, len(missing_local_files) * 15)

    link_score = max(0, link_score)

    # ── 3. Forms & Buttons Validation ────────────────────────────────────────
    form_button_issues: list[str] = []
    form_button_score = 100

    # Inspect <form> tags
    forms = re.findall(r'<form\b([^>]*)>(.*?)</form>', html_content, re.I | re.DOTALL)
    for idx, (attrs, body) in enumerate(forms, start=1):
        has_action = bool(re.search(r'\baction=["\']([^"\']+)["\']', attrs, re.I))
        has_onsubmit = bool(re.search(r'\bonsubmit=["\']([^"\']+)["\']', attrs, re.I))
        form_id_match = re.search(r'\bid=["\']([^"\']+)["\']', attrs, re.I)
        form_id = form_id_match.group(1) if form_id_match else None

        has_js_listener = bool(form_id and (form_id in combined_code and ("addEventListener" in combined_code or "submit" in combined_code)))

        if not has_action and not has_onsubmit and not has_js_listener:
            form_button_issues.append(f"Form #{idx} (id='{form_id or 'none'}') has no action endpoint, onsubmit handler, or JS submit listener")
            form_button_score -= 25

        inputs = re.findall(r'<input\b([^>]*)>', body, re.I)
        for i_attr in inputs:
            if 'type="submit"' in i_attr.lower() or 'type="button"' in i_attr.lower():
                continue
            if 'name=' not in i_attr.lower() and 'id=' not in i_attr.lower():
                form_button_issues.append("Input field found missing both 'name' and 'id' attributes (cannot be submitted)")
                form_button_score -= 10
                break

    # Inspect <button> tags
    buttons = re.findall(r'<button\b([^>]*)>(.*?)</button>', html_content, re.I | re.DOTALL)
    dead_buttons = 0
    for attrs, body in buttons:
        has_click = bool(re.search(r'\bonclick=["\']([^"\']+)["\']', attrs, re.I))
        is_submit = bool(re.search(r'\btype=["\']submit["\']', attrs, re.I))
        btn_id_match = re.search(r'\bid=["\']([^"\']+)["\']', attrs, re.I)
        btn_id = btn_id_match.group(1) if btn_id_match else None
        has_js_click = bool(btn_id and btn_id in combined_code and ("addEventListener" in combined_code or "onclick" in combined_code))

        if not has_click and not is_submit and not has_js_click:
            dead_buttons += 1

    if dead_buttons > 0:
        form_button_issues.append(f"Found {dead_buttons} non-interactive button(s) with no onclick handler, type='submit', or JS event listener")
        form_button_score -= min(40, dead_buttons * 10)

    form_button_score = max(0, form_button_score)

    # ── 4. SEO & Accessibility Foundations ───────────────────────────────────
    seo_issues: list[str] = []
    seo_score = 100

    title_match = re.search(r'<title\b[^>]*>(.*?)</title>', html_content, re.I)
    if not title_match or not title_match.group(1).strip():
        seo_issues.append("Missing or empty <title> tag")
        seo_score -= 30
    elif len(title_match.group(1).strip()) < 10:
        seo_issues.append("Page title is too short (< 10 chars)")
        seo_score -= 10

    if not re.search(r'<meta\s+name=["\']description["\'][^>]*content=["\']([^"\']{20,})["\']', html_content, re.I):
        seo_issues.append("Missing descriptive meta description (recommended: 50-160 chars)")
        seo_score -= 25

    images_missing_alt = len(re.findall(r'<img\b(?![^>]*\balt=)[^>]*>', html_content, re.I))
    if images_missing_alt > 0:
        seo_issues.append(f"Found {images_missing_alt} image(s) missing alt text (hurts SEO & accessibility)")
        seo_score -= min(20, images_missing_alt * 5)

    if "<h1" not in html_content.lower():
        seo_issues.append("Missing main <h1> heading tag")
        seo_score -= 15

    seo_score = max(0, seo_score)

    # ── Overall Composite Lighthouse Score ───────────────────────────────────
    overall_score = round((mobile_score * 0.3) + (link_score * 0.25) + (form_button_score * 0.25) + (seo_score * 0.2))
    passed = overall_score >= 80

    return {
        "overall_score": overall_score,
        "status": "PASS" if passed else "WARN" if overall_score >= 60 else "FAIL",
        "total_links_checked": len(all_links),
        "total_forms_checked": len(forms),
        "total_buttons_checked": len(buttons),
        "categories": {
            "mobile_responsiveness": {
                "score": mobile_score,
                "issues": mobile_issues,
            },
            "link_integrity": {
                "score": link_score,
                "issues": link_issues,
            },
            "forms_and_buttons": {
                "score": form_button_score,
                "issues": form_button_issues,
            },
            "seo_and_accessibility": {
                "score": seo_score,
                "issues": seo_issues,
            },
        },
    }

