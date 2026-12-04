from datetime import datetime, timezone
import json
import math
from pathlib import Path
import sqlite3
import threading
from typing import Protocol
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


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class LexGuardRepository(Protocol):
    """Storage abstraction supporting persistent SQLite+Vector and in-memory stores."""

    def mode_name(self) -> str: ...
    def save_document(self, doc: LegalDocument) -> LegalDocument: ...
    def list_documents(self) -> list[DocumentSummary]: ...
    def get_document(self, document_id: str) -> LegalDocument | None: ...
    def list_chunks(self, document_ids: list[str] | None = None) -> list[LegalChunk]: ...
    def search_chunks_vector(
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
    """In-memory deterministic repository for fast isolated unit tests."""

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
        return [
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
            for doc in sorted(self.documents.values(), key=lambda d: d.created_at, reverse=True)
        ]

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

    def search_chunks_vector(
        self, query_embedding: list[float], top_k: int, document_ids: list[str] | None = None
    ) -> list[LegalChunk]:
        candidates = [c for c in self.list_chunks(document_ids) if c.embedding]
        if not candidates or not query_embedding:
            return []
        scored = [
            c.model_copy(update={"retrieval_score": _cosine_similarity(query_embedding, c.embedding or [])})
            for c in candidates
        ]
        scored.sort(key=lambda item: item.retrieval_score, reverse=True)
        return scored[:top_k]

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


class SQLiteLexGuardRepository:
    """Zero-external-dependency SQLite repository storing corpora, embeddings, jobs, and reports."""

    def __init__(self, db_path: str = "data/lexguard.db") -> None:
        self.db_path = db_path
        self._lock = threading.RLock()
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def mode_name(self) -> str:
        if self.db_path == ":memory:":
            return "sqlite_memory"
        if self.db_path.startswith("/tmp"):
            return "sqlite_ephemeral_tmp"
        return "sqlite_local"

    def _init_schema(self) -> None:
        with self._lock:
            self._conn.execute("PRAGMA foreign_keys = ON;")
            if self.db_path != ":memory:":
                self._conn.execute("PRAGMA journal_mode = WAL;")
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS legal_documents (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    regulation_code TEXT NOT NULL,
                    jurisdiction TEXT NOT NULL,
                    version INTEGER NOT NULL,
                    is_simulated INTEGER NOT NULL DEFAULT 0,
                    is_fictional_demo INTEGER NOT NULL DEFAULT 0,
                    source_filename TEXT NOT NULL,
                    page_count INTEGER NOT NULL,
                    raw_text TEXT NOT NULL,
                    metadata_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS legal_chunks (
                    id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL REFERENCES legal_documents(id) ON DELETE CASCADE,
                    chunk_index INTEGER NOT NULL,
                    section_number TEXT NOT NULL,
                    section_title TEXT NOT NULL,
                    page_number INTEGER NOT NULL,
                    char_start INTEGER NOT NULL,
                    char_end INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    embedding_json TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_sqlite_chunks_doc ON legal_chunks(document_id);

                CREATE TABLE IF NOT EXISTS analysis_jobs (
                    id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    current_stage TEXT NOT NULL,
                    progress_pct INTEGER NOT NULL,
                    system_name TEXT NOT NULL,
                    scope_json TEXT NOT NULL,
                    agent_logs_json TEXT NOT NULL,
                    report_id TEXT,
                    error_message TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    completed_at TEXT
                );

                CREATE TABLE IF NOT EXISTS obligations (
                    id TEXT PRIMARY KEY,
                    job_id TEXT NOT NULL REFERENCES analysis_jobs(id) ON DELETE CASCADE,
                    document_id TEXT NOT NULL,
                    regulation_name TEXT NOT NULL,
                    section_number TEXT NOT NULL,
                    page_number INTEGER NOT NULL,
                    exact_quotation TEXT NOT NULL,
                    obligation_type TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    mandatory_right_category TEXT NOT NULL,
                    verification_status TEXT NOT NULL,
                    verification_reason TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS conflicts (
                    id TEXT PRIMARY KEY,
                    conflict_code TEXT NOT NULL,
                    job_id TEXT NOT NULL REFERENCES analysis_jobs(id) ON DELETE CASCADE,
                    payload_json TEXT NOT NULL,
                    classification TEXT NOT NULL,
                    evidence_verification_status TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS architecture_blueprints (
                    id TEXT PRIMARY KEY,
                    job_id TEXT NOT NULL REFERENCES analysis_jobs(id) ON DELETE CASCADE,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS compliance_reports (
                    id TEXT PRIMARY KEY,
                    job_id TEXT NOT NULL REFERENCES analysis_jobs(id) ON DELETE CASCADE,
                    version INTEGER NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS amendments (
                    id TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS agent_execution_logs (
                    id TEXT PRIMARY KEY,
                    job_id TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )
            self._conn.commit()

    def save_document(self, doc: LegalDocument) -> LegalDocument:
        with self._lock:
            self._conn.execute(
                """
                INSERT OR REPLACE INTO legal_documents (
                    id, title, regulation_code, jurisdiction, version, is_simulated,
                    is_fictional_demo, source_filename, page_count, raw_text, metadata_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    doc.id,
                    doc.title,
                    doc.regulation_code,
                    doc.jurisdiction,
                    doc.version,
                    1 if doc.is_simulated else 0,
                    1 if doc.is_fictional_demo else 0,
                    doc.source_filename,
                    doc.page_count,
                    doc.raw_text,
                    json.dumps(doc.metadata),
                    doc.created_at,
                ),
            )
            self._conn.execute("DELETE FROM legal_chunks WHERE document_id = ?", (doc.id,))
            for c in doc.chunks:
                self._conn.execute(
                    """
                    INSERT INTO legal_chunks (
                        id, document_id, chunk_index, section_number, section_title,
                        page_number, char_start, char_end, content, embedding_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        c.id,
                        doc.id,
                        c.chunk_index,
                        c.section_number,
                        c.section_title,
                        c.page_number,
                        c.char_start,
                        c.char_end,
                        c.content,
                        json.dumps(c.embedding) if c.embedding else None,
                    ),
                )
            self._conn.commit()
        return doc

    def list_documents(self) -> list[DocumentSummary]:
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT d.*, COUNT(c.id) AS chunk_count
                FROM legal_documents d
                LEFT JOIN legal_chunks c ON c.document_id = d.id
                GROUP BY d.id
                ORDER BY d.created_at DESC
                """
            ).fetchall()
        return [
            DocumentSummary(
                id=str(r["id"]),
                title=str(r["title"]),
                regulation_code=str(r["regulation_code"]),
                jurisdiction=str(r["jurisdiction"]),
                version=int(r["version"]),
                is_simulated=bool(r["is_simulated"]),
                is_fictional_demo=bool(r["is_fictional_demo"]),
                source_filename=str(r["source_filename"]),
                page_count=int(r["page_count"]),
                chunk_count=int(r["chunk_count"]),
                created_at=str(r["created_at"]),
            )
            for r in rows
        ]

    def get_document(self, document_id: str) -> LegalDocument | None:
        with self._lock:
            r = self._conn.execute(
                "SELECT * FROM legal_documents WHERE id = ? LIMIT 1", (document_id,)
            ).fetchone()
            if not r:
                return None
            chunks = self.list_chunks([document_id])
        return LegalDocument(
            id=str(r["id"]),
            title=str(r["title"]),
            regulation_code=str(r["regulation_code"]),
            jurisdiction=str(r["jurisdiction"]),
            version=int(r["version"]),
            is_simulated=bool(r["is_simulated"]),
            is_fictional_demo=bool(r["is_fictional_demo"]),
            source_filename=str(r["source_filename"]),
            page_count=int(r["page_count"]),
            raw_text=str(r["raw_text"]),
            metadata=json.loads(r["metadata_json"]),
            created_at=str(r["created_at"]),
            chunks=chunks,
        )

    def _row_to_chunk(self, r: sqlite3.Row) -> LegalChunk:
        emb_raw = r["embedding_json"]
        return LegalChunk(
            id=str(r["id"]),
            document_id=str(r["document_id"]),
            chunk_index=int(r["chunk_index"]),
            section_number=str(r["section_number"]),
            section_title=str(r["section_title"]),
            page_number=int(r["page_number"]),
            char_start=int(r["char_start"]),
            char_end=int(r["char_end"]),
            content=str(r["content"]),
            embedding=json.loads(emb_raw) if emb_raw else None,
        )

    def list_chunks(self, document_ids: list[str] | None = None) -> list[LegalChunk]:
        with self._lock:
            if document_ids:
                placeholders = ",".join("?" for _ in document_ids)
                rows = self._conn.execute(
                    f"SELECT * FROM legal_chunks WHERE document_id IN ({placeholders}) ORDER BY chunk_index ASC",
                    tuple(document_ids),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT * FROM legal_chunks ORDER BY document_id, chunk_index ASC"
                ).fetchall()
        return [self._row_to_chunk(r) for r in rows]

    def search_chunks_vector(
        self, query_embedding: list[float], top_k: int, document_ids: list[str] | None = None
    ) -> list[LegalChunk]:
        if not query_embedding:
            return []
        candidates = [c for c in self.list_chunks(document_ids) if c.embedding]
        scored = [
            c.model_copy(update={"retrieval_score": _cosine_similarity(query_embedding, c.embedding or [])})
            for c in candidates
        ]
        scored.sort(key=lambda item: item.retrieval_score, reverse=True)
        return scored[:top_k]

    def create_job(self, job: AnalysisJob) -> AnalysisJob:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO analysis_jobs (
                    id, status, current_stage, progress_pct, system_name, scope_json,
                    agent_logs_json, report_id, error_message, created_at, updated_at, completed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job.id,
                    job.status,
                    job.current_stage,
                    job.progress_pct,
                    job.system_name,
                    json.dumps(job.scope),
                    json.dumps([l.model_dump() for l in job.agent_logs]),
                    job.report_id,
                    job.error_message,
                    job.created_at,
                    job.updated_at,
                    job.completed_at,
                ),
            )
            self._conn.commit()
        return job

    def update_job(self, job: AnalysisJob) -> AnalysisJob:
        with self._lock:
            self._conn.execute(
                """
                UPDATE analysis_jobs
                SET status = ?, current_stage = ?, progress_pct = ?, agent_logs_json = ?,
                    report_id = ?, error_message = ?, updated_at = ?, completed_at = ?
                WHERE id = ?
                """,
                (
                    job.status,
                    job.current_stage,
                    job.progress_pct,
                    json.dumps([l.model_dump() for l in job.agent_logs]),
                    job.report_id,
                    job.error_message,
                    job.updated_at,
                    job.completed_at,
                    job.id,
                ),
            )
            self._conn.commit()
        return job

    def _row_to_job(self, r: sqlite3.Row) -> AnalysisJob:
        return AnalysisJob(
            id=str(r["id"]),
            status=r["status"],
            current_stage=str(r["current_stage"]),
            progress_pct=int(r["progress_pct"]),
            system_name=str(r["system_name"]),
            scope=json.loads(r["scope_json"]),
            agent_logs=[AgentExecutionLog.model_validate(x) for x in json.loads(r["agent_logs_json"])],
            report_id=str(r["report_id"]) if r["report_id"] else None,
            error_message=r["error_message"],
            created_at=str(r["created_at"]),
            updated_at=str(r["updated_at"]),
            completed_at=str(r["completed_at"]) if r["completed_at"] else None,
        )

    def get_job(self, job_id: str) -> AnalysisJob | None:
        with self._lock:
            r = self._conn.execute("SELECT * FROM analysis_jobs WHERE id = ? LIMIT 1", (job_id,)).fetchone()
        return self._row_to_job(r) if r else None

    def list_jobs(self) -> list[AnalysisJob]:
        with self._lock:
            rows = self._conn.execute("SELECT * FROM analysis_jobs ORDER BY created_at DESC").fetchall()
        return [self._row_to_job(r) for r in rows]

    def claim_next_queued_job(self) -> AnalysisJob | None:
        with self._lock:
            r = self._conn.execute(
                "SELECT * FROM analysis_jobs WHERE status = 'queued' ORDER BY created_at ASC LIMIT 1"
            ).fetchone()
            if not r:
                return None
            job = self._row_to_job(r).model_copy(
                update={"status": "running", "current_stage": "worker_claimed", "updated_at": utc_now_iso()}
            )
            return self.update_job(job)

    def save_obligations(self, job_id: str, obligations: list[ExtractedObligation]) -> None:
        now = utc_now_iso()
        with self._lock:
            self._conn.execute("DELETE FROM obligations WHERE job_id = ?", (job_id,))
            for ob in obligations:
                ob_id = ob.id or str(uuid.uuid4())
                self._conn.execute(
                    """
                    INSERT INTO obligations (
                        id, job_id, document_id, regulation_name, section_number, page_number,
                        exact_quotation, obligation_type, summary, mandatory_right_category,
                        verification_status, verification_reason, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ob_id,
                        job_id,
                        ob.document_id,
                        ob.regulation_name,
                        ob.section_number,
                        ob.page_number,
                        ob.exact_quotation,
                        ob.obligation_type,
                        ob.summary,
                        ob.mandatory_right_category,
                        ob.verification_status,
                        ob.verification_reason,
                        now,
                    ),
                )
            self._conn.commit()

    def list_obligations(
        self,
        *,
        job_id: str | None = None,
        document_id: str | None = None,
        verification_status: str | None = None,
    ) -> list[ExtractedObligation]:
        clauses: list[str] = []
        params: list[str] = []
        if job_id:
            clauses.append("job_id = ?")
            params.append(job_id)
        if document_id:
            clauses.append("document_id = ?")
            params.append(document_id)
        if verification_status:
            clauses.append("verification_status = ?")
            params.append(verification_status)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._lock:
            rows = self._conn.execute(
                f"SELECT * FROM obligations {where} ORDER BY created_at DESC", tuple(params)
            ).fetchall()
        return [
            ExtractedObligation(
                id=str(r["id"]),
                document_id=str(r["document_id"]),
                regulation_name=str(r["regulation_name"]),
                section_number=str(r["section_number"]),
                page_number=int(r["page_number"]),
                exact_quotation=str(r["exact_quotation"]),
                obligation_type=str(r["obligation_type"]),
                summary=str(r["summary"]),
                mandatory_right_category=r["mandatory_right_category"],
                verification_status=r["verification_status"],
                verification_reason=str(r["verification_reason"]),
            )
            for r in rows
        ]

    def save_conflicts(self, job_id: str, conflicts: list[ConflictRecord]) -> None:
        now = utc_now_iso()
        with self._lock:
            self._conn.execute("DELETE FROM conflicts WHERE job_id = ?", (job_id,))
            for c in conflicts:
                self._conn.execute(
                    """
                    INSERT INTO conflicts (
                        id, conflict_code, job_id, payload_json, classification,
                        evidence_verification_status, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(uuid.uuid4()),
                        c.conflict_id,
                        job_id,
                        c.model_dump_json(),
                        c.classification,
                        c.evidence_verification_status,
                        now,
                    ),
                )
            self._conn.commit()

    def list_conflicts(
        self,
        *,
        job_id: str | None = None,
        classification: str | None = None,
        verification_status: str | None = None,
    ) -> list[ConflictRecord]:
        clauses: list[str] = []
        params: list[str] = []
        if job_id:
            clauses.append("job_id = ?")
            params.append(job_id)
        if classification:
            clauses.append("classification = ?")
            params.append(classification)
        if verification_status:
            clauses.append("evidence_verification_status = ?")
            params.append(verification_status)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._lock:
            rows = self._conn.execute(
                f"SELECT payload_json FROM conflicts {where} ORDER BY created_at DESC", tuple(params)
            ).fetchall()
        return [ConflictRecord.model_validate_json(r["payload_json"]) for r in rows]

    def save_blueprint(self, blueprint: ArchitectureBlueprint) -> ArchitectureBlueprint:
        stored = blueprint.model_copy(
            update={
                "id": blueprint.id or str(uuid.uuid4()),
                "created_at": blueprint.created_at or utc_now_iso(),
            }
        )
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO architecture_blueprints (id, job_id, payload_json, created_at) VALUES (?, ?, ?, ?)",
                (stored.id, stored.job_id, stored.model_dump_json(), stored.created_at),
            )
            self._conn.commit()
        return stored

    def get_latest_blueprint(self) -> ArchitectureBlueprint | None:
        with self._lock:
            r = self._conn.execute(
                "SELECT payload_json FROM architecture_blueprints ORDER BY created_at DESC LIMIT 1"
            ).fetchone()
        return ArchitectureBlueprint.model_validate_json(r["payload_json"]) if r else None

    def save_report(self, report: ComplianceReport) -> ComplianceReport:
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO compliance_reports (id, job_id, version, payload_json, created_at) VALUES (?, ?, ?, ?, ?)",
                (report.id, report.job_id, report.version, report.model_dump_json(), report.created_at),
            )
            self._conn.commit()
        return report

    def get_report(self, report_id: str) -> ComplianceReport | None:
        with self._lock:
            r = self._conn.execute(
                "SELECT payload_json FROM compliance_reports WHERE id = ? LIMIT 1", (report_id,)
            ).fetchone()
        return ComplianceReport.model_validate_json(r["payload_json"]) if r else None

    def list_reports(self) -> list[ComplianceReport]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT payload_json FROM compliance_reports ORDER BY created_at DESC"
            ).fetchall()
        return [ComplianceReport.model_validate_json(r["payload_json"]) for r in rows]

    def save_amendment(self, amendment: AmendmentImpactRecord) -> AmendmentImpactRecord:
        stored = amendment.model_copy(
            update={
                "id": amendment.id or str(uuid.uuid4()),
                "created_at": amendment.created_at or utc_now_iso(),
            }
        )
        with self._lock:
            self._conn.execute(
                "INSERT INTO amendments (id, payload_json, created_at) VALUES (?, ?, ?)",
                (stored.id, stored.model_dump_json(), stored.created_at),
            )
            self._conn.commit()
        return stored

    def list_amendments(self) -> list[AmendmentImpactRecord]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT payload_json FROM amendments ORDER BY created_at DESC"
            ).fetchall()
        return [AmendmentImpactRecord.model_validate_json(r["payload_json"]) for r in rows]

    def save_agent_logs(self, job_id: str, logs: list[AgentExecutionLog]) -> None:
        with self._lock:
            for l in logs:
                self._conn.execute(
                    "INSERT INTO agent_execution_logs (id, job_id, payload_json, created_at) VALUES (?, ?, ?, ?)",
                    (str(uuid.uuid4()), job_id, l.model_dump_json(), l.timestamp or utc_now_iso()),
                )
            self._conn.commit()

    def list_agent_logs(self) -> list[AgentExecutionLog]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT payload_json FROM agent_execution_logs ORDER BY created_at DESC LIMIT 100"
            ).fetchall()
        return [AgentExecutionLog.model_validate_json(r["payload_json"]) for r in rows]


def build_repository(settings: Settings) -> LexGuardRepository:
    return SQLiteLexGuardRepository(settings.lexguard_db_path)
