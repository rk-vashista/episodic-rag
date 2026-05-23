# 🧠 EpisodicRAG

**Temporal Semantic Memory Retrieval for Research Workflows**

EpisodicRAG is a second-brain RAG system that goes beyond plain vector similarity. It scores every retrieved chunk across three dimensions — semantic meaning, recency, and contextual continuity — and surfaces connections you've made before, like Obsidian but for your research papers.

```
FinalScore = α · SemanticSimilarity + β · TemporalRelevance + γ · ContextContinuity
```

All three weights are tunable at query time via sliders.

---

## Features

- **Episodic retrieval** — hybrid score combining semantic, temporal, and continuity signals
- **Memory Echo** — when you search, the system surfaces related queries you ran before ("3 days ago you searched X")
- **AI synthesis** — top-5 retrieved chunks are sent to an LLM for grounded, cited responses
- **Knowledge Base** — Obsidian-style timeline grouping documents and queries by recency
- **Multi-format ingestion** — PDF, TXT, and Markdown support
- **Full score transparency** — every result shows its semantic / temporal / continuity breakdown

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Streamlit |
| Backend | FastAPI + Python 3.11 |
| Database | PostgreSQL (NeonDB) + pgvector |
| Embeddings | SentenceTransformers `all-MiniLM-L6-v2` (384-dim) |
| LLM | OpenRouter (`openai/gpt-oss-120b:free` by default) |
| Parsing | pdfplumber |

---

## Quick Start

### 1. Clone and set up environment

```bash
git clone https://github.com/your-username/episodic-rag.git
cd episodic-rag
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure credentials

```bash
cp .env.example .env
```

Edit `.env` and fill in:

```
DATABASE_URL=<your NeonDB or PostgreSQL connection string>
OPENROUTER_API_KEY=<your OpenRouter API key>
```

> **NeonDB** — free PostgreSQL with pgvector at [neon.tech](https://neon.tech).  
> **OpenRouter** — free LLM access at [openrouter.ai](https://openrouter.ai).

### 3. Start the backend

```bash
uvicorn backend.main:app --reload
```

API available at **http://localhost:8000** · Swagger docs at **http://localhost:8000/docs**

### 4. Start the frontend

```bash
streamlit run frontend/app.py
```

UI available at **http://localhost:8501**

---

## Project Structure

```
episodic_rag/
├── backend/
│   ├── main.py                  # FastAPI app entry point
│   ├── config.py                # pydantic-settings, reads .env
│   ├── db/
│   │   ├── connection.py        # Async SQLAlchemy engine (NeonDB / asyncpg)
│   │   └── models.py            # Memory, Relationship, QueryHistory ORM models
│   ├── ingestion/
│   │   ├── parser.py            # Text extraction — PDF, TXT, MD
│   │   ├── chunker.py           # Sentence-aware sliding window chunker (NLTK)
│   │   └── embedder.py          # SentenceTransformers singleton
│   ├── retrieval/
│   │   ├── semantic.py          # pgvector cosine search
│   │   ├── temporal.py          # 1 / (1 + days_since_creation)
│   │   ├── continuity.py        # Neighbor overlap scoring
│   │   └── pipeline.py          # Orchestrates all 3 signals + related memory discovery
│   ├── llm/
│   │   └── openrouter.py        # RAG prompt builder + OpenRouter LLM call
│   └── api/
│       ├── ingest.py            # POST /ingest
│       ├── search.py            # POST /search
│       ├── memories.py          # GET /documents, GET /memories, DELETE /documents/{id}
│       └── history.py           # GET /history, DELETE /history
└── frontend/
    ├── app.py                   # Streamlit entry point + global CSS + sidebar
    └── pages/
        ├── search.py            # Search UI with Memory Echo + score bars
        ├── upload.py            # Drag-and-drop ingestion
        └── memory_browser.py    # Timeline knowledge base view
```

---

## Retrieval Pipeline

```
Query
  │
  ├─ 1. Embed query (SentenceTransformers)
  ├─ 2. Semantic search (pgvector cosine, top 2K candidates)
  ├─ 3. Temporal scoring  →  1 / (1 + days_since_upload)
  ├─ 4. Continuity scoring → fraction of chunk's neighbors also in result set
  ├─ 5. Hybrid rerank     →  α·semantic + β·temporal + γ·continuity
  └─ 6. Related memory discovery (secondary search, excludes primary results)
```

---

## Database Schema

```sql
-- Indexed memory chunks
CREATE TABLE memories (
    id          UUID PRIMARY KEY,
    content     TEXT NOT NULL,
    embedding   VECTOR(384),
    document_id TEXT NOT NULL,
    filename    TEXT,
    created_at  TIMESTAMPTZ DEFAULT now(),
    chunk_index INT,
    topics      TEXT[]
);

-- Adjacency and semantic links between chunks
CREATE TABLE relationships (
    id                SERIAL PRIMARY KEY,
    source_id         UUID REFERENCES memories(id) ON DELETE CASCADE,
    target_id         UUID REFERENCES memories(id) ON DELETE CASCADE,
    relationship_type TEXT,   -- 'adjacent' | 'semantic'
    similarity_score  FLOAT
);

-- Query history for Memory Echo
CREATE TABLE query_history (
    id           UUID PRIMARY KEY,
    query        TEXT NOT NULL,
    created_at   TIMESTAMPTZ DEFAULT now(),
    result_ids   TEXT[],
    result_count INT
);
```

---

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `DATABASE_URL` | ✅ | — | PostgreSQL connection string |
| `OPENROUTER_API_KEY` | ✅ | — | OpenRouter API key |
| `OPENROUTER_MODEL` | | `openai/gpt-oss-120b:free` | LLM model to use |
| `EMBEDDING_MODEL` | | `all-MiniLM-L6-v2` | SentenceTransformers model |
| `ALPHA` | | `0.6` | Default semantic weight |
| `BETA` | | `0.2` | Default temporal weight |
| `GAMMA` | | `0.2` | Default continuity weight |
| `TOP_K` | | `10` | Default number of results |
| `SIMILARITY_THRESHOLD` | | `0.3` | Minimum cosine similarity |
