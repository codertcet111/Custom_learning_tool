"""PDF upload, listing, detail, and RAG search endpoints."""

from __future__ import annotations

from fastapi import APIRouter, File, HTTPException, Query, UploadFile

from config import PREVIEW_CHARS, RAG_TOP_K
from rag.retriever import retrieve
from rag.store import delete_pdf_chunks
from services.ingest_service import ingest_pdf_file
from services.quiz_service import public_history
from storage.file_store import delete_pdf, get_pdf, list_pdfs

router = APIRouter(prefix="/api/pdfs", tags=["pdfs"])


@router.get("")
def api_list_pdfs() -> list[dict]:
    return [p.summary() for p in list_pdfs()]


@router.post("")
async def api_upload_pdf(file: UploadFile = File(...)) -> dict:
    filename = file.filename or "document.pdf"
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only .pdf uploads are allowed.")

    data = await file.read()
    try:
        result = ingest_pdf_file(filename, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to ingest PDF: {exc}",
        ) from exc

    return result.pdf.detail(PREVIEW_CHARS)


@router.get("/{pdf_id}")
def api_get_pdf(
    pdf_id: str,
    include_full_text: bool = Query(False),
) -> dict:
    pdf = get_pdf(pdf_id)
    if not pdf:
        raise HTTPException(status_code=404, detail="PDF not found.")
    payload = pdf.detail(PREVIEW_CHARS)
    if not include_full_text:
        payload.pop("original_text", None)
    return payload


@router.get("/{pdf_id}/history")
def api_get_history(pdf_id: str) -> dict:
    pdf = get_pdf(pdf_id)
    if not pdf:
        raise HTTPException(status_code=404, detail="PDF not found.")
    return {"pdf_id": pdf_id, "history": public_history(pdf_id)}


@router.get("/{pdf_id}/search")
def api_search_pdf(
    pdf_id: str,
    q: str = Query(..., min_length=1, description="Natural-language RAG query"),
    top_k: int = Query(RAG_TOP_K, ge=1, le=20),
) -> dict:
    pdf = get_pdf(pdf_id)
    if not pdf:
        raise HTTPException(status_code=404, detail="PDF not found.")

    hits = retrieve(pdf_id, q, top_k=top_k)
    return {
        "pdf_id": pdf_id,
        "query": q,
        "top_k": top_k,
        "results": [h.as_dict() for h in hits],
    }


@router.delete("/{pdf_id}")
def api_delete_pdf(pdf_id: str) -> dict:
    pdf = get_pdf(pdf_id)
    if not pdf:
        raise HTTPException(status_code=404, detail="PDF not found.")

    delete_pdf_chunks(pdf_id)
    delete_pdf(pdf_id)
    return {"deleted": True, "id": pdf_id}
