"""Quiz loop: question generation, grading, feedback, history."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from agents.feedback import rewrite_feedback
from agents.grader import grade_answer
from agents.questioner import generate_question
from storage.file_store import (
    append_history,
    get_history,
    get_pending_quiz,
    get_pdf,
    set_pending_quiz,
)


def _recent_questions(pdf_id: str) -> list[str]:
    qs: list[str] = []
    for event in get_history(pdf_id):
        if event.get("type") in {"quiz_question", "quiz_attempt"} and event.get("question"):
            qs.append(str(event["question"]))
    return qs


def next_question(pdf_id: str) -> dict[str, Any]:
    pdf = get_pdf(pdf_id)
    if not pdf:
        raise FileNotFoundError("PDF not found")
    if not pdf.style_mode:
        raise ValueError("Choose a learning style first.")
    cache = pdf.lesson_cache or {}
    lesson = str(cache.get("transformed") or "").strip()
    excerpt = str(cache.get("original_excerpt") or "").strip()
    if not lesson or not excerpt:
        raise ValueError("Generate a lesson before starting the quiz.")

    q = generate_question(
        lesson_text=lesson,
        source_excerpt=excerpt,
        style_mode=pdf.style_mode,
        style_notes=pdf.style_notes,
        avoid_questions=_recent_questions(pdf_id),
    )
    attempt_id = str(uuid4())
    set_pending_quiz(
        pdf_id,
        {
            "attempt_id": attempt_id,
            "question": q.question,
            "expected_answer": q.expected_answer,
            "difficulty": q.difficulty,
            "source_excerpt": excerpt,
            "style_mode": pdf.style_mode,
            "style_notes": pdf.style_notes,
        },
    )
    append_history(
        pdf_id,
        {
            "type": "quiz_question",
            "attempt_id": attempt_id,
            "question": q.question,
            "difficulty": q.difficulty,
            # expected_answer intentionally omitted from history for safety in demos
        },
    )
    return {
        "attempt_id": attempt_id,
        "question": q.question,
        "difficulty": q.difficulty,
        "style_mode": pdf.style_mode,
    }


def answer_question(pdf_id: str, attempt_id: str, user_answer: str) -> dict[str, Any]:
    pdf = get_pdf(pdf_id)
    if not pdf:
        raise FileNotFoundError("PDF not found")

    pending = get_pending_quiz(pdf_id)
    if not pending or pending.get("attempt_id") != attempt_id:
        raise ValueError("No active quiz question for this attempt_id.")

    answer = (user_answer or "").strip()
    if not answer:
        raise ValueError("Answer cannot be empty.")

    question = str(pending["question"])
    expected = str(pending["expected_answer"])
    excerpt = str(pending.get("source_excerpt") or "")
    style_mode = str(pending.get("style_mode") or pdf.style_mode or "eli5")
    style_notes = str(pending.get("style_notes") or pdf.style_notes or "")

    grade = grade_answer(
        question=question,
        expected_answer=expected,
        user_answer=answer,
    )

    feedback_text = ""
    if not grade.is_correct:
        feedback_text = rewrite_feedback(
            question=question,
            expected_answer=expected,
            user_answer=answer,
            style_mode=style_mode,
            style_notes=style_notes,
            source_excerpt=excerpt,
        )
    else:
        feedback_text = (
            "Nice work — that matches the idea. Keep going with the next question "
            "when you're ready."
        )

    append_history(
        pdf_id,
        {
            "type": "quiz_attempt",
            "attempt_id": attempt_id,
            "question": question,
            "user_answer": answer,
            "is_correct": grade.is_correct,
            "score": grade.score,
            "grader_rationale": grade.rationale,
            "feedback_text": feedback_text,
            "expected_answer": expected,
        },
    )
    # Clear pending so expected answer isn't reused accidentally.
    set_pending_quiz(pdf_id, None)

    return {
        "attempt_id": attempt_id,
        "question": question,
        "user_answer": answer,
        "is_correct": grade.is_correct,
        "score": grade.score,
        "grader_rationale": grade.rationale,
        "feedback_text": feedback_text,
        # Reveal expected answer only after grading.
        "expected_answer": expected,
        "style_mode": style_mode,
    }


def public_history(pdf_id: str) -> list[dict[str, Any]]:
    """History for UI — strip expected answers on unanswered question events."""
    out: list[dict[str, Any]] = []
    for event in get_history(pdf_id):
        item = dict(event)
        if item.get("type") == "quiz_question":
            item.pop("expected_answer", None)
        out.append(item)
    return out
