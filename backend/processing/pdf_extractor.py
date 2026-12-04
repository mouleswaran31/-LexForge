import re
import uuid
from typing import Tuple

import pymupdf  # PyMuPDF

from backend.schemas.models import LegalChunk

SECTION_HEADING_RE = re.compile(
    r"^\s*((?:Section|Sec\.|Article|Art\.|§)\s*[A-Za-z0-9]+(?:\.[A-Za-z0-9]+)*(?:\([A-Za-z0-9]+\))*)(?:\s*[:\-–—]?\s*(.*))?$",
    re.IGNORECASE,
)


def _split_page_into_sections(
    page_text: str,
    *,
    page_number: int,
    document_id: str,
    start_chunk_index: int,
    default_section: str,
) -> Tuple[list[LegalChunk], str]:
    """Parse a single page into section-anchored chunks retaining page numbers & offsets."""
    lines = page_text.splitlines()
    chunks: list[LegalChunk] = []
    current_section = default_section
    current_title = ""
    buffer_lines: list[str] = []
    char_cursor = 0
    block_start = 0

    def _flush() -> None:
        nonlocal start_chunk_index
        text = "\n".join(buffer_lines).strip()
        if not text:
            return
        chunks.append(
            LegalChunk(
                id=str(uuid.uuid4()),
                document_id=document_id,
                chunk_index=start_chunk_index,
                section_number=current_section,
                section_title=current_title,
                page_number=page_number,
                char_start=block_start,
                char_end=block_start + len(text),
                content=text,
            )
        )
        start_chunk_index += 1

    for line in lines:
        match = SECTION_HEADING_RE.match(line.strip())
        if match:
            if buffer_lines:
                _flush()
                buffer_lines = []
            current_section = match.group(1).strip()
            current_title = (match.group(2) or "").strip()
            block_start = char_cursor
        buffer_lines.append(line)
        char_cursor += len(line) + 1

    if buffer_lines:
        _flush()

    return chunks, current_section


def extract_document_chunks(
    *,
    document_id: str,
    file_bytes: bytes,
    filename: str,
) -> Tuple[str, int, list[LegalChunk]]:
    """Extract verbatim text & page/section chunks from PDF (via PyMuPDF) or plain text."""
    lowered = filename.lower()
    all_chunks: list[LegalChunk] = []
    page_texts: list[str] = []
    current_section = "Section 1"
    chunk_index = 0

    if lowered.endswith(".pdf") or file_bytes.startswith(b"%PDF"):
        with pymupdf.open(stream=file_bytes, filetype="pdf") as pdf_doc:
            page_count = max(1, len(pdf_doc))
            for idx, page in enumerate(pdf_doc, start=1):
                raw_page = page.get_text("text") or ""
                normalized = raw_page.replace("\r\n", "\n").strip()
                page_texts.append(normalized)
                if normalized:
                    page_chunks, current_section = _split_page_into_sections(
                        normalized,
                        page_number=idx,
                        document_id=document_id,
                        start_chunk_index=chunk_index,
                        default_section=current_section,
                    )
                    all_chunks.extend(page_chunks)
                    chunk_index += len(page_chunks)
        full_text = "\n\n".join(page_texts).strip()
        return full_text, page_count, all_chunks

    decoded = file_bytes.decode("utf-8", errors="replace").replace("\r\n", "\n")
    pages = decoded.split("\f") if "\f" in decoded else [decoded]
    page_count = max(1, len(pages))
    for idx, page_body in enumerate(pages, start=1):
        normalized = page_body.strip()
        if not normalized:
            continue
        page_chunks, current_section = _split_page_into_sections(
            normalized,
            page_number=idx,
            document_id=document_id,
            start_chunk_index=chunk_index,
            default_section=current_section,
        )
        all_chunks.extend(page_chunks)
        chunk_index += len(page_chunks)

    return decoded.strip(), page_count, all_chunks
