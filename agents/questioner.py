"""Questioner agent — generate a quiz question + expected answer from context."""

from __future__ import annotations

from pydantic import BaseModel, Field

from agents.guardrails import parse_model, style_instruction, wrap_document
from agents.llm import get_llm_strict, invoke_text

SYSTEM = (
    "You are the Questioner agent. Create ONE open-ended quiz question that checks "
    "understanding of the provided learning material. "
    "Return ONLY valid JSON with keys: question, expected_answer, difficulty. "
    "The question must be answerable from the context. "
    "expected_answer should be a short factual gold answer (1-3 sentences). "
    "difficulty is one of: easy, medium, hard."
)


class QuestionOut(BaseModel):
    question: str = Field(min_length=8)
    expected_answer: str = Field(min_length=4)
    difficulty: str = "medium"


def generate_question(
    *,
    lesson_text: str,
    source_excerpt: str,
    style_mode: str,
    style_notes: str = "",
    avoid_questions: list[str] | None = None,
) -> QuestionOut:
    avoided = avoid_questions or []
    avoid_block = "\n".join(f"- {q}" for q in avoided[-8:]) or "(none)"
    style = style_instruction(style_mode, style_notes)
    user = (
        f"You may phrase the question in a tone compatible with this style:\n{style}\n\n"
        f"{wrap_document(lesson_text, label='transformed_lesson')}\n\n"
        f"{wrap_document(source_excerpt, label='source_excerpt')}\n\n"
        f"Do NOT repeat these recent questions:\n{avoid_block}\n\n"
        "Return JSON only."
    )
    raw = invoke_text(get_llm_strict(), SYSTEM, user)
    out = parse_model(QuestionOut, raw)
    out.difficulty = (out.difficulty or "medium").lower().strip()
    if out.difficulty not in {"easy", "medium", "hard"}:
        out.difficulty = "medium"
    return out
