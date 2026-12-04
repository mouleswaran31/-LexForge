from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.config import Settings, get_settings
from backend.db.repository import LexGuardRepository, build_repository
from backend.llm.gemini_client import GeminiClient, GeminiNotConfiguredError, LLMClientProtocol
from backend.orchestrator import LexGuardOrchestrator
from backend.schemas.models import (
    LEGAL_DISCLAIMER,
    AmendmentInjectRequest,
    AnalysisRunRequest,
)


def _error_json(status_code: int, code: str, message: str, details: Any = None) -> JSONResponse:
    payload: dict[str, Any] = {"error": {"code": code, "message": message}}
    if details is not None:
        payload["error"]["details"] = details
    return JSONResponse(status_code=status_code, content=payload)


def create_app(
    *,
    settings_override: Settings | None = None,
    repository_override: LexGuardRepository | None = None,
    llm_override: LLMClientProtocol | None = None,
) -> FastAPI:
    settings = settings_override or get_settings()
    repository = repository_override or build_repository(settings)
    llm_client = llm_override or GeminiClient(settings)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        application.state.settings = settings
        application.state.repository = repository
        application.state.llm_client = llm_client
        yield

    app = FastAPI(
        title="LexGuard AI — Compliance Engineering API",
        version="0.1.0",
        description="Custom 6-agent Python compliance engineering system (no Google ADK, no Cloud Run).",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.repository = repository
    app.state.llm_client = llm_client

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list(),
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Accept"],
    )

    @app.exception_handler(RequestValidationError)
    async def _validation_handler(_req: Request, exc: RequestValidationError) -> JSONResponse:
        return _error_json(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "validation_error",
            "Request failed Pydantic validation.",
            details=exc.errors(),
        )

    @app.exception_handler(HTTPException)
    async def _http_handler(_req: Request, exc: HTTPException) -> JSONResponse:
        if isinstance(exc.detail, dict) and "code" in exc.detail:
            return _error_json(exc.status_code, str(exc.detail["code"]), str(exc.detail.get("message", "")))
        return _error_json(exc.status_code, "http_error", str(exc.detail))

    def get_orchestrator(request: Request) -> LexGuardOrchestrator:
        return LexGuardOrchestrator(
            settings=request.app.state.settings,
            repository=request.app.state.repository,
            llm_client=request.app.state.llm_client,
        )

    @app.get("/health")
    def health(request: Request) -> dict[str, Any]:
        cfg: Settings = request.app.state.settings
        repo: LexGuardRepository = request.app.state.repository
        llm: LLMClientProtocol = request.app.state.llm_client
        return {
            "status": "ok",
            "service": "lexguard-ai",
            "architecture": "custom-python-orchestrator",
            "adkUsed": False,
            "cloudRunRequired": False,
            "databaseMode": repo.mode_name(),
            "geminiConfigured": llm.is_configured,
            "geminiModel": cfg.gemini_model,
            "supabaseConfigured": cfg.supabase_configured,
            "disclaimer": LEGAL_DISCLAIMER,
        }

    @app.post("/api/documents/upload", status_code=status.HTTP_201_CREATED)
    async def upload_document(
        request: Request,
        file: UploadFile = File(...),
        title: str = Form(...),
        regulation_code: str = Form(...),
        jurisdiction: str = Form("General"),
        is_fictional_demo: bool = Form(False),
        orchestrator: LexGuardOrchestrator = Depends(get_orchestrator),
    ) -> dict[str, Any]:
        cfg: Settings = request.app.state.settings
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail={"code": "empty_file", "message": "Uploaded file is empty."})
        if len(content) > cfg.max_upload_bytes:
            raise HTTPException(
                status_code=413,
                detail={"code": "file_too_large", "message": f"File exceeds {cfg.max_upload_bytes} byte limit."},
            )
        try:
            doc = orchestrator.ingest_document(
                title=title.strip(),
                regulation_code=regulation_code.strip(),
                jurisdiction=jurisdiction.strip() or "General",
                filename=file.filename or "uploaded_statute.txt",
                file_bytes=content,
                is_fictional_demo=is_fictional_demo,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail={"code": "extraction_failed", "message": str(exc)}) from exc

        return {
            "data": {
                "id": doc.id,
                "title": doc.title,
                "regulation_code": doc.regulation_code,
                "jurisdiction": doc.jurisdiction,
                "page_count": doc.page_count,
                "chunk_count": len(doc.chunks),
                "is_fictional_demo": doc.is_fictional_demo,
                "created_at": doc.created_at,
            }
        }

    @app.post("/api/documents/demo-seed", status_code=status.HTTP_201_CREATED)
    def seed_demo_corpus(
        orchestrator: LexGuardOrchestrator = Depends(get_orchestrator),
    ) -> dict[str, Any]:
        docs = orchestrator.load_fictional_demo_corpus()
        return {
            "data": {
                "loadedCount": len(docs),
                "documents": [{"id": d.id, "title": d.title, "regulation_code": d.regulation_code, "chunks": len(d.chunks)} for d in docs],
            }
        }

    @app.get("/api/documents")
    def list_documents(request: Request) -> dict[str, Any]:
        repo: LexGuardRepository = request.app.state.repository
        docs = repo.list_documents()
        chunks = repo.list_chunks()
        chunks_by_doc: dict[str, list[dict[str, Any]]] = {}
        for ch in chunks:
            chunks_by_doc.setdefault(ch.document_id, []).append(
                {
                    "id": ch.id,
                    "section_number": ch.section_number,
                    "section_title": ch.section_title,
                    "page_number": ch.page_number,
                    "content": ch.content,
                }
            )
        return {
            "data": [
                {**d.model_dump(), "chunks": chunks_by_doc.get(d.id, [])}
                for d in docs
            ]
        }

    @app.post("/api/analysis/run")
    def run_analysis(
        payload: AnalysisRunRequest,
        orchestrator: LexGuardOrchestrator = Depends(get_orchestrator),
    ) -> JSONResponse:
        if not payload.async_mode and not orchestrator.llm_client.is_configured:
            return _error_json(
                status.HTTP_503_SERVICE_UNAVAILABLE,
                "gemini_not_configured",
                "GOOGLE_API_KEY is not configured. Set GOOGLE_API_KEY on the server or run in async worker mode once configured.",
            )
        try:
            job, report = orchestrator.run_analysis(payload)
        except GeminiNotConfiguredError as exc:
            return _error_json(status.HTTP_503_SERVICE_UNAVAILABLE, "gemini_not_configured", str(exc))
        except ValueError as exc:
            return _error_json(status.HTTP_400_BAD_REQUEST, "invalid_corpus_state", str(exc))

        status_code = status.HTTP_202_ACCEPTED if payload.async_mode else status.HTTP_200_OK
        return JSONResponse(
            status_code=status_code,
            content={
                "data": {
                    "job": job.model_dump(),
                    "report": report.model_dump() if report else None,
                    "disclaimer": LEGAL_DISCLAIMER,
                }
            },
        )

    @app.get("/api/analysis/{analysis_id}")
    def get_analysis_status(analysis_id: str, request: Request) -> dict[str, Any]:
        repo: LexGuardRepository = request.app.state.repository
        job = repo.get_job(analysis_id)
        if not job:
            raise HTTPException(status_code=404, detail={"code": "job_not_found", "message": f"Analysis job '{analysis_id}' not found."})
        report = repo.get_report(job.report_id) if job.report_id else None
        return {"data": {"job": job.model_dump(), "report": report.model_dump() if report else None}}

    @app.get("/api/obligations")
    def list_obligations(
        request: Request,
        job_id: str | None = None,
        document_id: str | None = None,
        verification_status: str | None = None,
    ) -> dict[str, Any]:
        repo: LexGuardRepository = request.app.state.repository
        rows = repo.list_obligations(
            job_id=job_id,
            document_id=document_id,
            verification_status=verification_status,
        )
        return {"data": [r.model_dump() for r in rows]}

    @app.get("/api/conflicts")
    def list_conflicts(
        request: Request,
        job_id: str | None = None,
        classification: str | None = None,
        verification_status: str | None = None,
    ) -> dict[str, Any]:
        repo: LexGuardRepository = request.app.state.repository
        rows = repo.list_conflicts(
            job_id=job_id,
            classification=classification,
            verification_status=verification_status,
        )
        return {"data": [r.model_dump() for r in rows]}

    @app.post("/api/amendments/inject")
    def inject_amendment(
        payload: AmendmentInjectRequest,
        orchestrator: LexGuardOrchestrator = Depends(get_orchestrator),
    ) -> JSONResponse:
        try:
            impact = orchestrator.simulate_amendment(payload)
        except GeminiNotConfiguredError as exc:
            return _error_json(status.HTTP_503_SERVICE_UNAVAILABLE, "gemini_not_configured", str(exc))
        except LookupError as exc:
            return _error_json(status.HTTP_404_NOT_FOUND, "document_not_found", str(exc))
        return JSONResponse(
            status_code=status.HTTP_201_CREATED,
            content={"data": impact.model_dump(), "disclaimer": LEGAL_DISCLAIMER},
        )

    @app.get("/api/amendments/history")
    def amendment_history(request: Request) -> dict[str, Any]:
        repo: LexGuardRepository = request.app.state.repository
        return {"data": [a.model_dump() for a in repo.list_amendments()]}

    @app.get("/api/reports")
    def list_reports(request: Request) -> dict[str, Any]:
        repo: LexGuardRepository = request.app.state.repository
        return {"data": [r.model_dump() for r in repo.list_reports()]}

    @app.get("/api/reports/{report_id}")
    def get_report(report_id: str, request: Request) -> dict[str, Any]:
        repo: LexGuardRepository = request.app.state.repository
        report = repo.get_report(report_id)
        if not report:
            raise HTTPException(status_code=404, detail={"code": "report_not_found", "message": f"Report '{report_id}' not found."})
        return {"data": report.model_dump()}

    @app.get("/api/agents/status")
    def agents_status(
        request: Request,
        orchestrator: LexGuardOrchestrator = Depends(get_orchestrator),
    ) -> dict[str, Any]:
        repo: LexGuardRepository = request.app.state.repository
        latest_bp = repo.get_latest_blueprint()
        jobs = repo.list_jobs()
        return {
            "data": {
                "agents": [a.model_dump() for a in orchestrator.get_agents_status()],
                "latestBlueprint": latest_bp.model_dump() if latest_bp else None,
                "recentJobs": [j.model_dump() for j in jobs[:10]],
            }
        }

    return app


app = create_app()
