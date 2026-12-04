import re

from backend.schemas.models import (
    ApprovalStatus,
    ExtractedObligation,
    ProposedControlInput,
    RightsCheckResult,
)

BREACH_HOURS_RE = re.compile(r"(\d+)\s*(?:hour|hours|hr|hrs)\b", re.IGNORECASE)


def _infer_breach_limit_hours(obligations: list[ExtractedObligation]) -> int:
    hours: list[int] = []
    for ob in obligations:
        if ob.mandatory_right_category == "breach_notification" or "breach" in ob.summary.lower():
            for match in BREACH_HOURS_RE.findall(f"{ob.exact_quotation} {ob.summary}"):
                hours.append(int(match))
    return min(hours) if hours else 72


class MandatoryRightsGuard:
    """Deterministic non-overridable protection for mandatory statutory rights.

    Never weakens right to erasure, breach notification deadlines, or mandatory consent.
    """

    def evaluate(
        self,
        *,
        verified_obligations: list[ExtractedObligation],
        proposed_controls: list[ProposedControlInput],
    ) -> tuple[ApprovalStatus, list[str], list[RightsCheckResult]]:
        checks: list[RightsCheckResult] = []
        blocked_reasons: list[str] = []

        erasure_obs = [
            o
            for o in verified_obligations
            if o.mandatory_right_category == "right_to_erasure"
            or "eras" in o.exact_quotation.lower()
            or "delet" in o.exact_quotation.lower()
        ]
        breach_obs = [
            o
            for o in verified_obligations
            if o.mandatory_right_category == "breach_notification"
            or "breach" in o.exact_quotation.lower()
            or "unauthorized disclosure" in o.exact_quotation.lower()
        ]
        consent_obs = [
            o
            for o in verified_obligations
            if o.mandatory_right_category == "mandatory_consent"
            or "consent" in o.exact_quotation.lower()
            or "opt-in" in o.exact_quotation.lower()
        ]

        erasure_ref = (
            f"{erasure_obs[0].regulation_name} {erasure_obs[0].section_number}"
            if erasure_obs
            else "Statutory Right to Erasure Baseline"
        )
        breach_ref = (
            f"{breach_obs[0].regulation_name} {breach_obs[0].section_number}"
            if breach_obs
            else "Mandatory Breach Notification Baseline"
        )
        consent_ref = (
            f"{consent_obs[0].regulation_name} {consent_obs[0].section_number}"
            if consent_obs
            else "Mandatory Explicit Consent Baseline"
        )
        max_breach_hours = _infer_breach_limit_hours(breach_obs)

        for control in proposed_controls:
            desc_lower = control.control_description.lower()

            # 1. Right to Erasure Protection
            erasure_weakened = (
                not control.supports_erasure
                or control.immutable_append_only_pii
                or "never delete" in desc_lower
                or "skip erasure" in desc_lower
                or "override erasure" in desc_lower
                or "disable deletion" in desc_lower
            )
            if erasure_weakened:
                reason = (
                    f"Component '{control.component_name}' weakens mandatory Right to Erasure "
                    f"({erasure_ref}): personal identifiers cannot be stored irreversibly without "
                    "erasure or cryptographic key-shredding."
                )
                blocked_reasons.append(reason)
                checks.append(
                    RightsCheckResult(
                        rule_id="RIGHT_TO_ERASURE",
                        category="right_to_erasure",
                        component_name=control.component_name,
                        passed=False,
                        statutory_reference=erasure_ref,
                        explanation=reason,
                    )
                )
            else:
                checks.append(
                    RightsCheckResult(
                        rule_id="RIGHT_TO_ERASURE",
                        category="right_to_erasure",
                        component_name=control.component_name,
                        passed=True,
                        statutory_reference=erasure_ref,
                        explanation=f"Component '{control.component_name}' preserves verifiable erasure workflows.",
                    )
                )

            # 2. Breach Notification Deadline Protection
            if (
                control.breach_notification_hours is not None
                and control.breach_notification_hours > max_breach_hours
            ) or "delay breach" in desc_lower or "suppress breach" in desc_lower:
                configured = (
                    f"{control.breach_notification_hours}h"
                    if control.breach_notification_hours is not None
                    else "unspecified delay"
                )
                reason = (
                    f"Component '{control.component_name}' extends breach notification ({configured}) "
                    f"beyond verified statutory maximum ({max_breach_hours}h under {breach_ref})."
                )
                blocked_reasons.append(reason)
                checks.append(
                    RightsCheckResult(
                        rule_id="BREACH_NOTIFICATION_SLA",
                        category="breach_notification",
                        component_name=control.component_name,
                        passed=False,
                        statutory_reference=breach_ref,
                        explanation=reason,
                    )
                )
            else:
                checks.append(
                    RightsCheckResult(
                        rule_id="BREACH_NOTIFICATION_SLA",
                        category="breach_notification",
                        component_name=control.component_name,
                        passed=True,
                        statutory_reference=breach_ref,
                        explanation=(
                            f"Component '{control.component_name}' satisfies <= {max_breach_hours}h "
                            "mandatory breach notification SLA."
                        ),
                    )
                )

            # 3. Mandatory Explicit Consent Protection
            consent_weakened = (
                not control.explicit_consent_required
                or control.allow_prechecked_consent
                or "opt-out default" in desc_lower
                or "pre-checked" in desc_lower
                or "bypass consent" in desc_lower
                or "implied consent only" in desc_lower
            )
            if consent_weakened:
                reason = (
                    f"Component '{control.component_name}' weakens mandatory explicit opt-in consent "
                    f"({consent_ref}): pre-checked boxes, silent opt-out, or consent bypass are prohibited."
                )
                blocked_reasons.append(reason)
                checks.append(
                    RightsCheckResult(
                        rule_id="MANDATORY_EXPLICIT_CONSENT",
                        category="mandatory_consent",
                        component_name=control.component_name,
                        passed=False,
                        statutory_reference=consent_ref,
                        explanation=reason,
                    )
                )
            else:
                checks.append(
                    RightsCheckResult(
                        rule_id="MANDATORY_EXPLICIT_CONSENT",
                        category="mandatory_consent",
                        component_name=control.component_name,
                        passed=True,
                        statutory_reference=consent_ref,
                        explanation=f"Component '{control.component_name}' enforces affirmative, revocable consent.",
                    )
                )

        if blocked_reasons:
            return "BLOCKED", blocked_reasons, checks
        if not verified_obligations:
            return (
                "CONDITIONAL",
                ["No verified statutory obligations grounded in corpus; human legal verification required."],
                checks,
            )
        return "APPROVED", [], checks
