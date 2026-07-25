"""Learning-style session + lesson endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from config import STYLE_MODES
from services.lesson_service import advance_section, build_lesson, set_learning_style
from storage.file_store import get_pdf

router = APIRouter(prefix="/api/pdfs", tags=["lessons"])
styles_router = APIRouter(prefix="/api", tags=["lessons"])


class StyleBody(BaseModel):
    style_mode: str = Field(..., min_length=2)
    style_notes: str = ""


@styles_router.get("/styles")
def api_list_styles() -> dict:
    return {
        "styles": list(STYLE_MODES),
        "descriptions": {
            "song": "Learn as catchy song lyrics",
            "story": "Learn as a short story",
            "movie_scene": "Learn as a movie scene",
            "podcast": "Learn as a podcast script",
            "eli5": "Explain like I'm 5",
            "sports_commentary": "Sports-commentary energy",
            "custom": "Your own style notes",
        },
    }


@router.post("/{pdf_id}/session")
def api_set_session(pdf_id: str, body: StyleBody) -> dict:
    if not get_pdf(pdf_id):
        raise HTTPException(status_code=404, detail="PDF not found.")
    try:
        rec = set_learning_style(pdf_id, body.style_mode, body.style_notes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return rec.summary()


@router.get("/{pdf_id}/session")
def api_get_session(pdf_id: str) -> dict:
    pdf = get_pdf(pdf_id)
    if not pdf:
        raise HTTPException(status_code=404, detail="PDF not found.")
    return {
        "pdf_id": pdf_id,
        "style_mode": pdf.style_mode,
        "style_notes": pdf.style_notes,
        "section_index": pdf.section_index,
        "has_lesson": bool(pdf.lesson_cache and pdf.lesson_cache.get("transformed")),
    }


@router.get("/{pdf_id}/lesson")
def api_get_lesson(
    pdf_id: str,
    section: int | None = None,
    regenerate: bool = False,
) -> dict:
    if not get_pdf(pdf_id):
        raise HTTPException(status_code=404, detail="PDF not found.")
    try:
        return build_lesson(pdf_id, section_index=section, regenerate=regenerate)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Lesson failed: {exc}") from exc


@router.post("/{pdf_id}/lesson/next-section")
def api_next_section(pdf_id: str) -> dict:
    if not get_pdf(pdf_id):
        raise HTTPException(status_code=404, detail="PDF not found.")
    try:
        return advance_section(pdf_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Next section failed: {exc}") from exc
