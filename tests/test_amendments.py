from backend.schemas.models import AmendmentInjectRequest, AnalysisRunRequest


def test_amendment_simulator_preserves_original_and_versions_report(orchestrator_with_demo) -> None:
    # Run initial baseline assessment v1
    _, report_v1 = orchestrator_with_demo.run_analysis(
        AnalysisRunRequest(system_name="Amendment Test Platform")
    )
    assert report_v1 is not None
    assert report_v1.version == 1

    base_docs = [
        d for d in orchestrator_with_demo.repository.list_documents() if d.regulation_code == "ADSEA-2026"
    ]
    assert len(base_docs) == 1
    base_doc = orchestrator_with_demo.repository.get_document(base_docs[0].id)
    assert base_doc is not None
    original_text_before = base_doc.raw_text

    impact = orchestrator_with_demo.simulate_amendment(
        AmendmentInjectRequest(
            base_document_id=base_doc.id,
            section_number="Section 12(a)",
            previous_wording="erase all personal identifiers within 72 hours",
            new_wording="erase all personal identifiers within 24 hours and issue proof receipts",
            rerun_assessment=True,
            system_name="Amendment Test Platform",
        )
    )

    # Original corpus preserved untouched
    base_after = orchestrator_with_demo.repository.get_document(base_doc.id)
    assert base_after is not None
    assert base_after.raw_text == original_text_before
    assert base_after.is_simulated is False

    # Simulated document clearly labeled & new report version created
    all_docs = orchestrator_with_demo.repository.list_documents()
    sim_docs = [d for d in all_docs if d.is_simulated]
    assert len(sim_docs) == 1

    assert impact.is_simulated is True
    assert "Section 12(a)" in impact.modified_sections
    assert len(impact.new_obligations) >= 1
    assert len(impact.affected_conflicts) >= 1
    assert impact.report_version == 2

    reassessed = orchestrator_with_demo.repository.get_report(impact.reassessment_report_id)
    assert reassessed is not None
    assert reassessed.version == 2
    assert reassessed.parent_report_id == report_v1.id
    assert reassessed.is_simulated_amendment is True
