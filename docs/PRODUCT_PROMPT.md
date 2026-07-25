# Product Prompt — Custom Learning Tool

Updated product brief from the original request. Use this as the single source of intent when building or prompting agents. Detailed technical breakdown lives in `docs/IMPLEMENTATION_PLAN.md`.

---

## Vision

Build an AI learning system in **Custom_learning_tool** that turns boring PDF content into an interesting, personalized way to learn — then checks whether the user actually understood it.

This is a **prototype**, but core features must be solid enough for a **demo**.

---

## Core user journey

1. **PDF input**  
   User uploads a PDF.

2. **Local RAG + original content**  
   - Implement **RAG** with a **local vector database (Chroma)**.  
   - Also **save the original PDF text/content** on disk under `data/pdfs/{id}/` (not only embeddings/chunks).  
   - Demo app: **no PostgreSQL / SQLite** — folder files for content + chat history; Chroma only for vectors.  
   - RAG is used for retrieval; original text is kept for showing excerpts and grounding.

3. **Learning-style preference (critical product component)**  
   Ask the user how they want to learn the PDF content, for example:  
   - like a **song**  
   - like a **story**  
   - like a **movie**  
   - (other fun styles allowed)  

   This preference is a **first-class part of the product**: it stores the user’s preferred easy way to learn anything, and drives transforming boring material into interesting learning.

4. **Lesson view**  
   - Show a **short initial part** of the PDF (original excerpt).  
   - Generate a **different, easier-to-learn version** of that content in the chosen style (song / story / movie / etc.).

5. **Quiz modal**  
   - Open a **modal popup**.  
   - Ask questions based on the learning material to check if the user learned it.  
   - **No hard max question limit** (earlier idea of “max 3” is dropped).  
   - User controls the loop with buttons: **Next question** and **Close**.

6. **Answer checking via external LLM**  
   - Send the user’s answer to an **external LLM** (Groq).  
   - Check whether it is **semantically similar** to the correct/expected answer (not exact string match).  
   - If incorrect: in the **same thread**, show a **user-friendly, style-converted explanation** of the correct answer so the user keeps learning.  
   - Then continue to the next question when the user clicks **Next**.

7. **Persistence**  
   Store:
   - conversations / quiz thread  
   - whether each answer was **correct** or **incorrect**  
   - related session details (PDF, learning style, feedback, etc.)

8. **UI: one tab per PDF**  
   - **New tab per PDF upload** style interface.  
   - Each tab = one PDF + its conversations, lesson state, quiz history, and learning style.  
   - Further UX/data decisions can be made during implementation as long as this model holds.

---

## Explicit decisions (resolved from the original prompt)

| Topic | Decision |
|-------|----------|
| Question limit | **No max** — user uses **Next question** / **Close** |
| Original PDF | **Must store** original content alongside RAG chunks |
| Grading | External LLM judges **semantic similarity** |
| Wrong answers | Teach-back in the same thread, in the user’s learning style |
| Scope | Prototype, but **demo-ready core features** |
| Extra product/tech choices | Left open to implementer (see implementation plan) |

---

## Demo-ready core features (must work)

- PDF upload → local RAG index + original text saved  
- Learning-style selection and persistence  
- Original excerpt + style-transformed lesson  
- Quiz modal with free-text answers  
- LLM grading (correct / incorrect) + friendly correction  
- Next / Close controls (unlimited questions)  
- Stored conversation + score history  
- Multi-PDF tabs that keep data isolated per PDF  

---

## AI system concepts to call out in design/docs

When designing and documenting the system, explicitly place and name:

- **Agents / chains** — e.g. content transformer, question generator, answer grader (LLM-as-judge), feedback rewriter  
- **RAG** — chunking, embeddings, local vector DB, retrieval, grounded generation  
- **Harness** — prompts, structured outputs, retries, logging, temperature per role  
- **Guardrails** — grounding to PDF context, treat PDF text as untrusted (prompt-injection safe), don’t leak expected answers to the client early, schema validation, length/page caps for demo  
- Other useful terms: semantic similarity, faithfulness/groundedness, context window, short-term vs long-term memory, human-in-the-loop, evals/smoke tests, observability  

Full mapping of where these live in the architecture: `docs/IMPLEMENTATION_PLAN.md`.

---

## Out of scope for this prototype (unless needed for demo)

- Multi-user auth  
- Cloud-hosted vector DB  
- Perfect pedagogy research  
- Production-grade rate limiting / scaling  

---

## Related files

- Setup & run: `README.md`  
- Technical phases & API/data design: `docs/IMPLEMENTATION_PLAN.md`  
- Env keys: `.env.example` (`GROQ_API_KEY`, `GROQ_MODEL`, local paths)  
