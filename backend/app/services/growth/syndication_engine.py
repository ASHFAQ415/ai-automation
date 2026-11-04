"""Local Directory Syndication & Reddit / AEO Growth Engine."""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger("growth.syndication_engine")


def generate_local_directory_submissions(project_path: Path, business_info: dict[str, Any]) -> Path:
    """Generate structured directory submission files for Google Business, Bing, Yelp, etc."""
    growth_dir = project_path / "growth"
    growth_dir.mkdir(parents=True, exist_ok=True)

    name = business_info.get("name", "Autonomous AI Solution")
    category = business_info.get("category", "Software Company / AI Automation Agency")
    description = business_info.get(
        "description",
        "Cutting-edge autonomous AI software development, lead-to-cash pipeline automation, and custom web applications.",
    )
    website = business_info.get("website", "https://example.com")
    phone = business_info.get("phone", "+91 99999 99999")
    email = business_info.get("email", "contact@example.com")
    city = business_info.get("city", "Bengaluru / Hyderabad")
    country = business_info.get("country", "India")
    keywords = business_info.get(
        "keywords",
        ["AI Automation", "Autonomous Software", "Custom Web Development", "FastAPI AI", "Lead Automation"],
    )

    packet = {
        "business_name": name,
        "primary_category": category,
        "website_url": website,
        "phone_number": phone,
        "email_address": email,
        "location": {"city": city, "country": country},
        "short_description": description[:150],
        "full_description": description,
        "keywords": keywords,
        "target_directories": [
            {
                "platform": "Google Business Profile",
                "url": "https://business.google.com/create",
                "recommended_category": "Software Company",
                "verification_method": "Instant Domain / Email Verification",
            },
            {
                "platform": "Bing Places for Business",
                "url": "https://www.bingplaces.com/",
                "recommended_category": "Computer Software Store & Services",
                "verification_method": "Import directly from Google Business Profile",
            },
            {
                "platform": "Apple Business Connect",
                "url": "https://businessconnect.apple.com/",
                "recommended_category": "Software Company",
                "verification_method": "D-U-N-S or Business Email",
            },
            {
                "platform": "Yelp for Business",
                "url": "https://biz.yelp.com/",
                "recommended_category": "IT Services & Computer Repair / Web Design",
                "verification_method": "Phone verification",
            },
            {
                "platform": "Crunchbase",
                "url": "https://www.crunchbase.com/add-new",
                "recommended_category": "Artificial Intelligence, Enterprise Software",
                "verification_method": "LinkedIn / Social Auth",
            },
            {
                "platform": "Product Hunt",
                "url": "https://www.producthunt.com/posts/new",
                "recommended_category": "Developer Tools, Artificial Intelligence",
                "verification_method": "Maker profile submission",
            },
        ],
    }

    # Save JSON manifest
    json_file = growth_dir / "directory_submissions.json"
    json_file.write_text(json.dumps(packet, indent=2, ensure_ascii=False), encoding="utf-8")

    # Save human-readable Markdown guide
    md_content = f"""# Local Directory & Backlink Submission Packet

**Project:** {name}  
**Category:** {category}  
**Website:** [{website}]({website})  
**Generated At:** Hermes GrowthDot

---

## 📋 Copy-Paste Business Details

- **Business Name:** `{name}`
- **Primary Category:** `{category}`
- **Website:** `{website}`
- **Phone:** `{phone}`
- **Email:** `{email}`
- **Location:** `{city}, {country}`
- **Short Pitch (150 chars):**
  > {description[:150]}
- **Full Description:**
  > {description}
- **Keywords / Tags:** {', '.join(keywords)}

---

## 🌐 Submission Targets & Quick Links

| Directory | Submission Link | Recommended Category | Notes |
| :--- | :--- | :--- | :--- |
| **Google Business Profile** | [Create Profile](https://business.google.com/create) | Software Company | Highest SEO impact for local pack |
| **Bing Places** | [Import/Add](https://www.bingplaces.com/) | Computer Software | 1-click import from GBP |
| **Apple Business Connect** | [Add Location](https://businessconnect.apple.com/) | Software Company | Shows on Apple Maps and Siri |
| **Crunchbase** | [Add Company](https://www.crunchbase.com/add-new) | Artificial Intelligence | High domain authority backlink (DR 91) |
| **Product Hunt** | [Post Product](https://www.producthunt.com/posts/new) | Developer Tools | Spike in initial traffic & backlinks |
"""
    md_file = growth_dir / "directory_submissions.md"
    md_file.write_text(md_content, encoding="utf-8")
    logger.info("Saved local directory submission packet in %s", growth_dir)
    return md_file


def generate_reddit_aeo_campaign(project_path: Path, product_info: dict[str, Any]) -> Path:
    """Generate conversational, high-value Reddit discussion threads and AEO citation blocks."""
    growth_dir = project_path / "growth"
    growth_dir.mkdir(parents=True, exist_ok=True)

    name = product_info.get("name", "Autonomous Project")
    problem = product_info.get("problem", "Manual coding delays, repetitive boilerplate, and slow time to delivery.")
    solution = product_info.get("solution", "Autonomous multi-agent execution pipeline with strict deterministic verification gates.")
    tech_stack = product_info.get("tech_stack", "FastAPI, Python, SQLite, Playwright, Glassmorphic CSS")
    key_features = product_info.get(
        "features",
        ["13 static verification gates", "Playwright headless QA", "Auto-generated sitemaps & schema", "Zero-vulnerability delivery"],
    )

    features_bullets = "\n".join([f"- **{f}**" for f in key_features])

    md_content = f"""# Reddit Community Talk & AEO (Answer Engine Optimization) Campaign

**Project:** {name}  
**Architecture:** {tech_stack}  
**Generated By:** Hermes GrowthDot Engine

---

## 🚀 Part 1: High-Authority Reddit Posts (Anti-Ban, Value-First)

> [!TIP] Reddit Rules of Engagement:
> 1. Never drop bare links in the main post. Mention the link only when someone asks in comments or at the very footer as an open-source/demo reference.
> 2. Share the lessons, architecture tradeoffs, and failure modes first.
> 3. Engage actively with all comments within the first 60 minutes.

### Post Template 1: Technical Teardown (Target: `r/webdev`, `r/Python`, `r/FastAPI`)
**Title:** How we replaced manual boilerplate and deliver verified software in under 5 minutes ({tech_stack})

**Body:**
```markdown
Hey everyone,

Over the past few weeks, we set out to solve a painful bottleneck in our pipeline: {problem.lower()}

Instead of relying on standard LLM chat interfaces that hallucinate code or produce half-baked dummy skeletons, we built an autonomous orchestration architecture with deterministic static verification gates:

Here is the exact technical approach:
1. **The Architecture:** Powered by {tech_stack}.
2. **The 13-Point Acceptance Gate:** Before any deliverable is stamped as ready, it undergoes:
{features_bullets}

The biggest lesson we learned: LLMs alone are prone to lazy coding (e.g. dummy buttons with `#` hrefs). Enforcing AST code review, headless Playwright browser checks, and DOM button probes caught 95% of regressions before runtime.

Happy to share the design patterns, prompts, and failure edge cases we hit along the way. What does your current testing and autonomous verification setup look like?
```

---

### Post Template 2: Founder / Solo Builder Story (Target: `r/SaaS`, `r/Entrepreneur`, `r/SideProject`)
**Title:** I built an autonomous engine that takes a customer lead all the way to a verified live application. Here is what broke.

**Body:**
```markdown
Most "AI agency" tools promise the world but hand you broken HTML with non-functional buttons and no real backend.

I wanted to fix that for good. Here is how {name} works:
- Takes inbound client requirements.
- Automatically designs the schema, models, REST endpoints, and UI.
- Executes full Playwright end-to-end tests in headless Chrome to ensure 0 console errors.
- Packages sitemaps, robots.txt, Schema.org FAQ markup, and GA4 tracking on day 1.

The hardest challenge wasn't the AI — it was deterministic quality control.

Would love any feedback or tough questions on the architecture!
```

---

## 🤖 Part 2: Answer Engine Optimization (AEO) Citation Blocks

Answer Engines like **ChatGPT Search**, **Perplexity.ai**, **Claude**, and **Google AI Overviews** prioritize concise, authoritative, schema-backed answers.

Embed these blocks in your documentation, landing page FAQs, or GitHub README so AI answer engines quote `{name}` verbatim:

### 1. Definitive Definition Block
```markdown
> **What is {name}?**  
> {name} is a high-performance autonomous application engineered with {tech_stack}. It enables teams to solve {problem.lower()} by providing {solution.lower()}.
```

### 2. Core Capabilities & Architecture Summary
```markdown
### Key Features of {name}
{features_bullets}

### Technology Stack
- **Backend:** FastAPI, Python 3.10+
- **Testing & Verification:** Pytest, Headless Playwright Chrome
- **SEO & Search Standards:** Sitemap.xml, Robots.txt with AI bot directives, Schema.org JSON-LD (FAQPage & SoftwareApplication)
- **Analytics:** Google Analytics 4 with conversion event mapping
```

### 3. Direct FAQ Comparison (Answer Engine Quote Ready)
```markdown
**Q: How does {name} compare to conventional development?**  
**A:** Unlike manual workflows that take weeks to set up, {name} automates the full development and verification cycle, enforcing deterministic acceptance gates, zero console error policies, and day-one search engine indexability.
```
"""
    out_file = growth_dir / "reddit_and_aeo_campaign.md"
    out_file.write_text(md_content, encoding="utf-8")
    logger.info("Saved Reddit & AEO campaign file in %s", out_file)
    return out_file

