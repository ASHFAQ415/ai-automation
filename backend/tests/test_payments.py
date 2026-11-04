import pytest
import json
import hashlib
import hmac
from httpx import AsyncClient, ASGITransport
from main import app
from app.config import settings
from app.database import AsyncSessionLocal, init_db
from app.models import Lead, PaymentRecord
from app.services.payment_service import payment_service
from sqlalchemy import select

@pytest.mark.asyncio
async def test_payment_webhook_idempotency_and_validation():
    settings.TEST_MODE = True
    await init_db()
    
    # 1. Create a test lead
    async with AsyncSessionLocal() as session:
        lead = Lead(
            name="Test Payment Client",
            company="Acme Corp",
            email="payment_test@example.com",
            phone="919876543210",
            requirement="Need an autonomous POS system",
            budget="50,000",
            score=85,
            temperature="HOT",
            status="NEW",
            payment_status="UNPAID"
        )
        session.add(lead)
        await session.commit()
        await session.refresh(lead)
        lead_id = lead.id

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 2. Test create payment link
        link_resp = await client.post("/api/payments/create-link", json={
            "lead_id": lead_id,
            "amount": 1500000,
            "currency": "INR",
            "description": "30% Advance Software Deposit"
        })
        assert link_resp.status_code == 200
        link_data = link_resp.json()
        assert "payment_link" in link_data
        assert link_data["payment_status"] == "ADVANCE_PENDING"

        # 3. Test initial valid webhook
        webhook_payload = {
            "provider": "MOCK",
            "event_id": f"evt_test_{lead_id}_001",
            "order_id": f"order_{lead_id}",
            "payment_id": f"pay_{lead_id}_001",
            "lead_id": lead_id,
            "amount": 1500000,
            "currency": "INR"
        }
        res1 = await client.post("/api/payments/webhook", json=webhook_payload)
        assert res1.status_code == 200
        data1 = res1.json()
        assert data1["status"] == "payment_processed_successfully"
        assert data1["details"]["status"] == "ADVANCE_PAID"

        # Verify DB updated
        async with AsyncSessionLocal() as session:
            updated_lead = (await session.execute(select(Lead).where(Lead.id == lead_id))).scalar_one()
            assert updated_lead.payment_status == "ADVANCE_PAID"
            assert updated_lead.status == "NEW"
            
            # Check PaymentRecord count
            records = (await session.execute(
                select(PaymentRecord).where(PaymentRecord.lead_id == lead_id)
            )).scalars().all()
            assert len(records) == 1
            assert records[0].provider_event_id == f"evt_test_{lead_id}_001"

        # 4. IDEMPOTENCY TEST: Submit the EXACT same webhook payload again
        res2 = await client.post("/api/payments/webhook", json=webhook_payload)
        assert res2.status_code == 200
        data2 = res2.json()
        assert data2["status"] == "duplicate_event_ignored"
        assert data2["details"]["duplicate"] is True

        # Verify no duplicate payment record was created
        async with AsyncSessionLocal() as session:
            records = (await session.execute(
                select(PaymentRecord).where(PaymentRecord.lead_id == lead_id)
            )).scalars().all()
            assert len(records) == 1, "Duplicate webhook must NOT create another PaymentRecord"

        # 5. Invalid amount test
        bad_payload = webhook_payload.copy()
        bad_payload["event_id"] = f"evt_bad_{lead_id}"
        bad_payload["amount"] = 0
        res_bad = await client.post("/api/payments/webhook", json=bad_payload)
        assert res_bad.status_code == 422


@pytest.mark.asyncio
async def test_youpi_signed_webhook_is_verified_and_idempotent():
    settings.TEST_MODE = True
    settings.YOUPI_WEBHOOK_SECRET = "test-youpi-webhook-secret"
    await init_db()

    async with AsyncSessionLocal() as session:
        lead = Lead(
            name="YouPI Payment Client",
            requirement="Need a verified checkout",
            status="NEW",
            payment_status="ADVANCE_PENDING",
            advance_amount=150000,
        )
        session.add(lead)
        await session.commit()
        await session.refresh(lead)
        lead_id = lead.id

    payload = {
        "event": "SUCCESS",
        "paymentId": f"youpi-payment-{lead_id}",
        "orderId": f"FALTU-LEAD-{lead_id}",
        "amountPaise": 150000,
        "currency": "INR",
        "metadata": {"lead_id": str(lead_id)},
    }
    body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    signature = "sha256=" + hmac.new(
        settings.YOUPI_WEBHOOK_SECRET.encode("utf-8"), body, hashlib.sha256
    ).hexdigest()
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        invalid = await client.post(
            "/api/payments/webhook",
            content=body,
            headers={"X-Gateway-Signature": "sha256=invalid", "X-Gateway-Delivery-Id": "delivery-1"},
        )
        assert invalid.status_code == 401

        headers = {"X-Gateway-Signature": signature, "X-Gateway-Delivery-Id": "delivery-1"}
        first = await client.post("/api/payments/webhook", content=body, headers=headers)
        assert first.status_code == 200
        assert first.json()["status"] == "payment_processed_successfully"

        replay = await client.post(
            "/api/payments/webhook",
            content=body,
            headers={**headers, "X-Gateway-Delivery-Id": "delivery-replayed"},
        )
        assert replay.status_code == 200
        assert replay.json()["status"] == "duplicate_event_ignored"

    async with AsyncSessionLocal() as session:
        records = (await session.execute(
            select(PaymentRecord).where(PaymentRecord.lead_id == lead_id)
        )).scalars().all()
        assert len(records) == 1
        assert records[0].provider == "YOUPI"


@pytest.mark.asyncio
async def test_youpi_checkout_creation_uses_rupees_and_lead_metadata(monkeypatch):
    monkeypatch.setattr(settings, "PAYMENT_PROVIDER", "YOUPI")
    monkeypatch.setattr(settings, "YOUPI_BASE_URL", "https://payments.example")
    monkeypatch.setattr(settings, "YOUPI_MERCHANT_ID", "merchant-test")
    monkeypatch.setattr(settings, "YOUPI_WEBHOOK_SECRET", "webhook-test")
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"checkoutUrl": "https://payments.example/checkout/session-1"}

    class FakeClient:
        def __init__(self, timeout):
            assert timeout == 15.0

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, traceback):
            return False

        async def post(self, url, headers, json):
            captured.update(url=url, headers=headers, payload=json)
            return FakeResponse()

    monkeypatch.setattr("app.services.payment_service.httpx.AsyncClient", FakeClient)

    checkout_url = await payment_service.generate_checkout_link(
        lead_id=42,
        amount=150050,
        currency="INR",
        description="Project deposit",
    )

    assert checkout_url == "https://payments.example/checkout/session-1"
    assert captured["url"] == "https://payments.example/api/v1/payments"
    assert captured["payload"]["amount"] == "1500.50"
    assert captured["payload"]["orderId"] == "FALTU-LEAD-42"
    assert captured["payload"]["metadata"] == {"lead_id": "42"}


@pytest.mark.asyncio
async def test_unsupported_and_unsigned_payment_providers_fail_closed(monkeypatch):
    monkeypatch.setattr(settings, "TEST_MODE", False)
    monkeypatch.setattr(settings, "DEBUG", False)
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        unknown = await client.post("/api/payments/webhook", json={
            "provider": "UNVERIFIED_GATEWAY",
            "event_id": "forged-1",
            "lead_id": 1,
            "amount": 100,
            "currency": "INR",
        })
        mock = await client.post("/api/payments/webhook", json={
            "provider": "MOCK",
            "event_id": "forged-2",
            "lead_id": 1,
            "amount": 100,
            "currency": "INR",
        })
        unsigned_razorpay = await client.post("/api/payments/webhook", json={
            "provider": "RAZORPAY",
            "event": "payment.captured",
            "payload": {},
        })

    assert unknown.status_code == 400
    assert mock.status_code == 401
    assert unsigned_razorpay.status_code == 401


@pytest.mark.asyncio
async def test_debug_flag_does_not_enable_mock_payments(monkeypatch):
    monkeypatch.setattr(settings, "TEST_MODE", False)
    monkeypatch.setattr(settings, "DEBUG", True)
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        mock = await client.post("/api/payments/webhook", json={
            "provider": "MOCK",
            "event_id": "debug-mock-forgery",
            "lead_id": 1,
            "amount": 100,
            "currency": "INR",
        })

    assert mock.status_code == 401


@pytest.mark.asyncio
async def test_razorpay_success_requires_signature_and_exact_pending_amount(monkeypatch):
    monkeypatch.setattr(settings, "TEST_MODE", False)
    monkeypatch.setattr(settings, "DEBUG", False)
    monkeypatch.setattr(settings, "RAZORPAY_WEBHOOK_SECRET", "razorpay-test-secret")
    await init_db()

    async with AsyncSessionLocal() as session:
        lead = Lead(
            name="Razorpay Payment Client",
            requirement="Need a verified checkout",
            status="PLAN_PENDING",
            payment_status="ADVANCE_PENDING",
            advance_amount=250000,
        )
        session.add(lead)
        await session.commit()
        await session.refresh(lead)
        lead_id = lead.id

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        async def send_event(amount):
            payload = {
                "provider": "RAZORPAY",
                "event": "payment.captured",
                "payload": {
                    "payment": {"entity": {
                        "id": f"pay_{lead_id}",
                        "amount": amount,
                        "currency": "INR",
                        "status": "captured",
                        "notes": {"lead_id": str(lead_id)},
                    }}
                },
            }
            body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
            signature = hmac.new(
                settings.RAZORPAY_WEBHOOK_SECRET.encode("utf-8"), body, hashlib.sha256
            ).hexdigest()
            return await client.post(
                "/api/payments/webhook",
                content=body,
                headers={"X-Razorpay-Signature": signature},
            )

        wrong_amount = await send_event(249999)
        correct_amount = await send_event(250000)
        duplicate_with_unsigned_header_change = await send_event(250000)

    assert wrong_amount.status_code == 400
    assert wrong_amount.json()["detail"] == "amount_mismatch"
    assert correct_amount.status_code == 200
    assert correct_amount.json()["status"] == "payment_processed_successfully"
    assert duplicate_with_unsigned_header_change.status_code == 200
    assert duplicate_with_unsigned_header_change.json()["status"] == "duplicate_event_ignored"
