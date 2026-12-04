from backend.schemas.models import (
    CitationRightsAgentInput,
    CitationRightsAgentOutput,
    LegalChunk,
)
from backend.verification.citation_verifier import CitationVerifier
from backend.verification.rights_guard import MandatoryRightsGuard


class CitationAndRightsAgent:
    """Agent 4: Deterministic exact-quote citation auditing and mandatory rights gate."""

    name = "Citation and Mandatory Rights Verification Agent"
    role = "Verifies verbatim quotations/sections/pages and enforces non-derogable rights"
    input_schema = CitationRightsAgentInput
    output_schema = CitationRightsAgentOutput

    def __init__(self, chunks: list[LegalChunk], document_titles: dict[str, str] | None = None) -> None:
        self.verifier = CitationVerifier(chunks=chunks, document_titles=document_titles)
        self.rights_guard = MandatoryRightsGuard()

    def run(self, payload: CitationRightsAgentInput) -> CitationRightsAgentOutput:
        verified_obs, rejected_obs, ob_audits = self.verifier.verify_obligations(payload.obligations)
        audited_conflicts, conflict_audits = self.verifier.verify_conflicts(payload.conflicts)

        approval_status, blocked_reasons, rights_checks = self.rights_guard.evaluate(
            verified_obligations=verified_obs,
            proposed_controls=payload.proposed_controls,
        )

        return CitationRightsAgentOutput(
            verified_obligations=verified_obs,
            rejected_obligations=rejected_obs,
            audited_conflicts=audited_conflicts,
            citation_audits=[*ob_audits, *conflict_audits],
            rights_checks=rights_checks,
            approval_status=approval_status,
            blocked_reasons=blocked_reasons,
        )
