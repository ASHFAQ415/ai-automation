"""Payment Processing & Hardened Webhook Service.
Implements strict idempotency, provider event deduplication,
cryptographic signature verification, and atomic state transitions.
"""
from __future__ import annotations

import hashlib
import hmac
import logging
from datetime import datetime, timezone
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import bypass_allowed, settings
from app.models import ActivityLog, Lead, PaymentRecord

logger = logging.getLogger("payment_service")

def _now() -> datetime:
    return datetime.now(timezone.utc)


class PaymentService:
    """Hardened commercial payment processor with idempotency protections."""

    @staticmethod
    def verify_razorpay_signature(body: bytes, signature: str, secret: str) -> bool:
        """Verify HMAC-SHA256 signature from Razorpay webhook."""
        if not secret or not signature:
            return False
        # BUG #1 FIX: hmac.new(key, msg, digestmod) is the correct Python stdlib call
        expected = hmac.new(
            key=secret.encode("utf-8"),
            msg=body,
            digestmod=hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(expected, signature)

    @staticmethod
    def verify_youpi_signature(body: bytes, signature: str, secret: str) -> bool:
        """Verify YouPI's SHA-256 HMAC over the untouched webhook body."""
        if not secret or not signature:
            return False
        expected = "sha256=" + hmac.new(
            key=secret.encode("utf-8"),
            msg=body,
            digestmod=hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(expected, signature.strip())

    @staticmethod
    async def process_payment_webhook(
        provider: str,
        event_id: str,
        order_id: str | None,
        payment_id: str | None,
        lead_id: int,
        amount: int,
        currency: str,
        signature: str | None,
        raw_body: bytes,
        db: AsyncSession,
        test_mode: bool = False,
    ) -> tuple[bool, str, dict[str, Any]]:
        """Process incoming payment webhook with strict validation and idempotency.
        
        Returns:
            (success: bool, message: str, details: dict)
        """
        provider = provider.upper()
        logger.info("[PAYMENT] Processing %s event %s for lead #%s", provider, event_id, lead_id)

        if provider not in {"MOCK", "RAZORPAY", "YOUPI"}:
            return False, "unsupported_payment_provider", {"provider": provider}

        is_test_env = bypass_allowed()
        if provider == "MOCK" and not is_test_env:
            logger.error("[PAYMENT-SECURITY] MOCK provider is strictly forbidden outside TEST_MODE / DEBUG")
            return False, "mock_not_allowed_in_production", {"event_id": event_id}

        if provider == "RAZORPAY" and not is_test_env:
            secret = settings.RAZORPAY_WEBHOOK_SECRET
            if not secret or not signature:
                logger.error("[PAYMENT-SECURITY] Missing Razorpay webhook secret or signature for event %s", event_id)
                return False, "missing_webhook_signature", {"event_id": event_id}
            if not PaymentService.verify_razorpay_signature(raw_body, signature, secret):
                logger.error("[PAYMENT-SECURITY] Invalid Razorpay signature for event %s", event_id)
                return False, "invalid_signature", {"event_id": event_id}

        if provider == "YOUPI":
            secret = settings.YOUPI_WEBHOOK_SECRET
            if not PaymentService.verify_youpi_signature(raw_body, signature or "", secret):
                logger.error("[PAYMENT-SECURITY] Invalid YouPI signature for event %s", event_id)
                return False, "invalid_signature", {"event_id": event_id}

        # 1. IDEMPOTENCY GUARD: Check if event_id has already been processed
        if not event_id:
            return False, "missing_event_id", {"provider": provider}
        existing_event = (await db.execute(
            select(PaymentRecord).where(PaymentRecord.provider_event_id == event_id)
        )).scalar_one_or_none()

        if existing_event:
            logger.warning("[PAYMENT-IDEMPOTENT] Duplicate event %s already processed. Ignoring.", event_id)
            return True, "duplicate_event_ignored", {
                "event_id": event_id,
                "lead_id": lead_id,
                "processed": True,
                "duplicate": True,
                "payment_id": existing_event.provider_payment_id
            }

        # 2. LEAD AND EXPECTED PAYMENT VERIFICATION
        lead = (await db.execute(select(Lead).where(Lead.id == lead_id))).scalar_one_or_none()
        if not lead:
            logger.error("[PAYMENT-ERROR] Lead #%s not found for payment event %s", lead_id, event_id)
            return False, "lead_not_found", {"lead_id": lead_id}

        if lead.payment_status != "ADVANCE_PENDING":
            logger.error("[PAYMENT-SECURITY] Lead #%s has no pending advance payment", lead_id)
            return False, "no_pending_advance_payment", {"lead_id": lead_id}

        if not lead.advance_amount or lead.advance_amount != amount:
            logger.error("[PAYMENT-SECURITY] Amount mismatch for lead #%s", lead_id)
            return False, "amount_mismatch", {"lead_id": lead_id}

        # 3. AMOUNT & CURRENCY VALIDATION
        if amount <= 0 or currency.upper() != "INR":
            logger.error("[PAYMENT-ERROR] Invalid amount/currency for event %s", event_id)
            return False, "invalid_amount_or_currency", {"amount": amount, "currency": currency}

        # 5. ATOMIC PERSISTENCE & STATE ADVANCEMENT
        payment_record = PaymentRecord(
            lead_id=lead_id,
            provider=provider,
            provider_event_id=event_id,
            provider_order_id=order_id,
            provider_payment_id=payment_id,
            amount=amount,
            currency=currency.upper(),
            status="ADVANCE_PAID",
            raw_payload=raw_body.decode("utf-8", errors="ignore"),
            idempotency_key=f"{provider}_{event_id}",
            created_at=_now()
        )
        db.add(payment_record)

        # Update lead state
        lead.payment_status = "ADVANCE_PAID"
        lead.advance_amount = amount

        # Log Activity
        log = ActivityLog(
            lead_id=lead_id,
            event_type="PAYMENT_RECEIVED",
            title=f"Advance Payment Received: {currency} {amount / 100:.2f}",
            details=f"Provider: {provider} | Event: {event_id} | Payment ID: {payment_id}",
            channel="SYSTEM",
            created_at=_now()
        )
        db.add(log)

        await db.commit()
        await db.refresh(lead)

        logger.info("[PAYMENT-SUCCESS] Lead #%s advanced to ADVANCE_PAID. Amount: %s %s", lead_id, currency, amount)
        return True, "payment_processed_successfully", {
            "lead_id": lead_id,
            "status": "ADVANCE_PAID",
            "amount": amount,
            "currency": currency,
            "payment_id": payment_id,
            "mock": provider == "MOCK",
        }

    @staticmethod
    async def generate_checkout_link(lead_id: int, amount: int, currency: str = "INR", description: str = "Software Deposit") -> str:
        """Create a checkout with the configured provider, or a dev simulator."""
        provider = settings.PAYMENT_PROVIDER.upper()
        if provider == "YOUPI":
            if not settings.YOUPI_BASE_URL or not settings.YOUPI_MERCHANT_ID or not settings.YOUPI_WEBHOOK_SECRET:
                raise RuntimeError("YouPI base URL, merchant ID, and webhook secret are required")
            payload = {
                "orderId": f"FALTU-LEAD-{lead_id}",
                "amount": f"{amount // 100}.{amount % 100:02d}",
                "currency": currency.upper(),
                "description": description,
                "metadata": {"lead_id": str(lead_id)},
            }
            try:
                async with httpx.AsyncClient(timeout=15.0) as client:
                    response = await client.post(
                        f"{settings.YOUPI_BASE_URL}/api/v1/payments",
                        headers={
                            "X-Merchant-Id": settings.YOUPI_MERCHANT_ID,
                            "Idempotency-Key": f"faltu-lead-{lead_id}",
                        },
                        json=payload,
                    )
                response.raise_for_status()
                checkout_url = response.json().get("checkoutUrl")
            except (httpx.HTTPError, ValueError) as exc:
                logger.error("YouPI checkout creation failed for lead #%s: %s", lead_id, exc)
                raise RuntimeError("Unable to create YouPI checkout") from exc
            if not isinstance(checkout_url, str) or not checkout_url.startswith(("https://", "http://")):
                raise RuntimeError("YouPI did not return a valid checkout URL")
            return checkout_url

        if provider != "RAZORPAY":
            raise RuntimeError(f"Unsupported payment provider: {provider}")

        razorpay_key = getattr(settings, "RAZORPAY_KEY_ID", "")
        razorpay_secret = getattr(settings, "RAZORPAY_KEY_SECRET", "")
        if not bypass_allowed():
            if not razorpay_key or not razorpay_secret:
                raise RuntimeError("Razorpay credentials are required to create a production payment link")
            payload = {
                "amount": amount,
                "currency": currency.upper(),
                "description": description,
                "reference_id": f"faltu_lead_{lead_id}",
                "notes": {"lead_id": str(lead_id)},
            }
            try:
                async with httpx.AsyncClient(timeout=15.0) as client:
                    response = await client.post(
                        "https://api.razorpay.com/v1/payment_links",
                        auth=(razorpay_key, razorpay_secret),
                        json=payload,
                    )
                response.raise_for_status()
                short_url = response.json().get("short_url")
            except httpx.HTTPError as exc:
                logger.error("Razorpay link creation failed for lead #%s: %s", lead_id, exc)
                raise RuntimeError("Unable to create Razorpay payment link") from exc
            if not short_url:
                raise RuntimeError("Razorpay did not return a payment link")
            return str(short_url)

        # Local Sandbox Simulator URL (DEBUG / dev mode)
        host = getattr(settings, "HOST", "localhost")
        port = getattr(settings, "PORT", 8000)
        return f"http://{host}:{port}/api/payments/simulate/{lead_id}?amount={amount}&currency={currency}"

payment_service = PaymentService()
