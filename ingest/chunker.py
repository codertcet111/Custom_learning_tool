"""Simple character chunker for local RAG indexing."""

from __future__ import annotations

from dataclasses import dataclass

from config import CHUNK_OVERLAP, CHUNK_SIZE


@dataclass
class TextChunk:
    chunk_index: int
    text: str
    page: int | None = None


def _chunk_plain(
    text: str,
    *,
    chunk_size: int,
    overlap: int,
    page: int | None,
    start_index: int,
) -> list[TextChunk]:
    normalized = " ".join(text.split())
    if not normalized:
        return []

    chunks: list[TextChunk] = []
    start = 0
    index = start_index
    length = len(normalized)

    while start < length:
        end = min(start + chunk_size, length)
        if end < length:
            window = normalized[start:end]
            split_at = max(window.rfind(". "), window.rfind(" "))
            if split_at > chunk_size * 0.4:
                end = start + split_at + 1

        piece = normalized[start:end].strip()
        if piece:
            chunks.append(TextChunk(chunk_index=index, text=piece, page=page))
            index += 1

        if end >= length:
            break
        start = max(0, end - overlap)

    return chunks


def chunk_text(
    text: str,
    *,
    chunk_size: int | None = None,
    overlap: int | None = None,
) -> list[TextChunk]:
    size = CHUNK_SIZE if chunk_size is None else chunk_size
    ov = CHUNK_OVERLAP if overlap is None else overlap
    if size <= 0:
        raise ValueError("chunk_size must be positive")
    if ov < 0 or ov >= size:
        raise ValueError("overlap must be >= 0 and < chunk_size")
    return _chunk_plain(text, chunk_size=size, overlap=ov, page=None, start_index=0)


def chunk_pages(
    page_texts: list[str],
    *,
    chunk_size: int | None = None,
    overlap: int | None = None,
) -> list[TextChunk]:
    """Chunk each page separately so metadata keeps a reliable page number."""
    size = CHUNK_SIZE if chunk_size is None else chunk_size
    ov = CHUNK_OVERLAP if overlap is None else overlap
    if size <= 0:
        raise ValueError("chunk_size must be positive")
    if ov < 0 or ov >= size:
        raise ValueError("overlap must be >= 0 and < chunk_size")

    all_chunks: list[TextChunk] = []
    for page_num, page_text in enumerate(page_texts, start=1):
        page_chunks = _chunk_plain(
            page_text,
            chunk_size=size,
            overlap=ov,
            page=page_num,
            start_index=len(all_chunks),
        )
        all_chunks.extend(page_chunks)
    return all_chunks
