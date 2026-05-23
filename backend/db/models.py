import uuid
from datetime import datetime
from typing import List, Optional

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    UUID,
    ARRAY,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    DateTime,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.db.connection import Base


class Memory(Base):
    """A single semantically chunked piece of a research document."""

    __tablename__ = "memories"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[Optional[List[float]]] = mapped_column(Vector(384))
    document_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    filename: Mapped[Optional[str]] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    topics: Mapped[Optional[List[str]]] = mapped_column(ARRAY(String))

    # Relationships
    source_relationships: Mapped[List["Relationship"]] = relationship(
        "Relationship",
        foreign_keys="Relationship.source_id",
        back_populates="source",
        cascade="all, delete-orphan",
    )
    target_relationships: Mapped[List["Relationship"]] = relationship(
        "Relationship",
        foreign_keys="Relationship.target_id",
        back_populates="target",
    )


class Relationship(Base):
    """Semantic or adjacency link between two memory chunks."""

    __tablename__ = "relationships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("memories.id", ondelete="CASCADE"), index=True
    )
    target_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("memories.id", ondelete="CASCADE"), index=True
    )
    relationship_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # 'adjacent' | 'semantic'
    similarity_score: Mapped[float] = mapped_column(Float, nullable=False)

    source: Mapped["Memory"] = relationship(
        "Memory", foreign_keys=[source_id], back_populates="source_relationships"
    )
    target: Mapped["Memory"] = relationship(
        "Memory", foreign_keys=[target_id], back_populates="target_relationships"
    )


class QueryHistory(Base):
    """Stores past user queries for the history panel."""

    __tablename__ = "query_history"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    query: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    result_ids: Mapped[Optional[List[str]]] = mapped_column(ARRAY(String))
    result_count: Mapped[int] = mapped_column(Integer, default=0)
