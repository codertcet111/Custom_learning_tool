"""Local Chroma vector store for PDF chunks."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

import chromadb
from chromadb.utils import embedding_functions

from config import CHROMA_COLLECTION, VECTOR_DB_DIR, ensure_data_dirs
from ingest.chunker import TextChunk


@lru_cache(maxsize=1)
def _embedding_fn() -> Any:
    # Chroma's default ONNX MiniLM — no separate sentence-transformers load required.
    return embedding_functions.DefaultEmbeddingFunction()


@lru_cache(maxsize=1)
def get_client() -> chromadb.PersistentClient:
    ensure_data_dirs()
    return chromadb.PersistentClient(path=str(VECTOR_DB_DIR))


def get_collection() -> Any:
    return get_client().get_or_create_collection(
        name=CHROMA_COLLECTION,
        embedding_function=_embedding_fn(),
        metadata={"hnsw:space": "cosine"},
    )


def index_chunks(pdf_id: str, chunks: list[TextChunk]) -> int:
    """Upsert chunks for a PDF. Returns number of chunks indexed."""
    if not chunks:
        return 0

    collection = get_collection()
    # Replace any prior vectors for this pdf_id (re-upload safety).
    delete_pdf_chunks(pdf_id)

    ids = [f"{pdf_id}:{c.chunk_index}" for c in chunks]
    documents = [c.text for c in chunks]
    metadatas: list[dict[str, Any]] = [
        {
            "pdf_id": pdf_id,
            "chunk_index": c.chunk_index,
            "page": c.page if c.page is not None else -1,
        }
        for c in chunks
    ]

    # Chroma prefers modest batch sizes.
    batch = 64
    for i in range(0, len(ids), batch):
        collection.add(
            ids=ids[i : i + batch],
            documents=documents[i : i + batch],
            metadatas=metadatas[i : i + batch],
        )
    return len(chunks)


def delete_pdf_chunks(pdf_id: str) -> None:
    collection = get_collection()
    try:
        collection.delete(where={"pdf_id": {"$eq": pdf_id}})
    except Exception:
        # Collection may be empty / no matching ids on first ingest.
        pass


def collection_count() -> int:
    try:
        return int(get_collection().count())
    except Exception:
        return 0
