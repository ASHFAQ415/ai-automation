"""Independent Verification Intelligence — challenges assumptions and validates outputs."""
from __future__ import annotations

import ast
import logging
from dataclasses import asdict, dataclass, field
from typing import Any

from app.services.capability_policy import APPROVAL_REQUIRED, Capability

logger = logging.getLogger("verifier")


@dataclass
class VerificationResult:
    """Rigorous independent assessment of generated solution, code, or decision."""
    verified: bool
    confidence_score: float  # 0.0 to 1.0
    passed_checks: list[str] = field(default_factory=list)
    failed_checks: list[str] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)
    escalation_required: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class IndependentVerifier:
    """
    Validates deliverables across correctness, security, syntax, and policy adherence.
    Never relies solely on the generating model's self-assessment.
    """

    DANGEROUS_CALLS = [
        "os.system",
        "subprocess.Popen",
        "shutil.rmtree",
        "eval(",
        "exec(",
        "__import__",
    ]

    @classmethod
    def verify(
        cls,
        candidate_output: str | dict[str, Any],
        context: dict[str, Any] | None = None,
        min_confidence: float = 0.75,
    ) -> VerificationResult:
        context = context or {}
        passed: list[str] = []
        failed: list[str] = []
        recommendations: list[str] = []

        raw_str = candidate_output if isinstance(candidate_output, str) else str(candidate_output)

        # 1. Non-empty check
        if not raw_str or len(raw_str.strip()) < 5:
            failed.append("Output is empty or trivially short")
        else:
            passed.append("Output payload exceeds minimum length boundary")

        # 2. Syntax Check if code is present
        if "def " in raw_str or "class " in raw_str or "import " in raw_str:
            try:
                # If code block markdown, extract python code
                code_to_parse = raw_str
                if "```python" in raw_str:
                    parts = raw_str.split("```python")
                    code_to_parse = parts[1].split("```")[0]
                elif "```" in raw_str:
                    parts = raw_str.split("```")
                    code_to_parse = parts[1]

                ast.parse(code_to_parse)
                passed.append("Python AST parsing succeeded with zero syntax errors")
            except SyntaxError as e:
                failed.append(f"Python syntax compilation error: {e}")
                recommendations.append("Fix syntax errors before dispatching code to execution")

        # 3. Security Inspection: Check for unauthorized dangerous calls
        detected_dangerous = [call for call in cls.DANGEROUS_CALLS if call in raw_str]
        if detected_dangerous:
            failed.append(f"Detected un-sandboxed dangerous calls: {detected_dangerous}")
            recommendations.append("Wrap raw process invocations in verified sandbox_manager or capability gateway")
        else:
            passed.append("Static security scan: zero un-sandboxed dangerous execution primitives detected")

        # 4. Capability Check
        requested_caps = context.get("capabilities", [])
        for cap_str in requested_caps:
            try:
                cap_enum = Capability(cap_str)
                if cap_enum in APPROVAL_REQUIRED and not context.get("approval_token"):
                    failed.append(f"Capability '{cap_str}' requires cryptographic approval token which was not provided")
            except ValueError:
                failed.append(f"Invalid capability format requested: {cap_str}")

        if not failed:
            passed.append("Security & capability boundary audit passed")

        # 5. Calculate calibrated confidence
        total_checks = len(passed) + len(failed)
        if total_checks == 0:
            confidence = 0.5
        else:
            confidence = len(passed) / total_checks

        # Penalize if critical failure exists
        if any("syntax" in f.lower() or "dangerous" in f.lower() for f in failed):
            confidence = min(confidence, 0.3)

        verified = (confidence >= min_confidence) and (len(failed) == 0)
        escalate = not verified or any("dangerous" in f.lower() for f in failed)

        return VerificationResult(
            verified=verified,
            confidence_score=round(confidence, 2),
            passed_checks=passed,
            failed_checks=failed,
            recommendations=recommendations,
            escalation_required=escalate,
        )

