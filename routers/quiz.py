"""Quiz modal endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from services.quiz_service import answer_question, next_question, public_history
from storage.file_store import get_pdf

router = APIRouter(prefix="/api/pdfs", tags=["quiz"])


class AnswerBody(BaseModel):
    attempt_id: str = Field(..., min_length=8)
    answer: str = Field(..., min_length=1)


@router.post("/{pdf_id}/quiz/next")
def api_quiz_next(pdf_id: str) -> dict:
    if not get_pdf(pdf_id):
        raise HTTPException(status_code=404, detail="PDF not found.")
    try:
        return next_question(pdf_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Quiz question failed: {exc}") from exc


@router.post("/{pdf_id}/quiz/answer")
def api_quiz_answer(pdf_id: str, body: AnswerBody) -> dict:
    if not get_pdf(pdf_id):
        raise HTTPException(status_code=404, detail="PDF not found.")
    try:
        return answer_question(pdf_id, body.attempt_id, body.answer)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Grading failed: {exc}") from exc


@router.get("/{pdf_id}/quiz/history")
def api_quiz_history(pdf_id: str) -> dict:
    if not get_pdf(pdf_id):
        raise HTTPException(status_code=404, detail="PDF not found.")
    return {"pdf_id": pdf_id, "history": public_history(pdf_id)}
