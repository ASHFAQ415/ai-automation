"""Step 4 regression tests: Telegram inline Approve/Deny for /do commands."""
from __future__ import annotations

import asyncio
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND = str(ROOT / "backend")
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)


def test_resolve_tg_approval_single_use_and_forged_ignored():
    import app.services.telegram_bot as tg_mod

    ev = threading.Event()
    tg_mod._PENDING_TG_APPROVALS["real-1"] = {"event": ev, "approved": False}
    try:
        # Forged ID must return False and leave real-1 untouched.
        assert tg_mod.resolve_tg_approval("forged-999", approved=True) is False
        assert not ev.is_set()

        # First valid decision succeeds and consumes the entry.
        assert tg_mod.resolve_tg_approval("real-1", approved=True) is True
        assert ev.is_set()

        # Second decision (replay/double-tap) is ignored.
        assert tg_mod.resolve_tg_approval("real-1", approved=False) is False
    finally:
        tg_mod._PENDING_TG_APPROVALS.pop("real-1", None)


def test_unauthorized_callback_cannot_approve_pending_do(monkeypatch):
    import app.services.telegram_bot as tg_mod

    monkeypatch.setattr(tg_mod.settings, "TELEGRAM_CHAT_ID", "99999")
    answered: list[str] = []

    async def _fake_answer(_cb_id, text=""):
        answered.append(text)

    monkeypatch.setattr(tg_mod, "answer_callback_query", _fake_answer)

    ev = threading.Event()
    tg_mod._PENDING_TG_APPROVALS["sec-1"] = {"event": ev, "approved": False}
    try:
        # Wrong sender_id
        asyncio.run(
            tg_mod.process_update(
                {
                    "callback_query": {
                        "id": "cb1",
                        "data": "cu_approve:sec-1",
                        "from": {"id": 11111},
                        "message": {"chat": {"id": 99999}},
                    }
                }
            )
        )
        # Wrong chat_id
        asyncio.run(
            tg_mod.process_update(
                {
                    "callback_query": {
                        "id": "cb2",
                        "data": "cu_approve:sec-1",
                        "from": {"id": 99999},
                        "message": {"chat": {"id": 22222}},
                    }
                }
            )
        )
        assert not ev.is_set(), "Unauthorized callback MUST NOT approve pending /do action"
        assert len(answered) == 2

        # Authorized sender_id + chat_id resolves cleanly
        asyncio.run(
            tg_mod.process_update(
                {
                    "callback_query": {
                        "id": "cb3",
                        "data": "cu_approve:sec-1",
                        "from": {"id": 99999},
                        "message": {"chat": {"id": 99999}},
                    }
                }
            )
        )
        assert ev.is_set()
    finally:
        tg_mod._PENDING_TG_APPROVALS.pop("sec-1", None)


def test_tg_approval_callback_deny_and_timeout_return_none(monkeypatch):
    import app.services.telegram_bot as tg_mod
    from computer_use.models import ProposedAction, RiskTier
    from computer_use.stop_signal import StopSignal

    sent: list[dict] = []

    async def _fake_send(chat_id, text, parse_mode=None, reply_markup=None):
        sent.append({"chat_id": chat_id, "text": text, "parse_mode": parse_mode, "markup": reply_markup})
        return True

    monkeypatch.setattr(tg_mod, "send_tg_message", _fake_send)
    monkeypatch.setattr(tg_mod, "TG_APPROVAL_TIMEOUT_S", 0.25)

    loop = asyncio.new_event_loop()
    t = threading.Thread(target=loop.run_forever, daemon=True)
    t.start()
    try:
        cb = tg_mod._make_tg_approval_callback(
            chat_id=99999,
            loop=loop,
            stop=StopSignal(flag_file=ROOT / "logs" / "dev" / "NONEXISTENT_STOP_TEST.flag"),
            secret=b"tg-step4-secret-bytes-0123456789",
        )
        act = ProposedAction(
            action_type="send_message",
            target_app="workspace",
            mutating=True,
            risk_tier=RiskTier.IRREVERSIBLE,
        )
        # Timeout -> None
        tok = cb(act, "<b>untrusted</b> preview")
        assert tok is None
        assert len(sent) == 1
        assert sent[0]["parse_mode"] is None, "Approval preview must be plain text (parse_mode=None)"
        assert "<b>untrusted</b> preview" in sent[0]["text"]
    finally:
        loop.call_soon_threadsafe(loop.stop)
        t.join(timeout=2.0)
        loop.close()
