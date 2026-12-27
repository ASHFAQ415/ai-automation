import json
import os

json_path = r"d:\New folder (3)\ai automation\backend\scratch\claude_skills_research\skills_summary.json"
artifact_path = r"C:\Users\MOHD ASHFAQ\.gemini\antigravity\brain\e6730cb6-5bb0-480e-921d-f2579a122164\claude_skills_catalog.md"

with open(json_path, "r", encoding="utf-8") as f:
    domains = json.load(f)

lines = []
lines.append("# Complete Claude Skills Catalog (alirezarezvani/claude-skills)")
lines.append("")
lines.append("> Comprehensive audit of all **411 production-ready skills** across **20 domains** from [github.com/alirezarezvani/claude-skills](https://github.com/alirezarezvani/claude-skills).")
lines.append("")
lines.append("## Domain Summary Table")
lines.append("")
lines.append("| # | Domain | Skills Count | Description / Focus Area |")
lines.append("|---|---|---|---|")

domain_descriptions = {
    "agent-launcher": "Anthropic Claude Managed Agents launcher, interview, stage-launch, grade-iterate",
    "business-growth": "Customer success, sales engineering, revops, proposals & contracts",
    "business-operations": "Internal ops, vendor management, procurement, capacity & process mapping",
    "c-level-advisor": "Executive advisory across the full C-suite (CEO, CTO, CFO, CMO, CRO, CISO, etc.)",
    "c-level-agents": "Founder-mode autonomous decision agents, boardroom reviews, strategic sprints",
    "commercial": "Pricing strategy, deal desk, partnerships, RFP responses, channel economics",
    "compliance-os": "Audit readiness, control frameworks, governance workflows",
    "engineering": "Advanced engineering (RAG, agent harness, memory engineering, chaos testing, SLOs)",
    "engineering-team": "Core engineering (full-stack, frontend, backend, testing, Playwright, DevOps, a11y)",
    "finance": "Financial modeling, DCF, SaaS metrics, month-end close, LP deal screening",
    "loop-library": "Bounded AI-agent loop discovery, audit, repair, and synthesis",
    "markdown-html": "Interactive HTML generation from Markdown (reports, 2-col code reviews, slides)",
    "marketing": "Top-level marketing execution (landing pages, LinkedIn organic growth engine)",
    "marketing-skill": "Marketing pods: SEO, AEO (Answer Engine Opt), CRO, copy, growth, intelligence",
    "product-team": "Product management, user research, PRD synthesis, Apple HIG, UI finish QA",
    "productivity": "Executive capture, inbox triage, reflection, deep work, meetings cost gates",
    "project-management": "Scrum master, Jira/Confluence workflows, flow metrics, agile delivery",
    "ra-qm-team": "Regulatory affairs & quality management (ISO 13485, EU MDR, FDA, CMMC 2.0, SOC 2)",
    "research": "Academic research, literature review, grant writing (NIH), patent search, NotebookLM",
    "research-ops": "Enterprise research operations (clinical, market, product, interview mapping)"
}

idx = 1
for domain, skills in domains.items():
    desc = domain_descriptions.get(domain, "Specialized domain workflows")
    lines.append(f"| {idx} | `{domain}` | **{len(skills)}** | {desc} |")
    idx += 1

lines.append("")
lines.append("---")
lines.append("")

for domain, skills in domains.items():
    lines.append(f"## {domain} ({len(skills)} skills)")
    lines.append("")
    for s in skills:
        lines.append(f"### `{s['name']}`")
        lines.append(f"- **Path:** `{s['path']}`")
        lines.append(f"- **Description:** {s['description']}")
        lines.append("")
    lines.append("---")
    lines.append("")

with open(artifact_path, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

print(f"Artifact written to {artifact_path} with {len(domains)} domains.")

