"""Phase 0 Task 0A: legacy cu_approval_request must render as plain text (no md/innerHTML)."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP_JS = ROOT / "desktop_dongle" / "chibi" / "web" / "app.js"


def _extract_handler_block(src: str, marker: str, next_marker: str) -> str:
    start = src.index(marker)
    end = src.index(next_marker, start + len(marker))
    return src[start:end]


def test_cu_approval_request_uses_plain_text_not_md_or_inner_html():
    src = APP_JS.read_text(encoding="utf-8")
    block = _extract_handler_block(
        src,
        'e.type === "cu_approval_request"',
        'e.type === "chat_reply"',
    )
    assert "md(" not in block, "cu_approval_request must not render untrusted text through md()"
    assert "innerHTML" not in block, "cu_approval_request must not use innerHTML"
    assert "addMsg(" not in block, "cu_approval_request must build DOM nodes directly instead of HTML addMsg()"
    assert "textContent" in block, "cu_approval_request must assign untrusted fields via textContent"
