"""Grader agent — LLM-as-judge for semantic similarity of free-text answers."""

from __future__ import annotations

from pydantic import BaseModel, Field

from agents.guardrails import parse_model, wrap_document
from agents.llm import get_llm_strict, invoke_text

SYSTEM = (
    "You are the Grader agent (LLM-as-judge). Decide if the learner's answer is "
    "semantically similar / equivalent in meaning to the expected answer. "
    "Accept paraphrases. Reject unrelated or clearly wrong answers. "
    "Return ONLY JSON with keys: is_correct (boolean), rationale (short string), "
    "score (number 0 to 1)."
)


class GradeOut(BaseModel):
    is_correct: bool
    rationale: str = Field(default="")
    score: float = Field(default=0.0, ge=0.0, le=1.0)


def grade_answer(
    *,
    question: str,
    expected_answer: str,
    user_answer: str,
) -> GradeOut:
    user = (
        f"Question:\n{question}\n\n"
        f"{wrap_document(expected_answer, label='expected_answer')}\n\n"
        f"{wrap_document(user_answer, label='user_answer')}\n\n"
        "Return JSON only."
    )
    raw = invoke_text(get_llm_strict(), SYSTEM, user)
    out = parse_model(GradeOut, raw)
    # Soft threshold for borderline scores if model is inconsistent.
    if out.score >= 0.7:
        out.is_correct = True
    elif out.score <= 0.35:
        out.is_correct = False
    return out
