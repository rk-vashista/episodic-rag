"""
POST /ingest — Upload and index a research document.
"""

import uuid
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.connection import get_db
from backend.db.models import Memory, Relationship
from backend.ingestion.chunker import chunk_text
from backend.ingestion.embedder import embed_texts
from backend.ingestion.parser import extract_text

router = APIRouter()


class IngestResponse(BaseModel):
    document_id: str
    filename: str
    chunk_count: int
    status: str


@router.post("/ingest", response_model=IngestResponse)
async def ingest_document(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
) -> IngestResponse:
    """
    Upload a PDF, TXT, or Markdown file.
    The document is parsed → chunked → embedded → stored in NeonDB.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided.")

    # ── Read file bytes ───────────────────────────────────────────────────────
    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Empty file uploaded.")

    # ── Extract text ──────────────────────────────────────────────────────────
    try:
        raw_text = extract_text(file_bytes, file.filename)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    if not raw_text.strip():
        raise HTTPException(status_code=422, detail="Could not extract text from file.")

    # ── Chunk ─────────────────────────────────────────────────────────────────
    chunks = chunk_text(raw_text, chunk_size=5, overlap=1)
    if not chunks:
        raise HTTPException(status_code=422, detail="Document produced no chunks.")

    # ── Embed ─────────────────────────────────────────────────────────────────
    chunk_texts_list = [c.text for c in chunks]
    embeddings = embed_texts(chunk_texts_list)

    # ── Persist ───────────────────────────────────────────────────────────────
    document_id = str(uuid.uuid4())

    # asyncpg does not support :name::vector cast syntax in text() statements.
    # We inline the embedding float array as a SQL literal (safe — it's pure floats)
    # and use standard named params for all other columns.
    memory_ids: List[str] = []
    for chunk, embedding in zip(chunks, embeddings):
        mem_id = str(uuid.uuid4())
        memory_ids.append(mem_id)

        embedding_literal = "'[" + ",".join(str(v) for v in embedding) + "]'::vector"

        await db.execute(
            text(f"""
                INSERT INTO memories
                    (id, content, embedding, document_id, filename, chunk_index)
                VALUES
                    (:id, :content, {embedding_literal}, :document_id, :filename, :chunk_index)
            """),
            {
                "id": mem_id,
                "content": chunk.text,
                "document_id": document_id,
                "filename": file.filename,
                "chunk_index": chunk.index,
            },
        )

    # Insert adjacent relationships
    for i, chunk in enumerate(chunks):
        if chunk.next_index is not None and chunk.next_index < len(memory_ids):
            await db.execute(
                text("""
                    INSERT INTO relationships
                        (source_id, target_id, relationship_type, similarity_score)
                    VALUES
                        (:src, :tgt, 'adjacent', 1.0)
                """),
                {
                    "src": memory_ids[i],
                    "tgt": memory_ids[chunk.next_index],
                },
            )

    await db.commit()

    return IngestResponse(
        document_id=document_id,
        filename=file.filename,
        chunk_count=len(chunks),
        status="success",
    )
