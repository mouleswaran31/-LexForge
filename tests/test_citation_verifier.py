from backend.schemas.models import ExtractedObligation, LegalChunk
from backend.verification.citation_verifier import CitationVerifier


def _sample_chunks() -> list[LegalChunk]:
    return [
        LegalChunk(
            id="ch-1",
            document_id="doc-1",
            chunk_index=0,
            section_number="Section 12(a)",
            section_title="Right to Erasure",
            page_number=2,
            content="Every controller must permanently delete personal data within 72 hours of verified request.",
        )
    ]


def test_exact_citation_passes_and_fabricated_or_mismatched_fail() -> None:
    verifier = CitationVerifier(_sample_chunks())

    valid = ExtractedObligation(
        document_id="doc-1",
        regulation_name="ADSEA-2026",
        section_number="Section 12(a)",
        page_number=2,
        exact_quotation="permanently delete personal data within 72 hours of verified request",
        summary="Delete data within 72h.",
    )
    fabricated_quote = ExtractedObligation(
        document_id="doc-1",
        regulation_name="ADSEA-2026",
        section_number="Section 12(a)",
        page_number=2,
        exact_quotation="controllers may retain personal data indefinitely for marketing",
        summary="Invented marketing retention.",
    )
    wrong_page = ExtractedObligation(
        document_id="doc-1",
        regulation_name="ADSEA-2026",
        section_number="Section 12(a)",
        page_number=5,
        exact_quotation="permanently delete personal data within 72 hours of verified request",
        summary="Wrong page claim.",
    )
    missing_section = ExtractedObligation(
        document_id="doc-1",
        regulation_name="ADSEA-2026",
        section_number="Section 99(z)",
        page_number=2,
        exact_quotation="permanently delete personal data within 72 hours of verified request",
        summary="Missing section claim.",
    )

    verified, rejected, audits = verifier.verify_obligations(
        [valid, fabricated_quote, wrong_page, missing_section]
    )

    assert len(verified) == 1
    assert verified[0].verification_status == "VERIFIED"
    assert len(rejected) == 3
    assert all(r.verification_status == "UNVERIFIED" for r in rejected)
    reasons = [a.failure_reason for a in audits if a.status == "UNVERIFIED"]
    assert any("Exact quotation not found" in r for r in reasons)
    assert any("Page mismatch" in r for r in reasons)
    assert any("was not found" in r for r in reasons)
