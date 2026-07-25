"""Feedback Rewriter — style-matched teach-back after incorrect answers."""

from __future__ import annotations

from agents.guardrails import style_instruction, wrap_document
from agents.llm import get_llm_creative, invoke_text

SYSTEM = (
    "You are the Feedback Rewriter agent. The learner answered incorrectly. "
    "Explain the correct idea in a friendly, encouraging way using the chosen "
    "learning style. Stay faithful to the expected answer and source context. "
    "Do not shame the learner. Output only the feedback text."
)


def rewrite_feedback(
    *,
    question: str,
    expected_answer: str,
    user_answer: str,
    style_mode: str,
    style_notes: str = "",
    source_excerpt: str = "",
) -> str:
    style = style_instruction(style_mode, style_notes)
    user = (
        f"Learning style:\n{style}\n\n"
        f"Question:\n{question}\n\n"
        f"{wrap_document(user_answer, label='learner_answer')}\n\n"
        f"{wrap_document(expected_answer, label='correct_answer')}\n\n"
        f"{wrap_document(source_excerpt, label='source_excerpt')}\n\n"
        "Write a short teach-back (about 80-160 words) in the learning style."
    )
    text = invoke_text(get_llm_creative(), SYSTEM, user)
    if not text:
        return (
            f"Not quite. Here's the idea in plain words: {expected_answer}"
        )
    return text
