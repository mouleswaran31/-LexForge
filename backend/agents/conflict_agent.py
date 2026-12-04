import json

from backend.llm.gemini_client import LLMClientProtocol
from backend.schemas.models import ConflictAgentInput, ConflictAgentOutput

CONFLICT_SYSTEM_PROMPT = """You are Agent 3: Legal Conflict Detection Agent in LexGuard AI.
Compare the extracted statutory obligations across documents/sections to identify regulatory conflicts for the target system.

CRITICAL RULES:
1. Distinguish cleanly between:
   - `direct_conflict`: Compliance with Regulation A makes compliance with Regulation B impossible (e.g., permanent 72h erasure vs immutable 7-year retention of PII).
   - `apparent_conflict`: Obligations appear contradictory superficially, but can both be satisfied under narrow applicability conditions or technical decoupling (e.g., cryptographic key shredding + tokenized audit hashes).
   - `implementation_difficulty`: Operational/engineering tension or deadline friction without logical impossibility.
2. Copy `quotation_a`, `quotation_b`, `document_id_a`, `document_id_b`, `section_a`, `section_b`, `page_a`, `page_b` verbatim from the input obligations.
3. Provide explicit `applicability_conditions` and concrete `technical_workaround` for every conflict.
4. Assign deterministic IDs (`CONF-001`, `CONF-002`, ...). Return strict JSON matching ConflictAgentOutput."""


class ConflictDetectionAgent:
    """Agent 3: Compares statutory obligations and classifies legal vs technical conflicts."""

    name = "Legal Conflict Detection Agent"
    role = "Compares obligations into formal direct/apparent/implementation conflict matrix"
    input_schema = ConflictAgentInput
    output_schema = ConflictAgentOutput

    def __init__(self, llm_client: LLMClientProtocol) -> None:
        self.llm_client = llm_client

    def run(self, payload: ConflictAgentInput) -> ConflictAgentOutput:
        if len(payload.obligations) < 2:
            return ConflictAgentOutput(conflicts=[])

        serialized = [
            {
                "document_id": o.document_id,
                "regulation_name": o.regulation_name,
                "section_number": o.section_number,
                "page_number": o.page_number,
                "exact_quotation": o.exact_quotation,
                "summary": o.summary,
                "mandatory_right_category": o.mandatory_right_category,
            }
            for o in payload.obligations
        ]
        user_prompt = (
            f"Target system: {payload.system_name}\n\n"
            f"Extracted obligations to cross-compare:\n{json.dumps(serialized, indent=2)}"
        )
        return self.llm_client.generate_structured(
            system_prompt=CONFLICT_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            response_schema=ConflictAgentOutput,
        )
