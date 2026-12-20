"""UserProfileManager & ResumeManager — strictly separates verified vs missing facts.

Never invents experience, salary, dates, company names, or contact details.
Never logs PII to debug logs.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from computer_use.form_automation.models import DataOrigin

DEFAULT_PROFILE_PATH = Path.home() / ".gemini" / "secrets" / "cu_user_profile.json"
ACCEPTED_RESUME_EXTS = frozenset({".pdf", ".doc", ".docx"})
MAX_RESUME_BYTES = 5 * 1024 * 1024  # 5 MB default cap


class ProfileValue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: str = ""
    origin: DataOrigin = DataOrigin.MISSING


class UserProfile(BaseModel):
    """Structured user profile tracking provenance of every single value."""

    model_config = ConfigDict(extra="forbid")

    fields: dict[str, ProfileValue] = Field(default_factory=dict)
    approved_resumes: list[str] = Field(default_factory=list)
    primary_resume: str | None = None
    is_fresher: bool | None = None

    def get_value(self, key: str) -> tuple[str | None, DataOrigin]:
        item = self.fields.get(key)
        if item is None or not str(item.value).strip():
            return None, DataOrigin.MISSING
        return str(item.value).strip(), item.origin

    def set_value(self, key: str, value: str, origin: DataOrigin = DataOrigin.USER_PROVIDED) -> None:
        cleaned = str(value).strip()
        if not cleaned:
            self.fields[key] = ProfileValue(value="", origin=DataOrigin.MISSING)
        else:
            self.fields[key] = ProfileValue(value=cleaned, origin=origin)


def restrict_file_permissions(path: Path) -> bool:
    """Restrict profile file ACLs to the current user only (outside repo)."""
    try:
        if sys.platform == "win32":
            user = os.getenv("USERNAME", "")
            if not user:
                return False
            res = subprocess.run(
                ["icacls", str(path), "/inheritance:r", "/grant:r", f"{user}:(R,W)"],
                capture_output=True,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
                timeout=5,
            )
            return res.returncode == 0
        os.chmod(path, 0o600)
        return True
    except Exception:
        return False


class UserProfileManager:
    """Loads, validates, and persists UserProfile outside the repo with restricted ACLs."""

    def __init__(self, profile_path: Path = DEFAULT_PROFILE_PATH) -> None:
        self.profile_path = profile_path

    def load(self) -> UserProfile:
        if not self.profile_path.is_file():
            return UserProfile()
        raw: dict[str, Any] = json.loads(self.profile_path.read_text(encoding="utf-8"))
        return UserProfile.model_validate(raw)

    def save(self, profile: UserProfile) -> None:
        self.profile_path.parent.mkdir(parents=True, exist_ok=True)
        self.profile_path.write_text(
            json.dumps(profile.model_dump(mode="json"), indent=2, ensure_ascii=True),
            encoding="utf-8",
        )
        restrict_file_permissions(self.profile_path)

    def update_field(self, key: str, value: str, origin: DataOrigin = DataOrigin.USER_PROVIDED) -> UserProfile:
        prof = self.load()
        prof.set_value(key, value, origin=origin)
        self.save(prof)
        return prof

    def redacted_summary(self) -> dict[str, str]:
        """Safe non-PII summary for logs (records presence/origin, never raw values)."""
        prof = self.load()
        return {k: v.origin.value for k, v in prof.fields.items()}


class ResumeManager:
    """Selects and validates explicitly approved resume files (never picks arbitrary disk files)."""

    @staticmethod
    def validate_resume_file(
        resume_path: Path,
        accepted_exts: set[str] | frozenset[str] | None = None,
        max_bytes: int = MAX_RESUME_BYTES,
    ) -> tuple[bool, str]:
        if not resume_path.is_file():
            return False, f"Resume file not found: {resume_path.name}"
        ext = resume_path.suffix.lower()
        allowed = {e.lower().strip() for e in (accepted_exts or ACCEPTED_RESUME_EXTS) if e.strip()}
        if allowed and ext not in allowed:
            return False, f"Unsupported file format '{ext}'. Accepted: {', '.join(sorted(allowed))}."
        size = resume_path.stat().st_size
        if size <= 0:
            return False, "Resume file is empty."
        if size > max_bytes:
            return False, f"Resume file size ({size} bytes) exceeds limit ({max_bytes} bytes)."
        return True, "ok"

    @staticmethod
    def parse_accept_attr(accept: str) -> set[str]:
        if not (accept or "").strip():
            return set(ACCEPTED_RESUME_EXTS)
        exts: set[str] = set()
        for part in accept.split(","):
            token = part.strip().lower()
            if token.startswith("."):
                exts.add(token)
            elif token == "application/pdf":
                exts.add(".pdf")
            elif "wordprocessingml" in token:
                exts.add(".docx")
            elif token == "application/msword":
                exts.add(".doc")
        return exts or set(ACCEPTED_RESUME_EXTS)

    @classmethod
    def select_approved_resume(
        cls,
        profile: UserProfile,
        accept_attr: str = "",
        max_bytes: int = MAX_RESUME_BYTES,
    ) -> tuple[Path | None, str]:
        candidates: list[str] = []
        if profile.primary_resume:
            candidates.append(profile.primary_resume)
        for r in profile.approved_resumes:
            if r not in candidates:
                candidates.append(r)

        if not candidates:
            return None, "No approved resume configured in your profile."

        accepted = cls.parse_accept_attr(accept_attr)
        last_reason = "No matching approved resume found."
        for raw in candidates:
            p = Path(raw)
            ok, reason = cls.validate_resume_file(p, accepted_exts=accepted, max_bytes=max_bytes)
            if ok:
                return p, "ok"
            last_reason = reason
        return None, last_reason
