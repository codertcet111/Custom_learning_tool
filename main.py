"""
Custom Learning Tool — FastAPI entrypoint.

Phases 1–4: upload + folder store + Chroma RAG + learning styles + quiz loop.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from config import (
    GROQ_MODEL,
    MAX_PDF_PAGES,
    STORE_DIR,
    VECTOR_DB_DIR,
    ensure_data_dirs,
    groq_configured,
)
from rag.store import collection_count
from routers.lessons import router as lessons_router
from routers.lessons import styles_router
from routers.pdfs import router as pdfs_router
from routers.quiz import router as quiz_router
from storage.file_store import init_store

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_data_dirs()
    init_store()
    yield


app = FastAPI(
    title="Custom Learning Tool",
    version="0.3.0",
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.include_router(styles_router)
app.include_router(pdfs_router)
app.include_router(lessons_router)
app.include_router(quiz_router)


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "service": "custom-learning-tool",
        "phase": 3,
        "groq_configured": groq_configured(),
        "model": GROQ_MODEL,
        "store_dir": str(STORE_DIR),
        "vector_db_dir": str(VECTOR_DB_DIR),
        "storage": "folder+chroma",
        "max_pdf_pages": MAX_PDF_PAGES,
        "vector_chunks": collection_count(),
    }
