#!/usr/bin/env python3
"""Tiny smoke eval for the Grader agent (LLM-as-judge).

Usage (venv active, GROQ_API_KEY set):
  PYTHONPATH=. python scripts/eval_grader.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents.grader import grade_answer
from config import groq_configured

CASES = [
    {
        "name": "paraphrase_should_pass",
        "question": "What is photosynthesis?",
        "expected": "Photosynthesis is how plants convert light energy into chemical energy (sugar).",
        "answer": "Plants use sunlight to make food/energy in the form of sugar.",
        "want_correct": True,
    },
    {
        "name": "unrelated_should_fail",
        "question": "What is photosynthesis?",
        "expected": "Photosynthesis is how plants convert light energy into chemical energy (sugar).",
        "answer": "The capital of France is Paris.",
        "want_correct": False,
    },
]


def main() -> int:
    if not groq_configured():
        print("FAIL: GROQ_API_KEY not configured")
        return 2

    failed = 0
    for case in CASES:
        out = grade_answer(
            question=case["question"],
            expected_answer=case["expected"],
            user_answer=case["answer"],
        )
        ok = out.is_correct is case["want_correct"]
        status = "PASS" if ok else "FAIL"
        if not ok:
            failed += 1
        print(
            f"[{status}] {case['name']}: is_correct={out.is_correct} "
            f"score={out.score:.2f} rationale={out.rationale!r}"
        )
    print(f"\n{len(CASES) - failed}/{len(CASES)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
