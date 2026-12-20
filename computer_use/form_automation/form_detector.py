"""Dynamic Website & Form Detection (PageInspector, FormDetector, FieldMapper).

Uses multi-signal DOM/ARIA/label matching (never hardcoded sites or positional guesses).
Treats all webpage text as untrusted data. Never maps submit buttons or legal consent boxes.
"""
from __future__ import annotations

import re
from typing import Any

from bs4 import BeautifulSoup, Tag

from computer_use.form_automation.models import DataOrigin, FieldMapping, FormField
from computer_use.form_automation.profile import ResumeManager, UserProfile

_FIELD_SYNONYMS: list[tuple[str, tuple[str, ...]]] = [
    ("relevant_experience", ("relevant experience", "relevant exp", "rel exp", "relevant_exp", "relevantexperience")),
    ("total_experience", ("total experience", "total exp", "years of experience", "overall experience", "total_exp", "experience")),
    ("expected_ctc", ("expected ctc", "expected salary", "expected compensation", "expected_ctc", "ectc")),
    ("current_ctc", ("current ctc", "current salary", "present ctc", "current_ctc", "cctc")),
    ("current_company", ("current company", "current employer", "present company", "organization", "company")),
    ("notice_period", ("notice period", "notice", "joining time", "availability")),
    ("position_applied", ("position applied", "position", "job title", "role applied", "applying for")),
    ("current_location", ("current location", "location", "city", "preferred location")),
    ("linkedin", ("linkedin", "linked in")),
    ("github", ("github", "git hub")),
    ("portfolio", ("portfolio", "personal website", "website", "portfolio / github")),
    ("resume", ("resume", "cv", "curriculum vitae", "upload resume")),
    ("cover_note", ("cover note", "cover letter", "why this role", "why should we hire", "tell us why")),
    ("graduation_year", ("graduation year", "passing year", "year of graduation")),
    ("university", ("university", "college", "institution")),
    ("degree", ("degree", "qualification", "education")),
    ("skills", ("skills", "technical skills")),
    ("full_name", ("full name", "your name", "applicant name", "name")),
    ("email", ("email", "e-mail", "email address")),
    ("phone", ("phone", "mobile", "contact number", "phone number", "tel")),
    ("address", ("address", "street address")),
]

_CONSENT_RE = re.compile(
    r"\b(agree|consent|declare|declaration|certify|terms|privacy\s+policy|authorize|eligible|sponsorship|background\s+check|acknowledge)\b",
    re.IGNORECASE,
)
_SUBMIT_TEXT_RE = re.compile(r"\b(submit|apply\s+now|send\s+application|finish\s+application|confirm\s+application)\b", re.IGNORECASE)


def _clean_text(raw: str | None) -> str:
    return re.sub(r"\s+", " ", (raw or "").strip())


def _css_selector_for(el: Tag, fallback_idx: int) -> str:
    el_id = el.get("id")
    if isinstance(el_id, str) and el_id.strip():
        return f"#{el_id.strip()}"
    name = el.get("name")
    if isinstance(name, str) and name.strip():
        return f'{el.name}[name="{name.strip()}"]'
    return f"{el.name}:nth-of-type({fallback_idx})"


def _find_label_text(soup: BeautifulSoup, el: Tag) -> str:
    el_id = el.get("id")
    if isinstance(el_id, str) and el_id.strip():
        lbl = soup.find("label", attrs={"for": el_id.strip()})
        if lbl is not None:
            return _clean_text(lbl.get_text(" "))
    parent_lbl = el.find_parent("label")
    if parent_lbl is not None:
        return _clean_text(parent_lbl.get_text(" "))
    aria = el.get("aria-label")
    if isinstance(aria, str) and aria.strip():
        return _clean_text(aria)
    prev = el.find_previous_sibling(["label", "span", "div", "p"])
    if prev is not None:
        txt = _clean_text(prev.get_text(" "))
        if 0 < len(txt) <= 80:
            return txt
    return ""


def infer_canonical_key(field: FormField) -> str | None:
    """Infer semantic field key using combined multi-signal text (never position)."""
    if field.input_type == "file" or (field.input_type == "file" and ("resume" in field.label.lower() or "cv" in field.label.lower())):
        return "resume"
    if field.input_type == "email":
        return "email"
    if field.input_type == "tel":
        return "phone"

    primary = " ".join(
        [
            field.label,
            field.aria_label,
            field.name.replace("_", " ").replace("-", " "),
            field.placeholder,
        ]
    ).lower()

    # Handle explicit "portfolio / github" before individual checks
    if "portfolio" in primary and "github" in primary:
        return "portfolio"

    for canonical, keywords in _FIELD_SYNONYMS:
        for kw in keywords:
            if kw in primary:
                return canonical

    fallback = (field.surrounding_text or "").lower()
    if fallback:
        for canonical, keywords in _FIELD_SYNONYMS:
            for kw in keywords:
                if kw in fallback:
                    return canonical
    return None


class PageInspector:
    """Extracts structured, untrusted page signals from HTML."""

    @staticmethod
    def detect_page_alerts(html: str) -> list[str]:
        soup = BeautifulSoup(html or "", "html.parser")
        alerts: list[str] = []
        for el in soup.select('[role="alert"], .error, .invalid-feedback, .field-error, .validation-error, .form-error, .alert-danger'):
            txt = _clean_text(el.get_text(" "))
            if txt and txt not in alerts:
                alerts.append(txt)
        return alerts

    @staticmethod
    def has_captcha(html: str) -> bool:
        low = (html or "").lower()
        return any(
            marker in low
            for marker in ("recaptcha", "hcaptcha", "cf-turnstile", "captcha", "verify you are human", "i am not a robot")
        )

    @staticmethod
    def detect_submission_outcome(html: str) -> tuple[str, str]:
        """Classify post-manual-submission page state strictly on reliable evidence."""
        soup = BeautifulSoup(html or "", "html.parser")
        txt = _clean_text(soup.get_text(" "))
        low = txt.lower()
        if any(p in low for p in ("already applied", "duplicate application", "application already exists")):
            return "FAILURE", "Duplicate application warning detected on the page."
        if PageInspector.has_captcha(html):
            return "PENDING", "CAPTCHA / verification challenge detected. Please complete it manually."
        if any(p in low for p in ("session expired", "please log in again", "unauthorized")):
            return "FAILURE", "Session expired. Please sign in again."
        if any(p in low for p in ("application submitted", "thank you for applying", "we received your application", "reference number", "application id")):
            return "SUCCESS", "Reliable confirmation message detected on the page."
        alerts = PageInspector.detect_page_alerts(html)
        if alerts:
            return "FAILURE", f"Validation or server error detected: {alerts[0]}"
        return "PENDING", "No reliable confirmation or error detected yet. Verify directly on the page."


class FormDetector:
    """Dynamically detects all form controls, labels, options, consent boxes, and submit buttons."""

    @staticmethod
    def detect_fields(html: str) -> list[FormField]:
        soup = BeautifulSoup(html or "", "html.parser")
        fields: list[FormField] = []
        idx = 0
        for el in soup.find_all(["input", "select", "textarea", "button"]):
            if not isinstance(el, Tag):
                continue
            idx += 1
            tag = el.name.lower()
            raw_type = str(el.get("type", "text" if tag == "input" else tag)).lower()
            name = str(el.get("name", "") or "")
            el_id = str(el.get("id", "") or f"field_{idx}")
            placeholder = str(el.get("placeholder", "") or "")
            aria_label = str(el.get("aria-label", "") or "")
            label = _find_label_text(soup, el)
            btn_text = _clean_text(el.get_text(" ")) if tag == "button" else ""
            if tag == "input" and raw_type == "submit":
                btn_text = str(el.get("value", "Submit"))
            if not label and btn_text:
                label = btn_text

            surrounding = ""
            parent = el.parent
            if parent is not None and isinstance(parent, Tag) and parent.name.lower() not in ("form", "body", "html"):
                surrounding = _clean_text(parent.get_text(" "))[:120]

            hidden = raw_type == "hidden" or el.has_attr("hidden")
            disabled = el.has_attr("disabled")
            required = el.has_attr("required") or "*" in label or el.get("aria-required") == "true"
            accept = str(el.get("accept", "") or "")
            options: list[str] = []
            if tag == "select":
                for opt in el.find_all("option"):
                    opt_txt = _clean_text(opt.get_text(" "))
                    if opt_txt:
                        options.append(opt_txt)

            cur_val = str(el.get("value", "") or "")
            if tag == "textarea":
                cur_val = _clean_text(el.get_text(" "))

            is_submit = (tag == "button" and raw_type in ("submit", "button") and bool(_SUBMIT_TEXT_RE.search(btn_text))) or (
                tag == "input" and raw_type == "submit"
            )
            is_consent = (raw_type in ("checkbox", "radio")) and bool(_CONSENT_RE.search(f"{label} {surrounding}"))

            ff = FormField(
                field_id=el_id,
                selector=_css_selector_for(el, idx),
                tag=tag,
                input_type=raw_type,
                name=name,
                label=label or name or placeholder or el_id,
                placeholder=placeholder,
                aria_label=aria_label,
                surrounding_text=surrounding,
                required=required,
                hidden=hidden,
                disabled=disabled,
                accept=accept,
                options=options,
                current_value=cur_val,
                is_consent_or_legal=is_consent,
                is_submit_button=is_submit,
            )
            if not is_submit:
                ff.canonical_key = infer_canonical_key(ff)
            fields.append(ff)
        return fields


class FieldMapper:
    """Maps detected FormFields to verified UserProfile values without inventing facts."""

    @staticmethod
    def map_fields(
        fields: list[FormField],
        profile: UserProfile,
        only_missing: bool = False,
        include_cover_note: bool = True,
    ) -> list[FieldMapping]:
        mappings: list[FieldMapping] = []
        for f in fields:
            if f.hidden or f.disabled:
                mappings.append(
                    FieldMapping(
                        field_id=f.field_id,
                        selector=f.selector,
                        label=f.label,
                        canonical_key=f.canonical_key,
                        action="skip",
                        reason="Hidden or disabled field.",
                    )
                )
                continue

            if f.is_submit_button:
                mappings.append(
                    FieldMapping(
                        field_id=f.field_id,
                        selector=f.selector,
                        label=f.label,
                        action="blocked_submit",
                        reason="Final submission is strictly manual (never automated).",
                    )
                )
                continue

            if f.is_consent_or_legal:
                mappings.append(
                    FieldMapping(
                        field_id=f.field_id,
                        selector=f.selector,
                        label=f.label,
                        action="blocked_consent",
                        reason="Legal/consent/eligibility checkbox requires explicit user action.",
                    )
                )
                continue

            if only_missing and f.current_value.strip():
                mappings.append(
                    FieldMapping(
                        field_id=f.field_id,
                        selector=f.selector,
                        label=f.label,
                        canonical_key=f.canonical_key,
                        proposed_value=f.current_value,
                        origin=DataOrigin.USER_PROVIDED,
                        action="skip",
                        reason="Field already populated; preserved existing value.",
                    )
                )
                continue

            if f.input_type == "file" and f.canonical_key == "resume":
                res_path, reason = ResumeManager.select_approved_resume(profile, accept_attr=f.accept)
                if res_path is not None:
                    mappings.append(
                        FieldMapping(
                            field_id=f.field_id,
                            selector=f.selector,
                            label=f.label,
                            canonical_key="resume",
                            proposed_value=str(res_path),
                            origin=DataOrigin.VERIFIED,
                            action="upload",
                            reason="Matched explicitly approved resume.",
                        )
                    )
                else:
                    mappings.append(
                        FieldMapping(
                            field_id=f.field_id,
                            selector=f.selector,
                            label=f.label,
                            canonical_key="resume",
                            origin=DataOrigin.MISSING,
                            action="ask_user",
                            reason=reason,
                        )
                    )
                continue

            if f.canonical_key == "cover_note" and not include_cover_note:
                mappings.append(
                    FieldMapping(
                        field_id=f.field_id,
                        selector=f.selector,
                        label=f.label,
                        canonical_key="cover_note",
                        action="skip",
                        reason="Cover note not requested.",
                    )
                )
                continue

            if f.canonical_key is None:
                mappings.append(
                    FieldMapping(
                        field_id=f.field_id,
                        selector=f.selector,
                        label=f.label,
                        action="ask_user" if f.required else "skip",
                        reason="Unrecognized field; will not guess value.",
                    )
                )
                continue

            val, origin = profile.get_value(f.canonical_key)
            # Portfolio fallback to github only if profile explicitly has github and label says "Portfolio / GitHub"
            if val is None and f.canonical_key == "portfolio" and "github" in f.label.lower():
                val, origin = profile.get_value("github")

            # Fresher safety: never auto-fill experience = "1" unless explicitly in profile!
            if val is None and f.canonical_key in ("total_experience", "relevant_experience"):
                if profile.is_fresher is True:
                    val, origin = None, DataOrigin.MISSING
                    reason = "Fresher profile: confirm whether to enter 0 (never guessing 1 year)."
                else:
                    reason = f"Missing '{f.canonical_key}' in your saved profile."
                mappings.append(
                    FieldMapping(
                        field_id=f.field_id,
                        selector=f.selector,
                        label=f.label,
                        canonical_key=f.canonical_key,
                        origin=origin,
                        action="ask_user" if f.required else "skip",
                        reason=reason,
                    )
                )
                continue

            if val is None:
                mappings.append(
                    FieldMapping(
                        field_id=f.field_id,
                        selector=f.selector,
                        label=f.label,
                        canonical_key=f.canonical_key,
                        origin=DataOrigin.MISSING,
                        action="ask_user" if f.required else "skip",
                        reason=f"Missing '{f.canonical_key}' in your saved profile.",
                    )
                )
                continue

            if f.tag == "select":
                match = next((opt for opt in f.options if opt.strip().lower() == val.strip().lower()), None)
                if match is None:
                    match = next((opt for opt in f.options if val.strip().lower() in opt.strip().lower()), None)
                if match is None:
                    mappings.append(
                        FieldMapping(
                            field_id=f.field_id,
                            selector=f.selector,
                            label=f.label,
                            canonical_key=f.canonical_key,
                            proposed_value=val,
                            origin=origin,
                            action="ask_user",
                            reason=f"Value '{val}' does not match dropdown options {f.options[:6]}.",
                        )
                    )
                    continue
                mappings.append(
                    FieldMapping(
                        field_id=f.field_id,
                        selector=f.selector,
                        label=f.label,
                        canonical_key=f.canonical_key,
                        proposed_value=match,
                        origin=origin,
                        action="select",
                        reason="Matched valid dropdown option.",
                    )
                )
                continue

            mappings.append(
                FieldMapping(
                    field_id=f.field_id,
                    selector=f.selector,
                    label=f.label,
                    canonical_key=f.canonical_key,
                    proposed_value=val,
                    origin=origin,
                    action="fill",
                    reason=f"Mapped from {origin.value} profile field '{f.canonical_key}'.",
                )
            )
        return mappings
