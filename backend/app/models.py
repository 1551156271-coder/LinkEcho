from __future__ import annotations

from typing import Any

from sqlalchemy import JSON, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import TypeDecorator

from app.embeddings import DEFAULT_EMBEDDING_DIMENSION

try:
    from pgvector.sqlalchemy import Vector
except ImportError:  # pragma: no cover - dependency is required for PostgreSQL runs
    Vector = None  # type: ignore[assignment,misc]


class Base(DeclarativeBase):
    pass


class EmbeddingVector(TypeDecorator[list[float]]):
    """Use pgvector on PostgreSQL and JSON for lightweight SQLite tests."""

    impl = JSON
    cache_ok = True

    class Comparator(TypeDecorator.Comparator):
        def cosine_distance(self, other: list[float]):
            return self.expr.op("<=>")(other)

    comparator_factory = Comparator

    def __init__(self, dimensions: int, **kwargs: object) -> None:
        self.dimensions = dimensions
        super().__init__(**kwargs)

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            if Vector is None:
                raise RuntimeError("pgvector is required for PostgreSQL embeddings")
            return dialect.type_descriptor(Vector(self.dimensions))
        return dialect.type_descriptor(JSON())


class Passage(Base):
    __tablename__ = "passages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    external_id: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    work_title: Mapped[str] = mapped_column(String(255))
    author: Mapped[str] = mapped_column(String(255))
    language: Mapped[str] = mapped_column(String(32))
    source_url: Mapped[str] = mapped_column(String(2048))
    source_line: Mapped[int | None] = mapped_column(Integer, nullable=True)
    text: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float] | None] = mapped_column(
        EmbeddingVector(DEFAULT_EMBEDDING_DIMENSION), nullable=True
    )
    metadata_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
