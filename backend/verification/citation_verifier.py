import re
import uuid

from backend.schemas.models import (
    CitationAuditRecord,
    ConflictRecord,
    ExtractedObligation,
    LegalChunk,
)

WHITESPACE_RE = re.compile(r"\s+")
SECTION_NORM_RE = re.compile(r"[^a-z0-9]+")


def normalize_text(value: str) -> str:
    return WHITESPACE_RE.sub(" ", value).strip().lower()


def normalize_section(value: str) -> str:
    cleaned = value.strip().lower()
    for prefix in ("section", "sec.", "article", "art.", "§"):
        if cleaned.startswith(prefix):
            cleaned = cleaned[len(prefix) :].strip()
    return SECTION_NORM_RE.sub("", cleaned)


class CitationVerifier:
    """Deterministic verifier grounding every legal claim to exact uploaded corpus sections & pages."""

    def __init__(self, chunks: list[LegalChunk], document_titles: dict[str, str] | None = None) -> None:
        self.chunks = chunks
        self.document_titles = document_titles or {}
        self.chunks_by_doc: dict[str, list[LegalChunk]] = {}
        for chunk in chunks:
            self.chunks_by_doc.setdefault(chunk.document_id, []).append(chunk)

    def verify_claim(
        self,
        *,
        claim_id: str,
        claim_type: str,
        regulation_name: str,
        document_id: str,
        section_number: str,
        page_number: int,
        exact_quotation: str,
    ) -> CitationAuditRecord:
        quote_clean = normalize_text(exact_quotation)
        if len(quote_clean) < 12:
            return CitationAuditRecord(
                claim_id=claim_id,
                claim_type=claim_type,  # type: ignore[arg-type]
                regulation_name=regulation_name,
                document_id=document_id,
                section_number=section_number,
                page_number=page_number,
                exact_quotation=exact_quotation,
                status="UNVERIFIED",
                failure_reason="Quotation is too short or empty to verify verbatim statutory grounding.",
            )

        doc_chunks = self.chunks_by_doc.get(document_id)
        if not doc_chunks:
            return CitationAuditRecord(
                claim_id=claim_id,
                claim_type=claim_type,  # type: ignore[arg-type]
                regulation_name=regulation_name,
                document_id=document_id,
                section_number=section_number,
                page_number=page_number,
                exact_quotation=exact_quotation,
                status="UNVERIFIED",
                failure_reason=f"Source document '{document_id}' does not exist in uploaded legal corpus.",
            )

        target_sec = normalize_section(section_number)
        sec_matches = [c for c in doc_chunks if normalize_section(c.section_number) == target_sec]
        if not sec_matches:
            return CitationAuditRecord(
                claim_id=claim_id,
                claim_type=claim_type,  # type: ignore[arg-type]
                regulation_name=regulation_name,
                document_id=document_id,
                section_number=section_number,
                page_number=page_number,
                exact_quotation=exact_quotation,
                status="UNVERIFIED",
                failure_reason=(
                    f"Section '{section_number}' was not found in source document '{document_id}'."
                ),
            )

        page_matches = [c for c in sec_matches if c.page_number == page_number]
        if not page_matches:
            actual_pages = sorted({str(c.page_number) for c in sec_matches})
            return CitationAuditRecord(
                claim_id=claim_id,
                claim_type=claim_type,  # type: ignore[arg-type]
                regulation_name=regulation_name,
                document_id=document_id,
                section_number=section_number,
                page_number=page_number,
                exact_quotation=exact_quotation,
                status="UNVERIFIED",
                failure_reason=(
                    f"Page mismatch: '{section_number}' exists on page(s) {', '.join(actual_pages)}, "
                    f"not cited page {page_number}."
                ),
            )

        quote_matched = any(quote_clean in normalize_text(c.content) for c in page_matches)
        if not quote_matched:
            return CitationAuditRecord(
                claim_id=claim_id,
                claim_type=claim_type,  # type: ignore[arg-type]
                regulation_name=regulation_name,
                document_id=document_id,
                section_number=section_number,
                page_number=page_number,
                exact_quotation=exact_quotation,
                status="UNVERIFIED",
                failure_reason=(
                    f"Exact quotation not found verbatim in {section_number} (page {page_number})."
                ),
            )

        return CitationAuditRecord(
            claim_id=claim_id,
            claim_type=claim_type,  # type: ignore[arg-type]
            regulation_name=regulation_name,
            document_id=document_id,
            section_number=section_number,
            page_number=page_number,
            exact_quotation=exact_quotation,
            status="VERIFIED",
            failure_reason="",
        )

    def verify_obligations(
        self, obligations: list[ExtractedObligation]
    ) -> tuple[list[ExtractedObligation], list[ExtractedObligation], list[CitationAuditRecord]]:
        verified: list[ExtractedObligation] = []
        rejected: list[ExtractedObligation] = []
        audits: list[CitationAuditRecord] = []

        for ob in obligations:
            ob_id = ob.id or str(uuid.uuid4())
            audit = self.verify_claim(
                claim_id=ob_id,
                claim_type="obligation",
                regulation_name=ob.regulation_name,
                document_id=ob.document_id,
                section_number=ob.section_number,
                page_number=ob.page_number,
                exact_quotation=ob.exact_quotation,
            )
            audits.append(audit)
            updated = ob.model_copy(
                update={
                    "id": ob_id,
                    "verification_status": audit.status,
                    "verification_reason": audit.failure_reason,
                }
            )
            if audit.status == "VERIFIED":
                verified.append(updated)
            else:
                rejected.append(updated)

        return verified, rejected, audits

    def verify_conflicts(
        self, conflicts: list[ConflictRecord]
    ) -> tuple[list[ConflictRecord], list[CitationAuditRecord]]:
        audited_conflicts: list[ConflictRecord] = []
        audits: list[CitationAuditRecord] = []

        for conflict in conflicts:
            audit_a = self.verify_claim(
                claim_id=f"{conflict.conflict_id}-A",
                claim_type="conflict_a",
                regulation_name=conflict.regulation_a,
                document_id=conflict.document_id_a,
                section_number=conflict.section_a,
                page_number=conflict.page_a,
                exact_quotation=conflict.quotation_a,
            )
            audit_b = self.verify_claim(
                claim_id=f"{conflict.conflict_id}-B",
                claim_type="conflict_b",
                regulation_name=conflict.regulation_b,
                document_id=conflict.document_id_b,
                section_number=conflict.section_b,
                page_number=conflict.page_b,
                exact_quotation=conflict.quotation_b,
            )
            audits.extend([audit_a, audit_b])

            if audit_a.status == "VERIFIED" and audit_b.status == "VERIFIED":
                audited_conflicts.append(
                    conflict.model_copy(
                        update={
                            "evidence_verification_status": "VERIFIED",
                            "verification_notes": "Both sides grounded verbatim in source corpus.",
                        }
                    )
                )
            else:
                reasons = [r for r in (audit_a.failure_reason, audit_b.failure_reason) if r]
                audited_conflicts.append(
                    conflict.model_copy(
                        update={
                            "evidence_verification_status": "UNVERIFIED",
                            "verification_notes": " | ".join(reasons),
                        }
                    )
                )

        return audited_conflicts, audits
