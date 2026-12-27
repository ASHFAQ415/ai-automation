import os
import glob
import re
import yaml
import json

root = r"d:\New folder (3)\ai automation\backend\scratch\claude_skills_research"
skills_by_domain = {}

for skill_md in glob.glob(os.path.join(root, "**", "SKILL.md"), recursive=True):
    rel = os.path.relpath(skill_md, root)
    parts = rel.split(os.sep)
    if parts[0].startswith("."):
        continue
    domain = parts[0]
    
    name = parts[-2]
    desc = ""
    try:
        with open(skill_md, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read(5000)
            if content.startswith("---"):
                match = re.search(r"^---\s*\n(.*?)\n---", content, re.DOTALL)
                if match:
                    front = match.group(1)
                    parsed = yaml.safe_load(front)
                    if isinstance(parsed, dict):
                        name = parsed.get("name", name)
                        desc = str(parsed.get("description", ""))
    except Exception as e:
        pass
    
    if not desc:
        desc = "No description provided in frontmatter."
    else:
        desc = " ".join(desc.strip().split())  # normalize whitespace/newlines
        
    skills_by_domain.setdefault(domain, []).append({
        "name": name,
        "description": desc,
        "path": rel.replace("\\", "/")
    })

# Sort domains and skills within each domain
sorted_domains = {}
for domain in sorted(skills_by_domain.keys()):
    sorted_domains[domain] = sorted(skills_by_domain[domain], key=lambda x: x["name"].lower())

output_file = os.path.join(root, "skills_summary.json")
with open(output_file, "w", encoding="utf-8") as f:
    json.dump(sorted_domains, f, indent=2)

print(f"Successfully processed {sum(len(v) for v in sorted_domains.values())} skills across {len(sorted_domains)} domains.")
