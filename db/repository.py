"""SQLite persistence for PDF metadata and original text."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from config import SQLITE_DB_PATH, ensure_data_dirs


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _connect() -> sqlite3.Connection:
    ensure_data_dirs()
    conn = sqlite3.connect(str(SQLITE_DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS pdfs (
                id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                storage_path TEXT NOT NULL,
                title TEXT NOT NULL,
                original_text TEXT NOT NULL,
                page_count INTEGER NOT NULL,
                pages_indexed INTEGER NOT NULL,
                chunk_count INTEGER NOT NULL,
                truncated INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


@dataclass
class PdfRecord:
    id: str
    filename: str
    storage_path: str
    title: str
    original_text: str
    page_count: int
    pages_indexed: int
    chunk_count: int
    truncated: bool
    created_at: str

    def summary(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "filename": self.filename,
            "title": self.title,
            "page_count": self.page_count,
            "pages_indexed": self.pages_indexed,
            "chunk_count": self.chunk_count,
            "truncated": self.truncated,
            "created_at": self.created_at,
            "char_count": len(self.original_text),
        }

    def detail(self, preview_chars: int) -> dict[str, Any]:
        text = self.original_text
        preview = text[:preview_chars]
        return {
            **self.summary(),
            "storage_path": self.storage_path,
            "original_preview": preview,
            "original_preview_truncated": len(text) > preview_chars,
            "original_text": text,
        }


def _row_to_pdf(row: sqlite3.Row) -> PdfRecord:
    return PdfRecord(
        id=row["id"],
        filename=row["filename"],
        storage_path=row["storage_path"],
        title=row["title"],
        original_text=row["original_text"],
        page_count=row["page_count"],
        pages_indexed=row["pages_indexed"],
        chunk_count=row["chunk_count"],
        truncated=bool(row["truncated"]),
        created_at=row["created_at"],
    )


def insert_pdf(
    *,
    pdf_id: str,
    filename: str,
    storage_path: str,
    title: str,
    original_text: str,
    page_count: int,
    pages_indexed: int,
    chunk_count: int,
    truncated: bool,
) -> PdfRecord:
    created_at = _now()
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO pdfs (
                id, filename, storage_path, title, original_text,
                page_count, pages_indexed, chunk_count, truncated, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                pdf_id,
                filename,
                storage_path,
                title,
                original_text,
                page_count,
                pages_indexed,
                chunk_count,
                1 if truncated else 0,
                created_at,
            ),
        )
        conn.commit()
    return PdfRecord(
        id=pdf_id,
        filename=filename,
        storage_path=storage_path,
        title=title,
        original_text=original_text,
        page_count=page_count,
        pages_indexed=pages_indexed,
        chunk_count=chunk_count,
        truncated=truncated,
        created_at=created_at,
    )


def list_pdfs() -> list[PdfRecord]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM pdfs ORDER BY created_at DESC"
        ).fetchall()
    return [_row_to_pdf(r) for r in rows]


def get_pdf(pdf_id: str) -> PdfRecord | None:
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM pdfs WHERE id = ?", (pdf_id,)
        ).fetchone()
    return _row_to_pdf(row) if row else None


def delete_pdf(pdf_id: str) -> bool:
    with _connect() as conn:
        cur = conn.execute("DELETE FROM pdfs WHERE id = ?", (pdf_id,))
        conn.commit()
        return cur.rowcount > 0
