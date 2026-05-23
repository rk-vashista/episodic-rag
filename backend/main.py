"""
EpisodicRAG — FastAPI Application Entry Point
"""

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.db.connection import init_db
from backend.api import ingest, search, memories, history, graph


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialise DB tables on startup."""
    await init_db()
    yield


app = FastAPI(
    title="EpisodicRAG API",
    description="Temporal Semantic Memory Retrieval for Research Workflows",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Streamlit frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(ingest.router, tags=["Ingestion"])
app.include_router(search.router, tags=["Retrieval"])
app.include_router(memories.router, tags=["Memories"])
app.include_router(history.router, tags=["History"])
app.include_router(graph.router, tags=["Graph"])


@app.get("/health")
async def health():
    return {"status": "ok", "service": "EpisodicRAG"}
