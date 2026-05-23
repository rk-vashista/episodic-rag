"""
Episodic Retrieval Pipeline.
Orchestrates: semantic search → temporal scoring → continuity scoring →
hybrid reranking → related memory discovery.

FinalScore = α·SemanticSimilarity + β·TemporalRelevance + γ·ContextContinuity
"""

from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import get_settings
from backend.ingestion.embedder import embed_query
from backend.retrieval.semantic import semantic_search
from backend.retrieval.temporal import apply_temporal_scores
from backend.retrieval.continuity import apply_continuity_scores


async def run_episodic_pipeline(
    session: AsyncSession,
    query: str,
    top_k: int = 10,
    alpha: float = 0.6,
    beta: float = 0.2,
    gamma: float = 0.2,
    similarity_threshold: float = 0.3,
    document_id: Optional[str] = None,
) -> dict:
    """
    Full episodic retrieval pipeline.

    Returns:
        {
            "results": [...],           # primary results with full score breakdown
            "related_memories": [...],  # secondary related memories
        }
    """
    settings = get_settings()

    # ── Step 1: Embed the query ───────────────────────────────────────────────
    query_embedding = embed_query(query)

    # ── Step 2: Semantic search (pgvector) ────────────────────────────────────
    raw_results = await semantic_search(
        session=session,
        query_embedding=query_embedding,
        top_k=top_k * 2,  # fetch more candidates for reranking
        similarity_threshold=similarity_threshold,
        document_id=document_id,
    )

    if not raw_results:
        return {"results": [], "related_memories": []}

    # ── Step 3: Temporal scoring ──────────────────────────────────────────────
    raw_results = apply_temporal_scores(raw_results)

    # ── Step 4: Context continuity scoring ────────────────────────────────────
    raw_results = await apply_continuity_scores(session, raw_results)

    # ── Step 5: Hybrid episodic scoring ──────────────────────────────────────
    for r in raw_results:
        r["final_score"] = (
            alpha * r["semantic_score"]
            + beta * r["temporal_score"]
            + gamma * r["continuity_score"]
        )
        r["alpha"] = alpha
        r["beta"] = beta
        r["gamma"] = gamma

    # Sort by final score descending, take top_k
    raw_results.sort(key=lambda x: x["final_score"], reverse=True)
    primary_results = raw_results[:top_k]

    # ── Step 6: Related memory discovery ─────────────────────────────────────
    # Use the top result's embedding as a second query to find adjacent memories
    related_memories = []
    if primary_results:
        top_result_id = primary_results[0]["id"]
        top_semantic_score = primary_results[0]["semantic_score"]

        # Find semantically related chunks NOT already in primary results
        primary_ids = {r["id"] for r in primary_results}

        related_raw = await semantic_search(
            session=session,
            query_embedding=query_embedding,
            top_k=top_k + len(primary_ids),
            similarity_threshold=max(0.2, similarity_threshold - 0.1),
            document_id=document_id,
        )

        related_raw = apply_temporal_scores(related_raw)
        related_raw = await apply_continuity_scores(session, related_raw)

        for r in related_raw:
            if r["id"] not in primary_ids:
                r["final_score"] = (
                    alpha * r["semantic_score"]
                    + beta * r["temporal_score"]
                    + gamma * r["continuity_score"]
                )
                related_memories.append(r)

        related_memories.sort(key=lambda x: x["final_score"], reverse=True)
        related_memories = related_memories[:5]  # surface top 5 related memories

    return {
        "results": primary_results,
        "related_memories": related_memories,
    }
