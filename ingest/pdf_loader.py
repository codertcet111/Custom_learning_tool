"""PDF text extraction with a demo page-cap guardrail."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

from config import MAX_PDF_PAGES


@dataclass
class ExtractedPdf:
    text: str
    page_count: int
    pages_indexed: int
    truncated: bool
    page_texts: list[str]


def extract_pdf(path: Path, max_pages: int | None = None) -> ExtractedPdf:
    """Extract text from a PDF, optionally limiting pages for the prototype."""
    limit = MAX_PDF_PAGES if max_pages is None else max_pages
    reader = PdfReader(str(path))
    page_count = len(reader.pages)
    pages_indexed = min(page_count, limit)
    truncated = page_count > pages_indexed

    page_texts: list[str] = []
    parts: list[str] = []
    for i in range(pages_indexed):
        raw = reader.pages[i].extract_text() or ""
        cleaned = "\n".join(line.strip() for line in raw.splitlines()).strip()
        page_texts.append(cleaned)
        if cleaned:
            parts.append(f"[Page {i + 1}]\n{cleaned}")

    text = "\n\n".join(parts).strip()
    if not text:
        raise ValueError(
            "No extractable text found in this PDF. "
            "Scanned/image-only PDFs are not supported in the prototype."
        )
    return ExtractedPdf(
        text=text,
        page_count=page_count,
        pages_indexed=pages_indexed,
        truncated=truncated,
        page_texts=page_texts,
    )
