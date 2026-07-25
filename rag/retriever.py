"""RAG retrieval over the local Chroma store."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from config import RAG_TOP_K
from rag.store import get_collection


@dataclass
class RetrievedChunk:
    chunk_index: int
    text: str
    page: int | None
    distance: float | None
    pdf_id: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "chunk_index": self.chunk_index,
            "text": self.text,
            "page": self.page,
            "distance": self.distance,
            "pdf_id": self.pdf_id,
        }


def retrieve(
    pdf_id: str,
    query: str,
    *,
    top_k: int | None = None,
) -> list[RetrievedChunk]:
    q = query.strip()
    if not q:
        return []

    k = RAG_TOP_K if top_k is None else top_k
    collection = get_collection()
    result = collection.query(
        query_texts=[q],
        n_results=k,
        where={"pdf_id": {"$eq": pdf_id}},
        include=["documents", "metadatas", "distances"],
    )

    documents = (result.get("documents") or [[]])[0]
    metadatas = (result.get("metadatas") or [[]])[0]
    distances = (result.get("distances") or [[]])[0]

    chunks: list[RetrievedChunk] = []
    for doc, meta, dist in zip(documents, metadatas, distances):
        if doc is None:
            continue
        meta = meta or {}
        page_val = meta.get("page")
        page = None if page_val in (None, -1) else int(page_val)
        chunks.append(
            RetrievedChunk(
                chunk_index=int(meta.get("chunk_index", -1)),
                text=doc,
                page=page,
                distance=float(dist) if dist is not None else None,
                pdf_id=str(meta.get("pdf_id", pdf_id)),
            )
        )
    return chunks
