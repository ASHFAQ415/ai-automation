"""Phase 0 Feature Flags (all autonomous Chibi expansions ship OFF by default)."""
from __future__ import annotations

import os


def _env_flag(name: str, default: bool = False) -> bool:
    raw = os.getenv(name, "").strip().lower()
    if raw in ("1", "true", "yes", "on"):
        return True
    if raw in ("0", "false", "no", "off"):
        return False
    return default


class FeatureFlags:
    """Centralized default-OFF feature flags for Chibi Autonomous Companion."""

    @staticmethod
    def screen_eyes_enabled() -> bool:
        return _env_flag("CHIBI_SCREEN_EYES", False)

    @staticmethod
    def vision_enabled() -> bool:
        return _env_flag("CHIBI_VISION_ENABLED", False)

    @staticmethod
    def job_runner_enabled() -> bool:
        return _env_flag("CHIBI_JOB_RUNNER_ENABLED", False)

    @staticmethod
    def browser_profile_enabled() -> bool:
        return _env_flag("CHIBI_BROWSER_PROFILE_ENABLED", False)

    @staticmethod
    def browser_form_automation_enabled() -> bool:
        return _env_flag("CHIBI_BROWSER_FORM_AUTOMATION_ENABLED", False)

    @staticmethod
    def image_to_3d_enabled() -> bool:
        return _env_flag("CHIBI_IMAGE_TO_3D_ENABLED", False)

    @staticmethod
    def general_planner_enabled() -> bool:
        """Enable the new registry-driven general planner/executor path (ON by default; set to 0 to fall back)."""
        return _env_flag("CHIBI_GENERAL_PLANNER_ENABLED", True)

    @staticmethod
    def llm_transform_cloud_enabled() -> bool:
        """Allow cloud fallback for llm_transform over extracted page text (OFF by default)."""
        return _env_flag("CHIBI_LLM_TRANSFORM_CLOUD", False)
