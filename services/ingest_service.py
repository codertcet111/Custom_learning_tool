"""Orchestrates PDF save → extract → folder store → chunk → Chroma."""

from __future__ import annotations

import tempfile
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from config import ensure_data_dirs
from ingest.chunker import chunk_pages
from ingest.pdf_loader import extract_pdf
from rag.store import delete_pdf_chunks, index_chunks
from storage.file_store import PdfRecord, delete_pdf, insert_pdf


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

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(data)
        tmp_path = Path(tmp.name)

    try:
        extracted = extract_pdf(tmp_path)
        chunks = chunk_pages(extracted.page_texts)
        if not chunks:
            raise ValueError("Could not create text chunks from this PDF.")

        chunk_count = index_chunks(pdf_id, chunks)
        try:
            pdf = insert_pdf(
                pdf_id=pdf_id,
                filename=safe_name,
                pdf_bytes=data,
                title=_title_from_filename(safe_name),
                original_text=extracted.text,
                page_count=extracted.page_count,
                pages_indexed=extracted.pages_indexed,
                chunk_count=chunk_count,
                truncated=extracted.truncated,
            )
        except Exception:
            delete_pdf_chunks(pdf_id)
            delete_pdf(pdf_id)
            raise
        return IngestResult(pdf=pdf)
    finally:
        tmp_path.unlink(missing_ok=True)
