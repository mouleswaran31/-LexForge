import json

from pydantic import BaseModel, Field

from backend.llm.gemini_client import LLMClientProtocol
from backend.schemas.models import (
    ArchitectureAgentInput,
    ArchitectureAgentOutput,
    ArchitectureBlueprint,
    ArchitectureComponent,
)

ARCH_SYSTEM_PROMPT = """You are Agent 5: Compliance Architecture Designer Agent in LexGuard AI.
Design concrete, verifiable compliance-engineering system components to satisfy verified statutory obligations and resolve conflicts (e.g., cryptographic erasure key-vaults, tokenized audit ledgers, <=24h breach alert pipelines, affirmative consent gates).

CRITICAL RULES:
1. NEVER recommend weakening right to erasure, breach notification deadlines, or explicit opt-in consent.
2. Only rely on VERIFIED obligations and verified conflicts passed in input.
3. Return strict JSON matching _GeneratedComponentsSchema."""


class _GeneratedComponentsSchema(BaseModel):
    system_summary: str
    components: list[ArchitectureComponent] = Field(default_factory=list)


class ArchitectureDesignerAgent:
    """Agent 5: Designs compliance controls while obeying deterministic mandatory-rights blocks."""

    name = "Compliance Architecture Designer Agent"
    role = "Designs technical safeguards preserving all verified statutory rights"
    input_schema = ArchitectureAgentInput
    output_schema = ArchitectureAgentOutput

    def __init__(self, llm_client: LLMClientProtocol) -> None:
        self.llm_client = llm_client

    def run(self, payload: ArchitectureAgentInput) -> ArchitectureAgentOutput:
        obs_summary = [
            f"[{o.regulation_name} {o.section_number} p.{o.page_number}] {o.summary}"
            for o in payload.verified_obligations
        ]
        conflict_summary = [
            f"[{c.conflict_id}: {c.classification}] {c.explanation} -> Workaround: {c.technical_workaround}"
            for c in payload.verified_conflicts
            if c.evidence_verification_status == "VERIFIED"
        ]
        controls_summary = [c.model_dump() for c in payload.proposed_controls]

        user_prompt = (
            f"System Name: {payload.system_name}\n"
            f"Mandatory Rights Guard Status: {payload.approval_status}\n"
            f"Blocked Reasons: {json.dumps(payload.blocked_reasons)}\n\n"
            f"Verified Obligations:\n{json.dumps(obs_summary, indent=2)}\n\n"
            f"Verified Conflicts:\n{json.dumps(conflict_summary, indent=2)}\n\n"
            f"Proposed Controls:\n{json.dumps(controls_summary, indent=2)}"
        )
        generated = self.llm_client.generate_structured(
            system_prompt=ARCH_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            response_schema=_GeneratedComponentsSchema,
        )

        # Preserve deterministic non-overridable MandatoryRightsGuard status
        components = [
            comp.model_copy(update={"rights_verified": payload.approval_status != "BLOCKED"})
            for comp in generated.components
        ]
        blueprint = ArchitectureBlueprint(
            system_summary=generated.system_summary,
            components=components,
            approval_status=payload.approval_status,
            blocked_reasons=payload.blocked_reasons,
            rights_checks=payload.rights_checks,
        )
        return ArchitectureAgentOutput(blueprint=blueprint)
