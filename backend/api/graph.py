"""
GET /graph — Returns document nodes and semantic edges for the graph view.
"""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.connection import get_db

router = APIRouter()


@router.get("/graph")
async def get_graph(db: AsyncSession = Depends(get_db)):
    """
    Returns:
      nodes: [{id, label, chunk_count, created_at}]
      edges: [{source, target, weight}]  — aggregated from semantic relationships
    """
    nodes_sql = """
        SELECT
            document_id,
            filename,
            COUNT(*) AS chunk_count,
            MIN(created_at) AS created_at
        FROM memories
        GROUP BY document_id, filename
        ORDER BY MIN(created_at)
    """
    nodes_result = await db.execute(text(nodes_sql))
    nodes_rows = nodes_result.mappings().all()

    nodes = [
        {
            "id": row["document_id"],
            "label": row["filename"],
            "chunk_count": row["chunk_count"],
            "created_at": row["created_at"].isoformat() if row["created_at"] else None,
        }
        for row in nodes_rows
    ]

    # Aggregate chunk-level semantic relationships up to document-level edges.
    # Pick the max similarity score across all chunk pairs for each doc pair,
    # and normalise the pair so (A→B) and (B→A) collapse into one edge.
    edges_sql = """
        SELECT
            LEAST(m1.document_id, m2.document_id)    AS doc_a,
            GREATEST(m1.document_id, m2.document_id) AS doc_b,
            MAX(r.similarity_score)                   AS weight
        FROM relationships r
        JOIN memories m1 ON r.source_id = m1.id
        JOIN memories m2 ON r.target_id = m2.id
        WHERE r.relationship_type = 'semantic'
          AND m1.document_id != m2.document_id
        GROUP BY doc_a, doc_b
    """
    edges_result = await db.execute(text(edges_sql))
    edges_rows = edges_result.mappings().all()

    edges = [
        {
            "source": row["doc_a"],
            "target": row["doc_b"],
            "weight": round(float(row["weight"]), 4),
        }
        for row in edges_rows
    ]

    return {"nodes": nodes, "edges": edges}
