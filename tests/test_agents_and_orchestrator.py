from backend.schemas.models import AnalysisRunRequest, ProposedControlInput


def test_full_six_stage_orchestration_and_citation_filtering(orchestrator_with_demo) -> None:
    req = AnalysisRunRequest(
        system_name="LexGuard Demo Ledger",
        query="Analyze erasure, breach notification, consent, and 7-year retention conflicts.",
        proposed_controls=[
            ProposedControlInput(
                component_name="Compliant Tokenized Vault",
                control_description="KMS key-shredding supports erasure and 24h breach alerts.",
                supports_erasure=True,
                breach_notification_hours=24,
                explicit_consent_required=True,
            )
        ],
    )
    job, report = orchestrator_with_demo.run_analysis(req)

    assert job.status == "completed"
    assert job.progress_pct == 100
    assert report is not None
    assert len(report.agent_logs) == 5
    # 4 genuine obligations verified, 1 fabricated Section 99(z) claim rejected as UNVERIFIED
    assert len(report.verified_obligations) == 4
    assert len(report.unverified_obligations) == 1
    assert report.unverified_obligations[0].verification_status == "UNVERIFIED"
    assert report.unverified_obligations[0].section_number == "Section 99(z)"

    # Conflicts classified & verified
    classifications = {c.classification for c in report.conflicts}
    assert "direct_conflict" in classifications
    assert "implementation_difficulty" in classifications
    assert all(c.evidence_verification_status == "VERIFIED" for c in report.conflicts)
    assert report.architecture.approval_status == "APPROVED"
    assert "NOT FORMAL LEGAL COUNSEL" in report.disclaimer


def test_orchestrator_halts_and_logs_on_missing_corpus(test_settings, memory_repo) -> None:
    from backend.orchestrator import LexGuardOrchestrator
    from tests.conftest import MockLexGeminiClient
    import pytest

    empty_orch = LexGuardOrchestrator(
        settings=test_settings,
        repository=memory_repo,
        llm_client=MockLexGeminiClient(memory_repo),
    )
    with pytest.raises(ValueError, match="No documents exist"):
        empty_orch.run_analysis(AnalysisRunRequest(system_name="Empty Test"))

    jobs = memory_repo.list_jobs()
    assert len(jobs) == 1
    assert jobs[0].status == "failed"
    assert any(l.status == "failed" for l in jobs[0].agent_logs)
