"""Session identifier validation and path containment.

Used by the HTTP schema, run_dot(), and sandbox_manager so that a session id can
never escape a sandbox root or name a Windows device.
"""
from __future__ import annotations

import re
from pathlib import Path

SESSION_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
_WINDOWS_RESERVED = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


class InvalidSessionId(ValueError):
    """A session id failed validation."""


class PathEscapeError(ValueError):
    """A relative path would resolve outside its root, or crosses a symlink."""


def validate_session_id(value: str) -> str:
    """Return value if it is a safe session id; raise InvalidSessionId otherwise."""
    if not isinstance(value, str) or not SESSION_ID_PATTERN.fullmatch(value):
        raise InvalidSessionId("session_id must match [A-Za-z0-9][A-Za-z0-9_-]{0,63}")
    if value.upper() in _WINDOWS_RESERVED:
        raise InvalidSessionId("session_id uses a reserved device name")
    return value


def resolve_inside(root, relative) -> Path:
    """Resolve relative under root. Reject absolute paths, '.', '..', drive letters,
    colons, backslashes (for portability), symlinks, and anything that escapes root."""
    rel_text = str(relative)
    if "\\" in rel_text:
        raise PathEscapeError("backslashes are not allowed in relative paths")
    rel = Path(rel_text)
    if rel.is_absolute() or rel.drive or rel.root or not rel.parts:
        raise PathEscapeError("a relative path is required")
    for part in rel.parts:
        if part in ("", ".", "..") or ":" in part:
            raise PathEscapeError("'.', '..', and ':' are not allowed in path segments")

    root_path = Path(root).resolve()
    current = root_path
    for part in rel.parts:
        current = current / part
        if current.is_symlink():
            raise PathEscapeError("symlinks are not allowed inside sandboxes")
    resolved = current.resolve()
    if not resolved.is_relative_to(root_path):
        raise PathEscapeError("path escapes its root")
    return resolved
