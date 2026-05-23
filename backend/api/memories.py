"""
GET /memories  — Browse all indexed memories.
GET /documents — List all indexed documents.
"""

from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.connection import get_db

router = APIRouter()


class DocumentSummary(BaseModel):
    document_id: str
    filename: Optional[str]
    chunk_count: int
    created_at: datetime


class MemorySummary(BaseModel):
    id: str
    content: str
    document_id: str
    filename: Optional[str]
    created_at: datetime
    chunk_index: int


@router.get("/documents", response_model=List[DocumentSummary])
async def list_documents(db: AsyncSession = Depends(get_db)):
    """List all indexed documents with chunk counts."""
    result = await db.execute(
        text("""
            SELECT
                document_id,
                filename,
                COUNT(*) AS chunk_count,
                MIN(created_at) AS created_at
            FROM memories
            GROUP BY document_id, filename
            ORDER BY created_at DESC
        """)
    )
    rows = result.mappings().all()
    return [DocumentSummary(**dict(row)) for row in rows]


@router.get("/memories", response_model=List[MemorySummary])
async def list_memories(
    document_id: Optional[str] = Query(None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """List memory chunks, optionally filtered by document."""
    doc_filter = "WHERE document_id = :doc_id" if document_id else ""
    params = {"limit": limit, "offset": offset}
    if document_id:
        params["doc_id"] = document_id

    result = await db.execute(
        text(f"""
            SELECT id::text, content, document_id, filename, created_at, chunk_index
            FROM memories
            {doc_filter}
            ORDER BY created_at DESC, chunk_index ASC
            LIMIT :limit OFFSET :offset
        """),
        params,
    )
    rows = result.mappings().all()
    return [MemorySummary(**dict(row)) for row in rows]


@router.delete("/documents/{document_id}")
async def delete_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Delete all chunks for a specific document."""
    result = await db.execute(
        text("DELETE FROM memories WHERE document_id = :doc_id RETURNING id"),
        {"doc_id": document_id},
    )
    deleted = result.rowcount
    await db.commit()
    return {"deleted_chunks": deleted, "document_id": document_id}
