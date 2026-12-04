from fastapi.testclient import TestClient

from backend.main import create_app
from backend.orchestrator import LexGuardOrchestrator
from backend.worker import process_once
from tests.conftest import MockLexGeminiClient


def test_full_api_lifecycle_and_worker_queue(test_settings, memory_repo) -> None:
    mock_llm = MockLexGeminiClient(memory_repo, include_fabricated=True)
    app = create_app(
        settings_override=test_settings,
        repository_override=memory_repo,
        llm_override=mock_llm,
    )
    client = TestClient(app)

    # 1. Health endpoint confirms zero ADK, zero Cloud Run, and zero Supabase
    h = client.get("/health")
    assert h.status_code == 200
    assert h.json()["adkUsed"] is False
    assert h.json()["cloudRunRequired"] is False
    assert h.json()["supabaseUsed"] is False

    # 2. Seed fictional demo corpus & upload custom text regulation
    demo = client.post("/api/documents/demo-seed")
    assert demo.status_code == 201
    assert demo.json()["data"]["loadedCount"] == 3

    upload = client.post(
        "/api/documents/upload",
        data={
            "title": "Custom Privacy Rule",
            "regulation_code": "CPR-2026",
            "jurisdiction": "Testland",
        },
        files={"file": ("cpr.txt", b"Section 1(a): Scope\nAll personal telemetry requires minimization.", "text/plain")},
    )
    assert upload.status_code == 201
    assert client.get("/api/documents").status_code == 200

    # 3. Run synchronous analysis via POST /api/analysis/run
    run_res = client.post(
        "/api/analysis/run",
        json={
            "system_name": "API Test System",
            "query": "Check erasure and retention conflicts.",
            "proposed_controls": [
                {
                    "component_name": "Bad Immutable Store",
                    "control_description": "Never delete user identity logs.",
                    "supports_erasure": False,
                    "immutable_append_only_pii": True,
                }
            ],
        },
    )
    assert run_res.status_code == 200
    job_id = run_res.json()["data"]["job"]["id"]
    report_id = run_res.json()["data"]["report"]["id"]

    # Mandatory rights guard blocks approval because erasure is disabled
    assert run_res.json()["data"]["report"]["architecture"]["approval_status"] == "BLOCKED"

    # 4. Inspect job, obligations, conflicts, reports, agent status
    assert client.get(f"/api/analysis/{job_id}").status_code == 200
    assert len(client.get("/api/obligations").json()["data"]) >= 4
    assert len(client.get("/api/conflicts").json()["data"]) >= 1
    assert client.get(f"/api/reports/{report_id}").status_code == 200
    assert len(client.get("/api/agents/status").json()["data"]["agents"]) == 6

    # 5. Queue async worker job (202 Accepted) and process via worker.process_once
    queued = client.post(
        "/api/analysis/run",
        json={"system_name": "Worker Queued System", "async_mode": True},
    )
    assert queued.status_code == 202
    q_job_id = queued.json()["data"]["job"]["id"]
    assert queued.json()["data"]["job"]["status"] == "queued"

    orch = LexGuardOrchestrator(settings=test_settings, repository=memory_repo, llm_client=mock_llm)
    assert process_once(orch) is True
    assert client.get(f"/api/analysis/{q_job_id}").json()["data"]["job"]["status"] == "completed"

    # 6. Inject simulated amendment & check history
    docs = client.get("/api/documents").json()["data"]
    adsea = next(d for d in docs if d["regulation_code"] == "ADSEA-2026")
    amend = client.post(
        "/api/amendments/inject",
        json={
            "base_document_id": adsea["id"],
            "section_number": "Section 12(a)",
            "previous_wording": "erase within 72 hours",
            "new_wording": "erase within 24 hours",
        },
    )
    assert amend.status_code == 201
    assert len(client.get("/api/amendments/history").json()["data"]) == 1
