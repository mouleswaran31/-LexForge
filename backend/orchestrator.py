import time
from typing import Any
import uuid

from backend.agents.amendment_agent import AmendmentMonitoringAgent
from backend.agents.architecture_agent import ArchitectureDesignerAgent
from backend.agents.citation_rights_agent import CitationAndRightsAgent
from backend.agents.conflict_agent import ConflictDetectionAgent
from backend.agents.obligation_agent import ObligationExtractionAgent
from backend.agents.retrieval_agent import RetrievalAgent
from backend.config import Settings
from backend.data.demo_corpus import FICTIONAL_CORPUS_SPECS, build_pdf_bytes_from_pages
from backend.db.repository import LexGuardRepository, utc_now_iso
from backend.llm.gemini_client import GeminiNotConfiguredError, LLMClientProtocol
from backend.processing.pdf_extractor import extract_document_chunks
from backend.schemas.models import (
    LEGAL_DISCLAIMER,
    AgentExecutionLog,
    AgentHealthSummary,
    AmendmentAgentInput,
    AmendmentImpactRecord,
    AmendmentInjectRequest,
    AnalysisJob,
    AnalysisRunRequest,
    ArchitectureAgentInput,
    CitationRightsAgentInput,
    ComplianceReport,
    ConflictAgentInput,
    LegalDocument,
    ObligationAgentInput,
    RetrievalAgentInput,
)
from backend.verification.citation_verifier import normalize_section


class LexGuardOrchestrator:
    """Custom Python orchestrator coordinating all 6 independent LexGuard agents (no ADK)."""

    def __init__(
        self,
        *,
        settings: Settings,
        repository: LexGuardRepository,
        llm_client: LLMClientProtocol,
    ) -> None:
        self.settings = settings
        self.repository = repository
        self.llm_client = llm_client

    def ingest_document(
        self,
        *,
        title: str,
        regulation_code: str,
        jurisdiction: str,
        filename: str,
        file_bytes: bytes,
        is_simulated: bool = False,
        is_fictional_demo: bool = False,
        version: int = 1,
        metadata: dict[str, Any] | None = None,
    ) -> LegalDocument:
        doc_id = str(uuid.uuid4())
        full_text, page_count, chunks = extract_document_chunks(
            document_id=doc_id,
            file_bytes=file_bytes,
            filename=filename,
        )
        if not chunks:
            raise ValueError(f"Document '{filename}' produced zero extractable text chunks.")

        if self.llm_client.is_configured:
            embedded_chunks = []
            for chunk in chunks:
                try:
                    vec = self.llm_client.embed_text(chunk.content)
                    embedded_chunks.append(chunk.model_copy(update={"embedding": vec or None}))
                except Exception:
                    embedded_chunks.append(chunk)
            chunks = embedded_chunks

        doc = LegalDocument(
            id=doc_id,
            title=title,
            regulation_code=regulation_code,
            jurisdiction=jurisdiction,
            version=version,
            is_simulated=is_simulated,
            is_fictional_demo=is_fictional_demo,
            source_filename=filename,
            page_count=page_count,
            raw_text=full_text,
            metadata=metadata or {},
            created_at=utc_now_iso(),
            chunks=chunks,
        )
        return self.repository.save_document(doc)

    def load_fictional_demo_corpus(self) -> list[LegalDocument]:
        existing = {d.regulation_code: d for d in self.repository.list_documents() if d.is_fictional_demo}
        loaded: list[LegalDocument] = []
        for spec in FICTIONAL_CORPUS_SPECS:
            code = str(spec["regulation_code"])
            if code in existing:
                doc = self.repository.get_document(existing[code].id)
                if doc:
                    loaded.append(doc)
                continue
            pdf_bytes = build_pdf_bytes_from_pages(list(spec["pages"]))
            doc = self.ingest_document(
                title=str(spec["title"]),
                regulation_code=code,
                jurisdiction=str(spec["jurisdiction"]),
                filename=str(spec["source_filename"]),
                file_bytes=pdf_bytes,
                is_simulated=False,
                is_fictional_demo=True,
                metadata={"corpus_type": "fictional_demonstration", "generated_via": "PyMuPDF"},
            )
            loaded.append(doc)
        return loaded

    def create_job(self, request: AnalysisRunRequest) -> AnalysisJob:
        now = utc_now_iso()
        job = AnalysisJob(
            id=str(uuid.uuid4()),
            status="queued",
            current_stage="queued",
            progress_pct=0,
            system_name=request.system_name,
            scope=request.model_dump(),
            agent_logs=[],
            created_at=now,
            updated_at=now,
        )
        return self.repository.create_job(job)

    def execute_job(self, job_id: str, request: AnalysisRunRequest) -> tuple[AnalysisJob, ComplianceReport]:
        if not self.llm_client.is_configured:
            raise GeminiNotConfiguredError(
                "GOOGLE_API_KEY is not configured. Set GOOGLE_API_KEY in server environment variables."
            )

        job = self.repository.get_job(job_id) or self.create_job(request)
        logs: list[AgentExecutionLog] = []

        def _checkpoint(stage: str, pct: int, status: str = "running") -> None:
            nonlocal job
            job = job.model_copy(
                update={
                    "status": status,  # type: ignore[arg-type]
                    "current_stage": stage,
                    "progress_pct": pct,
                    "agent_logs": list(logs),
                    "updated_at": utc_now_iso(),
                }
            )
            self.repository.update_job(job)

        try:
            all_docs = self.repository.list_documents()
            target_doc_ids = request.document_ids or [
                d.id for d in all_docs if not d.is_simulated
            ]
            if not target_doc_ids:
                target_doc_ids = [d.id for d in all_docs]
            if not target_doc_ids:
                raise ValueError("No documents exist in the legal corpus. Upload a PDF or load the fictional demo corpus first.")

            doc_titles: dict[str, str] = {}
            for did in target_doc_ids:
                doc_obj = self.repository.get_document(did)
                if doc_obj:
                    doc_titles[did] = f"{doc_obj.regulation_code} ({doc_obj.title})"

            corpus_chunks = self.repository.list_chunks(document_ids=target_doc_ids)

            # --- Agent 1: Retrieval Agent ---
            _checkpoint("retrieval_agent", 15)
            t0 = time.perf_counter()
            retrieval_agent = RetrievalAgent(self.repository, self.llm_client)
            retrieval_out = retrieval_agent.run(
                RetrievalAgentInput(query=request.query, document_ids=target_doc_ids, top_k=16)
            )
            logs.append(
                AgentExecutionLog(
                    agent_name=retrieval_agent.name,
                    step_order=1,
                    status="completed",
                    duration_ms=max(1, int((time.perf_counter() - t0) * 1000)),
                    input_summary=f"query='{request.query[:80]}', docs={len(target_doc_ids)}",
                    output_summary=f"Retrieved {len(retrieval_out.retrieved_chunks)} chunks via {retrieval_out.retrieval_method}",
                    timestamp=utc_now_iso(),
                )
            )

            # --- Agent 2: Legal Obligation Extraction Agent ---
            _checkpoint("obligation_extraction_agent", 35)
            t0 = time.perf_counter()
            obligation_agent = ObligationExtractionAgent(self.llm_client)
            obligation_out = obligation_agent.run(
                ObligationAgentInput(
                    query=request.query,
                    chunks=retrieval_out.retrieved_chunks,
                    document_titles=doc_titles,
                )
            )
            logs.append(
                AgentExecutionLog(
                    agent_name=obligation_agent.name,
                    step_order=2,
                    status="completed",
                    duration_ms=max(1, int((time.perf_counter() - t0) * 1000)),
                    input_summary=f"chunks={len(retrieval_out.retrieved_chunks)}",
                    output_summary=f"Extracted {len(obligation_out.obligations)} candidate obligation(s)",
                    timestamp=utc_now_iso(),
                )
            )

            # --- Agent 3: Legal Conflict Detection Agent ---
            _checkpoint("conflict_detection_agent", 55)
            t0 = time.perf_counter()
            conflict_agent = ConflictDetectionAgent(self.llm_client)
            conflict_out = conflict_agent.run(
                ConflictAgentInput(
                    obligations=obligation_out.obligations,
                    system_name=request.system_name,
                )
            )
            logs.append(
                AgentExecutionLog(
                    agent_name=conflict_agent.name,
                    step_order=3,
                    status="completed",
                    duration_ms=max(1, int((time.perf_counter() - t0) * 1000)),
                    input_summary=f"obligations={len(obligation_out.obligations)}",
                    output_summary=f"Detected {len(conflict_out.conflicts)} potential regulatory conflict(s)",
                    timestamp=utc_now_iso(),
                )
            )

            # --- Agent 4: Citation & Mandatory Rights Verification Agent (Deterministic Guard) ---
            _checkpoint("citation_and_rights_verification", 75)
            t0 = time.perf_counter()
            citation_rights_agent = CitationAndRightsAgent(
                chunks=corpus_chunks,
                document_titles=doc_titles,
            )
            cr_out = citation_rights_agent.run(
                CitationRightsAgentInput(
                    obligations=obligation_out.obligations,
                    conflicts=conflict_out.conflicts,
                    proposed_controls=request.proposed_controls,
                )
            )
            logs.append(
                AgentExecutionLog(
                    agent_name=citation_rights_agent.name,
                    step_order=4,
                    status="completed",
                    duration_ms=max(1, int((time.perf_counter() - t0) * 1000)),
                    input_summary=f"claims={len(obligation_out.obligations)}, controls={len(request.proposed_controls)}",
                    output_summary=(
                        f"VERIFIED={len(cr_out.verified_obligations)}, UNVERIFIED={len(cr_out.rejected_obligations)}, "
                        f"rights_gate={cr_out.approval_status}"
                    ),
                    timestamp=utc_now_iso(),
                )
            )

            # --- Agent 5: Compliance Architecture Designer Agent ---
            _checkpoint("architecture_designer_agent", 90)
            t0 = time.perf_counter()
            arch_agent = ArchitectureDesignerAgent(self.llm_client)
            arch_out = arch_agent.run(
                ArchitectureAgentInput(
                    system_name=request.system_name,
                    verified_obligations=cr_out.verified_obligations,
                    verified_conflicts=cr_out.audited_conflicts,
                    proposed_controls=request.proposed_controls,
                    approval_status=cr_out.approval_status,
                    blocked_reasons=cr_out.blocked_reasons,
                    rights_checks=cr_out.rights_checks,
                )
            )
            blueprint = arch_out.blueprint.model_copy(
                update={"id": str(uuid.uuid4()), "job_id": job.id, "created_at": utc_now_iso()}
            )
            logs.append(
                AgentExecutionLog(
                    agent_name=arch_agent.name,
                    step_order=5,
                    status="completed",
                    duration_ms=max(1, int((time.perf_counter() - t0) * 1000)),
                    input_summary=f"verified_obligations={len(cr_out.verified_obligations)}",
                    output_summary=f"Designed {len(blueprint.components)} components (approval={blueprint.approval_status})",
                    timestamp=utc_now_iso(),
                )
            )

            all_obligations = [*cr_out.verified_obligations, *cr_out.rejected_obligations]
            self.repository.save_obligations(job.id, all_obligations)
            self.repository.save_conflicts(job.id, cr_out.audited_conflicts)
            saved_blueprint = self.repository.save_blueprint(blueprint)

            existing_reports = self.repository.list_reports()
            next_version = (max((r.version for r in existing_reports), default=0) + 1)

            verified_count = sum(1 for a in cr_out.citation_audits if a.status == "VERIFIED")
            unverified_count = sum(1 for a in cr_out.citation_audits if a.status == "UNVERIFIED")

            report = ComplianceReport(
                id=str(uuid.uuid4()),
                job_id=job.id,
                version=next_version,
                parent_report_id=request.parent_report_id,
                is_simulated_amendment=request.is_simulated_amendment,
                system_name=request.system_name,
                verified_obligations=cr_out.verified_obligations,
                unverified_obligations=cr_out.rejected_obligations,
                conflicts=cr_out.audited_conflicts,
                citation_audits=cr_out.citation_audits,
                architecture=saved_blueprint,
                agent_logs=list(logs),
                verified_claims_count=verified_count,
                unverified_claims_count=unverified_count,
                executive_summary=(
                    f"Completed 5-stage analysis + deterministic verification across {len(target_doc_ids)} document(s). "
                    f"Verified obligations: {len(cr_out.verified_obligations)}; Rejected unverified: {len(cr_out.rejected_obligations)}; "
                    f"Conflicts: {len(cr_out.audited_conflicts)}; Architecture approval: {saved_blueprint.approval_status}."
                ),
                disclaimer=LEGAL_DISCLAIMER,
                created_at=utc_now_iso(),
            )
            self.repository.save_report(report)
            self.repository.save_agent_logs(job.id, logs)

            completed_job = job.model_copy(
                update={
                    "status": "completed",
                    "current_stage": "completed",
                    "progress_pct": 100,
                    "agent_logs": list(logs),
                    "report_id": report.id,
                    "completed_at": utc_now_iso(),
                    "updated_at": utc_now_iso(),
                }
            )
            self.repository.update_job(completed_job)
            return completed_job, report

        except Exception as exc:
            logs.append(
                AgentExecutionLog(
                    agent_name="LexGuardOrchestrator",
                    step_order=len(logs) + 1,
                    status="failed",
                    duration_ms=0,
                    input_summary=job.current_stage,
                    output_summary="Pipeline halted",
                    error_detail=str(exc),
                    timestamp=utc_now_iso(),
                )
            )
            failed_job = job.model_copy(
                update={
                    "status": "failed",
                    "error_message": str(exc),
                    "agent_logs": list(logs),
                    "updated_at": utc_now_iso(),
                }
            )
            self.repository.update_job(failed_job)
            self.repository.save_agent_logs(job.id, logs)
            raise

    def run_analysis(self, request: AnalysisRunRequest) -> tuple[AnalysisJob, ComplianceReport | None]:
        job = self.create_job(request)
        if request.async_mode:
            return job, None
        completed_job, report = self.execute_job(job.id, request)
        return completed_job, report

    def simulate_amendment(self, request: AmendmentInjectRequest) -> AmendmentImpactRecord:
        if not self.llm_client.is_configured:
            raise GeminiNotConfiguredError(
                "GOOGLE_API_KEY is not configured. Set GOOGLE_API_KEY to run amendment simulation."
            )

        base_doc = self.repository.get_document(request.base_document_id)
        if base_doc is None:
            raise LookupError(f"Base document '{request.base_document_id}' not found.")

        existing_obligations = self.repository.list_obligations(verification_status="VERIFIED")
        existing_conflicts = self.repository.list_conflicts()
        latest_bp = self.repository.get_latest_blueprint()
        existing_components = latest_bp.components if latest_bp else []

        # Agent 6: Regulatory Amendment Monitoring Agent
        t0 = time.perf_counter()
        amendment_agent = AmendmentMonitoringAgent(self.llm_client)
        impact = amendment_agent.run(
            AmendmentAgentInput(
                base_document=base_doc,
                section_number=request.section_number,
                previous_wording=request.previous_wording,
                new_wording=request.new_wording,
                existing_obligations=existing_obligations,
                existing_conflicts=existing_conflicts,
                existing_components=existing_components,
            )
        )
        duration_ms = max(1, int((time.perf_counter() - t0) * 1000))

        # Preserve original base_doc untouched; create clearly labeled simulated snapshot
        target_norm = normalize_section(request.section_number)
        updated_sections: list[str] = []
        replaced = False
        for chunk in base_doc.chunks:
            if normalize_section(chunk.section_number) == target_norm:
                updated_sections.append(f"{chunk.section_number}: [SIMULATED AMENDMENT]\n{request.new_wording}")
                replaced = True
            else:
                updated_sections.append(chunk.content)
        if not replaced:
            updated_sections.append(f"{request.section_number}: [SIMULATED AMENDMENT]\n{request.new_wording}")

        simulated_text = "\n\n".join(updated_sections)
        simulated_doc = self.ingest_document(
            title=f"[SIMULATED AMENDMENT v{base_doc.version + 1}] {base_doc.title}",
            regulation_code=f"{base_doc.regulation_code}-SIM-V{base_doc.version + 1}",
            jurisdiction=base_doc.jurisdiction,
            filename=f"simulated_{base_doc.regulation_code.lower()}_v{base_doc.version + 1}.txt",
            file_bytes=simulated_text.encode("utf-8"),
            is_simulated=True,
            is_fictional_demo=base_doc.is_fictional_demo,
            version=base_doc.version + 1,
            metadata={"parent_document_id": base_doc.id, "amendment_title": request.amendment_title},
        )

        reassessment_job_id: str | None = None
        reassessment_report_id: str | None = None
        latest_reports = self.repository.list_reports()
        parent_report_id = latest_reports[0].id if latest_reports else None
        report_version = (max((r.version for r in latest_reports), default=0) + 1)

        if request.rerun_assessment:
            active_ids = [
                simulated_doc.id if d.id == base_doc.id else d.id
                for d in self.repository.list_documents()
                if not d.is_simulated
            ]
            if simulated_doc.id not in active_ids:
                active_ids.append(simulated_doc.id)
            rerun_req = AnalysisRunRequest(
                system_name=request.system_name,
                query=f"Re-evaluate obligations & conflicts after simulated amendment to {base_doc.regulation_code} {request.section_number}.",
                document_ids=active_ids,
                proposed_controls=request.proposed_controls,
                async_mode=False,
                parent_report_id=parent_report_id,
                is_simulated_amendment=True,
            )
            re_job, re_report = self.run_analysis(rerun_req)
            reassessment_job_id = re_job.id
            if re_report:
                reassessment_report_id = re_report.id
                report_version = re_report.version

        self.repository.save_agent_logs(
            reassessment_job_id or str(uuid.uuid4()),
            [
                AgentExecutionLog(
                    agent_name=amendment_agent.name,
                    step_order=6,
                    status="completed",
                    duration_ms=duration_ms,
                    input_summary=f"{base_doc.regulation_code} {request.section_number}",
                    output_summary=impact.diff_summary[:180],
                    timestamp=utc_now_iso(),
                )
            ],
        )

        record = AmendmentImpactRecord(
            base_document_id=base_doc.id,
            regulation_code=base_doc.regulation_code,
            section_number=request.section_number,
            previous_wording=request.previous_wording,
            new_wording=request.new_wording,
            is_simulated=True,
            diff_summary=impact.diff_summary,
            modified_sections=impact.modified_sections,
            new_obligations=impact.new_obligations,
            removed_or_modified_obligations=impact.removed_or_modified_obligations,
            affected_conflicts=impact.affected_conflicts,
            affected_architecture_components=impact.affected_architecture_components,
            reassessment_job_id=reassessment_job_id,
            reassessment_report_id=reassessment_report_id,
            report_version=report_version,
        )
        return self.repository.save_amendment(record)

    def get_agents_status(self) -> list[AgentHealthSummary]:
        logs = self.repository.list_agent_logs()
        latest_by_name: dict[str, AgentExecutionLog] = {}
        for item in logs:
            if item.agent_name not in latest_by_name:
                latest_by_name[item.agent_name] = item

        catalog = [
            ("Retrieval Agent", "backend/agents/retrieval_agent.py", RetrievalAgent.role),
            ("Legal Obligation Extraction Agent", "backend/agents/obligation_agent.py", ObligationExtractionAgent.role),
            ("Legal Conflict Detection Agent", "backend/agents/conflict_agent.py", ConflictDetectionAgent.role),
            ("Citation and Mandatory Rights Verification Agent", "backend/agents/citation_rights_agent.py", CitationAndRightsAgent.role),
            ("Compliance Architecture Designer Agent", "backend/agents/architecture_agent.py", ArchitectureDesignerAgent.role),
            ("Regulatory Amendment Monitoring Agent", "backend/agents/amendment_agent.py", AmendmentMonitoringAgent.role),
        ]
        statuses: list[AgentHealthSummary] = []
        for name, mod_path, role in catalog:
            last = latest_by_name.get(name)
            statuses.append(
                AgentHealthSummary(
                    agent_name=name,
                    module_path=mod_path,
                    role=role,
                    status=last.status if last else ("ready" if self.llm_client.is_configured or "Verification" in name or "Retrieval" in name else "awaiting_google_api_key"),
                    last_duration_ms=last.duration_ms if last else 0,
                    last_run_at=last.timestamp if last else None,
                    last_output_summary=last.output_summary if last else "Idle — awaiting analysis run.",
                )
            )
        return statuses
