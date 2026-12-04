import json

from backend.llm.gemini_client import LLMClientProtocol
from backend.schemas.models import AmendmentAgentInput, AmendmentAgentOutput

AMENDMENT_SYSTEM_PROMPT = """You are Agent 6: Regulatory Amendment Monitoring Agent in LexGuard AI.
Compare previous statutory wording against simulated amended wording for a specific section and trace downstream compliance impacts.

CRITICAL RULES:
1. Explicitly identify modified sections, new obligations introduced, removed or relaxed obligations, affected existing conflicts, and affected architecture components.
2. Clearly treat this as a simulated regulatory amendment (original corpus remains preserved).
3. Return strict JSON matching AmendmentAgentOutput."""


class AmendmentMonitoringAgent:
    """Agent 6: Analyzes simulated statutory amendments and traces obligation/conflict/architecture impacts."""

    name = "Regulatory Amendment Monitoring Agent"
    role = "Diffs statutory amendments and identifies impacted obligations, conflicts, and controls"
    input_schema = AmendmentAgentInput
    output_schema = AmendmentAgentOutput

    def __init__(self, llm_client: LLMClientProtocol) -> None:
        self.llm_client = llm_client

    def run(self, payload: AmendmentAgentInput) -> AmendmentAgentOutput:
        context = {
            "regulation_code": payload.base_document.regulation_code,
            "document_title": payload.base_document.title,
            "section_number": payload.section_number,
            "previous_wording": payload.previous_wording,
            "new_wording": payload.new_wording,
            "existing_obligations": [
                f"{o.regulation_name} {o.section_number}: {o.summary}"
                for o in payload.existing_obligations
            ],
            "existing_conflicts": [
                f"{c.conflict_id} ({c.regulation_a} {c.section_a} vs {c.regulation_b} {c.section_b})"
                for c in payload.existing_conflicts
            ],
            "existing_components": [comp.component_name for comp in payload.existing_components],
        }
        user_prompt = f"Analyze simulated statutory amendment impact:\n{json.dumps(context, indent=2)}"
        return self.llm_client.generate_structured(
            system_prompt=AMENDMENT_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            response_schema=AmendmentAgentOutput,
        )
