import json

from backend.llm.gemini_client import LLMClientProtocol
from backend.schemas.models import ObligationAgentInput, ObligationAgentOutput

OBLIGATION_SYSTEM_PROMPT = """You are Agent 2: Legal Obligation Extraction Agent in LexGuard AI.
Extract concrete statutory obligations from the provided legal corpus chunks.

CRITICAL RULES:
1. For EVERY obligation, copy `exact_quotation` CHARACTER-FOR-CHARACTER verbatim from the chunk `content`. Never paraphrase inside `exact_quotation`.
2. Preserve the exact `document_id`, `regulation_name` (from document title/code), `section_number`, and `page_number` provided in the chunk metadata.
3. Classify `mandatory_right_category` accurately as one of:
   - right_to_erasure
   - breach_notification
   - mandatory_consent
   - data_minimization
   - access_portability
   - automated_decision_review
   - none
4. Return strict JSON matching ObligationAgentOutput."""


class ObligationExtractionAgent:
    """Agent 2: Extracts grounded statutory obligations from retrieved corpus sections."""

    name = "Legal Obligation Extraction Agent"
    role = "Extracts verbatim statutory obligations with section & page anchors"
    input_schema = ObligationAgentInput
    output_schema = ObligationAgentOutput

    def __init__(self, llm_client: LLMClientProtocol) -> None:
        self.llm_client = llm_client

    def run(self, payload: ObligationAgentInput) -> ObligationAgentOutput:
        if not payload.chunks:
            return ObligationAgentOutput(obligations=[])

        serialized_chunks = [
            {
                "document_id": c.document_id,
                "regulation_name": payload.document_titles.get(c.document_id, c.document_id),
                "section_number": c.section_number,
                "page_number": c.page_number,
                "content": c.content,
            }
            for c in payload.chunks
        ]
        user_prompt = (
            f"Compliance analysis query: {payload.query}\n\n"
            f"Source chunks:\n{json.dumps(serialized_chunks, indent=2)}"
        )
        return self.llm_client.generate_structured(
            system_prompt=OBLIGATION_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            response_schema=ObligationAgentOutput,
        )
