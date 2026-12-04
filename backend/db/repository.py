from datetime import datetime, timezone
from typing import Any, Protocol
import uuid

from backend.config import Settings
from backend.schemas.models import (
    AgentExecutionLog,
    AmendmentImpactRecord,
    AnalysisJob,
    ArchitectureBlueprint,
    ComplianceReport,
    ConflictRecord,
    DocumentSummary,
    ExtractedObligation,
    LegalChunk,
    LegalDocument,
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class LexGuardRepository(Protocol):
    """Storage abstraction supporting Supabase PostgreSQL+pgvector and local/test stores."""

    def mode_name(self) -> str: ...
    def save_document(self, doc: LegalDocument) -> LegalDocument: ...
    def list_documents(self) -> list[DocumentSummary]: ...
    def get_document(self, document_id: str) -> LegalDocument | None: ...
    def list_chunks(self, document_ids: list[str] | None = None) -> list[LegalChunk]: ...
    def search_chunks_pgvector(
        self, query_embedding: list[float], top_k: int, document_ids: list[str] | None = None
    ) -> list[LegalChunk]: ...
    def create_job(self, job: AnalysisJob) -> AnalysisJob: ...
    def update_job(self, job: AnalysisJob) -> AnalysisJob: ...
    def get_job(self, job_id: str) -> AnalysisJob | None: ...
    def list_jobs(self) -> list[AnalysisJob]: ...
    def claim_next_queued_job(self) -> AnalysisJob | None: ...
    def save_obligations(self, job_id: str, obligations: list[ExtractedObligation]) -> None: ...
    def list_obligations(
        self,
        *,
        job_id: str | None = None,
        document_id: str | None = None,
        verification_status: str | None = None,
    ) -> list[ExtractedObligation]: ...
    def save_conflicts(self, job_id: str, conflicts: list[ConflictRecord]) -> None: ...
    def list_conflicts(
        self,
        *,
        job_id: str | None = None,
        classification: str | None = None,
        verification_status: str | None = None,
    ) -> list[ConflictRecord]: ...
    def save_blueprint(self, blueprint: ArchitectureBlueprint) -> ArchitectureBlueprint: ...
    def get_latest_blueprint(self) -> ArchitectureBlueprint | None: ...
    def save_report(self, report: ComplianceReport) -> ComplianceReport: ...
    def get_report(self, report_id: str) -> ComplianceReport | None: ...
    def list_reports(self) -> list[ComplianceReport]: ...
    def save_amendment(self, amendment: AmendmentImpactRecord) -> AmendmentImpactRecord: ...
    def list_amendments(self) -> list[AmendmentImpactRecord]: ...
    def save_agent_logs(self, job_id: str, logs: list[AgentExecutionLog]) -> None: ...
    def list_agent_logs(self) -> list[AgentExecutionLog]: ...


class InMemoryLexGuardRepository:
    """Thread/process-local deterministic store for unit/integration tests and unconfigured mode."""

    def __init__(self) -> None:
        self.documents: dict[str, LegalDocument] = {}
        self.chunks_by_doc: dict[str, list[LegalChunk]] = {}
        self.jobs: dict[str, AnalysisJob] = {}
        self.obligations: list[ExtractedObligation] = []
        self.conflicts: list[ConflictRecord] = []
        self.blueprints: list[ArchitectureBlueprint] = []
        self.reports: dict[str, ComplianceReport] = {}
        self.amendments: list[AmendmentImpactRecord] = []
        self.agent_logs: list[AgentExecutionLog] = []

    def mode_name(self) -> str:
        return "in_memory"

    def save_document(self, doc: LegalDocument) -> LegalDocument:
        self.documents[doc.id] = doc
        self.chunks_by_doc[doc.id] = list(doc.chunks)
        return doc

    def list_documents(self) -> list[DocumentSummary]:
        summaries: list[DocumentSummary] = []
        for doc in sorted(self.documents.values(), key=lambda d: d.created_at, reverse=True):
            summaries.append(
                DocumentSummary(
                    id=doc.id,
                    title=doc.title,
                    regulation_code=doc.regulation_code,
                    jurisdiction=doc.jurisdiction,
                    version=doc.version,
                    is_simulated=doc.is_simulated,
                    is_fictional_demo=doc.is_fictional_demo,
                    source_filename=doc.source_filename,
                    page_count=doc.page_count,
                    chunk_count=len(self.chunks_by_doc.get(doc.id, [])),
                    created_at=doc.created_at,
                )
            )
        return summaries

    def get_document(self, document_id: str) -> LegalDocument | None:
        doc = self.documents.get(document_id)
        if not doc:
            return None
        return doc.model_copy(update={"chunks": list(self.chunks_by_doc.get(document_id, []))})

    def list_chunks(self, document_ids: list[str] | None = None) -> list[LegalChunk]:
        if document_ids:
            out: list[LegalChunk] = []
            for doc_id in document_ids:
                out.extend(self.chunks_by_doc.get(doc_id, []))
            return out
        out = []
        for chunk_list in self.chunks_by_doc.values():
            out.extend(chunk_list)
        return out

    def search_chunks_pgvector(
        self, query_embedding: list[float], top_k: int, document_ids: list[str] | None = None
    ) -> list[LegalChunk]:
        del query_embedding, top_k, document_ids
        return []

    def create_job(self, job: AnalysisJob) -> AnalysisJob:
        self.jobs[job.id] = job
        return job

    def update_job(self, job: AnalysisJob) -> AnalysisJob:
        self.jobs[job.id] = job
        return job

    def get_job(self, job_id: str) -> AnalysisJob | None:
        return self.jobs.get(job_id)

    def list_jobs(self) -> list[AnalysisJob]:
        return sorted(self.jobs.values(), key=lambda j: j.created_at, reverse=True)

    def claim_next_queued_job(self) -> AnalysisJob | None:
        for job in sorted(self.jobs.values(), key=lambda j: j.created_at):
            if job.status == "queued":
                updated = job.model_copy(
                    update={"status": "running", "current_stage": "worker_claimed", "updated_at": utc_now_iso()}
                )
                self.jobs[job.id] = updated
                return updated
        return None

    def save_obligations(self, job_id: str, obligations: list[ExtractedObligation]) -> None:
        self.obligations = [o for o in self.obligations if getattr(o, "_job_id", None) != job_id]
        for ob in obligations:
            stamped = ob.model_copy(update={"id": ob.id or str(uuid.uuid4())})
            object.__setattr__(stamped, "_job_id", job_id)
            self.obligations.append(stamped)

    def list_obligations(
        self,
        *,
        job_id: str | None = None,
        document_id: str | None = None,
        verification_status: str | None = None,
    ) -> list[ExtractedObligation]:
        rows = list(self.obligations)
        if job_id:
            rows = [r for r in rows if getattr(r, "_job_id", None) == job_id]
        if document_id:
            rows = [r for r in rows if r.document_id == document_id]
        if verification_status:
            rows = [r for r in rows if r.verification_status == verification_status]
        return rows

    def save_conflicts(self, job_id: str, conflicts: list[ConflictRecord]) -> None:
        self.conflicts = [c for c in self.conflicts if getattr(c, "_job_id", None) != job_id]
        for conflict in conflicts:
            copied = conflict.model_copy()
            object.__setattr__(copied, "_job_id", job_id)
            self.conflicts.append(copied)

    def list_conflicts(
        self,
        *,
        job_id: str | None = None,
        classification: str | None = None,
        verification_status: str | None = None,
    ) -> list[ConflictRecord]:
        rows = list(self.conflicts)
        if job_id:
            rows = [r for r in rows if getattr(r, "_job_id", None) == job_id]
        if classification:
            rows = [r for r in rows if r.classification == classification]
        if verification_status:
            rows = [r for r in rows if r.evidence_verification_status == verification_status]
        return rows

    def save_blueprint(self, blueprint: ArchitectureBlueprint) -> ArchitectureBlueprint:
        stored = blueprint.model_copy(
            update={
                "id": blueprint.id or str(uuid.uuid4()),
                "created_at": blueprint.created_at or utc_now_iso(),
            }
        )
        self.blueprints.append(stored)
        return stored

    def get_latest_blueprint(self) -> ArchitectureBlueprint | None:
        return self.blueprints[-1] if self.blueprints else None

    def save_report(self, report: ComplianceReport) -> ComplianceReport:
        self.reports[report.id] = report
        return report

    def get_report(self, report_id: str) -> ComplianceReport | None:
        return self.reports.get(report_id)

    def list_reports(self) -> list[ComplianceReport]:
        return sorted(self.reports.values(), key=lambda r: r.created_at, reverse=True)

    def save_amendment(self, amendment: AmendmentImpactRecord) -> AmendmentImpactRecord:
        stored = amendment.model_copy(
            update={
                "id": amendment.id or str(uuid.uuid4()),
                "created_at": amendment.created_at or utc_now_iso(),
            }
        )
        self.amendments.insert(0, stored)
        return stored

    def list_amendments(self) -> list[AmendmentImpactRecord]:
        return list(self.amendments)

    def save_agent_logs(self, job_id: str, logs: list[AgentExecutionLog]) -> None:
        del job_id
        self.agent_logs.extend(logs)

    def list_agent_logs(self) -> list[AgentExecutionLog]:
        return list(self.agent_logs)


class SupabaseLexGuardRepository:
    """Supabase PostgreSQL + pgvector persistent repository."""

    def __init__(self, settings: Settings) -> None:
        from supabase import create_client

        key = settings.supabase_service_role_key.strip() or settings.supabase_anon_key.strip()
        self.client = create_client(settings.supabase_url.strip(), key)

    def mode_name(self) -> str:
        return "supabase_pgvector"

    def save_document(self, doc: LegalDocument) -> LegalDocument:
        doc_row = {
            "id": doc.id,
            "title": doc.title,
            "regulation_code": doc.regulation_code,
            "jurisdiction": doc.jurisdiction,
            "version": doc.version,
            "is_simulated": doc.is_simulated,
            "is_fictional_demo": doc.is_fictional_demo,
            "source_filename": doc.source_filename,
            "page_count": doc.page_count,
            "raw_text": doc.raw_text,
            "metadata": doc.metadata,
            "created_at": doc.created_at,
        }
        self.client.table("legal_documents").upsert(doc_row).execute()

        if doc.chunks:
            chunk_rows = [
                {
                    "id": c.id,
                    "document_id": doc.id,
                    "chunk_index": c.chunk_index,
                    "section_number": c.section_number,
                    "section_title": c.section_title,
                    "page_number": c.page_number,
                    "char_start": c.char_start,
                    "char_end": c.char_end,
                    "content": c.content,
                    "embedding": c.embedding,
                }
                for c in doc.chunks
            ]
            self.client.table("legal_chunks").upsert(chunk_rows).execute()
        return doc

    def list_documents(self) -> list[DocumentSummary]:
        docs = (
            self.client.table("legal_documents")
            .select("id,title,regulation_code,jurisdiction,version,is_simulated,is_fictional_demo,source_filename,page_count,created_at")
            .order("created_at", desc=True)
            .execute()
            .data
            or []
        )
        chunks = self.client.table("legal_chunks").select("document_id").execute().data or []
        counts: dict[str, int] = {}
        for c in chunks:
            did = str(c.get("document_id", ""))
            counts[did] = counts.get(did, 0) + 1
        return [
            DocumentSummary(
                id=str(d["id"]),
                title=str(d["title"]),
                regulation_code=str(d["regulation_code"]),
                jurisdiction=str(d.get("jurisdiction", "General")),
                version=int(d.get("version", 1)),
                is_simulated=bool(d.get("is_simulated", False)),
                is_fictional_demo=bool(d.get("is_fictional_demo", False)),
                source_filename=str(d["source_filename"]),
                page_count=int(d.get("page_count", 1)),
                chunk_count=counts.get(str(d["id"]), 0),
                created_at=str(d["created_at"]),
            )
            for d in docs
        ]

    def get_document(self, document_id: str) -> LegalDocument | None:
        rows = (
            self.client.table("legal_documents")
            .select("*")
            .eq("id", document_id)
            .limit(1)
            .execute()
            .data
            or []
        )
        if not rows:
            return None
        row = rows[0]
        chunks = self.list_chunks([document_id])
        return LegalDocument(
            id=str(row["id"]),
            title=str(row["title"]),
            regulation_code=str(row["regulation_code"]),
            jurisdiction=str(row.get("jurisdiction", "General")),
            version=int(row.get("version", 1)),
            is_simulated=bool(row.get("is_simulated", False)),
            is_fictional_demo=bool(row.get("is_fictional_demo", False)),
            source_filename=str(row["source_filename"]),
            page_count=int(row.get("page_count", 1)),
            raw_text=str(row.get("raw_text", "")),
            metadata=dict(row.get("metadata") or {}),
            created_at=str(row["created_at"]),
            chunks=chunks,
        )

    def list_chunks(self, document_ids: list[str] | None = None) -> list[LegalChunk]:
        query = self.client.table("legal_chunks").select(
            "id,document_id,chunk_index,section_number,section_title,page_number,char_start,char_end,content"
        )
        if document_ids:
            query = query.in_("document_id", document_ids)
        rows = query.order("chunk_index").execute().data or []
        return [LegalChunk.model_validate(r) for r in rows]

    def search_chunks_pgvector(
        self, query_embedding: list[float], top_k: int, document_ids: list[str] | None = None
    ) -> list[LegalChunk]:
        params: dict[str, Any] = {
            "query_embedding": query_embedding,
            "match_count": top_k,
            "filter_document_ids": document_ids if document_ids else None,
        }
        rows = self.client.rpc("match_legal_chunks", params).execute().data or []
        results: list[LegalChunk] = []
        for r in rows:
            chunk = LegalChunk(
                id=str(r["id"]),
                document_id=str(r["document_id"]),
                chunk_index=int(r["chunk_index"]),
                section_number=str(r["section_number"]),
                section_title=str(r.get("section_title", "")),
                page_number=int(r["page_number"]),
                char_start=int(r.get("char_start", 0)),
                char_end=int(r.get("char_end", 0)),
                content=str(r["content"]),
                retrieval_score=float(r.get("similarity", 0.0)),
            )
            results.append(chunk)
        return results

    def create_job(self, job: AnalysisJob) -> AnalysisJob:
        row = {
            "id": job.id,
            "status": job.status,
            "current_stage": job.current_stage,
            "progress_pct": job.progress_pct,
            "system_name": job.system_name,
            "scope_json": job.scope,
            "agent_logs_json": [l.model_dump() for l in job.agent_logs],
            "report_id": job.report_id,
            "error_message": job.error_message,
            "created_at": job.created_at,
            "updated_at": job.updated_at,
            "completed_at": job.completed_at,
        }
        self.client.table("analysis_jobs").insert(row).execute()
        return job

    def update_job(self, job: AnalysisJob) -> AnalysisJob:
        row = {
            "status": job.status,
            "current_stage": job.current_stage,
            "progress_pct": job.progress_pct,
            "agent_logs_json": [l.model_dump() for l in job.agent_logs],
            "report_id": job.report_id,
            "error_message": job.error_message,
            "updated_at": job.updated_at,
            "completed_at": job.completed_at,
        }
        self.client.table("analysis_jobs").update(row).eq("id", job.id).execute()
        return job

    def _row_to_job(self, r: dict[str, Any]) -> AnalysisJob:
        return AnalysisJob(
            id=str(r["id"]),
            status=r["status"],
            current_stage=str(r.get("current_stage", "queued")),
            progress_pct=int(r.get("progress_pct", 0)),
            system_name=str(r.get("system_name", "")),
            scope=dict(r.get("scope_json") or {}),
            agent_logs=[AgentExecutionLog.model_validate(item) for item in (r.get("agent_logs_json") or [])],
            report_id=str(r["report_id"]) if r.get("report_id") else None,
            error_message=r.get("error_message"),
            created_at=str(r["created_at"]),
            updated_at=str(r["updated_at"]),
            completed_at=str(r["completed_at"]) if r.get("completed_at") else None,
        )

    def get_job(self, job_id: str) -> AnalysisJob | None:
        rows = self.client.table("analysis_jobs").select("*").eq("id", job_id).limit(1).execute().data or []
        return self._row_to_job(rows[0]) if rows else None

    def list_jobs(self) -> list[AnalysisJob]:
        rows = self.client.table("analysis_jobs").select("*").order("created_at", desc=True).execute().data or []
        return [self._row_to_job(r) for r in rows]

    def claim_next_queued_job(self) -> AnalysisJob | None:
        rows = (
            self.client.table("analysis_jobs")
            .select("*")
            .eq("status", "queued")
            .order("created_at")
            .limit(1)
            .execute()
            .data
            or []
        )
        if not rows:
            return None
        job = self._row_to_job(rows[0]).model_copy(
            update={"status": "running", "current_stage": "worker_claimed", "updated_at": utc_now_iso()}
        )
        return self.update_job(job)

    def save_obligations(self, job_id: str, obligations: list[ExtractedObligation]) -> None:
        self.client.table("obligations").delete().eq("job_id", job_id).execute()
        if not obligations:
            return
        rows = [
            {
                "id": o.id or str(uuid.uuid4()),
                "job_id": job_id,
                "document_id": o.document_id,
                "regulation_name": o.regulation_name,
                "section_number": o.section_number,
                "page_number": o.page_number,
                "exact_quotation": o.exact_quotation,
                "obligation_type": o.obligation_type,
                "summary": o.summary,
                "mandatory_right_category": o.mandatory_right_category,
                "verification_status": o.verification_status,
                "verification_reason": o.verification_reason,
            }
            for o in obligations
        ]
        self.client.table("obligations").insert(rows).execute()

    def list_obligations(
        self,
        *,
        job_id: str | None = None,
        document_id: str | None = None,
        verification_status: str | None = None,
    ) -> list[ExtractedObligation]:
        query = self.client.table("obligations").select("*").order("created_at", desc=True)
        if job_id:
            query = query.eq("job_id", job_id)
        if document_id:
            query = query.eq("document_id", document_id)
        if verification_status:
            query = query.eq("verification_status", verification_status)
        rows = query.execute().data or []
        return [ExtractedObligation.model_validate(r) for r in rows]

    def save_conflicts(self, job_id: str, conflicts: list[ConflictRecord]) -> None:
        self.client.table("conflicts").delete().eq("job_id", job_id).execute()
        if not conflicts:
            return
        rows = [
            {
                "conflict_code": c.conflict_id,
                "job_id": job_id,
                "regulation_a": c.regulation_a,
                "section_a": c.section_a,
                "quotation_a": c.quotation_a,
                "regulation_b": c.regulation_b,
                "section_b": c.section_b,
                "quotation_b": c.quotation_b,
                "obligation_a": c.obligation_a,
                "obligation_b": c.obligation_b,
                "classification": c.classification,
                "explanation": c.explanation,
                "applicability_conditions": c.applicability_conditions,
                "technical_workaround": c.technical_workaround,
                "evidence_verification_status": c.evidence_verification_status,
                "verification_notes": c.verification_notes,
            }
            for c in conflicts
        ]
        self.client.table("conflicts").insert(rows).execute()

    def list_conflicts(
        self,
        *,
        job_id: str | None = None,
        classification: str | None = None,
        verification_status: str | None = None,
    ) -> list[ConflictRecord]:
        query = self.client.table("conflicts").select("*").order("created_at", desc=True)
        if job_id:
            query = query.eq("job_id", job_id)
        if classification:
            query = query.eq("classification", classification)
        if verification_status:
            query = query.eq("evidence_verification_status", verification_status)
        rows = query.execute().data or []
        return [
            ConflictRecord(
                conflict_id=str(r.get("conflict_code", r["id"])),
                regulation_a=str(r["regulation_a"]),
                section_a=str(r["section_a"]),
                quotation_a=str(r["quotation_a"]),
                regulation_b=str(r["regulation_b"]),
                section_b=str(r["section_b"]),
                quotation_b=str(r["quotation_b"]),
                obligation_a=str(r["obligation_a"]),
                obligation_b=str(r["obligation_b"]),
                classification=r["classification"],
                explanation=str(r["explanation"]),
                applicability_conditions=str(r.get("applicability_conditions", "")),
                technical_workaround=str(r.get("technical_workaround", "")),
                evidence_verification_status=r["evidence_verification_status"],
                verification_notes=str(r.get("verification_notes", "")),
            )
            for r in rows
        ]

    def save_blueprint(self, blueprint: ArchitectureBlueprint) -> ArchitectureBlueprint:
        row = {
            "id": blueprint.id or str(uuid.uuid4()),
            "job_id": blueprint.job_id,
            "version": blueprint.version,
            "system_summary": blueprint.system_summary,
            "components_json": [c.model_dump() for c in blueprint.components],
            "approval_status": blueprint.approval_status,
            "blocked_reasons_json": blueprint.blocked_reasons,
            "rights_checks_json": [rc.model_dump() for rc in blueprint.rights_checks],
            "created_at": blueprint.created_at or utc_now_iso(),
        }
        self.client.table("architecture_blueprints").insert(row).execute()
        return blueprint.model_copy(update={"id": row["id"], "created_at": row["created_at"]})

    def get_latest_blueprint(self) -> ArchitectureBlueprint | None:
        rows = (
            self.client.table("architecture_blueprints")
            .select("*")
            .order("created_at", desc=True)
            .limit(1)
            .execute()
            .data
            or []
        )
        if not rows:
            return None
        r = rows[0]
        return ArchitectureBlueprint(
            id=str(r["id"]),
            job_id=str(r["job_id"]),
            version=int(r.get("version", 1)),
            system_summary=str(r["system_summary"]),
            components=r.get("components_json") or [],
            approval_status=r["approval_status"],
            blocked_reasons=r.get("blocked_reasons_json") or [],
            rights_checks=r.get("rights_checks_json") or [],
            created_at=str(r["created_at"]),
        )

    def save_report(self, report: ComplianceReport) -> ComplianceReport:
        row = {
            "id": report.id,
            "job_id": report.job_id,
            "version": report.version,
            "parent_report_id": report.parent_report_id,
            "is_simulated_amendment": report.is_simulated_amendment,
            "payload_json": report.model_dump(),
            "verified_claims_count": report.verified_claims_count,
            "unverified_claims_count": report.unverified_claims_count,
            "disclaimer": report.disclaimer,
            "created_at": report.created_at,
        }
        self.client.table("compliance_reports").upsert(row).execute()
        return report

    def get_report(self, report_id: str) -> ComplianceReport | None:
        rows = (
            self.client.table("compliance_reports")
            .select("payload_json")
            .eq("id", report_id)
            .limit(1)
            .execute()
            .data
            or []
        )
        if not rows:
            return None
        return ComplianceReport.model_validate(rows[0]["payload_json"])

    def list_reports(self) -> list[ComplianceReport]:
        rows = (
            self.client.table("compliance_reports")
            .select("payload_json")
            .order("created_at", desc=True)
            .execute()
            .data
            or []
        )
        return [ComplianceReport.model_validate(r["payload_json"]) for r in rows]

    def save_amendment(self, amendment: AmendmentImpactRecord) -> AmendmentImpactRecord:
        aid = amendment.id or str(uuid.uuid4())
        created = amendment.created_at or utc_now_iso()
        row = {
            "id": aid,
            "base_document_id": amendment.base_document_id,
            "regulation_code": amendment.regulation_code,
            "section_number": amendment.section_number,
            "previous_wording": amendment.previous_wording,
            "new_wording": amendment.new_wording,
            "is_simulated": amendment.is_simulated,
            "diff_summary": amendment.diff_summary,
            "modified_sections_json": amendment.modified_sections,
            "new_obligations_json": amendment.new_obligations,
            "removed_obligations_json": amendment.removed_or_modified_obligations,
            "affected_conflicts_json": amendment.affected_conflicts,
            "affected_components_json": amendment.affected_architecture_components,
            "reassessment_job_id": amendment.reassessment_job_id,
            "report_version": amendment.report_version,
            "created_at": created,
        }
        self.client.table("amendments").insert(row).execute()
        return amendment.model_copy(update={"id": aid, "created_at": created})

    def list_amendments(self) -> list[AmendmentImpactRecord]:
        rows = self.client.table("amendments").select("*").order("created_at", desc=True).execute().data or []
        return [
            AmendmentImpactRecord(
                id=str(r["id"]),
                base_document_id=str(r["base_document_id"]),
                regulation_code=str(r["regulation_code"]),
                section_number=str(r["section_number"]),
                previous_wording=str(r["previous_wording"]),
                new_wording=str(r["new_wording"]),
                is_simulated=bool(r.get("is_simulated", True)),
                diff_summary=str(r["diff_summary"]),
                modified_sections=r.get("modified_sections_json") or [],
                new_obligations=r.get("new_obligations_json") or [],
                removed_or_modified_obligations=r.get("removed_obligations_json") or [],
                affected_conflicts=r.get("affected_conflicts_json") or [],
                affected_architecture_components=r.get("affected_components_json") or [],
                reassessment_job_id=str(r["reassessment_job_id"]) if r.get("reassessment_job_id") else None,
                report_version=int(r.get("report_version", 2)),
                created_at=str(r["created_at"]),
            )
            for r in rows
        ]

    def save_agent_logs(self, job_id: str, logs: list[AgentExecutionLog]) -> None:
        if not logs:
            return
        rows = [
            {
                "job_id": job_id,
                "agent_name": l.agent_name,
                "step_order": l.step_order,
                "status": l.status,
                "duration_ms": l.duration_ms,
                "input_summary": l.input_summary,
                "output_summary": l.output_summary,
                "error_detail": l.error_detail,
            }
            for l in logs
        ]
        self.client.table("agent_execution_logs").insert(rows).execute()

    def list_agent_logs(self) -> list[AgentExecutionLog]:
        rows = (
            self.client.table("agent_execution_logs")
            .select("*")
            .order("created_at", desc=True)
            .limit(100)
            .execute()
            .data
            or []
        )
        return [
            AgentExecutionLog(
                agent_name=str(r["agent_name"]),
                step_order=int(r["step_order"]),
                status=str(r["status"]),
                duration_ms=int(r.get("duration_ms", 0)),
                input_summary=str(r.get("input_summary", "")),
                output_summary=str(r.get("output_summary", "")),
                error_detail=r.get("error_detail"),
                timestamp=str(r.get("created_at", "")),
            )
            for r in rows
        ]


def build_repository(settings: Settings) -> LexGuardRepository:
    if settings.supabase_configured:
        return SupabaseLexGuardRepository(settings)
    return InMemoryLexGuardRepository()
