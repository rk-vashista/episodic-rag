# EpisodicRAG — Session Handoff

## What This Project Is

**EpisodicRAG** is a full-stack research knowledge base with "second brain" retrieval.
It's like Obsidian but for research papers — you drop PDFs in, and it indexes them as semantic memories. When you search, it doesn't just do cosine similarity; it scores every chunk across three signals:

```
FinalScore = α·SemanticSimilarity + β·TemporalRelevance + γ·ContextContinuity
```

It also shows a **Memory Echo** — "3 days ago you searched for X and got 8 results" — so the system surfaces your own past research trail every time you query.

---

## How to Run It

```bash
cd /home/roshan/Documents/code/episodic_rag
source .venv/bin/activate

# Terminal 1 — backend
uvicorn backend.main:app --port 8000

# Terminal 2 — frontend
streamlit run frontend/app.py --server.port 8501
```

- Frontend: http://localhost:8501
- API docs: http://localhost:8000/docs
- Health: http://localhost:8000/health

**Credentials** are in `.env` (gitignored). The `.env.example` shows the required keys:
- `DATABASE_URL` — NeonDB PostgreSQL connection string (already has live DB with 10 docs / 1228 chunks)
- `OPENROUTER_API_KEY` — for LLM synthesis (uses `openai/gpt-oss-120b:free`)

---

## Tech Stack

| Layer | Tech |
|---|---|
| Frontend | Streamlit 1.40.2 |
| Backend | FastAPI + Python 3.11 |
| DB | PostgreSQL (NeonDB) + pgvector |
| Embeddings | SentenceTransformers `all-MiniLM-L6-v2` (384-dim) |
| LLM | OpenRouter via OpenAI SDK |
| PDF parsing | pdfplumber |

---

## Project Structure

```
episodic_rag/
├── backend/
│   ├── main.py                  # FastAPI app, CORS, lifespan (DB init)
│   ├── config.py                # pydantic-settings, reads .env
│   ├── db/
│   │   ├── connection.py        # Async SQLAlchemy engine, NeonDB URL rewrite
│   │   └── models.py            # Memory, Relationship, QueryHistory ORM
│   ├── ingestion/
│   │   ├── parser.py            # PDF/TXT/MD → plain text
│   │   ├── chunker.py           # NLTK sentence-aware sliding window (5 sentences, 1 overlap)
│   │   └── embedder.py          # Singleton SentenceTransformer, 384-dim normalized
│   ├── retrieval/
│   │   ├── semantic.py          # pgvector cosine search (1 - <=> operator)
│   │   ├── temporal.py          # Score = 1 / (1 + days_since_upload)
│   │   ├── continuity.py        # Score = neighbors_also_in_results / total_neighbors
│   │   └── pipeline.py          # Orchestrates all 3 + related memory discovery
│   ├── llm/
│   │   └── openrouter.py        # RAG prompt builder, calls OpenRouter
│   └── api/
│       ├── ingest.py            # POST /ingest
│       ├── search.py            # POST /search
│       ├── memories.py          # GET /documents, GET /memories, DELETE /documents/{id}
│       └── history.py           # GET /history, DELETE /history
└── frontend/
    ├── app.py                   # Entry point, global CSS (dark theme), sidebar
    └── pages/
        ├── search.py            # Search UI, Memory Echo, score bar cards
        ├── upload.py            # Drag-drop ingestion, doc list
        └── memory_browser.py    # Time-grouped knowledge base timeline
```

---

## DB Schema (PostgreSQL + pgvector on NeonDB)

```sql
memories        — id UUID, content TEXT, embedding VECTOR(384), document_id, filename, created_at, chunk_index, topics[]
relationships   — source_id UUID→memories, target_id UUID→memories, type ('adjacent'|'semantic'), similarity_score
query_history   — id UUID, query TEXT, created_at, result_ids[], result_count
```

Currently has **10 documents, 1228 chunks** (all ArXiv PDFs, uploaded today).

---

## Bugs Fixed This Session

### 1. Search returning 500 (critical)
**File:** `backend/retrieval/continuity.py`  
**Cause:** SQL used `:ids::uuid[]` — asyncpg rejects `::` cast syntax after named parameters in `text()` statements.  
**Fix:** Inline UUIDs as a SQL array literal (safe — UUIDs are hex-only):
```python
ids_literal = "ARRAY[" + ",".join(f"'{id}'" for id in result_ids) + "]::uuid[]"
```
Same fix applied to `backend/retrieval/semantic.py` `get_embeddings_by_ids`.

### 2. Memory cards rendering raw HTML (visual)
**Files:** `frontend/pages/search.py`, `frontend/pages/memory_browser.py`  
**Cause 1:** PDF content contains raw `<` and `>` characters (e.g., `>SOE<`, `>dap<` from figure labels). These broke the HTML structure when injected directly into f-strings.  
**Fix:** `html.escape(result["content"])` before inserting into card HTML.  
**Cause 2:** Earlier attempts split the card across multiple `st.markdown()` calls — Streamlit renders each call as an isolated block, so open/close tags across calls don't compose.  
**Fix:** Each card is one single `st.markdown()` call with the entire HTML string.  
**Cause 3:** Multiline indented HTML in triple-quoted strings — Streamlit's markdown parser treats 4-space-indented lines as code blocks.  
**Fix:** All HTML strings are compact single-line concatenations with no leading whitespace.

---

## Features Added This Session

### Memory Echo
When the user searches, the system fetches query history, finds past queries with keyword overlap, and displays them as a panel above results:
> 🔮 *Memory Echo — You've explored this before*  
> → "transformer attention" — 3 days ago, 8 results

Implemented in `frontend/pages/search.py` → `_render_memory_echo()`. Pure frontend — fetches `/history`, does keyword overlap matching, no new backend endpoint needed.

### Relative Time Labels
All timestamps now read as "today", "yesterday", "3 days ago", "last week" instead of raw ISO dates. `_relative_time()` helper in both `search.py` and `memory_browser.py`.

### Sidebar Live Stats
The sidebar shows live document count + total chunk count fetched from `/documents`, plus the 5 most recent query strings from `/history`.

### Time-Grouped Knowledge Base
Memory Browser renamed to "Knowledge Base". Documents and query history are grouped into **Today / This Week / Last Week / This Month / Earlier** buckets.

---

## Known Gotchas

- **asyncpg SQL casting** — Never use `:param::type` syntax in `text()` statements. Always inline values or use `CAST(:param AS type)`. This affects any future SQL that uses arrays of UUIDs.
- **Streamlit HTML rendering** — Always use `html.escape()` on any user-supplied or DB-sourced text before inserting into HTML strings. Always put entire HTML blocks in ONE `st.markdown()` call. No multiline indented triple-quoted HTML strings.
- **Streamlit CSS** — Global CSS is defined once in `frontend/app.py` via `st.markdown("<style>...</style>")`. CSS classes like `.memory-card`, `.badge`, `.score-bar-wrap` etc. are available globally. Inline styles also work fine.
- **Embedding model** — `all-MiniLM-L6-v2` is downloaded on first run and cached in `.cache/`. Takes ~30s on first boot.
- **Semantic relationships** — The `relationships` table only has `adjacent` type entries (created at ingest time between consecutive chunks). The `semantic` relationship type is in the schema but never populated. This is future work.
- **NeonDB pooler** — The DB URL uses the pooler endpoint. asyncpg requires SSL and doesn't support `sslmode=` query params — handled in `db/connection.py` by stripping those params and passing `ssl="require"` via `connect_args`.

---

## What Could Be Built Next

- **Semantic relationship creation** — after ingestion, run a background job that creates `semantic` relationships between chunks with cosine similarity > 0.8. This would boost the continuity score meaningfully.
- **Graph view** — D3.js or Pyvis visualization of memory connections (would need a new `/graph` endpoint).
- **Temporal decay tuning** — Currently `1/(1+days)` decays very fast. Could add a configurable half-life.
- **Multi-user support** — All memories are global right now. Adding a `user_id` column to `memories` and `query_history` would enable per-user isolation.
- **Better chunking** — Current chunker is sentence-window based. Semantic chunking (split on topic shifts) would improve retrieval quality.
- **Conversation mode** — Let users ask follow-up questions that maintain context across turns.
