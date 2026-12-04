from backend.db.repository import LexGuardRepository
from backend.llm.gemini_client import LLMClientProtocol
from backend.processing.retriever import HybridLegalRetriever
from backend.schemas.models import RetrievalAgentInput, RetrievalAgentOutput


class RetrievalAgent:
    """Agent 1: Hybrid BM25 + Gemini Embedding cosine statutory section retrieval."""

    name = "Retrieval Agent"
    role = "Hybrid BM25 & Gemini embedding vector statutory chunk retrieval"
    input_schema = RetrievalAgentInput
    output_schema = RetrievalAgentOutput

    def __init__(self, repository: LexGuardRepository, llm_client: LLMClientProtocol | None = None) -> None:
        self.retriever = HybridLegalRetriever(repository=repository, llm_client=llm_client)

    def run(self, payload: RetrievalAgentInput) -> RetrievalAgentOutput:
        chunks, method = self.retriever.retrieve(
            payload.query,
            document_ids=payload.document_ids or None,
            top_k=payload.top_k,
        )
        return RetrievalAgentOutput(
            query=payload.query,
            retrieved_chunks=chunks,
            retrieval_method=method,
        )
