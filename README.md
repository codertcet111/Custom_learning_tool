# Custom Learning Tool

Prototype FastAPI app that turns PDF content into an engaging learning experience (song, story, movie-style, etc.), backed by **local RAG**, then quizzes the learner with LLM-graded answers.

> **Phase 1 done:** PDF upload, SQLite original text, local Chroma RAG, per-PDF tabs.  
> Product brief: [`docs/PRODUCT_PROMPT.md`](docs/PRODUCT_PROMPT.md) · Full plan: [`docs/IMPLEMENTATION_PLAN.md`](docs/IMPLEMENTATION_PLAN.md).

---

## What this repo will do (demo scope)

1. **Upload a PDF** → extract + store original text, and index chunks into a **local vector DB** (RAG).
2. Ask the user **how they want to learn** (song / story / movie / custom style).
3. Show a short slice of the original PDF + a **transformed, easy-to-learn** version of that slice.
4. Open a **quiz modal**: ask questions from the material; user answers freely.
5. Send each answer to an **external LLM (Groq)** to judge semantic similarity vs the expected answer.
6. On miss: show a friendly corrected explanation in the same thread; user can click **Next question** or **Close** (no hard max question limit).
7. Persist conversations + correct/incorrect outcomes. UI uses **one tab per uploaded PDF**.

---

## Env & API keys (same pattern as Agentic-chatbot-fastapi)

Keys are loaded with `python-dotenv` + `os.getenv` from a local `.env` file.

| Variable | Purpose |
|----------|---------|
| `GROQ_API_KEY` | Groq API key (required for LLM features) |
| `GROQ_MODEL` | Model id (default `llama-3.3-70b-versatile`) |
| `UPLOAD_DIR` | Where uploaded PDFs are stored |
| `VECTOR_DB_DIR` | Local Chroma persistence path |
| `SQLITE_DB_PATH` | App metadata / original text DB |
| `MAX_PDF_PAGES` | Demo page cap for ingest (default `15`) |

```bash
cp .env.example .env
# edit .env and set GROQ_API_KEY=...
```

Get a key: [https://console.groq.com/](https://console.groq.com/)

---

## Setup (venv)

From WSL / Linux:

```bash
cd ~/work/Custom_learning_tool

# create virtualenv
python3 -m venv venv

# activate
source venv/bin/activate

# install deps
pip install -U -r requirements.txt
```

Or one-shot helper:

```bash
cd ~/work/Custom_learning_tool
bash setup_venv.sh
source venv/bin/activate
```

On Windows PowerShell (if not using WSL):

```powershell
cd \\wsl$\Ubuntu\home\shubham\work\Custom_learning_tool
# prefer running the WSL commands above inside Ubuntu instead
```

---

## Run the app

```bash
cd ~/work/Custom_learning_tool
source venv/bin/activate
uvicorn main:app --reload --host 0.0.0.0 --port 8001
```

Then open: [http://127.0.0.1:8001/](http://127.0.0.1:8001/)

Health check: [http://127.0.0.1:8001/api/health](http://127.0.0.1:8001/api/health)

> Port **8001** avoids clashing with Agentic-chatbot-fastapi on **8000**.

### Quick command cheat-sheet

| Step | Command |
|------|---------|
| Activate venv | `source venv/bin/activate` |
| Deactivate | `deactivate` |
| Install / update deps | `pip install -U -r requirements.txt` |
| Start server | `uvicorn main:app --reload --host 0.0.0.0 --port 8001` |

---

## Phase 1 API

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/health` | Status, vector count, paths |
| `GET` | `/api/pdfs` | List PDFs (tabs) |
| `POST` | `/api/pdfs` | Upload + ingest (multipart `file`) |
| `GET` | `/api/pdfs/{id}` | Detail + original preview |
| `GET` | `/api/pdfs/{id}/search?q=` | Local RAG retrieval |
| `DELETE` | `/api/pdfs/{id}` | Remove file, SQLite row, vectors |

---

## Project layout

```text
Custom_learning_tool/
├── main.py                 # FastAPI entry
├── config.py               # env + paths
├── db/repository.py        # SQLite (original text + metadata)
├── ingest/                 # PDF extract + chunking
├── rag/                    # Chroma store + retriever
├── services/               # ingest orchestration
├── routers/pdfs.py         # upload/list/search API
├── static/index.html       # tabs + upload + RAG tester
├── data/uploads/           # PDF files (gitignored)
├── data/vectordb/          # Chroma (gitignored)
├── docs/
│   ├── PRODUCT_PROMPT.md
│   └── IMPLEMENTATION_PLAN.md
├── requirements.txt
├── .env.example
└── README.md
```

---

## Relation to Agentic-chatbot-fastapi

Mirrored conventions:

- `python3 -m venv venv` + `source venv/bin/activate`
- `.env` / `.env.example` + `python-dotenv`
- `GROQ_API_KEY` / `GROQ_MODEL` naming
- FastAPI + `static/index.html` served at `/`

---

## Next steps

**Phase 2** — learning-style sessions + transformed lessons (see [`docs/IMPLEMENTATION_PLAN.md`](docs/IMPLEMENTATION_PLAN.md)).
