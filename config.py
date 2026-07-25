"""App configuration loaded from environment (.env)."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT_DIR = Path(__file__).resolve().parent

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", str(ROOT_DIR / "data" / "uploads")))
VECTOR_DB_DIR = Path(os.getenv("VECTOR_DB_DIR", str(ROOT_DIR / "data" / "vectordb")))
SQLITE_DB_PATH = Path(os.getenv("SQLITE_DB_PATH", str(ROOT_DIR / "data" / "app.db")))

# Demo guardrail: only index the first N pages of large PDFs.
MAX_PDF_PAGES = int(os.getenv("MAX_PDF_PAGES", "15"))

# Character-based chunking (simple + predictable for prototype).
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "900"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "150"))

# RAG defaults
RAG_TOP_K = int(os.getenv("RAG_TOP_K", "4"))
CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "pdf_chunks")

PREVIEW_CHARS = int(os.getenv("PREVIEW_CHARS", "1200"))


def ensure_data_dirs() -> None:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    VECTOR_DB_DIR.mkdir(parents=True, exist_ok=True)
    SQLITE_DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def groq_configured() -> bool:
    return bool(GROQ_API_KEY) and GROQ_API_KEY != "your_groq_key_here"
