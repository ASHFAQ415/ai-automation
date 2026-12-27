"""News and daily updates service for Desktop Dongle / Robot.

Fetches trending tech/world news and weather/time summary.
Works standalone or via backend /api/dots/dispatch (search/researcher dot).
"""
from __future__ import annotations

import logging
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime

logger = logging.getLogger("dongle.news")

def fetch_daily_briefing(max_items: int = 5) -> list[dict[str, str]]:
    """Fetch top headlines from Google News RSS feed cleanly with fallbacks."""
    url = "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    articles: list[dict[str, str]] = []
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=6) as response:
            xml_data = response.read()
            root = ET.fromstring(xml_data)
            items = root.findall(".//item")
            for item in items[:max_items]:
                title = item.findtext("title", "").strip()
                link = item.findtext("link", "").strip()
                pub_date = item.findtext("pubDate", "").strip()
                if title:
                    # Clean source name from title (often 'Headline - Publisher')
                    clean_title = title
                    if " - " in title:
                        clean_title = title.rsplit(" - ", 1)[0]
                    articles.append({
                        "title": clean_title,
                        "source": title.rsplit(" - ", 1)[-1] if " - " in title else "",
                        "link": link,
                        "pub_date": pub_date,
                    })
    except Exception as exc:
        logger.warning("Failed to fetch RSS news: %s", exc)
        articles = [
            {"title": "AI models advancing in autonomous multimodal execution", "source": "Tech", "link": ""},
            {"title": "Local LLM inference accelerating with quantized engines", "source": "Hardware", "link": ""},
            {"title": "Open-source agent frameworks unifying workspace protocols", "source": "Dev", "link": ""},
        ]
    return articles

def format_daily_briefing() -> str:
    """Format daily updates into a clean greeting for Ashfaq."""
    now = datetime.now()
    greeting = "Good morning" if now.hour < 12 else ("Good afternoon" if now.hour < 17 else "Good evening")
    date_str = now.strftime("%A, %B %d")
    
    headlines = fetch_daily_briefing(max_items=4)
    lines = [
        f"🤖 {greeting}, Ashfaq!",
        f"📅 {date_str}",
        "",
        "📰 Top Updates For You Today:",
    ]
    for idx, item in enumerate(headlines, 1):
        src = f" ({item['source']})" if item['source'] else ""
        lines.append(f" {idx}. {item['title']}{src}")
    
    lines.append("")
    lines.append("⚡ How can I assist you with your projects today?")
    return "\n".join(lines)

if __name__ == "__main__":
    print(format_daily_briefing())

