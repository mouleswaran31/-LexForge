import sys
from pathlib import Path

from pydantic import BaseModel
import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.config import Settings
from backend.db.repository import InMemoryLexGuardRepository
from backend.orchestrator import LexGuardOrchestrator
from backend.schemas.models import (
    AmendmentAgentOutput,
    ArchitectureComponent,
    ConflictAgentOutput,
    ConflictRecord,
    ExtractedObligation,
    ObligationAgentOutput,
)


class MockLexGeminiClient:
    """Deterministic mock google-genai client returning grounded & fabricated test claims."""

    def __init__(self, repository: InMemoryLexGuardRepository, *, include_fabricated: bool = True) -> None:
        self.repository = repository
        self.include_fabricated = include_fabricated
        self.is_configured = True

    def embed_text(self, text: str) -> list[float]:
        # Deterministic pseudo-embedding vector (768 dims) keyed on legal terms
        vec = [0.01] * 768
        lower = text.lower()
        if "eras" in lower:
            vec[0] = 0.95
        if "immutable" in lower or "retention" in lower:
            vec[1] = 0.95
        if "breach" in lower or "24 hours" in lower:
            vec[2] = 0.95
        if "consent" in lower or "opt-in" in lower:
            vec[3] = 0.95
        return vec

    def generate_structured(self, *, system_prompt: str, user_prompt: str, response_schema: type[BaseModel]):
        schema_name = response_schema.__name__
        docs = {d.regulation_code: d for d in self.repository.documents.values()}

        if schema_name == "ObligationAgentOutput":
            obs: list[ExtractedObligation] = []
            adsea = docs.get("ADSEA-2026") or next((d for c, d in docs.items() if "ADSEA-2026" in c), None)
            vfarm = docs.get("VFARM-2025") or next((d for c, d in docs.items() if "VFARM-2025" in c), None)

            if adsea:
                obs.append(
                    ExtractedObligation(
                        document_id=adsea.id,
                        regulation_name="ADSEA-2026",
                        section_number="Section 12(a)",
                        page_number=1,
                        exact_quotation=(
                            "Every data controller shall permanently erase all personal identifiers and linked "
                            "behavioral telemetry within 72 hours of receiving a verified erasure request"
                        ),
                        obligation_type="mandatory",
                        summary="Erase all personal identifiers within 72 hours upon verified request.",
                        mandatory_right_category="right_to_erasure",
                    )
                )
                obs.append(
                    ExtractedObligation(
                        document_id=adsea.id,
                        regulation_name="ADSEA-2026",
                        section_number="Section 14(b)",
                        page_number=1,
                        exact_quotation=(
                            "the controller shall notify the Supervisory Authority and affected individuals within 24 hours of awareness."
                        ),
                        obligation_type="mandatory",
                        summary="Mandatory 24-hour breach notification to regulator and subjects.",
                        mandatory_right_category="breach_notification",
                    )
                )
                obs.append(
                    ExtractedObligation(
                        document_id=adsea.id,
                        regulation_name="ADSEA-2026",
                        section_number="Section 19(c)",
                        page_number=2,
                        exact_quotation=(
                            "Pre-checked consent boxes and silent opt-out defaults are strictly prohibited"
                        ),
                        obligation_type="prohibition",
                        summary="Affirmative unbundled opt-in consent required.",
                        mandatory_right_category="mandatory_consent",
                    )
                )
                if self.include_fabricated:
                    obs.append(
                        ExtractedObligation(
                            document_id=adsea.id,
                            regulation_name="ADSEA-2026",
                            section_number="Section 99(z)",
                            page_number=1,
                            exact_quotation="Invented clause claiming 30-day breach exemption for cloud providers.",
                            obligation_type="exception",
                            summary="Fabricated exception claim to verify rejection.",
                            mandatory_right_category="none",
                        )
                    )
            if vfarm:
                obs.append(
                    ExtractedObligation(
                        document_id=vfarm.id,
                        regulation_name="VFARM-2025",
                        section_number="Section 4(1)",
                        page_number=1,
                        exact_quotation=(
                            "Licensed payment processors must preserve immutable, append-only transaction audit ledgers "
                            "including originating user identity hashes, IP addresses, and settlement metadata for exactly 7 years"
                        ),
                        obligation_type="mandatory",
                        summary="Preserve immutable payment audit logs with identity hashes & IPs for 7 years.",
                        mandatory_right_category="none",
                    )
                )
            return ObligationAgentOutput(obligations=obs)

        if schema_name == "ConflictAgentOutput":
            adsea = docs.get("ADSEA-2026") or next((d for c, d in docs.items() if "ADSEA-2026" in c), None)
            vfarm = docs.get("VFARM-2025") or next((d for c, d in docs.items() if "VFARM-2025" in c), None)
            if not (adsea and vfarm):
                return ConflictAgentOutput(conflicts=[])
            return ConflictAgentOutput(
                conflicts=[
                    ConflictRecord(
                        conflict_id="CONF-001",
                        regulation_a="ADSEA-2026",
                        section_a="Section 12(a)",
                        quotation_a=(
                            "Every data controller shall permanently erase all personal identifiers and linked "
                            "behavioral telemetry within 72 hours of receiving a verified erasure request"
                        ),
                        document_id_a=adsea.id,
                        page_a=1,
                        regulation_b="VFARM-2025",
                        section_b="Section 4(1)",
                        quotation_b=(
                            "Licensed payment processors must preserve immutable, append-only transaction audit ledgers "
                            "including originating user identity hashes, IP addresses, and settlement metadata for exactly 7 years"
                        ),
                        document_id_b=vfarm.id,
                        page_b=1,
                        obligation_a="Permanent erasure of personal identifiers within 72 hours.",
                        obligation_b="Immutable 7-year retention of identity hashes & IP metadata.",
                        classification="direct_conflict",
                        explanation=(
                            "Append-only storage containing direct IP/identity hashes conflicts with permanent 72h erasure unless PII is decoupled."
                        ),
                        applicability_conditions="Applies when licensed payment processing records fall under both statutes.",
                        technical_workaround=(
                            "Store PII in a separate key-encrypted vault and keep only salted cryptographic commitments in the 7-year ledger."
                        ),
                    ),
                    ConflictRecord(
                        conflict_id="CONF-002",
                        regulation_a="ADSEA-2026",
                        section_a="Section 14(b)",
                        quotation_a=(
                            "the controller shall notify the Supervisory Authority and affected individuals within 24 hours of awareness."
                        ),
                        document_id_a=adsea.id,
                        page_a=1,
                        regulation_b="VFARM-2025",
                        section_b="Section 7(2)",
                        quotation_b=(
                            "During an active anti-fraud inquiry, automated deletion workflows targeting flagged customer ledgers must be suspended"
                        ),
                        document_id_b=vfarm.id,
                        page_b=1,
                        obligation_a="24-hour breach notification.",
                        obligation_b="Suspension of automated deletion during fraud holds.",
                        classification="implementation_difficulty",
                        explanation="Incident triage pipelines must separate breach alerting from deletion freezes.",
                        applicability_conditions="Triggered during concurrent security breach and financial fraud inquiries.",
                        technical_workaround="Isolate SIEM incident alert pipelines from ledger lifecycle lock states.",
                    ),
                ]
            )

        if schema_name == "_GeneratedComponentsSchema":
            return response_schema.model_validate(
                {
                    "system_summary": "Dual-vault compliance engineering topology preserving erasure and 24h breach SLAs.",
                    "components": [
                        {
                            "component_name": "Key-Shredding PII Isolation Vault",
                            "purpose": "Satisfies 72h erasure via per-subject key destruction while keeping tokenized 7-year audit logs.",
                            "safeguards": ["Per-subject KMS keys", "Zero plaintext IP in immutable ledger"],
                            "mapped_obligations": ["ADSEA-2026 Section 12(a)", "VFARM-2025 Section 4(1)"],
                            "conflict_mitigations": ["CONF-001"],
                            "rights_verified": True,
                        },
                        {
                            "component_name": "24h Automated Breach Dispatcher",
                            "purpose": "Ensures supervisory authority & subject alerts fire within 24h.",
                            "safeguards": ["Automated SOC triage webhook", "SLA countdown escalation"],
                            "mapped_obligations": ["ADSEA-2026 Section 14(b)"],
                            "conflict_mitigations": ["CONF-002"],
                            "rights_verified": True,
                        },
                    ],
                }
            )

        if schema_name == "AmendmentAgentOutput":
            return AmendmentAgentOutput(
                diff_summary="Shortens erasure deadline from 72 hours to 24 hours and adds mandatory erasure receipts.",
                modified_sections=["Section 12(a)"],
                new_obligations=["Issue cryptographic erasure proof receipts to data subjects within 24 hours."],
                removed_or_modified_obligations=["Modified 72-hour erasure SLA down to 24 hours."],
                affected_conflicts=["CONF-001"],
                affected_architecture_components=["Key-Shredding PII Isolation Vault"],
            )

        raise ValueError(f"Unexpected schema in mock client: {schema_name}")


@pytest.fixture
def test_settings() -> Settings:
    return Settings(
        environment="development",
        google_api_key="mock-key",
        gemini_model="gemini-3.5-flash-lite",
    )


@pytest.fixture
def memory_repo() -> InMemoryLexGuardRepository:
    return InMemoryLexGuardRepository()


@pytest.fixture
def orchestrator_with_demo(test_settings: Settings, memory_repo: InMemoryLexGuardRepository):
    llm = MockLexGeminiClient(memory_repo, include_fabricated=True)
    orch = LexGuardOrchestrator(settings=test_settings, repository=memory_repo, llm_client=llm)
    orch.load_fictional_demo_corpus()
    return orch
