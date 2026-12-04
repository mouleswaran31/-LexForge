import re
from typing import Any

from rank_bm25 import BM25Okapi

from backend.db.repository import LexGuardRepository
from backend.schemas.models import LegalChunk

TOKEN_RE = re.compile(r"[a-zA-Z0-9_\.\(\)§]+")


def tokenize(text: str) -> list[str]:
    return [tok.lower() for tok in TOKEN_RE.findall(text)]


class HybridLegalRetriever:
    """Hybrid BM25 + Gemini Embeddings cosine vector retriever with RRF fusion (SQLite-backed)."""

    def __init__(self, repository: LexGuardRepository, llm_client: Any | None = None) -> None:
        self.repository = repository
        self.llm_client = llm_client

    def retrieve(
        self,
        query: str,
        *,
        document_ids: list[str] | None = None,
        top_k: int = 12,
    ) -> tuple[list[LegalChunk], str]:
        chunks = self.repository.list_chunks(document_ids=document_ids or None)
        if not chunks:
            return [], "empty_corpus"

        tokenized_docs = [tokenize(f"{c.section_number} {c.section_title} {c.content}") for c in chunks]
        bm25 = BM25Okapi(tokenized_docs)
        bm25_scores = bm25.get_scores(tokenize(query))

        ranked_bm25 = sorted(
            zip(chunks, bm25_scores),
            key=lambda pair: float(pair[1]),
            reverse=True,
        )

        rrf_scores: dict[str, float] = {}
        chunk_by_id: dict[str, LegalChunk] = {c.id: c for c in chunks}
        for rank, (chunk, score) in enumerate(ranked_bm25[: max(top_k * 2, 10)], start=1):
            if float(score) >= 0:
                rrf_scores[chunk.id] = rrf_scores.get(chunk.id, 0.0) + (1.0 / (50 + rank))

        method = "bm25_lexical"
        query_embedding: list[float] | None = None
        if self.llm_client is not None and getattr(self.llm_client, "is_configured", False):
            try:
                query_embedding = self.llm_client.embed_text(query)
            except Exception:
                query_embedding = None

        if query_embedding:
            vec_hits = self.repository.search_chunks_vector(
                query_embedding,
                top_k=max(top_k * 2, 10),
                document_ids=document_ids or None,
            )
            if vec_hits:
                method = "hybrid_bm25_sqlite_vector_rrf"
                for rank, hit in enumerate(vec_hits, start=1):
                    chunk_by_id.setdefault(hit.id, hit)
                    rrf_scores[hit.id] = rrf_scores.get(hit.id, 0.0) + (1.0 / (50 + rank))

        ordered_ids = sorted(rrf_scores.keys(), key=lambda cid: rrf_scores[cid], reverse=True)
        selected: list[LegalChunk] = []
        for cid in ordered_ids[:top_k]:
            c = chunk_by_id[cid]
            selected.append(c.model_copy(update={"retrieval_score": round(rrf_scores[cid], 6)}))

        if not selected:
            selected = chunks[:top_k]

        return selected, method
