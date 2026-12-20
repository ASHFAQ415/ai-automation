"""Autonomous Browser Form Automation & Floating Assistant backend modules.

Reuses canonical `computer_use/` policy, StopSignal, audit, and controller invariants.
Final application submission is technically excluded from all tools and engines.
"""
from computer_use.form_automation.command_parser import parse_command_intent
from computer_use.form_automation.error_recovery import (
    ErrorDetector,
    ErrorRecoveryEngine,
    ValidationEngine,
)
from computer_use.form_automation.form_detector import (
    FieldMapper,
    FormDetector,
    PageInspector,
)
from computer_use.form_automation.models import (
    CommandIntent,
    DataOrigin,
    FieldMapping,
    FormErrorCategory,
    FormErrorItem,
    FormField,
    FormReviewSummary,
    FormTaskState,
    ReviewStatus,
)
from computer_use.form_automation.profile import ResumeManager, UserProfile, UserProfileManager

__all__ = [
    "CommandIntent",
    "DataOrigin",
    "ErrorDetector",
    "ErrorRecoveryEngine",
    "FieldMapper",
    "FieldMapping",
    "FormDetector",
    "FormErrorCategory",
    "FormErrorItem",
    "FormField",
    "FormReviewSummary",
    "FormTaskState",
    "PageInspector",
    "ResumeManager",
    "ReviewStatus",
    "UserProfile",
    "UserProfileManager",
    "ValidationEngine",
    "parse_command_intent",
]
