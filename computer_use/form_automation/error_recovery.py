"""Real-Time Validation, 14-Category Error Detection & Safe Recovery Engine.

Never bypasses CAPTCHA/OTP, never forces submission, never invents user facts,
and never duplicates submissions after uncertain network failures.
"""
from __future__ import annotations

import re

from computer_use.form_automation.models import (
    FormErrorCategory,
    FormErrorItem,
    FormField,
)
from computer_use.form_automation.profile import UserProfile

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PHONE_RE = re.compile(r"^\+?[\d\s\-()]{7,18}$")
_NUM_RE = re.compile(r"^\d+(?:\.\d+)?$")


class ValidationEngine:
    """Validates populated form field values before user review."""

    @staticmethod
    def validate_fields(fields: list[FormField], values_by_id: dict[str, str]) -> list[FormErrorItem]:
        errors: list[FormErrorItem] = []
        for f in fields:
            if f.hidden or f.disabled or f.is_submit_button or f.is_consent_or_legal:
                continue
            val = values_by_id.get(f.field_id, f.current_value).strip()
            if f.required and not val:
                errors.append(
                    FormErrorItem(
                        category=FormErrorCategory.REQUIRED_MISSING,
                        field_id=f.field_id,
                        field_label=f.label,
                        raw_message="Required field is empty.",
                        explanation=f"'{f.label}' is marked required but has no value.",
                        suggested_fix="Provide the missing value in your profile or review modal.",
                        auto_fixable=False,
                        source_layer="user_data",
                    )
                )
                continue
            if not val:
                continue

            if f.canonical_key == "email" and not _EMAIL_RE.match(val):
                errors.append(
                    FormErrorItem(
                        category=FormErrorCategory.INVALID_EMAIL,
                        field_id=f.field_id,
                        field_label=f.label,
                        raw_message=f"Invalid email format: {val}",
                        explanation="The email field did not pass validation.",
                        suggested_fix="Verify the email address in your saved profile.",
                        auto_fixable=False,
                        source_layer="user_data",
                    )
                )
            elif f.canonical_key == "phone" and not _PHONE_RE.match(val):
                errors.append(
                    FormErrorItem(
                        category=FormErrorCategory.INVALID_PHONE,
                        field_id=f.field_id,
                        field_label=f.label,
                        raw_message="Invalid phone format.",
                        explanation="Phone number contains invalid characters or length.",
                        suggested_fix="Enter a valid phone number with digits only or country code.",
                        auto_fixable=False,
                        source_layer="user_data",
                    )
                )
            elif f.canonical_key in ("total_experience", "relevant_experience") and not _NUM_RE.match(val):
                errors.append(
                    FormErrorItem(
                        category=FormErrorCategory.INVALID_EXPERIENCE_FORMAT,
                        field_id=f.field_id,
                        field_label=f.label,
                        raw_message=f"Non-numeric experience entry: '{val}'",
                        explanation="Experience field requires a numeric value.",
                        suggested_fix="Convert verified experience to a numeric value (e.g. '0', '1.5').",
                        auto_fixable=bool(re.search(r"\d+(?:\.\d+)?", val)),
                        source_layer="frontend",
                    )
                )
        return errors


class ErrorDetector:
    """Classifies raw webpage/network/upload messages into the 14 error categories."""

    @staticmethod
    def classify(message: str, field_id: str | None = None, field_label: str = "") -> FormErrorItem:
        low = (message or "").lower()
        if any(k in low for k in ("captcha", "recaptcha", "hcaptcha", "turnstile", "verify you are human", "otp", "two-factor", "mfa")):
            return FormErrorItem(
                category=FormErrorCategory.CAPTCHA_OR_MFA,
                field_id=field_id,
                field_label=field_label,
                raw_message=message,
                explanation="Security verification (CAPTCHA/MFA/OTP) requires manual completion.",
                suggested_fix="Complete the verification directly in the browser window, then click Recheck.",
                auto_fixable=False,
                source_layer="security",
            )
        if any(k in low for k in ("already applied", "duplicate")):
            return FormErrorItem(
                category=FormErrorCategory.DUPLICATE_APPLICATION,
                field_id=field_id,
                field_label=field_label,
                raw_message=message,
                explanation="The website indicates an application already exists for this role.",
                suggested_fix="Check your email or application portal before attempting again.",
                auto_fixable=False,
                source_layer="backend",
            )
        if any(k in low for k in ("session expired", "log in again", "unauthorized", "401")):
            return FormErrorItem(
                category=FormErrorCategory.SESSION_EXPIRED,
                field_id=field_id,
                field_label=field_label,
                raw_message=message,
                explanation="Your website session expired.",
                suggested_fix="Sign back in manually and re-run form check.",
                auto_fixable=False,
                source_layer="backend",
            )
        if any(k in low for k in ("network", "timed out", "timeout", "connection", "offline", "econnreset")):
            return FormErrorItem(
                category=FormErrorCategory.NETWORK_FAILURE,
                field_id=field_id,
                field_label=field_label,
                raw_message=message,
                explanation="A network error occurred. It is uncertain whether the server received the request.",
                suggested_fix="Do NOT resubmit immediately; refresh or check status first to avoid duplicates.",
                auto_fixable=False,
                source_layer="network",
            )
        if any(k in low for k in ("500", "502", "503", "504", "server error", "internal error")):
            return FormErrorItem(
                category=FormErrorCategory.SERVER_ERROR,
                field_id=field_id,
                field_label=field_label,
                raw_message=message,
                explanation="The website returned a server-side error.",
                suggested_fix="Wait briefly or check application status before retrying manually.",
                auto_fixable=False,
                source_layer="backend",
            )
        if any(k in low for k in ("file size", "exceeds", "too large", "max size", "unsupported file", "invalid file", "only pdf")):
            cat = (
                FormErrorCategory.UNSUPPORTED_RESUME_FORMAT
                if any(w in low for w in ("unsupported", "invalid file", "only pdf", "format"))
                else FormErrorCategory.RESUME_UPLOAD_FAILURE
            )
            return FormErrorItem(
                category=cat,
                field_id=field_id,
                field_label=field_label or "Resume",
                raw_message=message,
                explanation="Resume upload was rejected by the website.",
                suggested_fix="Select a compliant resume file (correct format/size) and approve upload.",
                auto_fixable=False,
                source_layer="upload",
            )
        if "experience" in low and "numeric" in low:
            return FormErrorItem(
                category=FormErrorCategory.INVALID_EXPERIENCE_FORMAT,
                field_id=field_id,
                field_label=field_label or "Experience",
                raw_message=message,
                explanation="Experience field requires a numeric value.",
                suggested_fix="Format your verified experience as a number (e.g. '0', '1').",
                auto_fixable=True,
                source_layer="frontend",
            )
        if "email" in low:
            return FormErrorItem(
                category=FormErrorCategory.INVALID_EMAIL,
                field_id=field_id,
                field_label=field_label or "Email",
                raw_message=message,
                explanation="The email field did not pass validation.",
                suggested_fix="Verify the email address in your saved profile.",
                auto_fixable=False,
                source_layer="user_data",
            )
        if "phone" in low or "mobile" in low:
            return FormErrorItem(
                category=FormErrorCategory.INVALID_PHONE,
                field_id=field_id,
                field_label=field_label or "Phone",
                raw_message=message,
                explanation="The phone number did not pass validation.",
                suggested_fix="Verify the phone format in your saved profile.",
                auto_fixable=False,
                source_layer="user_data",
            )
        if "required" in low or "cannot be empty" in low:
            return FormErrorItem(
                category=FormErrorCategory.REQUIRED_MISSING,
                field_id=field_id,
                field_label=field_label,
                raw_message=message,
                explanation="A required field is missing.",
                suggested_fix="Provide the missing value before submitting.",
                auto_fixable=False,
                source_layer="user_data",
            )
        return FormErrorItem(
            category=FormErrorCategory.FIELD_VALIDATION_FAILURE,
            field_id=field_id,
            field_label=field_label,
            raw_message=message,
            explanation="The website reported a validation error.",
            suggested_fix="Review the highlighted field directly and correct the entry.",
            auto_fixable=False,
            source_layer="frontend",
        )


class ErrorRecoveryEngine:
    """Applies ONLY safe, verified formatting fixes; never guesses or submits."""

    @staticmethod
    def attempt_safe_fix(err: FormErrorItem, current_value: str, profile: UserProfile) -> tuple[bool, str | None, str]:
        if err.category == FormErrorCategory.INVALID_EXPERIENCE_FORMAT:
            m = re.search(r"\d+(?:\.\d+)?", current_value or "")
            if m:
                return True, m.group(0), f"Formatted numeric experience '{current_value}' -> '{m.group(0)}'."
            return False, None, "No numeric value present to safely reformat."
        if err.category == FormErrorCategory.CAPTCHA_OR_MFA:
            return False, None, "Paused: CAPTCHA/MFA must be completed manually."
        if err.category == FormErrorCategory.NETWORK_FAILURE:
            return False, None, "Halted: will not resubmit automatically after uncertain network response."
        if err.category in (FormErrorCategory.UNSUPPORTED_RESUME_FORMAT, FormErrorCategory.RESUME_UPLOAD_FAILURE):
            return False, None, "Will not replace your document without your explicit approval."
        return False, None, f"Manual correction needed for '{err.field_label or err.category.value}'."
