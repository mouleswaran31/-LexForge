"""External background worker for long-running Supabase-queued LexGuard AI analyses."""

import time

from backend.config import get_settings
from backend.db.repository import build_repository
from backend.llm.gemini_client import GeminiClient
from backend.orchestrator import LexGuardOrchestrator
from backend.schemas.models import AnalysisRunRequest


def process_once(orchestrator: LexGuardOrchestrator) -> bool:
    job = orchestrator.repository.claim_next_queued_job()
    if job is None:
        return False
    req = AnalysisRunRequest.model_validate(job.scope)
    orchestrator.execute_job(job.id, req)
    return True


def run_worker_loop(poll_interval_seconds: float = 3.0) -> None:
    settings = get_settings()
    repo = build_repository(settings)
    llm = GeminiClient(settings)
    orchestrator = LexGuardOrchestrator(settings=settings, repository=repo, llm_client=llm)
    print(f"[LexGuard Worker] Started in {repo.mode_name()} mode. Polling queued jobs...")
    while True:
        processed = False
        try:
            processed = process_once(orchestrator)
        except Exception as exc:
            print(f"[LexGuard Worker] Job failed: {exc}")
        if not processed:
            time.sleep(poll_interval_seconds)


if __name__ == "__main__":
    run_worker_loop()
