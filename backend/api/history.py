"""
GET /history — Retrieve past query sessions.
"""

from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.connection import get_db

router = APIRouter()


class HistoryEntry(BaseModel):
    id: str
    query: str
    created_at: datetime
    result_count: int


@router.get("/history", response_model=List[HistoryEntry])
async def get_history(
    limit: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve the most recent query history entries."""
    result = await db.execute(
        text("""
            SELECT id::text, query, created_at, result_count
            FROM query_history
            ORDER BY created_at DESC
            LIMIT :limit
        """),
        {"limit": limit},
    )
    rows = result.mappings().all()
    return [HistoryEntry(**dict(row)) for row in rows]


@router.delete("/history")
async def clear_history(db: AsyncSession = Depends(get_db)):
    """Clear all query history."""
    await db.execute(text("DELETE FROM query_history"))
    await db.commit()
    return {"status": "cleared"}
