"""
Folder-based demo storage (no SQL).

Layout per PDF:
  data/pdfs/{pdf_id}/
    meta.json          — metadata + learning session fields
    original.txt       — full extracted PDF text
    document.pdf       — uploaded binary
    history.json       — chat / quiz / lesson events
    pending_quiz.json  — server-only expected answers (never sent early)
"""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config import STORE_DIR, ensure_data_dirs

META_NAME = "meta.json"
TEXT_NAME = "original.txt"
PDF_NAME = "document.pdf"
HISTORY_NAME = "history.json"
PENDING_QUIZ_NAME = "pending_quiz.json"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def init_store() -> None:
    ensure_data_dirs()


def pdf_dir(pdf_id: str) -> Path:
    return STORE_DIR / pdf_id


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _read_meta(pdf_id: str) -> dict[str, Any]:
    return _read_json(pdf_dir(pdf_id) / META_NAME, {})


def _write_meta(pdf_id: str, meta: dict[str, Any]) -> None:
    _write_json(pdf_dir(pdf_id) / META_NAME, meta)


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
    style_mode: str | None = None
    style_notes: str = ""
    section_index: int = 0
    lesson_cache: dict[str, Any] | None = None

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
            "style_mode": self.style_mode,
            "style_notes": self.style_notes,
            "section_index": self.section_index,
            "has_lesson": bool(self.lesson_cache and self.lesson_cache.get("transformed")),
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
            "lesson_cache": self.lesson_cache,
        }


def _load_record(folder: Path) -> PdfRecord | None:
    meta_path = folder / META_NAME
    text_path = folder / TEXT_NAME
    if not meta_path.exists() or not text_path.exists():
        return None
    meta = _read_json(meta_path, {})
    original_text = text_path.read_text(encoding="utf-8")
    return PdfRecord(
        id=str(meta["id"]),
        filename=str(meta["filename"]),
        storage_path=str(folder / PDF_NAME),
        title=str(meta["title"]),
        original_text=original_text,
        page_count=int(meta["page_count"]),
        pages_indexed=int(meta["pages_indexed"]),
        chunk_count=int(meta["chunk_count"]),
        truncated=bool(meta.get("truncated", False)),
        created_at=str(meta["created_at"]),
        style_mode=meta.get("style_mode"),
        style_notes=str(meta.get("style_notes") or ""),
        section_index=int(meta.get("section_index") or 0),
        lesson_cache=meta.get("lesson_cache"),
    )


def insert_pdf(
    *,
    pdf_id: str,
    filename: str,
    pdf_bytes: bytes,
    title: str,
    original_text: str,
    page_count: int,
    pages_indexed: int,
    chunk_count: int,
    truncated: bool,
) -> PdfRecord:
    ensure_data_dirs()
    folder = pdf_dir(pdf_id)
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True, exist_ok=True)

    created_at = _now()
    (folder / PDF_NAME).write_bytes(pdf_bytes)
    (folder / TEXT_NAME).write_text(original_text, encoding="utf-8")
    _write_json(
        folder / META_NAME,
        {
            "id": pdf_id,
            "filename": filename,
            "title": title,
            "page_count": page_count,
            "pages_indexed": pages_indexed,
            "chunk_count": chunk_count,
            "truncated": truncated,
            "created_at": created_at,
            "style_mode": None,
            "style_notes": "",
            "section_index": 0,
            "lesson_cache": None,
        },
    )
    _write_json(folder / HISTORY_NAME, [])

    return PdfRecord(
        id=pdf_id,
        filename=filename,
        storage_path=str(folder / PDF_NAME),
        title=title,
        original_text=original_text,
        page_count=page_count,
        pages_indexed=pages_indexed,
        chunk_count=chunk_count,
        truncated=truncated,
        created_at=created_at,
    )


def list_pdfs() -> list[PdfRecord]:
    ensure_data_dirs()
    records: list[PdfRecord] = []
    for folder in STORE_DIR.iterdir():
        if not folder.is_dir():
            continue
        rec = _load_record(folder)
        if rec:
            records.append(rec)
    records.sort(key=lambda r: r.created_at, reverse=True)
    return records


def get_pdf(pdf_id: str) -> PdfRecord | None:
    return _load_record(pdf_dir(pdf_id))


def delete_pdf(pdf_id: str) -> bool:
    folder = pdf_dir(pdf_id)
    if not folder.exists():
        return False
    shutil.rmtree(folder)
    return True


def update_session(
    pdf_id: str,
    *,
    style_mode: str | None = None,
    style_notes: str | None = None,
    section_index: int | None = None,
    lesson_cache: dict[str, Any] | None = None,
    clear_lesson: bool = False,
) -> PdfRecord:
    folder = pdf_dir(pdf_id)
    if not folder.exists():
        raise FileNotFoundError(f"PDF folder not found: {pdf_id}")
    meta = _read_meta(pdf_id)
    if style_mode is not None:
        meta["style_mode"] = style_mode
    if style_notes is not None:
        meta["style_notes"] = style_notes
    if section_index is not None:
        meta["section_index"] = section_index
    if clear_lesson:
        meta["lesson_cache"] = None
    if lesson_cache is not None:
        meta["lesson_cache"] = lesson_cache
    meta["updated_at"] = _now()
    _write_meta(pdf_id, meta)
    rec = get_pdf(pdf_id)
    if not rec:
        raise FileNotFoundError(f"PDF folder not found: {pdf_id}")
    return rec


def get_history(pdf_id: str) -> list[dict[str, Any]]:
    path = pdf_dir(pdf_id) / HISTORY_NAME
    data = _read_json(path, [])
    return data if isinstance(data, list) else []


def append_history(pdf_id: str, event: dict[str, Any]) -> list[dict[str, Any]]:
    folder = pdf_dir(pdf_id)
    if not folder.exists():
        raise FileNotFoundError(f"PDF folder not found: {pdf_id}")
    history = get_history(pdf_id)
    entry = {"at": _now(), **event}
    history.append(entry)
    _write_json(folder / HISTORY_NAME, history)
    return history


def set_pending_quiz(pdf_id: str, payload: dict[str, Any] | None) -> None:
    path = pdf_dir(pdf_id) / PENDING_QUIZ_NAME
    if payload is None:
        if path.exists():
            path.unlink()
        return
    _write_json(path, payload)


def get_pending_quiz(pdf_id: str) -> dict[str, Any] | None:
    path = pdf_dir(pdf_id) / PENDING_QUIZ_NAME
    data = _read_json(path, None)
    return data if isinstance(data, dict) else None
