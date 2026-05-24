# EpisodicRAG

> Retrieval-augmented generation with temporal and contextual awareness — a research knowledge base that thinks in time, not just similarity.

Most RAG systems treat retrieval as a pure similarity problem. EpisodicRAG treats it as an episodic memory problem: *what did you read, when did you read it, and does it cluster coherently with what else you know?* Every retrieved chunk is scored across three independent signals before reranking:

```
FinalScore = α · SemanticSimilarity + β · TemporalRelevance + γ · ContextContinuity
```

All three weights are user-adjustable at query time. The result surfaces not just *relevant* material but *contextually appropriate* material — recent work gets a natural boost, and isolated out-of-context fragments are penalized relative to chunks that appear alongside their neighbors.

---

## Features

- **Three-signal hybrid retrieval** — semantic similarity (pgvector cosine), temporal recency (`1/(1+days)`), and context continuity (neighbor overlap in result set), combined with configurable weights
- **Knowledge graph** — Obsidian-style D3.js force-directed graph showing semantic connections between documents; nodes colored by degree (gray → yellow → orange → red), edges weighted by similarity
- **Memory Echo** — on every search, surfaces past queries with keyword overlap ("3 days ago you searched X and got 8 results")
- **LLM synthesis** — top-5 retrieved chunks passed to an OpenRouter LLM with a grounded RAG prompt; responses cite memory numbers
- **Full score transparency** — every result card shows semantic / temporal / continuity breakdown with visual score bars
- **Knowledge Base timeline** — documents and queries grouped by recency (Today / This Week / This Month / Earlier)
- **Multi-format ingestion** — PDF (pdfplumber), TXT, Markdown
- **Ingest-time graph wiring** — cross-document semantic relationships computed and stored at upload time, no background job required

---

## Tech Stack

| Layer | Technology | Why |
|---|---|---|
| Frontend | Streamlit 1.40.2 | Fast iteration; custom D3.js via `components.html` for graph |
| Backend | FastAPI + Python 3.11 | Async-native; clean dependency injection for DB sessions |
| Database | PostgreSQL (NeonDB) + pgvector | Vector search as first-class SQL; single store for relational + vector data |
| Embeddings | `all-MiniLM-L6-v2` (384-dim) | Fast, strong on English scientific text; fits in RAM |
| LLM | OpenRouter (`gpt-oss-120b:free`) | Model-agnostic router; swap models via env var |
| Parsing | pdfplumber | Reliable text extraction from research PDFs |
| Graph | D3.js v7 | Full control over physics, colors, hover — not achievable with PyVis or Plotly |

---

## Quickstart

**Prerequisites:** Python 3.11+, a PostgreSQL database with `pgvector` ([NeonDB](https://neon.tech) free tier works out of the box), and an [OpenRouter](https://openrouter.ai) API key.

```bash
git clone https://github.com/your-username/episodic-rag.git
cd episodic-rag

python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env — fill in DATABASE_URL and OPENROUTER_API_KEY
```

Then start everything with one command:

```bash
./start.sh
```

The script starts both servers, polls until they're healthy, and prints the URLs. `Ctrl+C` stops both cleanly. Logs go to `logs/backend.log` and `logs/frontend.log`.

| Service | URL |
|---|---|
| Frontend | http://localhost:8501 |
| Backend API | http://localhost:8000 |
| Swagger docs | http://localhost:8000/docs |

> **First boot:** the embedding model downloads and caches on first run (~30s). Subsequent starts are instant.

---

## How It Works

### Ingestion

```
Upload (PDF / TXT / MD)
  → extract text                           pdfplumber / plain read
  → sentence-aware sliding window          5 sentences, 1 overlap (NLTK)
  → batch embed, L2-normalize              all-MiniLM-L6-v2, 384-dim
  → store chunks in memories table
  → store adjacent relationships           consecutive chunks, score = 1.0
  → compute doc average embedding
  → pgvector search across other docs      threshold ≥ 0.65, limit 50
  → store semantic relationships           one per connected document pair
```

Chunks use sentence-aware windowing instead of fixed token counts — NLTK tokenization preserves semantic units and prevents mid-sentence splits. L2 normalization at ingest means cosine similarity equals dot product at query time, letting pgvector's `<=>` operator work without extra normalization.

Cross-document semantic relationships are built at upload time. The knowledge graph is always live.

### Retrieval

```
Query string
  → embed                                  SentenceTransformers
  → pgvector cosine search                 top 2K candidates (double for reranking headroom)
  → temporal scoring                       1 / (1 + days_since_upload)
  → continuity scoring                     |chunk neighbors ∩ result set| / |chunk neighbors|
  → hybrid rerank                          α·semantic + β·temporal + γ·continuity
  → slice top K
  → secondary search for related memories  exclude primary results, surface top 5
  → optional LLM synthesis                 top 5 chunks → RAG prompt → OpenRouter
  → save to query_history
```

The continuity score rewards chunks whose neighbors also appear in the result set. A chunk that surfaces alongside 3 of its 4 adjacent neighbors scores higher than an isolated high-similarity fragment — which is almost always the better retrieval.

Fetching 2× candidates before reranking gives the temporal and continuity signals room to promote lower-ranked semantic hits that are contextually stronger.

### Knowledge Graph

`GET /graph` aggregates chunk-level semantic relationships to document level — max similarity across all chunk pairs per document pair, bidirectional edges deduplicated with `LEAST/GREATEST`. The D3.js frontend renders a force-directed layout:

- **Node size** scales with chunk count
- **Node color** encodes degree: gray (isolated) → yellow → orange → red (hub)
- **Edge opacity and width** scale with similarity score
- **Hover** dims unrelated nodes and highlights the hovered node's connections

---

## Project Structure

```
episodic_rag/
├── start.sh                     # One-command launcher — starts, health-checks, stops both servers
├── backend/
│   ├── main.py                  # FastAPI app — CORS, lifespan (DB init), router registration
│   ├── config.py                # pydantic-settings; all env vars; lru_cached singleton
│   ├── db/
│   │   ├── connection.py        # Async SQLAlchemy engine, NeonDB URL rewrite, SSL config
│   │   └── models.py            # Memory, Relationship, QueryHistory ORM models
│   ├── ingestion/
│   │   ├── parser.py            # extract_text() — PDF / TXT / MD dispatch
│   │   ├── chunker.py           # NLTK sentence tokenizer + sliding window chunker
│   │   └── embedder.py          # SentenceTransformer singleton via lru_cache
│   ├── retrieval/
│   │   ├── semantic.py          # pgvector cosine search; get_embeddings_by_ids()
│   │   ├── temporal.py          # 1 / (1 + days), pure Python
│   │   ├── continuity.py        # Neighbor overlap via relationships table
│   │   └── pipeline.py          # Orchestrates all three signals + related memory discovery
│   ├── llm/
│   │   └── openrouter.py        # RAG prompt builder; async OpenAI SDK pointed at OpenRouter
│   └── api/
│       ├── ingest.py            # POST /ingest — full pipeline + ingest-time semantic rels
│       ├── search.py            # POST /search — episodic pipeline + LLM + history save
│       ├── memories.py          # GET /documents, GET /memories, DELETE /documents/{id}
│       ├── history.py           # GET /history, DELETE /history
│       └── graph.py             # GET /graph — aggregated doc nodes + semantic edges
└── frontend/
    ├── app.py                   # Entry point — global CSS, session-state routing, sidebar nav
    └── views/                   # Named 'views' not 'pages' — prevents Streamlit auto-discovery
        ├── graph.py             # D3.js knowledge graph (full-canvas, Obsidian-style)
        ├── search.py            # Search UI, Memory Echo, score bar result cards
        ├── upload.py            # Drag-drop ingestion, document list with delete
        └── memory_browser.py    # Time-grouped knowledge base timeline
```

---

## API Reference

| Method | Path | Description |
|---|---|---|
| `POST` | `/ingest` | Upload file → parse → chunk → embed → store + build semantic relationships |
| `POST` | `/search` | Episodic search; accepts `alpha`, `beta`, `gamma`, `top_k`, `include_llm_response` |
| `GET` | `/documents` | All documents with chunk counts |
| `GET` | `/memories` | Individual chunks, filterable by `?document_id=` |
| `DELETE` | `/documents/{id}` | Delete document and cascade-delete all its chunks and relationships |
| `GET` | `/history` | Recent queries; accepts `?limit=N` |
| `DELETE` | `/history` | Clear all query history |
| `GET` | `/graph` | Document nodes + semantic edges aggregated from relationships table |
| `GET` | `/health` | `{"status": "ok"}` |

Full interactive docs at `/docs` (Swagger UI) and `/redoc`.

---

## Database Schema

```sql
-- Semantic memory chunks
CREATE TABLE memories (
    id          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    content     TEXT        NOT NULL,
    embedding   VECTOR(384),
    document_id VARCHAR(255) NOT NULL,
    filename    VARCHAR(500),
    created_at  TIMESTAMPTZ DEFAULT now(),
    chunk_index INT         NOT NULL DEFAULT 0,
    topics      TEXT[]
);

-- Chunk-to-chunk links (adjacent and cross-document semantic)
CREATE TABLE relationships (
    id                SERIAL PRIMARY KEY,
    source_id         UUID  REFERENCES memories(id) ON DELETE CASCADE,
    target_id         UUID  REFERENCES memories(id) ON DELETE CASCADE,
    relationship_type VARCHAR(50) NOT NULL,  -- 'adjacent' | 'semantic'
    similarity_score  FLOAT NOT NULL
);

-- Query history for Memory Echo
CREATE TABLE query_history (
    id           UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    query        TEXT        NOT NULL,
    created_at   TIMESTAMPTZ DEFAULT now(),
    result_ids   TEXT[],
    result_count INT         DEFAULT 0
);
```

`adjacent` links consecutive chunks within a document (similarity_score = 1.0). `semantic` links cross-document chunk pairs with cosine similarity ≥ 0.65 — one relationship per connected document pair, written at ingest time.

---

## Configuration

| Variable | Required | Default | Description |
|---|---|---|---|
| `DATABASE_URL` | ✅ | — | PostgreSQL connection string (`postgres://` and `postgresql://` both accepted) |
| `OPENROUTER_API_KEY` | ✅ | — | OpenRouter API key |
| `OPENROUTER_MODEL` | | `openai/gpt-oss-120b:free` | LLM model identifier |
| `OPENROUTER_BASE_URL` | | `https://openrouter.ai/api/v1` | Override for self-hosted or alternative routers |
| `EMBEDDING_MODEL` | | `all-MiniLM-L6-v2` | Any SentenceTransformers model name |
| `ALPHA` | | `0.6` | Default semantic weight |
| `BETA` | | `0.2` | Default temporal weight |
| `GAMMA` | | `0.2` | Default continuity weight |
| `TOP_K` | | `10` | Default result count per query |
| `SIMILARITY_THRESHOLD` | | `0.3` | Minimum cosine similarity to include a candidate |

---

## Known Limitations

**No deduplication on re-ingest** — uploading the same file twice creates duplicate chunks and edges. Delete the document via the Upload page before re-ingesting.

**No unique constraint on relationships** — a consequence of the above. Bulk imports should go through the API, not direct DB inserts, to avoid duplicates.

**Temporal signal is symmetric on upload day** — everything ingested today scores ~1.0, making the temporal signal neutral for same-session uploads. A configurable exponential decay (`exp(-λ·days)`) would be more useful for research sprints with hard recency cutoffs.

**Exact nearest-neighbor search** — pgvector defaults to exact search (no ANN index). Correct and fast at this scale (≤ 10K chunks). At 100K+ chunks, add an HNSW index: `CREATE INDEX ON memories USING hnsw (embedding vector_cosine_ops)`.

**Single-user** — all memories and query history are global. Adding `user_id` to `memories` and `query_history` isolates knowledge bases per user.

**Ingest-direction graph edges only** — when a new document is uploaded, it gets edges to existing documents. Existing documents don't get retroactive edges to each other when a new document arrives. Run a backfill script after bulk imports.
