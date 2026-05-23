"""
Semantic similarity retrieval using pgvector.
Uses cosine distance (<=> operator) with an optional document_id filter.
"""

from typing import List, Optional
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import get_settings


async def semantic_search(
    session: AsyncSession,
    query_embedding: List[float],
    top_k: int,
    similarity_threshold: float,
    document_id: Optional[str] = None,
) -> List[dict]:
    """
    Retrieve top-K most semantically similar chunks from pgvector.

    Returns list of dicts with keys:
        id, content, document_id, filename, created_at,
        chunk_index, topics, semantic_score
    """
    embedding_literal = "'[" + ",".join(str(v) for v in query_embedding) + "]'::vector"

    doc_filter = "AND document_id = :doc_id" if document_id else ""

    sql = f"""
        SELECT
            id::text,
            content,
            document_id,
            filename,
            created_at,
            chunk_index,
            topics,
            1 - (embedding <=> {embedding_literal}) AS semantic_score
        FROM memories
        WHERE 1 - (embedding <=> {embedding_literal}) >= :threshold
        {doc_filter}
        ORDER BY embedding <=> {embedding_literal}
        LIMIT :top_k
    """

    params: dict = {
        "threshold": similarity_threshold,
        "top_k": top_k,
    }
    if document_id:
        params["doc_id"] = document_id

    result = await session.execute(text(sql), params)
    rows = result.mappings().all()

    return [dict(row) for row in rows]


async def get_embeddings_by_ids(
    session: AsyncSession,
    ids: List[str],
) -> dict[str, List[float]]:
    """Fetch embeddings for a list of memory IDs (for related memory discovery)."""
    if not ids:
        return {}

    # Inline UUIDs as array literal — asyncpg doesn't support :param::type syntax.
    ids_literal = "ARRAY[" + ",".join(f"'{id}'" for id in ids) + "]::uuid[]"
    sql = f"""
        SELECT id::text, embedding::text
        FROM memories
        WHERE id = ANY({ids_literal})
    """
    result = await session.execute(text(sql))
    rows = result.mappings().all()

    out = {}
    for row in rows:
        # Parse the vector string back to a list of floats
        vec_str = row["embedding"].strip("[]")
        out[row["id"]] = [float(v) for v in vec_str.split(",")]
    return out
