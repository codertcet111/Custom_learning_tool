"""Learning-style session + lesson generation."""

from __future__ import annotations

from typing import Any

from agents.transformer import transform_lesson
from config import LESSON_SECTION_CHARS, STYLE_MODES
from rag.retriever import retrieve
from storage.file_store import (
    PdfRecord,
    append_history,
    get_pdf,
    update_session,
)


def _section_excerpt(text: str, section_index: int, size: int) -> tuple[str, bool]:
    if not text:
        return "", False
    start = section_index * size
    if start >= len(text):
        # Clamp to last section.
        last_start = max(0, ((len(text) - 1) // size) * size)
        start = last_start
    end = min(len(text), start + size)
    excerpt = text[start:end].strip()
    has_more = end < len(text)
    return excerpt, has_more


def set_learning_style(
    pdf_id: str,
    style_mode: str,
    style_notes: str = "",
) -> PdfRecord:
    pdf = get_pdf(pdf_id)
    if not pdf:
        raise FileNotFoundError("PDF not found")
    mode = (style_mode or "").strip().lower()
    if mode not in STYLE_MODES:
        raise ValueError(
            f"Invalid style_mode. Choose one of: {', '.join(STYLE_MODES)}"
        )
    notes = (style_notes or "").strip()
    if mode == "custom" and not notes:
        raise ValueError("style_notes are required when style_mode is 'custom'.")

    rec = update_session(
        pdf_id,
        style_mode=mode,
        style_notes=notes,
        section_index=0,
        clear_lesson=True,
    )
    append_history(
        pdf_id,
        {
            "type": "style_selected",
            "style_mode": mode,
            "style_notes": notes,
        },
    )
    return rec


def build_lesson(
    pdf_id: str,
    *,
    section_index: int | None = None,
    regenerate: bool = False,
) -> dict[str, Any]:
    pdf = get_pdf(pdf_id)
    if not pdf:
        raise FileNotFoundError("PDF not found")
    if not pdf.style_mode:
        raise ValueError("Choose a learning style before generating a lesson.")

    idx = pdf.section_index if section_index is None else max(0, int(section_index))
    cache = pdf.lesson_cache or {}
    cache_hit = (
        not regenerate
        and cache.get("style_mode") == pdf.style_mode
        and int(cache.get("section_index", -1)) == idx
        and cache.get("transformed")
        and cache.get("original_excerpt")
    )
    if cache_hit:
        return {
            "pdf_id": pdf_id,
            "style_mode": pdf.style_mode,
            "style_notes": pdf.style_notes,
            "section_index": idx,
            "original_excerpt": cache["original_excerpt"],
            "transformed": cache["transformed"],
            "has_more_sections": bool(cache.get("has_more_sections")),
            "cached": True,
            "rag_chunks_used": cache.get("rag_chunks_used", 0),
        }

    excerpt, has_more = _section_excerpt(pdf.original_text, idx, LESSON_SECTION_CHARS)
    if not excerpt:
        raise ValueError("No text available for this lesson section.")

    query = excerpt[:240]
    hits = retrieve(pdf_id, query, top_k=4)
    rag_context = "\n\n".join(h.text for h in hits) if hits else excerpt

    transformed = transform_lesson(
        excerpt=excerpt,
        rag_context=rag_context,
        style_mode=pdf.style_mode,
        style_notes=pdf.style_notes,
    )

    lesson_cache = {
        "section_index": idx,
        "style_mode": pdf.style_mode,
        "style_notes": pdf.style_notes,
        "original_excerpt": excerpt,
        "transformed": transformed,
        "has_more_sections": has_more,
        "rag_chunks_used": len(hits),
    }
    update_session(
        pdf_id,
        section_index=idx,
        lesson_cache=lesson_cache,
    )
    append_history(
        pdf_id,
        {
            "type": "lesson_generated",
            "section_index": idx,
            "style_mode": pdf.style_mode,
            "rag_chunks_used": len(hits),
        },
    )
    return {
        "pdf_id": pdf_id,
        "style_mode": pdf.style_mode,
        "style_notes": pdf.style_notes,
        "section_index": idx,
        "original_excerpt": excerpt,
        "transformed": transformed,
        "has_more_sections": has_more,
        "cached": False,
        "rag_chunks_used": len(hits),
    }


def advance_section(pdf_id: str) -> dict[str, Any]:
    pdf = get_pdf(pdf_id)
    if not pdf:
        raise FileNotFoundError("PDF not found")
    next_idx = int(pdf.section_index or 0) + 1
    start = next_idx * LESSON_SECTION_CHARS
    if start >= len(pdf.original_text):
        raise ValueError("No further sections in this PDF (demo window).")
    update_session(pdf_id, section_index=next_idx, clear_lesson=True)
    return build_lesson(pdf_id, section_index=next_idx, regenerate=True)
