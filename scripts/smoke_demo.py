#!/usr/bin/env python3
"""Non-LLM + optional LLM smoke checks for the demo app.

  PYTHONPATH=. python scripts/smoke_demo.py
  PYTHONPATH=. python scripts/smoke_demo.py --with-llm
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient

from main import app


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--with-llm", action="store_true", help="Also hit lesson/quiz Groq paths")
    args = parser.parse_args()

    client = TestClient(app)
    failed = 0

    def check(name: str, ok: bool, detail: str = "") -> None:
        nonlocal failed
        status = "PASS" if ok else "FAIL"
        if not ok:
            failed += 1
        print(f"[{status}] {name} {detail}".rstrip())

    r = client.get("/api/health")
    check("health", r.status_code == 200 and r.json().get("status") == "ok", str(r.status_code))

    r = client.get("/api/styles")
    styles = r.json().get("styles") if r.status_code == 200 else []
    check("styles", r.status_code == 200 and "movie_scene" in styles, str(styles))

    r = client.get("/api/pdfs")
    pdfs = r.json() if r.status_code == 200 else []
    check("list_pdfs", r.status_code == 200, f"count={len(pdfs)}")

    if not pdfs:
        print("No PDF uploaded yet — upload one in the UI before --with-llm checks.")
        return 1 if failed else 0

    pid = pdfs[0]["id"]
    r = client.post(f"/api/pdfs/{pid}/session", json={"style_mode": "eli5", "style_notes": ""})
    check("set_session", r.status_code == 200 and r.json().get("style_mode") == "eli5")

    if args.with_llm:
        r = client.get(f"/api/pdfs/{pid}/lesson?regenerate=true")
        body = r.json() if r.status_code == 200 else {}
        check(
            "lesson",
            r.status_code == 200 and bool(body.get("transformed")),
            r.text[:180],
        )
        if r.status_code == 200:
            r = client.post(f"/api/pdfs/{pid}/quiz/next")
            q = r.json() if r.status_code == 200 else {}
            check("quiz_next", r.status_code == 200 and "attempt_id" in q, r.text[:180])
            if r.status_code == 200:
                r = client.post(
                    f"/api/pdfs/{pid}/quiz/answer",
                    json={
                        "attempt_id": q["attempt_id"],
                        "answer": "I am not sure about the details.",
                    },
                )
                ans = r.json() if r.status_code == 200 else {}
                check(
                    "quiz_answer",
                    r.status_code == 200 and "is_correct" in ans and "feedback_text" in ans,
                    r.text[:180],
                )

    print(f"\nDone with {failed} failure(s)")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
