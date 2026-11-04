"""Generate the Hermes operator guide PDF. Run from the repository root."""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "HERMES_OPERATOR_GUIDE.pdf"


def p(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(text, style)


def footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#D7E4F4"))
    canvas.line(18 * mm, 13 * mm, 192 * mm, 13 * mm)
    canvas.setFillColor(colors.HexColor("#59708B"))
    canvas.setFont("Helvetica", 8)
    canvas.drawString(18 * mm, 8 * mm, "Hermes AI Automation - Operator Guide")
    canvas.drawRightString(192 * mm, 8 * mm, f"Page {doc.page}")
    canvas.restoreState()


def build() -> None:
    doc = SimpleDocTemplate(
        str(OUTPUT), pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm,
        topMargin=17 * mm, bottomMargin=20 * mm, title="Hermes Operator Guide",
        author="Mohd Ashfaq",
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Cover", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=29, leading=34, textColor=colors.HexColor("#102A43"), alignment=TA_CENTER, spaceAfter=10))
    styles.add(ParagraphStyle(name="Subtitle", parent=styles["Normal"], fontSize=12, leading=18, textColor=colors.HexColor("#486581"), alignment=TA_CENTER))
    styles.add(ParagraphStyle(name="H1x", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=19, leading=24, textColor=colors.HexColor("#102A43"), spaceBefore=10, spaceAfter=9))
    styles.add(ParagraphStyle(name="H2x", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=13, leading=17, textColor=colors.HexColor("#1D4E89"), spaceBefore=9, spaceAfter=5))
    styles.add(ParagraphStyle(name="Bodyx", parent=styles["BodyText"], fontSize=9.5, leading=14, textColor=colors.HexColor("#243B53"), spaceAfter=6))
    styles.add(ParagraphStyle(name="Small", parent=styles["BodyText"], fontSize=8.5, leading=12, textColor=colors.HexColor("#486581")))
    styles.add(ParagraphStyle(name="Codex", parent=styles["Code"], fontName="Courier", fontSize=7.8, leading=10.5, backColor=colors.HexColor("#EDF4FA"), borderColor=colors.HexColor("#C6D8E8"), borderWidth=.4, borderPadding=6, spaceAfter=8))
    story = []

    story += [Spacer(1, 42 * mm), p("HERMES", styles["Cover"]), p("AI Lead-to-Delivery Automation", styles["Cover"]), Spacer(1, 5 * mm), p("Operator guide for capturing client needs, approving scope, collecting an advance, generating a verified project, and delivering the package.", styles["Subtitle"]), Spacer(1, 24 * mm)]
    cover = Table([["LOCAL-FIRST", "HUMAN-CONTROLLED", "VERIFIED DELIVERY"]], colWidths=[58 * mm] * 3)
    cover.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#E8F4FB")), ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#1D4E89")), ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 9), ("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("BOX", (0, 0), (-1, -1), .6, colors.HexColor("#B9D8EE")), ("INNERGRID", (0, 0), (-1, -1), .6, colors.HexColor("#B9D8EE")), ("TOPPADDING", (0, 0), (-1, -1), 11), ("BOTTOMPADDING", (0, 0), (-1, -1), 11)]))
    story += [cover, Spacer(1, 16 * mm), p("Current companion documentation: docs/PROJECT_WALKTHROUGH.md", styles["Subtitle"]), PageBreak()]

    story += [p("1. What Hermes does", styles["H1x"]), p("Hermes is an operator-assisted automation platform. It captures a client enquiry, qualifies and plans the work with AI, pauses for human approval, creates a client software project, verifies it, and packages it for delivery. SQLite stores leads and project records; FastAPI serves the API and dashboard; Ollama is the default local AI provider.", styles["Bodyx"])]
    flow = Table([["Inbound lead", "AI qualification", "Plan review", "Advance payment", "Build + verify", "Delivery"]], colWidths=[29 * mm] * 6)
    flow.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#143F6B")), ("TEXTCOLOR", (0, 0), (-1, -1), colors.white), ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 8), ("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 10), ("BOTTOMPADDING", (0, 0), (-1, -1), 10), ("GRID", (0, 0), (-1, -1), .5, colors.HexColor("#326A9B"))]))
    story += [Spacer(1, 4 * mm), flow, Spacer(1, 8 * mm), p("The dashboard is at <b>http://localhost:8000/brain</b>. API documentation is at <b>http://localhost:8000/docs</b>.", styles["Bodyx"])]

    story += [p("2. Before you start", styles["H1x"]), p("Install Python 3.11+, Ollama, and the configured model. Create <b>backend/.env</b> from <b>backend/.env.example</b>. Use a real API secret in every non-test environment.", styles["Bodyx"]), p("ollama pull qwen3:4b\ncd backend\npy -3.11 -m venv .venv\n.\\.venv\\Scripts\\python -m pip install -r requirements.txt", styles["Codex"])]
    setup = [["Setting", "Purpose"], ["API_SECRET_KEY", "Protects approvals, project files, builds, and downloads."], ["OLLAMA_BASE_URL / OLLAMA_MODEL", "Local AI qualification and plan generation."], ["TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID", "Optional operator notifications and approvals."], ["RAZORPAY_KEY_ID / KEY_SECRET / WEBHOOK_SECRET", "Live payment links and verified payment callbacks."]]
    table = Table(setup, colWidths=[61 * mm, 113 * mm])
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCECF8")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#102A43")), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTNAME", (0, 1), (-1, -1), "Helvetica"), ("FONTSIZE", (0, 0), (-1, -1), 8.3), ("LEADING", (0, 0), (-1, -1), 11), ("TEXTCOLOR", (0, 1), (-1, -1), colors.HexColor("#243B53")), ("GRID", (0, 0), (-1, -1), .4, colors.HexColor("#B8CDE1")), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 7), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    story += [table, Spacer(1, 7 * mm), p("Start the platform with <b>run_system.bat</b>. Use <b>run_tests.bat</b> before a release; it runs the verification suite in isolated test mode.", styles["Bodyx"])]

    story += [PageBreak(), p("3. Daily operating flow", styles["H1x"])]
    steps = [
        ("1. Create or receive a lead", "A website form, WhatsApp webhook, Telegram workflow, or the dashboard intake form creates a lead. Hermes records the client, requirement, budget, and timeline."),
        ("2. Let the graph qualify it", "The background workflow checks duplicate contact data, assigns a score and HOT/WARM/COLD temperature, estimates a budget, and creates a plan for software-build requests."),
        ("3. Review the implementation plan", "Open Approval queue in the dashboard. Read the delivery scope, features, technology stack, and steps. Approve it only after the commercial scope is clear, or reject it with feedback."),
        ("4. Collect and confirm the advance", "Create a Razorpay payment link through the API or operator workflow. The payment webhook validates the provider signature and creates a payment record. Confirm the client has paid before authorizing construction."),
        ("5. Start the build", "Use Authorize build for an approved, paid lead. The builder creates a project below projects/, then the verifier checks the generated output."),
        ("6. Inspect and deliver", "Monitor Deliverables. After completion, download the ZIP, review the generated application and verifier result, then send the final package or hosted demo to the client."),
    ]
    for title, body in steps:
        story += [KeepTogether([p(title, styles["H2x"]), p(body, styles["Bodyx"])])]

    story += [p("4. Using the dashboard", styles["H1x"]), p("<b>Overview</b> shows live totals and provides the fastest way to add a client request. <b>Lead inbox</b> lists every enquiry with score and workflow status. <b>Approval queue</b> is where scope is approved or rejected. <b>Deliverables</b> tracks build status and retrieves completed ZIP packages.", styles["Bodyx"]), p("The console refreshes periodically. Use Refresh after a manual action if you want to see the state immediately.", styles["Bodyx"])]

    story += [p("5. API quick reference", styles["H1x"]), p("Use the API for integrations or scripted operations. Sensitive calls require the X-Api-Key header. The lead intake endpoint is rate limited and intentionally accepts inbound requests.", styles["Bodyx"])]
    api_rows = [["Operation", "Endpoint"], ["Create lead", "POST /api/leads"], ["List / inspect leads", "GET /api/leads and GET /api/leads/{id}"], ["Inspect workflow", "GET /api/graph/state/{lead_id}"], ["Approve or reject plan", "POST /api/approvals/{lead_id}/plan"], ["Create payment link", "POST /api/payments/create-link"], ["Start build", "POST /api/approvals/{lead_id}/build"], ["Retrieve deliverable", "GET /api/projects/{build_id}/download-zip"], ["Health and metrics", "GET /api/health/ready, /api/stats, /api/metrics"]]
    api = Table(api_rows, colWidths=[64 * mm, 110 * mm])
    api.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCECF8")), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTNAME", (0, 1), (-1, -1), "Helvetica"), ("FONTSIZE", (0, 0), (-1, -1), 8.5), ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#243B53")), ("GRID", (0, 0), (-1, -1), .4, colors.HexColor("#B8CDE1")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5), ("LEFTPADDING", (0, 0), (-1, -1), 7)]))
    story += [api, Spacer(1, 7 * mm), p("Example approval request:", styles["Bodyx"]), p("Invoke-RestMethod http://localhost:8000/api/approvals/42/plan -Method Post -Headers @{ 'X-Api-Key' = 'your-secret' } -ContentType 'application/json' -Body '{\"decision\":\"APPROVED\"}'", styles["Codex"])]

    story += [PageBreak(), p("6. Verification and delivery", styles["H1x"]), p("A build is not considered ready simply because files were written. The verifier checks dependencies, compilation, secret scanning, AST security checks, application boot, acceptance tests, frontend completeness, port availability, domain risk, vulnerability scan, SBOM, checksum integrity, and the audit ledger. Failed verification should be investigated before delivery.", styles["Bodyx"]), p("Generated projects are stored under <b>projects/</b>. Typical deliverables include main.py, index.html, requirements.txt, and run_local.bat. The sandbox manager starts demos on an isolated dynamic local port and removes agency secrets from the child environment.", styles["Bodyx"])]

    story += [p("7. Safety rules", styles["H1x"]), p("1. Never deploy with the example API secret.\n2. Keep DEBUG=false and TEST_MODE=false in real deployments.\n3. Do not treat the dashboard as the payment record; verify the signed provider callback.\n4. Review the generated project and verifier output before delivery.\n5. Keep the backend behind a VPN or reverse proxy if it stores client material.\n6. Back up backend/ai_automation.db and the projects/ directory.", styles["Bodyx"]), p("Important current operating rule: build authorization enforces plan approval. The operator must also verify the advance payment before starting the build until payment-status enforcement is added directly to the build endpoint.", styles["Bodyx"])]

    story += [p("8. Quick troubleshooting", styles["H1x"])]
    issues = [["If this happens", "Check this first"], ["Dashboard cannot connect", "Confirm run_system.bat is running and open /api/health/ready."], ["AI is slow or unavailable", "Run ollama serve, then verify qwen3:4b is installed and reachable on port 11434."], ["Lead stops before approval", "Check /api/graph/state/{lead_id}; duplicates and low-intent requests may stop early."], ["Payment-link error", "Confirm Razorpay credentials and outbound network access."], ["Build fails", "Inspect project build logs, graph state, and verifier report before retrying."], ["Demo does not open", "Inspect the generated main.py and sandbox startup logs; the port is allocated dynamically."]]
    issue_table = Table(issues, colWidths=[57 * mm, 117 * mm])
    issue_table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCECF8")), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 8.4), ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#243B53")), ("GRID", (0, 0), (-1, -1), .4, colors.HexColor("#B8CDE1")), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6), ("LEFTPADDING", (0, 0), (-1, -1), 7)]))
    story += [issue_table, Spacer(1, 10 * mm), p("For the full technical workflow and examples, read docs/PROJECT_WALKTHROUGH.md.", styles["Small"])]
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(OUTPUT)


if __name__ == "__main__":
    build()
