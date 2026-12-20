"""Layer 5 — Verification: only independent verification can mark success."""
from __future__ import annotations

from pathlib import Path

from computer_use.models import ExecutionResult, ProposedAction, VerificationResult


def verify_outcome(action: ProposedAction, exec_res: ExecutionResult) -> VerificationResult:
    """Verify post-action state independently of dispatch status."""
    if not exec_res.dispatched:
        return VerificationResult(verified=False, reason=exec_res.detail)

    if exec_res.dry_run:
        return VerificationResult(
            verified=True,
            reason="Dry-run simulation verified without mutating state.",
            evidence={"dry_run": True},
        )

    if action.action_type == "uia_read_window":
        wins = exec_res.output.get("windows", [])
        return VerificationResult(
            verified=isinstance(wins, list),
            reason=f"Captured {len(wins)} window title(s).",
            evidence={"window_count": len(wins)},
        )

    if action.action_type in ("inspect_file", "verify_path"):
        ok = bool(exec_res.output.get("exists"))
        return VerificationResult(
            verified=ok,
            reason="Target exists." if ok else "Target does not exist.",
            evidence=exec_res.output,
        )

    if action.action_type == "write_note":
        p = Path(action.target_path or "")
        expected = str(action.payload.get("content", ""))
        ok = p.is_file() and p.read_text(encoding="utf-8") == expected
        return VerificationResult(
            verified=ok,
            reason="Written file matches expected content." if ok else "File content verification failed.",
            evidence={"path": str(p), "verified": ok},
        )

    if action.action_type == "notepad_gui_write":
        if exec_res.output.get("vanished") or exec_res.output.get("window_found") is False:
            return VerificationResult(verified=False, reason=exec_res.detail, evidence=exec_res.output)
        p = Path(exec_res.output.get("target_path") or (action.target_path or ""))
        expected = str(action.payload.get("content", ""))
        disk_ok = p.is_file() and p.read_text(encoding="utf-8") == expected
        gui_ok = bool(exec_res.output.get("gui_set")) and (exec_res.output.get("gui_readback") == expected)
        ok = disk_ok and gui_ok
        return VerificationResult(
            verified=ok,
            reason="Notepad GUI readback and disk file match exact unique payload." if ok else f"Verification failed (disk_ok={disk_ok}, gui_ok={gui_ok}).",
            evidence={"disk_ok": disk_ok, "gui_ok": gui_ok, "spawned_pid": exec_res.output.get("spawned_pid")},
        )

    if action.action_type == "browser_search":
        url = str(exec_res.output.get("url", ""))
        ok = url.startswith(
            (
                "https://www.youtube.com/",
                "https://www.google.com/",
                "https://www.linkedin.com/",
                "https://github.com/",
                "https://en.wikipedia.org/",
                "https://www.naukri.com/",
                "https://www.indeed.com/",
                "https://wellfound.com/",
                "https://internshala.com/",
                "https://mail.google.com/",
            )
        )
        return VerificationResult(
            verified=ok,
            reason=f"Browser opened safe search URL: {url}" if ok else "Unsafe or missing search URL.",
            evidence=exec_res.output,
        )

    if action.action_type == "playwright_browse":
        from computer_use.tools.browser_tool import is_allowed_browser_url

        url = str(exec_res.output.get("url", ""))
        ok_url, _ = is_allowed_browser_url(url)
        ok = bool(exec_res.output.get("ok")) and ok_url
        return VerificationResult(
            verified=ok,
            reason=f"Isolated Playwright read '{exec_res.output.get('title', url)}'." if ok else "Playwright verification failed.",
            evidence=exec_res.output,
        )

    return VerificationResult(verified=False, reason="No verifier for action type.")
