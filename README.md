# Custom Learning Tool

Prototype FastAPI app that turns PDF content into an engaging learning experience (song, story, movie-style, etc.), backed by **local Chroma RAG**, then quizzes the learner with **Groq LLM-graded** answers.

> **Phases 1–4 implemented** for a demo-ready loop.  
> Product brief: [`docs/PRODUCT_PROMPT.md`](docs/PRODUCT_PROMPT.md) · Plan: [`docs/IMPLEMENTATION_PLAN.md`](docs/IMPLEMENTATION_PLAN.md).

---

## Demo flow (2–3 minutes)

1. Start the server (port **8001**).
2. Upload a short educational PDF (tab opens).
3. Choose a learning style (e.g. **movie_scene** or **song**) → Save style.
4. Click **Generate / refresh lesson** → compare original vs transformed.
5. **Start quiz** → answer once wrong (see style-matched teach-back) → **Next question** → Close.
6. Upload a second PDF → confirm tabs/history stay isolated.

```bash
cd ~/work/Custom_learning_tool
source venv/bin/activate
uvicorn main:app --reload --host 0.0.0.0 --port 8001
```

Open [http://127.0.0.1:8001/](http://127.0.0.1:8001/)

Smoke checks:

```bash
PYTHONPATH=. python scripts/smoke_demo.py
PYTHONPATH=. python scripts/smoke_demo.py --with-llm   # lesson + quiz via Groq
PYTHONPATH=. python scripts/eval_grader.py             # grader paraphrase cases
```

---

## Storage (demo-simple)

| Data | Where |
|------|--------|
| PDF binary + original text + meta + history | `data/pdfs/{id}/` |
| Pending quiz gold answers (server-only) | `data/pdfs/{id}/pending_quiz.json` |
| RAG vectors | Chroma @ `data/vectordb/` |

No PostgreSQL / SQLite for this prototype.

---

## AI pieces

| Piece | Role |
|-------|------|
| **RAG** | Chroma retrieve for lesson grounding |
| **Content Transformer** | Style rewrite (`agents/transformer.py`) |
| **Questioner** | Quiz Q + expected answer JSON |
| **Grader** | LLM-as-judge semantic similarity |
| **Feedback Rewriter** | Style-matched teach-back on misses |
| **Guardrails** | `<document>` wrapping, JSON schema parse, page cap, no early answer leak |

---

## Setup

```bash
cd ~/work/Custom_learning_tool
python3 -m venv venv
source venv/bin/activate
pip install -U -r requirements.txt
cp .env.example .env
# set GROQ_API_KEY in .env
```

| Env var | Purpose |
|---------|---------|
| `GROQ_API_KEY` | Required for lesson/quiz LLM calls |
| `GROQ_MODEL` | Default `llama-3.3-70b-versatile` |
| `STORE_DIR` | Folder store root |
| `VECTOR_DB_DIR` | Chroma path |
| `MAX_PDF_PAGES` | Ingest page cap |

---

## API (core)

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/health` | Status |
| `GET/POST/DELETE` | `/api/pdfs`… | Upload / list / delete |
| `GET` | `/api/styles` | Learning styles |
| `POST` | `/api/pdfs/{id}/session` | Set style |
| `GET` | `/api/pdfs/{id}/lesson` | Original + transformed |
| `POST` | `/api/pdfs/{id}/lesson/next-section` | Advance section |
| `POST` | `/api/pdfs/{id}/quiz/next` | Next question |
| `POST` | `/api/pdfs/{id}/quiz/answer` | Grade answer |
| `GET` | `/api/pdfs/{id}/history` | Per-PDF activity |

---

## Layout

```text
agents/          # transformer, questioner, grader, feedback, guardrails
storage/         # folder store
rag/             # Chroma
ingest/          # PDF extract + chunk
services/        # ingest, lesson, quiz orchestration
routers/         # FastAPI routes
static/index.html
scripts/eval_grader.py
```
