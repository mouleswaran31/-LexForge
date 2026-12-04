from backend.data.demo_corpus import build_pdf_bytes_from_pages
from backend.processing.pdf_extractor import extract_document_chunks
from backend.processing.retriever import HybridLegalRetriever


def test_pymupdf_extracts_sections_and_page_numbers() -> None:
    pdf_bytes = build_pdf_bytes_from_pages(
        [
            "Section 10(a): Data Minimization\nControllers shall collect only strictly necessary attributes.",
            "Section 15(b): Cross-Border Safeguards\nTransfers require adequacy or standard contractual clauses.",
        ]
    )
    full_text, page_count, chunks = extract_document_chunks(
        document_id="doc-pdf-1",
        file_bytes=pdf_bytes,
        filename="sample_statute.pdf",
    )
    assert page_count == 2
    assert "Data Minimization" in full_text
    assert len(chunks) == 2
    assert chunks[0].section_number == "Section 10(a)"
    assert chunks[0].page_number == 1
    assert chunks[1].section_number == "Section 15(b)"
    assert chunks[1].page_number == 2


def test_hybrid_retriever_ranks_relevant_statutory_sections(orchestrator_with_demo) -> None:
    retriever = HybridLegalRetriever(
        repository=orchestrator_with_demo.repository,
        llm_client=orchestrator_with_demo.llm_client,
    )
    chunks, method = retriever.retrieve("72 hours permanent erase personal identifiers", top_k=5)
    assert len(chunks) >= 1
    assert "hybrid_bm25" in method
    assert any("Section 12(a)" in c.section_number for c in chunks)
