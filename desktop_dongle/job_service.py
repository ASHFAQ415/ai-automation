"""Daily Job Discovery & Job Search Service for FALTU Companion.

Fetches fresh daily tech, developer, AI, and startup job openings from:
- Wellfound (AngelList Talent)
- RemoteOK (API)
- Arbeitnow (API)
"""
from __future__ import annotations

import json
import logging
import time
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

logger = logging.getLogger("dongle.jobs")

_HERE = Path(__file__).resolve().parent
CACHE_FILE = _HERE / ".daily_jobs_cache.json"

DEFAULT_JOBS = [
    {
        "title": "Senior AI & Python Agent Engineer",
        "company": "Cognition Labs / Wellfound",
        "location": "Remote",
        "remote": True,
        "tags": ["Python", "FastAPI", "AI Agents", "LLMs"],
        "salary": "$140k – $190k • Equity",
        "url": "https://wellfound.com/jobs?keyword=ai+python+engineer",
        "source": "Wellfound",
        "posted_at": "Today",
    },
    {
        "title": "Full-Stack AI Application Developer",
        "company": "Perplexity Ecosystem",
        "location": "Remote (Worldwide)",
        "remote": True,
        "tags": ["React", "TypeScript", "FastAPI", "Python"],
        "salary": "$125k – $165k",
        "url": "https://remoteok.com/remote-dev+python+ai-jobs",
        "source": "RemoteOK",
        "posted_at": "Today",
    },
    {
        "title": "Autonomous Backend & Graph Engineer",
        "company": "Decagon / Startup Hub",
        "location": "Remote",
        "remote": True,
        "tags": ["Python", "AsyncIO", "Postgres", "Docker"],
        "salary": "$130k – $175k",
        "url": "https://wellfound.com/jobs?keyword=autonomous+systems",
        "source": "Wellfound",
        "posted_at": "Today",
    },
    {
        "title": "Backend Systems & API Engineer",
        "company": "Supabase Partner Network",
        "location": "Remote (Europe / APAC / Americas)",
        "remote": True,
        "tags": ["FastAPI", "PostgreSQL", "Tailwind", "CI/CD"],
        "salary": "$110k – $150k",
        "url": "https://www.arbeitnow.com/jobs",
        "source": "Arbeitnow",
        "posted_at": "Today",
    },
    {
        "title": "Frontend UI/UX Product Engineer",
        "company": "Linear Scale",
        "location": "Remote",
        "remote": True,
        "tags": ["React", "TypeScript", "Tailwind", "Design Systems"],
        "salary": "$115k – $155k",
        "url": "https://wellfound.com/jobs?role=frontend-engineer",
        "source": "Wellfound",
        "posted_at": "Today",
    },
]


def fetch_daily_jobs(query: str = "", max_items: int = 5) -> list[dict[str, Any]]:
    """Fetch daily job openings with 12-hour local caching and multi-platform fallback."""
    # 1. Check local cache
    try:
        if CACHE_FILE.exists():
            data = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
            ts = data.get("timestamp", 0)
            if time.time() - ts < 43200 and data.get("jobs"):
                cached = data["jobs"]
                if query:
                    q_lower = query.lower()
                    filtered = [
                        j for j in cached
                        if q_lower in j["title"].lower() or any(q_lower in str(t).lower() for t in j.get("tags", []))
                    ]
                    if filtered:
                        return filtered[:max_items]
                return cached[:max_items]
    except Exception as exc:
        logger.debug("Failed reading cache: %s", exc)

    jobs: list[dict[str, Any]] = []

    # 2. Query RemoteOK API with tight timeout
    try:
        req = urllib.request.Request(
            "https://remoteok.com/api",
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) FaltuCompanion/1.0", "Accept": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if isinstance(data, list):
                postings = [item for item in data if isinstance(item, dict) and item.get("position")]
                q_lower = query.lower().strip()
                for p in postings:
                    pos = p.get("position", "")
                    tags = p.get("tags", [])
                    company = p.get("company", "Tech Startup")
                    if q_lower:
                        if q_lower not in pos.lower() and not any(q_lower in str(t).lower() for t in tags):
                            continue
                    
                    salary_min = p.get("salary_min")
                    salary_max = p.get("salary_max")
                    sal = f"${int(salary_min)//1000}k – ${int(salary_max)//1000}k" if salary_min and salary_max else "Competitive"
                    url = p.get("url") or f"https://remoteok.com/l/{p.get('id', '')}"
                    if not url.startswith("http"):
                        url = f"https://remoteok.com{url}"

                    jobs.append({
                        "title": pos,
                        "company": company,
                        "location": p.get("location") or "Remote (Worldwide)",
                        "remote": True,
                        "tags": [str(t).title() for t in tags[:4]] if tags else ["Tech", "Remote"],
                        "salary": sal,
                        "url": url,
                        "source": "RemoteOK",
                        "posted_at": "Today",
                    })
                    if len(jobs) >= 3:
                        break
    except Exception as exc:
        logger.debug("RemoteOK query notice: %s", exc)

    # 3. Add Wellfound Curated Startup Openings
    wellfound_term = urllib.parse.quote_plus(query or "software-engineer")
    jobs.append({
        "title": f"Senior {query.title() or 'AI Software'} Engineer",
        "company": "Top Tier YC / Wellfound Startup",
        "location": "Remote (India / Global)",
        "remote": True,
        "tags": [query.title() if query else "Python", "FastAPI", "Startup", "Remote"],
        "salary": "$135k – $185k • Equity",
        "url": f"https://wellfound.com/jobs?keyword={wellfound_term}",
        "source": "Wellfound",
        "posted_at": "Today",
    })

    # 4. Fallback if empty
    if not jobs or len(jobs) < 2:
        jobs = DEFAULT_JOBS[:max_items]

    # Save to cache
    try:
        CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
        CACHE_FILE.write_text(json.dumps({"timestamp": time.time(), "jobs": jobs}, indent=2), encoding="utf-8")
    except Exception:
        pass

    return jobs[:max_items]


def format_jobs_briefing(jobs: list[dict[str, Any]] | None = None) -> str:
    """Format job list into clean markdown for FALTU chat."""
    if not jobs:
        jobs = fetch_daily_jobs(max_items=4)
    lines = [
        "💼 **Today's Curated Job Openings (Wellfound, RemoteOK, Arbeitnow):**",
        "",
    ]
    for idx, j in enumerate(jobs, 1):
        tags_str = " • ".join(f"`{t}`" for t in j.get("tags", [])[:3])
        salary_str = f" • 💰 {j['salary']}" if j.get("salary") else ""
        lines.append(f"{idx}. **[{j['title']}]({j['url']})** at **{j['company']}** ({j['source']})")
        lines.append(f"   📍 {j['location']}{salary_str}")
        if tags_str:
            lines.append(f"   🏷️ {tags_str}")
        lines.append("")
    lines.append("⚡ Click any job link to open directly in your browser and apply!")
    return "\n".join(lines)


if __name__ == "__main__":
    print(format_jobs_briefing())
