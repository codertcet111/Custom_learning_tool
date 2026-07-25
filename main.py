"""
Custom Learning Tool — FastAPI entrypoint.

Phase 1: PDF upload, SQLite original-text store, local Chroma RAG.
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
    SQLITE_DB_PATH,
    UPLOAD_DIR,
    VECTOR_DB_DIR,
    ensure_data_dirs,
    groq_configured,
)
from db.repository import init_db
from rag.store import collection_count
from routers.pdfs import router as pdfs_router

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_data_dirs()
    init_db()
    yield


app = FastAPI(
    title="Custom Learning Tool",
    version="0.2.0",
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.include_router(pdfs_router)


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "service": "custom-learning-tool",
        "phase": 1,
        "groq_configured": groq_configured(),
        "model": GROQ_MODEL,
        "upload_dir": str(UPLOAD_DIR),
        "vector_db_dir": str(VECTOR_DB_DIR),
        "sqlite_db": str(SQLITE_DB_PATH),
        "max_pdf_pages": MAX_PDF_PAGES,
        "vector_chunks": collection_count(),
    }
