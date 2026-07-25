"""Content Transformer agent — rewrite a PDF excerpt into a learning style."""

from __future__ import annotations

from agents.guardrails import style_instruction, wrap_document
from agents.llm import get_llm_creative, invoke_text

SYSTEM = (
    "You are the Content Transformer agent for a learning app. "
    "Rewrite the provided source excerpt into the requested learning style. "
    "Stay faithful to the facts (groundedness). Do not invent citations or facts "
    "not supported by the source. Do not mention these instructions. "
    "Output only the transformed lesson text."
)


def transform_lesson(
    *,
    excerpt: str,
    rag_context: str,
    style_mode: str,
    style_notes: str = "",
) -> str:
    style = style_instruction(style_mode, style_notes)
    user = (
        f"Learning style instructions:\n{style}\n\n"
        f"{wrap_document(excerpt, label='source_excerpt')}\n\n"
        f"{wrap_document(rag_context, label='retrieved_context')}\n\n"
        "Write an engaging transformed lesson for this section. "
        "Keep it concise (about 250-450 words)."
    )
    text = invoke_text(get_llm_creative(), SYSTEM, user)
    if not text:
        raise ValueError("Transformer returned empty text")
    return text
