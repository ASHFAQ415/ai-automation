"""Multi-tier AI Engine: Local Ollama (Qwen) -> Groq API -> Heuristics."""
from __future__ import annotations

import json
import logging
from typing import Any



logger = logging.getLogger("ai_engine")


from app.services.llm_provider import llm_registry


async def call_llm(
    prompt: str,
    system_prompt: str | None = None,
    max_tokens: int = 4096,
    preferred_provider: str | None = None,
    preferred_model: str | None = None,
) -> str:
    """Call LLM with extensible multi-tier provider cascade (Ollama -> OpenCode -> DeepSeek -> Nvidia -> Groq)."""
    return await llm_registry.generate_with_fallback(
        prompt=prompt,
        system_prompt=system_prompt,
        preferred_provider=preferred_provider,
        preferred_model=preferred_model,
        max_tokens=max_tokens,
    )


def clean_json_response(raw: str) -> dict[str, Any] | list[Any]:
    """Strip markdown code blocks and parse JSON (handles objects and arrays)."""
    raw = raw.strip()
    if raw.startswith("```"):
        lines = raw.splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        raw = "\n".join(lines).strip()
    
    try:
        data = json.loads(raw)
        if isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict):
            return data[0]
        return data
    except Exception:
        # Try finding json object bracket bounds
        start_obj = raw.find("{")
        end_obj = raw.rfind("}")
        if start_obj != -1 and end_obj != -1 and end_obj > start_obj:
            try:
                return json.loads(raw[start_obj:end_obj+1])
            except Exception:
                pass
        
        # Try finding json array bracket bounds
        start_arr = raw.find("[")
        end_arr = raw.rfind("]")
        if start_arr != -1 and end_arr != -1 and end_arr > start_arr:
            try:
                arr = json.loads(raw[start_arr:end_arr+1])
                if isinstance(arr, list) and len(arr) > 0 and isinstance(arr[0], dict):
                    return arr[0]
                return arr
            except Exception:
                pass
        # BUG #6 FIX: bare `raise` re-raises the LAST inner exception (from array parse),
        # not the original json.JSONDecodeError. Raise a descriptive ValueError instead.
        raise ValueError(f"Could not extract valid JSON from LLM response. Raw content: {raw[:300]!r}")


async def score_and_analyze_lead(lead: dict[str, Any]) -> dict[str, Any]:
    """Score and classify incoming lead (HOT, WARM, COLD)."""
    system_prompt = (
        "You are an expert B2B sales qualification AI. Evaluate this inbound lead.\n"
        "Score from 0 to 100 based on budget, urgency, requirement clarity, and business viability.\n"
        "Classify as:\n"
        "- 'HOT' (score >= 75): clear high budget, urgent need, concrete requirements\n"
        "- 'WARM' (score 45-74): interested, moderate budget or flexible timeline\n"
        "- 'COLD' (score < 45): vague, low budget, student project or spam\n\n"
        "Return ONLY a valid JSON object with keys:\n"
        "{\n"
        '  "score": 85,\n'
        '  "temperature": "HOT",\n'
        '  "reason": "Clear commercial intent with allocated budget and urgent timeline.",\n'
        '  "detected_needs": ["WhatsApp CRM", "Lead Qualification Bot"],\n'
        '  "recommended_deliverable": "Full-Stack Automation Suite",\n'
        '  "estimated_value": "₹35,000 - ₹50,000"\n'
        "}"
    )
    user_prompt = f"""
Lead Name: {lead.get('name')}
Company: {lead.get('company') or 'Not specified'}
Email: {lead.get('email') or 'Not specified'}
Phone: {lead.get('phone') or 'Not specified'}
Requirement: {lead.get('requirement')}
Budget: {lead.get('budget', 'Flexible')}
Timeline: {lead.get('timeline', 'Immediate')}
Source: {lead.get('source', 'website')}
"""
    raw = await call_llm(user_prompt, system_prompt, max_tokens=400)
    try:


        data = clean_json_response(raw)
        # Ensure score bounds
        score = int(data.get("score", 60))
        temp = "HOT" if score >= 75 else ("WARM" if score >= 45 else "COLD")
        data["score"] = score
        data["temperature"] = temp
        return data
    except Exception as e:
        logger.warning("Failed to parse AI scoring: %s. Using heuristic fallback.", e)
        # Heuristic fallback
        req = (lead.get("requirement") or "").lower()
        budget = (lead.get("budget") or "").lower()
        score = 50
        if any(w in req for w in ["urgent", "ready to pay", "build", "immediately", "crm", "automation", "scale"]):
            score += 25
        if any(w in budget for w in ["35", "50", "70", "lakh", "thousand", "k", "$"]):
            score += 20
        temp = "HOT" if score >= 75 else ("WARM" if score >= 45 else "COLD")
        return {
            "score": score,
            "temperature": temp,
            "reason": "Heuristic qualification based on commercial keywords and intent.",
            "detected_needs": ["Custom Business Automation"],
            "recommended_deliverable": "Full-Stack System",
            "estimated_value": lead.get("budget") or "₹25,000 - ₹50,000"
        }


async def generate_project_plan(lead: dict[str, Any], analysis: dict[str, Any]) -> dict[str, Any]:
    """Generate technical goals, architecture, and step-by-step implementation plan with strict domain fidelity."""
    system_prompt = (
        "You are an elite Chief Software Architect and Automation Engineer.\n"
        "Generate a complete, highly specialized, production-grade implementation plan for building a custom client deliverable.\n\n"
        "DOMAIN FIDELITY ARCHITECTURAL RULES:\n"
        "1. DOMAIN EXTRACTION: You MUST tailor the plan's title, deliverable, and core features directly to the client requirement:\n"
        "   - If requirement is a SCHOOL TIMETABLE / SCHEDULE:\n"
        "     * Title: '[Client/School] Timetable & Schedule Management System'\n"
        "     * Deliverable: 'Interactive Multi-Grade Timetable Grid & Resource Scheduler'\n"
        "     * Core Features: ['Dynamic Weekly Timetable Grid (Mon-Fri, Periods 1-7)', 'Teacher & Classroom Conflict Detection Engine', 'Grade/Class Switcher (Grade 10-A, 10-B, 9-A)', 'Live Slot Assignment Modal & CSV/Print Exporter']\n"
        "     * Tech Stack: ['FastAPI', 'Pydantic v2', 'Vanilla JS (ES6+)', 'Glassmorphism CSS', 'CSV/Print Engine']\n"
        "   - If requirement is a RESTAURANT POS / ORDERING:\n"
        "     * Title: '[Client] Smart Restaurant POS & Kitchen Display System'\n"
        "     * Deliverable: 'Real-Time Order & Table Billing Terminal'\n"
        "     * Core Features: ['Visual Table Floor Plan & Status', 'Touch Menu with Category Filter', 'Live Ticket Calculation with Taxes', 'Receipt Generation & Kitchen Dispatch']\n"
        "   - If requirement is a CRM / LEAD PIPELINE:\n"
        "     * Title: '[Client] Enterprise CRM & Sales Pipeline Engine'\n"
        "     * Deliverable: 'Interactive Kanban Deal Pipeline & Contact Hub'\n"
        "     * Core Features: ['Multi-Stage Deal Board (Lead, Qualified, Proposal, Won, Lost)', 'Deal Value Tracking & Metrics', 'Instant Inbound Alerts', 'CSV Data Exporter']\n"
        "   - If requirement is E-COMMERCE / STOREFRONT:\n"
        "     * Title: '[Client] Digital Commerce & Inventory Storefront'\n"
        "     * Deliverable: 'Full-Stack Product Catalog & Cart Checkout System'\n"
        "     * Core Features: ['Product Grid with Filter & Stock Status', 'Real-Time Shopping Cart Drawer', 'Mock Order Checkout Flow', 'Admin Inventory Manager']\n"
        "   - If requirement is a TASK / KANBAN BOARD:\n"
        "     * Title: '[Client] Sprint & Task Orchestration Platform'\n"
        "     * Deliverable: 'Kanban Workflow & Task Tracker'\n"
        "     * Core Features: ['Custom Swimlanes (To Do, In Progress, Review, Done)', 'Priority Badges & Due Date Tracking', 'Subtask Checklists', 'Search & Filtering']\n"
        "2. NEVER output generic 'CRM / Automation Suite' if the client requirement is a Timetable, POS, or specialized domain application!\n"
        "3. Output MUST be ONLY valid JSON matching this schema:\n"
        "{\n"
        '  "title": "Exact Domain System Title",\n'
        '  "target_deliverable": "Domain Deliverable Name",\n'
        '  "core_features": ["Feature 1", "Feature 2", "Feature 3", "Feature 4"],\n'
        '  "tech_stack": ["FastAPI", "Pydantic", "Vanilla JS", "Glassmorphism CSS"],\n'
        '  "architecture_overview": "Detailed description of system components and data flow.",\n'
        '  "implementation_steps": [\n'
        '     {"step": 1, "title": "Scaffold & Config", "description": "Dependencies, runtime configs, and constants", "files": ["requirements.txt", "config.py"]},\n'
        '     {"step": 2, "title": "Domain Backend & APIs", "description": "Data models, seed records, and REST endpoints", "files": ["main.py"]},\n'
        '     {"step": 3, "title": "Interactive Domain UI", "description": "Glassmorphism control center with live JS bindings", "files": ["index.html"]},\n'
        '     {"step": 4, "title": "Documentation & Runner", "description": "README and local launcher script", "files": ["README.md", "run_local.bat"]}\n'
        '  ]\n'
        "}"
    )
    user_prompt = f"""
Client Name: {lead.get('name')}
Company: {lead.get('company') or 'Independent'}
Client Requirement: {lead.get('requirement')}
Budget: {lead.get('budget', 'Flexible')}
Timeline: {lead.get('timeline', 'Immediate')}
AI Analysis Summary: {json.dumps(analysis)}
"""
    raw = await call_llm(user_prompt, system_prompt, max_tokens=1500)
    try:
        return clean_json_response(raw)
    except Exception as e:
        logger.warning("Failed to parse AI plan: %s. Using domain-intelligent plan fallback.", e)
        req = (lead.get("requirement") or "").lower()
        client_name = lead.get("name", "Client")
        comp = lead.get("company") or client_name

        if any(k in req for k in ["timetable", "schedule", "school", "period", "class"]):
            return {
                "title": f"{comp} School Timetable Management System",
                "target_deliverable": "Enterprise School Timetable & Resource Scheduling Suite",
                "core_features": [
                    "Dynamic Timetable Grid with Mon-Fri Periods 1-7",
                    "Teacher & Classroom Conflict Detection Engine",
                    "Class Switcher (Grade 10-A, Grade 10-B, Grade 9-A)",
                    "Real-Time Slot Assignment Modal & CSV Exporter"
                ],
                "tech_stack": ["FastAPI", "Pydantic v2", "Vanilla JS (ES6+)", "Glassmorphism CSS", "Uvicorn"],
                "architecture_overview": "A high-performance timetable scheduling system with conflict detection, period matrix views, and instant data persistence.",
                "implementation_steps": [
                    {"step": 1, "title": "Scaffold & Config", "description": "FastAPI dependencies and environment configuration", "files": ["requirements.txt"]},
                    {"step": 2, "title": "Domain Backend & APIs", "description": "Timetable slots, conflict detection logic, and CSV exporter", "files": ["main.py"]},
                    {"step": 3, "title": "Interactive Domain UI", "description": "Weekly schedule matrix grid with period cards and assignment modals", "files": ["index.html"]},
                    {"step": 4, "title": "Documentation & Runner", "description": "README guide and one-click local startup bat", "files": ["README.md", "run_local.bat"]}
                ]
            }
        elif any(k in req for k in ["pos", "restaurant", "cafe", "food", "table"]):
            return {
                "title": f"{comp} Restaurant POS & Order Terminal",
                "target_deliverable": "Full-Stack Point of Sale & Table Billing System",
                "core_features": [
                    "Interactive Table Floor Plan",
                    "Touch Menu Catalog with Category Tabs",
                    "Real-Time Order Ticket & Bill Calculation",
                    "Receipt Printing & Daily Sales Summary"
                ],
                "tech_stack": ["FastAPI", "Pydantic", "Vanilla JS", "Glassmorphism CSS"],
                "architecture_overview": "Zero-latency point of sale terminal for table management, order tracking, and instant invoicing.",
                "implementation_steps": [
                    {"step": 1, "title": "Setup", "description": "Dependencies", "files": ["requirements.txt"]},
                    {"step": 2, "title": "POS Backend", "description": "Tables, menu items, and order billing API", "files": ["main.py"]},
                    {"step": 3, "title": "Terminal Frontend", "description": "Floor plan, touch menu, and active receipt ticket UI", "files": ["index.html"]},
                    {"step": 4, "title": "Runner", "description": "Run script and documentation", "files": ["README.md", "run_local.bat"]}
                ]
            }
        elif any(k in req for k in ["store", "ecommerce", "shop", "product", "cart"]):
            return {
                "title": f"{comp} E-Commerce Storefront & Inventory Hub",
                "target_deliverable": "Full-Stack Online Store & Inventory Manager",
                "core_features": [
                    "Product Showcase with Live Stock Badges",
                    "Slide-out Shopping Cart with Dynamic Subtotal",
                    "Order Checkout Simulation & Confirmation",
                    "Product Search, Filters, and CSV Inventory Export"
                ],
                "tech_stack": ["FastAPI", "Pydantic", "Vanilla JS", "Glassmorphism CSS"],
                "architecture_overview": "Responsive digital storefront backed by FastAPI CRUD endpoints and modern reactive UI.",
                "implementation_steps": [
                    {"step": 1, "title": "Setup", "description": "Dependencies", "files": ["requirements.txt"]},
                    {"step": 2, "title": "Store API", "description": "Products, cart calculations, and orders API", "files": ["main.py"]},
                    {"step": 3, "title": "Storefront UI", "description": "Product grid, shopping cart drawer, and checkout modal", "files": ["index.html"]},
                    {"step": 4, "title": "Runner", "description": "Run script and documentation", "files": ["README.md", "run_local.bat"]}
                ]
            }
        elif any(k in req for k in ["ticket", "helpdesk", "support", "triage", "sla", "customer service"]):
            return {
                "title": f"{comp} AI Customer Helpdesk & Ticket Routing Suite",
                "target_deliverable": "Enterprise Helpdesk, Real-Time Ticket Triage & SLA Routing Suite",
                "core_features": [
                    "Real-Time Ticket Ingestion & Automated Priority Scoring (P1-P4)",
                    "Dynamic SLA Countdown & Escalation Engine",
                    "Live Filterable Ticket Board with Status Tabs (Open, In Progress, Resolved)",
                    "Resolution Analytics Dashboard & Instant CSV Exporter"
                ],
                "tech_stack": ["FastAPI", "Pydantic v2", "Vanilla JS (ES6+)", "Glassmorphism CSS", "Uvicorn"],
                "architecture_overview": "A modern, asynchronous customer support and ticket management suite featuring automated priority escalation, SLA tracking, and resolution analytics.",
                "implementation_steps": [
                    {"step": 1, "title": "Scaffold & Config", "description": "FastAPI dependencies and environment configuration", "files": ["requirements.txt"]},
                    {"step": 2, "title": "Helpdesk Backend & APIs", "description": "Ticket lifecycle, SLA calculation, and resolution metrics API", "files": ["main.py"]},
                    {"step": 3, "title": "Interactive Helpdesk UI", "description": "Glassmorphism ticket board, SLA timers, and analytics dashboard", "files": ["index.html"]},
                    {"step": 4, "title": "Documentation & Runner", "description": "README guide and one-click local startup bat", "files": ["README.md", "run_local.bat"]}
                ]
            }
        elif any(k in req for k in ["login", "signin", "sign-in", "auth", "portal", "password", "session"]):
            return {
                "title": f"{comp} Professional Authentication & Access Portal",
                "target_deliverable": "Enterprise Secure Authentication & User Access Portal",
                "core_features": [
                    "Glassmorphic Dark Mode Authentication Card",
                    "Password Reveal Toggle & Input Validation",
                    "Session Token Issuance & Demo Account Switcher",
                    "Interactive Feedback, Shake Animation & Status Toast"
                ],
                "tech_stack": ["FastAPI", "Pydantic v2", "Vanilla JS (ES6+)", "Glassmorphism CSS", "Uvicorn"],
                "architecture_overview": "A sleek, production-grade authentication gateway featuring modern glassmorphic aesthetics, instant credentials validation, and session management.",
                "implementation_steps": [
                    {"step": 1, "title": "Scaffold & Config", "description": "FastAPI dependencies and environment configuration", "files": ["requirements.txt"]},
                    {"step": 2, "title": "Authentication Backend", "description": "Login authentication, credentials verification, and health probe API", "files": ["main.py"]},
                    {"step": 3, "title": "Professional Frontend UI", "description": "Glassmorphism login card with password toggle, demo pills, and animated states", "files": ["index.html"]},
                    {"step": 4, "title": "Documentation & Runner", "description": "README guide and one-click local startup bat", "files": ["README.md", "run_local.bat"]}
                ]
            }
        else:
            return {
                "title": f"{comp} Enterprise Operations & Workflow Suite",
                "target_deliverable": "Full-Stack Custom Business Operations Platform",
                "core_features": [
                    "Centralized Operational Records & Pipeline",
                    "Status Tracking & Priority Classification",
                    "Real-Time Search, Filtering, and Metrics",
                    "CSV Data Export & Audit Logging"
                ],
                "tech_stack": ["FastAPI", "Pydantic", "Vanilla JS", "Glassmorphism CSS"],
                "architecture_overview": "Modular business suite with high-throughput REST APIs and dark glassmorphic control center.",
                "implementation_steps": [
                    {"step": 1, "title": "Setup", "description": "Dependencies", "files": ["requirements.txt"]},
                    {"step": 2, "title": "Backend Services", "description": "REST APIs, database models, and exporter", "files": ["main.py"]},
                    {"step": 3, "title": "Dashboard UI", "description": "Interactive data table with modals and analytics cards", "files": ["index.html"]},
                    {"step": 4, "title": "Runner", "description": "Run script and documentation", "files": ["README.md", "run_local.bat"]}
                ]
            }


async def generate_file_content(file_name: str, file_desc: str, project_plan: dict[str, Any], lead: dict[str, Any]) -> str:
    """Generate complete, non-placeholder, enterprise-grade functional code for a file using domain-specialist Dots."""
    from app.services.dots_engine import get_specialist_dot_for_file
    specialist_dot = get_specialist_dot_for_file(file_name, file_desc)

    # 1. Base Domain Mandate
    domain_guidance = (
        "DOMAIN FIDELITY MANDATES:\n"
        "- Tailor data structures, APIs, and UI directly to client requirement.\n"
        "- If School Timetable: TimetableSlot (id, day [Mon..Fri], period [1..7], subject, teacher, room, color_type). Weekly matrix grid UI.\n"
        "- If Task Manager / Kanban: Task (id, title, category, priority, due_date, status, subtasks). Board UI.\n"
        "- If CRM / Leads: Lead/Deal (id, contact_name, company, value, stage, source, notes). Deal Pipeline Kanban.\n"
        "- If E-Commerce: Product (id, name, price, category, stock, image_url, description). Cart & Checkout.\n"
        "- If POS: Table, MenuItem, Order, Bill. Floor plan and live order ticket.\n"
        "- If Authentication / Portal: User (id, email, hashed_password, role, created_at). Glassmorphic card, toggle password, JWT/session response.\n"
    )

    # 2. Specialized Persona & Rules per Agent Domain
    if specialist_dot.name == "web_design":
        system_prompt = (
            f"You are {specialist_dot.title}.\n"
            f"{specialist_dot.persona}\n\n"
            "STRICT FRONTEND & DESIGN ENGINEERING MANDATES:\n"
            "1. MODERN LUXURY AESTHETICS: Dark obsidian glassmorphic card (backdrop-filter: blur(16px), border: 1px solid rgba(255,255,255,0.08), deep radial glow).\n"
            "2. TYPOGRAPHY: Import and use Google Fonts (Outfit and Inter). Optical letter-spacing (-0.025em).\n"
            "3. EMIL KOWALSKI MOTION CRAFT: 60fps animations (transform & opacity only, NO transition: all), physics-driven cubic-bezier transitions, hover scales, active presses.\n"
            "4. PAUL BAKAUS IMPECCABLE DESIGN: Generous padding (>=32px), clean visual hierarchy, WCAG contrast compliance, responsive Bento grids.\n"
            "5. INTERACTIVE ES6 JS: Full client-side JavaScript. Connect directly to backend endpoints, handle input validation, form submission, password visibility toggling, error shakes, and toast alerts.\n"
            "6. Zero placeholder skeletons or dummy buttons. Write the COMPLETE HTML file with closing </html> and </script> tags.\n"
            "7. Output ONLY clean executable raw code without markdown fences or chat text.\n\n"
            f"{domain_guidance}"
        )
    elif specialist_dot.name in ("opencode", "github_dev"):
        system_prompt = (
            f"You are {specialist_dot.title}.\n"
            f"{specialist_dot.persona}\n\n"
            "STRICT BACKEND & ARCHITECTURE MANDATES:\n"
            "1. FASTAPI & PYDANTIC V2: Implement clean, asynchronous FastAPI routes with CORS middleware, Pydantic v2 schemas, and robust error handlers.\n"
            "2. ENDPOINTS: Include GET /, GET /api/health, and complete domain REST routes (CRUD, search, export).\n"
            "3. DATA INTEGRITY: Pre-seed 3-5 realistic domain records so the application is completely functional out of the box.\n"
            "4. STATIC MOUNTING: Mount static files or serve index.html directly from /.\n"
            "5. SELF-CONTAINED RUNNER: Ensure `uvicorn.run('main:app', host='0.0.0.0', port=8080, reload=False)` works cleanly.\n"
            "6. Output ONLY clean executable Python code without markdown fences or chat text.\n\n"
            f"{domain_guidance}"
        )
    elif specialist_dot.name == "tester":
        system_prompt = (
            f"You are {specialist_dot.title}.\n"
            f"{specialist_dot.persona}\n\n"
            "STRICT CONTRACT TEST MANDATES:\n"
            "1. Test-first contract tests using Starlette TestClient / Pytest.\n"
            "2. Assert real status codes, content-type headers, and JSON structure on all endpoints.\n"
            "3. Zero mocks where real client calls can verify behavior.\n"
            "4. Output ONLY clean executable test code without markdown fences."
        )
    elif specialist_dot.name == "doc_engineer":
        system_prompt = (
            f"You are {specialist_dot.title}.\n"
            f"{specialist_dot.persona}\n\n"
            "STRICT DIATAXIS DOCUMENTATION MANDATES:\n"
            "1. Clear, structured Markdown documentation.\n"
            "2. Include Quickstart instructions, API endpoint reference tables, environment variables, and architecture summary.\n"
            "3. Output ONLY the raw Markdown document without markdown code block wrapping."
        )
    else:
        system_prompt = (
            f"You are {specialist_dot.title}.\n"
            f"{specialist_dot.persona}\n\n"
            "STRICT PRODUCTION MANDATE: Write fully complete, functional, high-quality code with zero placeholders.\n"
            f"{domain_guidance}"
        )

    from app.services.context7_researcher import context7_researcher
    doc_context = context7_researcher.get_docs_for_stack(project_plan.get("tech_stack", []))

    user_prompt = f"""
SPECIALIST AGENT: {specialist_dot.title}
PROJECT TITLE: {project_plan.get('title')}
TARGET DELIVERABLE: {project_plan.get('target_deliverable')}
CLIENT: {lead.get('name')} ({lead.get('company') or 'Enterprise Client'})
CLIENT REQUIREMENT: {lead.get('requirement')}
CORE FEATURES: {json.dumps(project_plan.get('core_features', []))}
TECH STACK: {json.dumps(project_plan.get('tech_stack', []))}

{doc_context}

FILE TO GENERATE: {file_name}
PURPOSE & STEP: {file_desc}

Generate the complete, production-grade, domain-accurate code for {file_name} now:
"""
    raw = await call_llm(
        user_prompt,
        system_prompt,
        max_tokens=4096,
        preferred_provider=specialist_dot.default_model_provider,
        preferred_model=specialist_dot.preferred_model,
    )
    raw = raw.strip()
    # Strip any accidental markdown fences if LLM included them
    if raw.startswith("```"):
        lines = raw.splitlines()
        # Remove opening fence e.g. ```python or ```html
        if lines[0].startswith("```"):
            lines = lines[1:]
        # Remove closing fence
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        raw = "\n".join(lines).strip()

    # Pre-flight check: verify Python files compile cleanly
    if file_name.endswith(".py") and raw:
        import py_compile
        import tempfile
        from pathlib import Path
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tf:
                tf.write(raw)
                tmp_path = tf.name
            py_compile.compile(tmp_path, doraise=True)
        except Exception as e:
            logger.warning("Generated Python code for %s failed syntax compilation (%s). Discarding for fallback.", file_name, e)
            raw = ""
        finally:
            if tmp_path:
                Path(tmp_path).unlink(missing_ok=True)

    # Pre-flight check: verify HTML completeness (no truncated files or unclosed scripts)
    elif file_name.endswith(".html") and raw:
        raw_lower = raw.lower().strip()
        if not raw_lower.endswith("</html>"):
            logger.warning("Generated HTML for %s was truncated (missing </html>). Discarding for fallback.", file_name)
            raw = ""
        elif raw_lower.count("<script") > raw_lower.count("</script>"):
            logger.warning("Generated HTML for %s has unclosed <script> tags. Discarding for fallback.", file_name)
            raw = ""

    return raw
