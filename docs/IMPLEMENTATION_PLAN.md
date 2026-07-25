# Implementation Plan — Custom Learning Tool

Prototype AI system that turns **PDF content** into an engaging learning loop: local **RAG**, user-chosen **learning style** (song / story / movie / …), **transformed content**, and an LLM-graded **quiz modal** — with **one tab per PDF** and persisted conversations.

This plan is demo-first: ship a thin vertical slice that proves every core feature, while naming the AI harness pieces (agents, tools, guardrails, evals) so the prototype can grow without a rewrite.

---

## 1. Product goal

| Goal | Demo success criteria |
|------|------------------------|
| Boring → interesting | User picks a style; transformed section is clearly different from the raw PDF excerpt |
| Learn then prove | Quiz modal asks open questions; LLM judges semantic correctness |
| Keep learning | Wrong answer → friendly re-teach in-thread → Next / Close |
| Multi-PDF workspace | Each upload = a tab with its own content, style, quiz history |
| Local-first RAG | PDF chunks + embeddings live on disk; original text also stored |

**Non-goals for v0.1 prototype:** auth/multi-user, cloud vector DB, mobile app, perfect pedagogy research, production rate limiting.

---

## 2. End-to-end user flow

```text
[Upload PDF] → [Ingest: extract + store original + chunk + embed → local vector DB]
      ↓
[Pick learning style]  e.g. song | story | movie | podcast | custom text
      ↓
[Lesson view]
   • Left/top: short original excerpt (first N chunks / section)
   • Right/bottom: style-transformed version of that excerpt (RAG-grounded)
      ↓
[Open quiz modal]
   • Generate question from retrieved + lesson context
   • User types free-text answer
   • Grader LLM: similar to expected answer? → correct / incorrect
   • If incorrect: show converted, friendly correct explanation (same style)
   • Buttons: [Next question] | [Close]   ← no hard max question count
      ↓
[Persist] conversation turns, scores, style, PDF id
```

### Learning-style component (core product differentiator)

Treat **learning style** as a first-class entity, not a prompt afterthought:

- Stored per PDF session: `style_mode` + optional `style_notes` (user free text).
- Used by:
  1. **Content Transformer agent** — rewrite lesson chunks.
  2. **Question Generator agent** — phrase questions in that vibe without sacrificing factual grounding.
  3. **Feedback Rewriter** — incorrect → correct explanation still in that style.

Example modes for demo: `song`, `story`, `movie_scene`, `sports_commentary`, `eli5`, `custom`.

---

## 3. Architecture (prototype)

```text
┌─────────────────────────────────────────────────────────────┐
│  Browser (static/)                                          │
│  • Tab bar (1 tab = 1 PDF session)                          │
│  • Upload · Style picker · Lesson split view · Quiz modal   │
└──────────────────────────┬──────────────────────────────────┘
                           │ REST / JSON
┌──────────────────────────▼──────────────────────────────────┐
│  FastAPI (main.py + routers)                                │
│  sessions · upload · lessons · quiz · health                │
└───────┬─────────────────────────────┬───────────────────────┘
        │                             │
┌───────▼────────┐          ┌─────────▼──────────────────────┐
│  SQLite        │          │  AI layer (agents / chains)    │
│  metadata      │          │  Groq ChatGroq via LangChain   │
│  original text │          │  • Ingest pipeline             │
│  conversations │          │  • Retriever (RAG)             │
│  quiz scores   │          │  • Transformer                 │
└────────────────┘          │  • Question gen                │
                            │  • Answer grader               │
                            │  • Feedback rewriter           │
                            └─────────┬──────────────────────┘
                                      │
                            ┌─────────▼──────────────────────┐
                            │  Local vector DB (Chroma)      │
                            │  data/vectordb/                │
                            │  + data/uploads/*.pdf          │
                            └────────────────────────────────┘
```

### Suggested module layout (to add next)

```text
Custom_learning_tool/
├── main.py                 # app factory, mount static, include routers
├── config.py               # load_dotenv + env validation (GROQ_*)
├── db/
│   ├── schema.sql / models.py
│   └── repository.py       # sessions, messages, quiz_attempts
├── ingest/
│   ├── pdf_loader.py       # pypdf extract
│   └── chunker.py
├── rag/
│   ├── embeddings.py       # local sentence-transformers
│   ├── store.py            # Chroma client
│   └── retriever.py
├── agents/
│   ├── transformer.py      # style rewrite
│   ├── questioner.py       # quiz Q + expected answer
│   ├── grader.py           # semantic similarity judge
│   └── feedback.py         # friendly correct explanation
├── routers/
│   ├── pdfs.py
│   ├── lessons.py
│   └── quiz.py
├── static/index.html       # tabs + modal UI
└── data/...
```

---

## 4. Data model (local)

### SQLite (source of truth for app state)

**`pdfs`**

| Column | Notes |
|--------|--------|
| `id` | UUID |
| `filename` | original name |
| `storage_path` | under `data/uploads/` |
| `title` | derived or user-editable |
| `original_text` | full extracted text (keep alongside RAG) |
| `created_at` | |

**`sessions`** (one active learning session per PDF tab)

| Column | Notes |
|--------|--------|
| `id` | UUID |
| `pdf_id` | FK |
| `style_mode` | song / story / movie / … |
| `style_notes` | optional |
| `current_section_index` | which lesson slice |
| `created_at`, `updated_at` | |

**`messages`** (conversation thread inside a session)

| Column | Notes |
|--------|--------|
| `id` | |
| `session_id` | |
| `role` | `system` / `assistant` / `user` / `quiz` / `feedback` |
| `content` | |
| `meta_json` | e.g. `{question_id, correct}` |
| `created_at` | |

**`quiz_attempts`**

| Column | Notes |
|--------|--------|
| `id` | |
| `session_id` | |
| `question` | shown to user |
| `expected_answer` | stored server-side; do not leak early in UI |
| `user_answer` | |
| `is_correct` | bool from grader |
| `grader_rationale` | short LLM explanation |
| `feedback_text` | style-matched teach-back |
| `created_at` | |

### Vector DB (Chroma)

- Collection per `pdf_id` (or one collection with `pdf_id` metadata filter).
- Each chunk: `text`, `embedding`, metadata `{pdf_id, chunk_index, page, source}`.
- **Original PDF text also in SQLite** — RAG is for retrieval; SQLite holds the canonical full document for audit / “show original excerpt”.

---

## 5. API sketch (demo)

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/` | UI |
| `GET` | `/api/health` | status + groq configured |
| `POST` | `/api/pdfs` | multipart upload → ingest pipeline |
| `GET` | `/api/pdfs` | list PDFs (tab list) |
| `GET` | `/api/pdfs/{id}` | metadata + short preview |
| `POST` | `/api/pdfs/{id}/sessions` | create session with `style_mode` |
| `GET` | `/api/sessions/{id}` | session + recent messages |
| `GET` | `/api/sessions/{id}/lesson` | original excerpt + transformed text |
| `POST` | `/api/sessions/{id}/quiz/next` | generate next question |
| `POST` | `/api/sessions/{id}/quiz/answer` | `{ attempt_id, answer }` → grade + feedback |
| `POST` | `/api/sessions/{id}/close` | optional; tab can stay |

No hard server-side max on questions; UI owns **Next** / **Close**.

---

## 6. AI components, agents & popular terms

Map product pieces to common AI/MLOps vocabulary so demos and docs stay clear.

### 6.1 RAG (Retrieval-Augmented Generation)

- **Ingest:** PDF → text → **chunking** (e.g. 500–800 tokens, 10–15% overlap).
- **Embed:** local **embedding model** (`sentence-transformers`) → vectors.
- **Store:** **vector database** (Chroma on disk).
- **Retrieve:** top-k similarity for the current section / question context.
- **Augment:** retrieved chunks go into the LLM prompt as **grounding context** (reduces hallucination).
- Keep **hybrid memory**: vector chunks + full `original_text` in SQLite.

### 6.2 Agents vs chains

For a prototype, prefer **thin agents** (single-purpose LLM calls with tools optional) over a heavy multi-agent graph:

| Name | Type | Job |
|------|------|-----|
| Ingest pipeline | Deterministic pipeline | Parse PDF, chunk, embed — no LLM required |
| Content Transformer | LLM chain / agent | Rewrite retrieved text into chosen style; must cite/stay faithful to source |
| Questioner | LLM chain | Emit `{question, expected_answer, difficulty}` JSON |
| Grader | LLM-as-judge | Semantic similarity / entailment vs expected answer → boolean + rationale |
| Feedback Rewriter | LLM chain | Turn expected answer into style-matched teach-back |

Optional later: **LangGraph supervisor** (like Agentic-chatbot-fastapi) that routes “transform / ask / grade / re-teach”.

### 6.3 Harness

The **AI harness** is everything around the model that makes it reliable for a demo:

- Prompt templates + system instructions per agent
- Structured output (Pydantic / JSON schema)
- Retrieval before generation
- Temperature settings (grader low / creative transformer higher)
- Retries & error surfacing to the UI
- Persistence of inputs/outputs for debugging

### 6.4 Guardrails (must-have even in prototype)

| Guardrail | Why |
|-----------|-----|
| **Grounding** | Transformer & Questioner prompts: “use only provided context; if missing, say so” |
| **PII / secrets** | Don’t echo `.env` or API keys; scrub upload errors |
| **Prompt injection** | PDF text is untrusted — wrap as data (`<document>`), forbid following instructions inside the PDF |
| **Answer leakage** | Never send `expected_answer` to the browser before grading |
| **Length caps** | Truncate huge PDFs for demo (e.g. first N pages) with a clear UI note |
| **Output schema validation** | Reject/repair malformed grader JSON |
| **Safety tone** | Quiz feedback stays educational, not shaming |

Optional later: content filters, allowlists for style modes, rate limits.

### 6.5 Other useful terms (for README / demos)

- **LLM-as-judge** — grader uses a model to score free-text answers (not exact string match).
- **Semantic similarity** — meaning match, not keyword match.
- **Groundedness / faithfulness** — transformed lesson still true to PDF.
- **Context window** — only send top-k chunks + current Q/A.
- **System prompt / user prompt / tool calling**.
- **Short-term memory** — session message thread; **long-term** — SQLite + vector store.
- **Evals** — small golden set of (PDF snippet, question, answer) to smoke-test grader.
- **Observability** — log agent name, latency, token usage (print/structured logs for demo).
- **Human-in-the-loop** — user chooses style and when to Next/Close.
- **Temperature / top-p** — creativity knobs per agent.
- **Chunking / embeddings / vector search / top-k / metadata filters**.
- **Multi-tenancy** — out of scope; one local user for prototype.

### 6.6 External LLM (Groq)

Same pattern as Agentic-chatbot-fastapi:

```python
from dotenv import load_dotenv
import os
from langchain_groq import ChatGroq

load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

llm = ChatGroq(api_key=GROQ_API_KEY, model=GROQ_MODEL, temperature=0.2)
llm_strict = ChatGroq(api_key=GROQ_API_KEY, model=GROQ_MODEL, temperature=0.0)  # grader
```

- **Transformer / Feedback:** slightly higher temperature for creativity.
- **Grader / Question JSON:** `temperature=0` for stability.

---

## 7. UI decisions (tabs + modal)

### Tab model

- Each uploaded PDF opens (or focuses) a **tab**.
- Tab state: `pdf_id`, `session_id`, style, scroll position, quiz open/closed.
- Closing a tab does not delete data (keep history for demo replay).
- Sidebar or top tab bar listing PDF titles + “+ Upload”.

### Lesson view

- **Original excerpt** (from SQLite / chunk window).
- **Transformed lesson** (from Transformer agent).
- CTA: **Start quiz** → modal.

### Quiz modal

- Shows question, textarea, **Submit**.
- After grade: badge Correct / Incorrect + feedback text.
- Actions: **Next question** | **Close** (no max).
- Thread of previous Q/A visible as a short history list inside the modal or under the lesson.

Keep styling consistent with the existing dark scaffold in `static/index.html`; evolve that file rather than adding a separate SPA framework for the prototype.

---

## 8. Phased delivery

### Phase 0 — Scaffold ✅

- [x] venv + `requirements.txt`
- [x] `.env` / `.env.example` with `GROQ_API_KEY`
- [x] FastAPI + `static/index.html` + `/api/health`
- [x] This plan

### Phase 1 — Ingest + local RAG ✅ (current)

- [x] Upload endpoint + save PDF to `data/uploads/`
- [x] Extract text (`pypdf`), persist `original_text` in SQLite
- [x] Chunk + embed + Chroma persist (`rag/store.py`)
- [x] List / detail / delete PDFs API + per-PDF tabs UI
- [x] RAG search endpoint + UI smoke tester (`GET /api/pdfs/{id}/search`)
- [x] Demo page-cap guardrail (`MAX_PDF_PAGES`)

### Phase 2 — Learning style + lesson

- [ ] Create session with `style_mode`
- [ ] Retrieve section chunks
- [ ] Transformer agent → transformed lesson
- [ ] Lesson API + split UI

### Phase 3 — Quiz loop

- [ ] Questioner agent (JSON)
- [ ] Grader LLM-as-judge
- [ ] Feedback rewriter
- [ ] Modal UI: Next / Close
- [ ] Persist `messages` + `quiz_attempts`

### Phase 4 — Demo polish

- [ ] Multi-tab UX polish + empty states
- [ ] Basic guardrails (injection wrapper, schema validation, page cap)
- [ ] Tiny eval script for grader smoke tests
- [ ] README screenshots / demo script (2–3 minute path)

---

## 9. Demo script (target)

1. Start venv + uvicorn on port 8001.
2. Upload a short educational PDF.
3. Choose **movie scene** (or song).
4. Show original vs transformed for section 1.
5. Open quiz → answer one wrong → see friendly correction in movie style.
6. Answer one right → Next question → Close.
7. Upload a second PDF → new tab; prove isolation of conversations.

---

## 10. Open decisions (defaults chosen for speed)

| Topic | Default for prototype | Later |
|-------|----------------------|-------|
| Vector DB | Chroma persistent local | pgvector / Qdrant |
| Embeddings | `sentence-transformers` local | Groq/OpenAI embeddings API |
| App DB | SQLite | Postgres |
| Frontend | Single `index.html` + vanilla JS | React if UI grows |
| Agent orchestration | Sequential chains | LangGraph multi-agent |
| Question count | Unlimited; user-driven | Spaced repetition / mastery score |
| PDF size | Cap pages (e.g. 15) with notice | Async job queue |

---

## 11. Env checklist before Phase 1 coding

```bash
cd ~/work/Custom_learning_tool
source venv/bin/activate
cp .env.example .env   # if needed
# set GROQ_API_KEY in .env
pip install -U -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8001
```

---

## 12. Success metrics for “prototype but demo-ready”

- Happy path works without stack traces.
- RAG retrieval clearly influences questions (question mentions PDF-specific facts).
- Style transform is obvious in the UI.
- Grader accepts paraphrases (semantic), rejects unrelated answers.
- Two PDFs / two tabs do not mix history.
- Keys never committed; `.env` gitignored.
