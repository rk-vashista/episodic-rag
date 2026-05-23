"""
POST /search — Episodic retrieval + LLM synthesis.
"""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import get_settings
from backend.db.connection import get_db
from backend.llm.openrouter import generate_response
from backend.retrieval.pipeline import run_episodic_pipeline

router = APIRouter()
settings = get_settings()


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    top_k: int = Field(default=10, ge=1, le=50)
    alpha: float = Field(default=0.6, ge=0.0, le=1.0)
    beta: float = Field(default=0.2, ge=0.0, le=1.0)
    gamma: float = Field(default=0.2, ge=0.0, le=1.0)
    similarity_threshold: float = Field(default=0.3, ge=0.0, le=1.0)
    document_id: Optional[str] = None
    include_llm_response: bool = True


class ScoreBreakdown(BaseModel):
    semantic: float
    temporal: float
    continuity: float
    final: float


class MemoryResult(BaseModel):
    id: str
    content: str
    document_id: str
    filename: Optional[str]
    created_at: datetime
    chunk_index: int
    topics: Optional[List[str]]
    scores: ScoreBreakdown


class SearchResponse(BaseModel):
    query: str
    results: List[MemoryResult]
    related_memories: List[MemoryResult]
    llm_response: Optional[str]
    result_count: int
    weights: dict


def _format_result(r: dict) -> MemoryResult:
    return MemoryResult(
        id=r["id"],
        content=r["content"],
        document_id=r["document_id"],
        filename=r.get("filename"),
        created_at=r["created_at"],
        chunk_index=r["chunk_index"],
        topics=r.get("topics"),
        scores=ScoreBreakdown(
            semantic=round(r.get("semantic_score", 0), 4),
            temporal=round(r.get("temporal_score", 0), 4),
            continuity=round(r.get("continuity_score", 0), 4),
            final=round(r.get("final_score", 0), 4),
        ),
    )


@router.post("/search", response_model=SearchResponse)
async def search(
    req: SearchRequest,
    db: AsyncSession = Depends(get_db),
) -> SearchResponse:
    """
    Episodic semantic search.
    Returns ranked memory chunks with score breakdowns + optional LLM synthesis.
    """
    # Run the episodic pipeline
    pipeline_output = await run_episodic_pipeline(
        session=db,
        query=req.query,
        top_k=req.top_k,
        alpha=req.alpha,
        beta=req.beta,
        gamma=req.gamma,
        similarity_threshold=req.similarity_threshold,
        document_id=req.document_id,
    )

    primary = pipeline_output["results"]
    related = pipeline_output["related_memories"]

    # LLM synthesis over top results
    llm_response = None
    if req.include_llm_response:
        llm_response = await generate_response(req.query, primary[:5])

    # Save to query history (non-fatal — don't let history errors kill the response)
    try:
        import uuid as _uuid
        result_ids = [r["id"] for r in primary]
        await db.execute(
            text("""
                INSERT INTO query_history (id, query, result_ids, result_count)
                VALUES (:id, :query, :result_ids, :result_count)
            """),
            {
                "id": str(_uuid.uuid4()),
                "query": req.query,
                "result_ids": result_ids,
                "result_count": len(primary),
            },
        )
        await db.commit()
    except Exception:
        await db.rollback()

    return SearchResponse(
        query=req.query,
        results=[_format_result(r) for r in primary],
        related_memories=[_format_result(r) for r in related],
        llm_response=llm_response,
        result_count=len(primary),
        weights={"alpha": req.alpha, "beta": req.beta, "gamma": req.gamma},
    )
