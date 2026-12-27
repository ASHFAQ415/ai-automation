"""End-to-End Lead -> Plan -> Approval -> Payment -> 13-Gate Verification -> ZIP Test."""
from __future__ import annotations

import hashlib
import hmac
import io
import json
import tempfile
import zipfile
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.config import settings
from app.database import AsyncSessionLocal, init_db
from app.models import Lead, ProjectBuild, ProjectGoalPlan
from app.services.build_verifier import run_full_build_verification
from main import app


@pytest.mark.asyncio
async def test_e2e_lead_approval_payment_and_13_gate_zip():
    settings.TEST_MODE = True
    settings.RAZORPAY_WEBHOOK_SECRET = "e2e-test-webhook-secret"
    await init_db()

    headers = {"X-Api-Key": settings.API_SECRET_KEY}
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Create Lead
        lead_resp = await client.post(
            "/api/leads",
            headers=headers,
            json={
                "name": "E2E Verification Client",
                "company": "Apex E2E Labs",
                "email": "e2e@example.com",
                "phone": "+919876543210",
                "requirement": "Build a generic item inventory API with health and CRUD endpoints.",
                "budget": "50,000",
                "timeline": "1 week",
                "source": "e2e_test",
            },
        )
        assert lead_resp.status_code in (200, 201), lead_resp.text
        lead_id = lead_resp.json()["id"]

        # 2. Ensure a plan exists (generate-plan or fallback insert if offline LLM unavailable)
        plan_resp = await client.post(f"/api/leads/{lead_id}/generate-plan", headers=headers)
        if plan_resp.status_code != 200 or not plan_resp.json().get("plan"):
            async with AsyncSessionLocal() as db:
                db.add(
                    ProjectGoalPlan(
                        lead_id=lead_id,
                        title="E2E Inventory API",
                        target_deliverable="FastAPI Inventory CRUD App",
                        core_features=json.dumps(["List items", "Create item", "Health check"]),
                        architecture_overview="FastAPI + HTML",
                        approval_status="PENDING",
                    )
                )
                await db.commit()

        # 3. Approve Plan
        approve_resp = await client.post(
            f"/api/approvals/{lead_id}/plan",
            headers=headers,
            json={"decision": "APPROVED", "feedback": "E2E approved"},
        )
        assert approve_resp.status_code == 200, approve_resp.text
        assert approve_resp.json()["plan_status"] == "APPROVED"

        # 4. Payment Gate Check: unpaid build must return 402
        unpaid_build_resp = await client.post(f"/api/approvals/{lead_id}/build", headers=headers, json={})
        assert unpaid_build_resp.status_code == 402

        # 5. Create payment link (sets ADVANCE_PENDING + exact advance_amount) then send signed Razorpay webhook
        link_resp = await client.post(
            "/api/payments/create-link",
            headers=headers,
            json={
                "lead_id": lead_id,
                "amount": 1500000,
                "currency": "INR",
                "description": "30% Advance Software Deposit",
            },
        )
        assert link_resp.status_code == 200, link_resp.text

        webhook_payload = json.dumps(
            {
                "event": "payment.captured",
                "payload": {
                    "payment": {
                        "entity": {
                            "id": f"pay_e2e_{lead_id}",
                            "amount": 1500000,
                            "currency": "INR",
                            "notes": {"lead_id": str(lead_id)},
                        }
                    }
                },
            }
        ).encode("utf-8")
        sig = hmac.new(
            settings.RAZORPAY_WEBHOOK_SECRET.encode("utf-8"),
            webhook_payload,
            hashlib.sha256,
        ).hexdigest()
        pay_resp = await client.post(
            "/api/payments/webhook",
            content=webhook_payload,
            headers={"Content-Type": "application/json", "X-Razorpay-Signature": sig},
        )
        assert pay_resp.status_code == 200, pay_resp.text

        # Confirm lead is now ADVANCE_PAID
        async with AsyncSessionLocal() as db:
            lead_row = (await db.execute(select(Lead).where(Lead.id == lead_id))).scalar_one()
            assert lead_row.payment_status == "ADVANCE_PAID"

    # 6. Verify 13-Gate Build Verifier passes 13/13 on a compliant generated project
    with tempfile.TemporaryDirectory() as tmp:
        proj_dir = Path(tmp) / "e2e_inventory_app"
        proj_dir.mkdir(parents=True)
        (proj_dir / "requirements.txt").write_text("fastapi>=0.115.0\nuvicorn>=0.32.0\n", encoding="utf-8")
        (proj_dir / "index.html").write_text(
            "<!doctype html><html><head><title>Inventory</title><style>body{font-family:sans-serif}</style></head>"
            "<body><h1>Inventory</h1><script>console.log('ready')</script></body></html>",
            encoding="utf-8",
        )
        (proj_dir / "main.py").write_text(
            "from fastapi import FastAPI\n"
            "from pydantic import BaseModel\n"
            "app = FastAPI(title='Generic CRUD')\n"
            "ITEMS = [{'id': 1, 'name': 'Sample Item', 'title': 'Sample Item'}]\n"
            "class ItemIn(BaseModel):\n"
            "    name: str | None = None\n"
            "    title: str | None = None\n"
            "    description: str | None = None\n"
            "@app.get('/')\n"
            "def root():\n"
            "    return {'ok': True}\n"
            "@app.get('/api/health')\n"
            "def health():\n"
            "    return {'status': 'online'}\n"
            "@app.get('/api/items')\n"
            "def list_items():\n"
            "    return ITEMS\n"
            "@app.post('/api/items')\n"
            "def create_item(item: ItemIn):\n"
            "    rec = {'id': len(ITEMS) + 1, 'name': item.name or item.title or 'Item', 'title': item.title or item.name or 'Item'}\n"
            "    ITEMS.append(rec)\n"
            "    return rec\n"
            "@app.delete('/api/items/{item_id}')\n"
            "def delete_item(item_id: int):\n"
            "    ITEMS[:] = [x for x in ITEMS if x['id'] != item_id]\n"
            "    return {'deleted': item_id}\n",
            encoding="utf-8",
        )

        report = run_full_build_verification(
            proj_dir,
            requirement="Generic CRUD dashboard",
            title="E2E Generic App",
            plan={"core_features": ["List items", "Create item"]},
        )
        assert report["total_gates_evaluated"] == 13
        assert report["gate_passed"] is True, f"Failed gates: {report['gates']}"

        # 7. Register verified build & verify /download-zip returns a valid ZIP
        async with AsyncSessionLocal() as db:
            build = ProjectBuild(
                lead_id=lead_id,
                project_name="E2E Inventory App",
                project_path=str(proj_dir),
                status="VERIFIED",
                progress_percent=100,
                gate_passed=True,
                artifact_checksum=report["checksum"],
            )
            db.add(build)
            await db.commit()
            await db.refresh(build)
            build_id = build.id

        async with AsyncClient(transport=transport, base_url="http://test") as client:
            zip_resp = await client.get(f"/api/projects/{build_id}/download-zip", headers=headers)
            assert zip_resp.status_code == 200
            with zipfile.ZipFile(io.BytesIO(zip_resp.content)) as zf:
                names = zf.namelist()
                assert "main.py" in names
                assert "requirements.txt" in names
                assert "index.html" in names
