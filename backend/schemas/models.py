from typing import Any, Literal

from pydantic import BaseModel, Field

LEGAL_DISCLAIMER = (
    "COMPLIANCE-ENGINEERING DRAFT ONLY — NOT FORMAL LEGAL COUNSEL. "
    "All outputs must be reviewed by qualified legal counsel prior to regulatory reliance."
)

VerificationStatus = Literal["VERIFIED", "UNVERIFIED"]
ConflictClassification = Literal[
    "direct_conflict",
    "apparent_conflict",
    "implementation_difficulty",
]
MandatoryRightCategory = Literal[
    "none",
    "right_to_erasure",
    "breach_notification",
    "mandatory_consent",
    "data_minimization",
    "access_portability",
    "automated_decision_review",
]
ApprovalStatus = Literal["APPROVED", "CONDITIONAL", "BLOCKED"]
JobStatus = Literal["queued", "running", "completed", "failed"]


class LegalChunk(BaseModel):
    id: str
    document_id: str
    chunk_index: int
    section_number: str
    section_title: str = ""
    page_number: int = Field(ge=1)
    char_start: int = 0
    char_end: int = 0
    content: str
    embedding: list[float] | None = None
    retrieval_score: float = 0.0


class LegalDocument(BaseModel):
    id: str
    title: str
    regulation_code: str
    jurisdiction: str = "General"
    version: int = 1
    is_simulated: bool = False
    is_fictional_demo: bool = False
    source_filename: str
    page_count: int = Field(ge=1)
    raw_text: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: str
    chunks: list[LegalChunk] = Field(default_factory=list)


class DocumentSummary(BaseModel):
    id: str
    title: str
    regulation_code: str
    jurisdiction: str
    version: int
    is_simulated: bool
    is_fictional_demo: bool
    source_filename: str
    page_count: int
    chunk_count: int
    created_at: str


class ProposedControlInput(BaseModel):
    component_name: str = Field(min_length=2, max_length=160)
    control_description: str = Field(min_length=5, max_length=1500)
    retention_days: int | None = Field(default=None, ge=0, le=36500)
    supports_erasure: bool = True
    breach_notification_hours: int | None = Field(default=None, ge=1, le=8760)
    explicit_consent_required: bool = True
    allow_prechecked_consent: bool = False
    immutable_append_only_pii: bool = False


class AnalysisRunRequest(BaseModel):
    system_name: str = Field(default="Enterprise Cloud Platform", min_length=2, max_length=160)
    query: str = Field(
        default="Identify regulatory obligations, cross-statute conflicts, and mandatory rights requirements.",
        min_length=5,
        max_length=1000,
    )
    document_ids: list[str] = Field(default_factory=list)
    proposed_controls: list[ProposedControlInput] = Field(default_factory=list)
    async_mode: bool = False
    parent_report_id: str | None = None
    is_simulated_amendment: bool = False


class ExtractedObligation(BaseModel):
    id: str = ""
    document_id: str
    regulation_name: str
    section_number: str
    page_number: int = Field(ge=1)
    exact_quotation: str
    obligation_type: str = "mandatory"
    summary: str
    mandatory_right_category: MandatoryRightCategory = "none"
    verification_status: VerificationStatus = "UNVERIFIED"
    verification_reason: str = ""


class ConflictRecord(BaseModel):
    conflict_id: str
    regulation_a: str
    section_a: str
    quotation_a: str
    document_id_a: str = ""
    page_a: int = Field(default=1, ge=1)
    regulation_b: str
    section_b: str
    quotation_b: str
    document_id_b: str = ""
    page_b: int = Field(default=1, ge=1)
    obligation_a: str
    obligation_b: str
    classification: ConflictClassification
    explanation: str
    applicability_conditions: str = ""
    technical_workaround: str = ""
    evidence_verification_status: VerificationStatus = "UNVERIFIED"
    verification_notes: str = ""


class CitationAuditRecord(BaseModel):
    claim_id: str
    claim_type: Literal["obligation", "conflict_a", "conflict_b", "amendment"]
    regulation_name: str
    document_id: str
    section_number: str
    page_number: int = Field(ge=1)
    exact_quotation: str
    status: VerificationStatus
    failure_reason: str = ""


class RightsCheckResult(BaseModel):
    rule_id: str
    category: MandatoryRightCategory
    component_name: str
    passed: bool
    statutory_reference: str
    explanation: str


class ArchitectureComponent(BaseModel):
    component_name: str
    purpose: str
    safeguards: list[str] = Field(default_factory=list)
    mapped_obligations: list[str] = Field(default_factory=list)
    conflict_mitigations: list[str] = Field(default_factory=list)
    rights_verified: bool = True


class ArchitectureBlueprint(BaseModel):
    id: str = ""
    job_id: str = ""
    version: int = 1
    system_summary: str
    components: list[ArchitectureComponent] = Field(default_factory=list)
    approval_status: ApprovalStatus
    blocked_reasons: list[str] = Field(default_factory=list)
    rights_checks: list[RightsCheckResult] = Field(default_factory=list)
    created_at: str = ""


# --- Agent Input / Output Contracts ---


class RetrievalAgentInput(BaseModel):
    query: str
    document_ids: list[str] = Field(default_factory=list)
    top_k: int = Field(default=12, ge=1, le=50)


class RetrievalAgentOutput(BaseModel):
    query: str
    retrieved_chunks: list[LegalChunk]
    retrieval_method: str


class ObligationAgentInput(BaseModel):
    query: str
    chunks: list[LegalChunk]
    document_titles: dict[str, str] = Field(default_factory=dict)


class ObligationAgentOutput(BaseModel):
    obligations: list[ExtractedObligation]


class ConflictAgentInput(BaseModel):
    obligations: list[ExtractedObligation]
    system_name: str


class ConflictAgentOutput(BaseModel):
    conflicts: list[ConflictRecord]


class CitationRightsAgentInput(BaseModel):
    obligations: list[ExtractedObligation]
    conflicts: list[ConflictRecord]
    proposed_controls: list[ProposedControlInput] = Field(default_factory=list)


class CitationRightsAgentOutput(BaseModel):
    verified_obligations: list[ExtractedObligation]
    rejected_obligations: list[ExtractedObligation]
    audited_conflicts: list[ConflictRecord]
    citation_audits: list[CitationAuditRecord]
    rights_checks: list[RightsCheckResult]
    approval_status: ApprovalStatus
    blocked_reasons: list[str]


class ArchitectureAgentInput(BaseModel):
    system_name: str
    verified_obligations: list[ExtractedObligation]
    verified_conflicts: list[ConflictRecord]
    proposed_controls: list[ProposedControlInput] = Field(default_factory=list)
    approval_status: ApprovalStatus
    blocked_reasons: list[str] = Field(default_factory=list)
    rights_checks: list[RightsCheckResult] = Field(default_factory=list)


class ArchitectureAgentOutput(BaseModel):
    blueprint: ArchitectureBlueprint


class AmendmentInjectRequest(BaseModel):
    base_document_id: str = Field(min_length=1)
    section_number: str = Field(min_length=1, max_length=64)
    previous_wording: str = Field(min_length=5, max_length=8000)
    new_wording: str = Field(min_length=5, max_length=8000)
    amendment_title: str = Field(default="Simulated Statutory Amendment", min_length=2, max_length=200)
    rerun_assessment: bool = True
    system_name: str = "Enterprise Cloud Platform"
    proposed_controls: list[ProposedControlInput] = Field(default_factory=list)


class AmendmentAgentInput(BaseModel):
    base_document: LegalDocument
    section_number: str
    previous_wording: str
    new_wording: str
    existing_obligations: list[ExtractedObligation] = Field(default_factory=list)
    existing_conflicts: list[ConflictRecord] = Field(default_factory=list)
    existing_components: list[ArchitectureComponent] = Field(default_factory=list)


class AmendmentImpactRecord(BaseModel):
    id: str = ""
    base_document_id: str
    regulation_code: str
    section_number: str
    previous_wording: str
    new_wording: str
    is_simulated: bool = True
    diff_summary: str
    modified_sections: list[str] = Field(default_factory=list)
    new_obligations: list[str] = Field(default_factory=list)
    removed_or_modified_obligations: list[str] = Field(default_factory=list)
    affected_conflicts: list[str] = Field(default_factory=list)
    affected_architecture_components: list[str] = Field(default_factory=list)
    reassessment_job_id: str | None = None
    reassessment_report_id: str | None = None
    report_version: int = 2
    created_at: str = ""


class AmendmentAgentOutput(BaseModel):
    diff_summary: str
    modified_sections: list[str]
    new_obligations: list[str]
    removed_or_modified_obligations: list[str]
    affected_conflicts: list[str]
    affected_architecture_components: list[str]


class AgentExecutionLog(BaseModel):
    agent_name: str
    step_order: int
    status: str
    duration_ms: int = 0
    input_summary: str = ""
    output_summary: str = ""
    error_detail: str | None = None
    timestamp: str = ""


class AnalysisJob(BaseModel):
    id: str
    status: JobStatus
    current_stage: str
    progress_pct: int = Field(ge=0, le=100)
    system_name: str
    scope: dict[str, Any] = Field(default_factory=dict)
    agent_logs: list[AgentExecutionLog] = Field(default_factory=list)
    report_id: str | None = None
    error_message: str | None = None
    created_at: str
    updated_at: str
    completed_at: str | None = None


class ComplianceReport(BaseModel):
    id: str
    job_id: str
    version: int = 1
    parent_report_id: str | None = None
    is_simulated_amendment: bool = False
    system_name: str
    verified_obligations: list[ExtractedObligation] = Field(default_factory=list)
    unverified_obligations: list[ExtractedObligation] = Field(default_factory=list)
    conflicts: list[ConflictRecord] = Field(default_factory=list)
    citation_audits: list[CitationAuditRecord] = Field(default_factory=list)
    architecture: ArchitectureBlueprint
    agent_logs: list[AgentExecutionLog] = Field(default_factory=list)
    verified_claims_count: int = 0
    unverified_claims_count: int = 0
    executive_summary: str = ""
    disclaimer: str = LEGAL_DISCLAIMER
    created_at: str = ""


class AgentHealthSummary(BaseModel):
    agent_name: str
    module_path: str
    role: str
    status: str
    last_duration_ms: int = 0
    last_run_at: str | None = None
    last_output_summary: str = ""
