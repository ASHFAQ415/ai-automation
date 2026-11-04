"""Google Analytics 4 (GA4) & Custom Conversion Tracking Engine."""
from __future__ import annotations

import logging
import re
from pathlib import Path

logger = logging.getLogger("growth.analytics_engine")


def build_ga4_snippet(measurement_id: str) -> str:
    """Build production GA4 gtag.js script with conversion auto-tracking."""
    clean_id = measurement_id.strip()
    return f"""<!-- Google Analytics 4 (GA4) with Conversion Tracking injected by Hermes GrowthDot -->
<script async src="https://www.googletagmanager.com/gtag/js?id={clean_id}"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', '{clean_id}', {{
    'send_page_view': true,
    'custom_map': {{
      'dimension1': 'user_role',
      'metric1': 'conversion_value'
    }}
  }});

  // Conversion Event Trackers
  document.addEventListener('DOMContentLoaded', function() {{
    // 1. Form Submission Conversions
    document.querySelectorAll('form').forEach(function(form) {{
      form.addEventListener('submit', function() {{
        var formId = form.id || form.getAttribute('name') || 'unnamed_form';
        gtag('event', 'lead_form_submit', {{
          'event_category': 'conversion',
          'event_label': formId,
          'value': 1
        }});
      }});
    }});

    // 2. CTA & Button Click Conversions
    document.querySelectorAll('button, a.cta, .btn-primary, [role="button"]').forEach(function(btn) {{
      btn.addEventListener('click', function() {{
        var btnText = (btn.innerText || btn.getAttribute('aria-label') || 'button').trim().substring(0, 50);
        gtag('event', 'cta_button_click', {{
          'event_category': 'engagement',
          'event_label': btnText
        }});
      }});
    }});
  }});
</script>
"""


def inject_ga4_tracking(project_path: Path, measurement_id: str) -> bool:
    """Inject GA4 script tag and event tracking into project's index.html."""
    if not measurement_id or not measurement_id.strip():
        logger.warning("No GA4 measurement ID provided.")
        return False

    clean_id = measurement_id.strip()
    index_html = project_path / "index.html"
    if not index_html.exists():
        logger.warning("No index.html found at %s to inject GA4", project_path)
        return False

    content = index_html.read_text(encoding="utf-8", errors="replace")
    snippet = build_ga4_snippet(clean_id)

    # Check if GA4 already injected
    if "googletagmanager.com/gtag/js" in content:
        # Update existing measurement ID
        content = re.sub(
            r"https://www.googletagmanager.com/gtag/js\?id=[A-Za-z0-9_-]+",
            f"https://www.googletagmanager.com/gtag/js?id={clean_id}",
            content,
        )
        content = re.sub(
            r"gtag\('config',\s*'[A-Za-z0-9_-]+'",
            f"gtag('config', '{clean_id}'",
            content,
        )
        index_html.write_text(content, encoding="utf-8")
        logger.info("Updated existing GA4 ID to %s in %s", clean_id, index_html)
        return True

    # Inject right before </head> or at start of <head>
    if "</head>" in content:
        content = content.replace("</head>", f"{snippet}\n</head>")
    elif "<body" in content:
        content = content.replace("<body", f"{snippet}\n<body")
    else:
        content = f"{snippet}\n{content}"

    index_html.write_text(content, encoding="utf-8")
    logger.info("Successfully injected GA4 snippet (%s) into %s", clean_id, index_html)
    return True

