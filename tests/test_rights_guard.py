from backend.schemas.models import ExtractedObligation, ProposedControlInput
from backend.verification.rights_guard import MandatoryRightsGuard


def _verified_rights_obligations() -> list[ExtractedObligation]:
    return [
        ExtractedObligation(
            id="ob-1",
            document_id="doc-1",
            regulation_name="ADSEA-2026",
            section_number="Section 12(a)",
            page_number=1,
            exact_quotation="permanently erase all personal identifiers within 72 hours",
            summary="Right to erasure within 72h.",
            mandatory_right_category="right_to_erasure",
            verification_status="VERIFIED",
        ),
        ExtractedObligation(
            id="ob-2",
            document_id="doc-1",
            regulation_name="ADSEA-2026",
            section_number="Section 14(b)",
            page_number=1,
            exact_quotation="notify Supervisory Authority within 24 hours of awareness",
            summary="24-hour breach notification deadline.",
            mandatory_right_category="breach_notification",
            verification_status="VERIFIED",
        ),
        ExtractedObligation(
            id="ob-3",
            document_id="doc-1",
            regulation_name="ADSEA-2026",
            section_number="Section 19(c)",
            page_number=2,
            exact_quotation="Pre-checked consent boxes and silent opt-out defaults are strictly prohibited",
            summary="Mandatory explicit consent.",
            mandatory_right_category="mandatory_consent",
            verification_status="VERIFIED",
        ),
    ]


def test_rights_guard_blocks_weakening_of_erasure_breach_or_consent() -> None:
    guard = MandatoryRightsGuard()
    bad_controls = [
        ProposedControlInput(
            component_name="Append-Only Customer Table",
            control_description="Keep plaintext PII forever in immutable ledger.",
            supports_erasure=False,
            immutable_append_only_pii=True,
            breach_notification_hours=96,
            explicit_consent_required=False,
            allow_prechecked_consent=True,
        )
    ]

    status, reasons, checks = guard.evaluate(
        verified_obligations=_verified_rights_obligations(),
        proposed_controls=bad_controls,
    )

    assert status == "BLOCKED"
    assert len(reasons) == 3
    assert all(not chk.passed for chk in checks)


def test_rights_guard_approves_compliant_architecture_controls() -> None:
    guard = MandatoryRightsGuard()
    good_controls = [
        ProposedControlInput(
            component_name="KMS Key-Shredding Erasure Store",
            control_description="Supports full erasure within 72h, 12h breach paging, and explicit opt-in.",
            supports_erasure=True,
            immutable_append_only_pii=False,
            breach_notification_hours=12,
            explicit_consent_required=True,
            allow_prechecked_consent=False,
        )
    ]

    status, reasons, checks = guard.evaluate(
        verified_obligations=_verified_rights_obligations(),
        proposed_controls=good_controls,
    )

    assert status == "APPROVED"
    assert reasons == []
    assert all(chk.passed for chk in checks)
