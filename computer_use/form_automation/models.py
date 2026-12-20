"""Pinned Pydantic v2 schemas & explicit lifecycle state machine for form automation."""
from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class FormTaskState(str, Enum):
    IDLE = "IDLE"
    COMMAND_RECEIVED = "COMMAND_RECEIVED"
    UNDERSTANDING_INTENT = "UNDERSTANDING_INTENT"
    INSPECTING_WEBPAGE = "INSPECTING_WEBPAGE"
    MAPPING_FORM_FIELDS = "MAPPING_FORM_FIELDS"
    CHECKING_PROFILE_DATA = "CHECKING_PROFILE_DATA"
    WAITING_FOR_MISSING_INFORMATION = "WAITING_FOR_MISSING_INFORMATION"
    EXECUTING_AUTOMATION = "EXECUTING_AUTOMATION"
    VALIDATING_FIELDS = "VALIDATING_FIELDS"
    ERROR_RECOVERY = "ERROR_RECOVERY"
    FINAL_VERIFICATION = "FINAL_VERIFICATION"
    WAITING_FOR_USER_REVIEW = "WAITING_FOR_USER_REVIEW"
    READY_FOR_MANUAL_SUBMISSION = "READY_FOR_MANUAL_SUBMISSION"
    USER_SUBMITS = "USER_SUBMITS"
    MONITORING_RESULT = "MONITORING_RESULT"
    SUCCESS = "SUCCESS"
    FAILURE = "FAILURE"
    PENDING = "PENDING"
    CANCELLED = "CANCELLED"


class DataOrigin(str, Enum):
    VERIFIED = "verified"
    USER_PROVIDED = "user_provided"
    AI_SUGGESTED = "ai_suggested"
    MISSING = "missing"


class ReviewStatus(str, Enum):
    VERIFIED = "green"
    NEEDS_ATTENTION = "yellow"
    ERROR_OR_MISSING = "red"
    NOT_APPLICABLE = "grey"


class FormErrorCategory(str, Enum):
    REQUIRED_MISSING = "REQUIRED_MISSING"
    INVALID_EMAIL = "INVALID_EMAIL"
    INVALID_PHONE = "INVALID_PHONE"
    INCORRECT_NUMBER_FORMAT = "INCORRECT_NUMBER_FORMAT"
    INVALID_EXPERIENCE_FORMAT = "INVALID_EXPERIENCE_FORMAT"
    UNSUPPORTED_RESUME_FORMAT = "UNSUPPORTED_RESUME_FORMAT"
    RESUME_UPLOAD_FAILURE = "RESUME_UPLOAD_FAILURE"
    DROPDOWN_SELECTION_FAILURE = "DROPDOWN_SELECTION_FAILURE"
    FIELD_VALIDATION_FAILURE = "FIELD_VALIDATION_FAILURE"
    SESSION_EXPIRED = "SESSION_EXPIRED"
    NETWORK_FAILURE = "NETWORK_FAILURE"
    SERVER_ERROR = "SERVER_ERROR"
    DUPLICATE_APPLICATION = "DUPLICATE_APPLICATION"
    CAPTCHA_OR_MFA = "CAPTCHA_OR_MFA"


class CommandIntent(BaseModel):
    """Structured interpretation of a natural-language user command.

    SECURITY INVARIANT: `submission_permission` is hardcoded to Literal[False].
    """

    model_config = ConfigDict(extra="forbid")

    intent: Literal[
        "fill_job_application",
        "scan_page",
        "fill_missing",
        "check_info",
        "fix_errors",
        "upload_resume",
        "explain_blockers",
        "stop_automation",
        "clear_filled",
        "help",
        "unknown",
    ]
    target: str = "active_browser_tab"
    data_source: str = "saved_user_profile"
    resume_source: str = "latest_approved_resume"
    actions: list[str] = Field(default_factory=list)
    submission_permission: Literal[False] = False
    raw_command: str = ""


class FormField(BaseModel):
    """Dynamically detected form control with multi-signal metadata."""

    model_config = ConfigDict(extra="forbid")

    field_id: str
    selector: str
    tag: str
    input_type: str = "text"
    name: str = ""
    label: str = ""
    placeholder: str = ""
    aria_label: str = ""
    surrounding_text: str = ""
    required: bool = False
    hidden: bool = False
    disabled: bool = False
    accept: str = ""
    options: list[str] = Field(default_factory=list)
    current_value: str = ""
    is_consent_or_legal: bool = False
    is_submit_button: bool = False
    canonical_key: str | None = None


class FieldMapping(BaseModel):
    """Explicit mapping between a detected FormField and a profile value."""

    model_config = ConfigDict(extra="forbid")

    field_id: str
    selector: str
    label: str
    canonical_key: str | None = None
    proposed_value: str | None = None
    origin: DataOrigin = DataOrigin.MISSING
    action: Literal["fill", "select", "upload", "skip", "ask_user", "blocked_submit", "blocked_consent"]
    reason: str = ""


class FormErrorItem(BaseModel):
    """Structured error detected during fill, upload, validation, or post-submit."""

    model_config = ConfigDict(extra="forbid")

    category: FormErrorCategory
    field_id: str | None = None
    field_label: str = ""
    raw_message: str = ""
    explanation: str = ""
    suggested_fix: str = ""
    auto_fixable: bool = False
    source_layer: Literal["frontend", "backend", "upload", "network", "user_data", "security"] = "frontend"


class ReviewEntry(BaseModel):
    """Single row displayed inside the mandatory Pre-Submission Review Modal."""

    model_config = ConfigDict(extra="forbid")

    section: Literal["PERSONAL", "JOB", "PROFILES", "DOCUMENTS", "COVER_NOTE", "OTHER"]
    field_id: str
    label: str
    value: str = ""
    origin: DataOrigin = DataOrigin.MISSING
    status: ReviewStatus = ReviewStatus.NOT_APPLICABLE
    note: str = ""


class FormReviewSummary(BaseModel):
    """Structured review modal payload shown BEFORE manual submission."""

    model_config = ConfigDict(extra="forbid")

    title: str = "APPLICATION READY FOR REVIEW"
    subtitle: str = "I have completed the application. Please verify the information before submitting."
    footer_note: str = "Your application has been filled and checked. The final submission is yours to complete."
    page_url: str = ""
    page_title: str = ""
    state: FormTaskState = FormTaskState.WAITING_FOR_USER_REVIEW
    entries: list[ReviewEntry] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
    errors: list[FormErrorItem] = Field(default_factory=list)
    resume_filename: str = ""
    resume_status: str = "Not uploaded"
    submission_blocked: Literal[True] = True
