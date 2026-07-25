"""Orchestrates PDF save → extract → SQLite → chunk → Chroma."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from config import UPLOAD_DIR, ensure_data_dirs
from db.repository import PdfRecord, insert_pdf
from ingest.chunker import chunk_pages
from ingest.pdf_loader import extract_pdf
from rag.store import index_chunks


@dataclass
class IngestResult:
    pdf: PdfRecord


def _title_from_filename(filename: str) -> str:
    stem = Path(filename).stem.replace("_", " ").replace("-", " ").strip()
    return stem or "Untitled PDF"


def ingest_pdf_file(filename: str, data: bytes) -> IngestResult:
    if not filename.lower().endswith(".pdf"):
        raise ValueError("Only PDF files are supported.")
    if not data:
        raise ValueError("Uploaded file is empty.")

    ensure_data_dirs()
    pdf_id = str(uuid4())
    safe_name = Path(filename).name
    storage_path = UPLOAD_DIR / f"{pdf_id}_{safe_name}"
    storage_path.write_bytes(data)

    try:
        extracted = extract_pdf(storage_path)
        chunks = chunk_pages(extracted.page_texts)
        if not chunks:
            raise ValueError("Could not create text chunks from this PDF.")

        chunk_count = index_chunks(pdf_id, chunks)
        pdf = insert_pdf(
            pdf_id=pdf_id,
            filename=safe_name,
            storage_path=str(storage_path),
            title=_title_from_filename(safe_name),
            original_text=extracted.text,
            page_count=extracted.page_count,
            pages_indexed=extracted.pages_indexed,
            chunk_count=chunk_count,
            truncated=extracted.truncated,
        )
        return IngestResult(pdf=pdf)
    except Exception:
        if storage_path.exists():
            storage_path.unlink(missing_ok=True)
        raise
