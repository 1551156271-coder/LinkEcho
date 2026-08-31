from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.embeddings import DEFAULT_EMBEDDING_DIMENSION, EmbeddingClient
from app.models import Passage


class CorpusRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    external_id: str = Field(min_length=1, max_length=255)
    work_title: str = Field(min_length=1, max_length=255)
    author: str = Field(min_length=1, max_length=255)
    language: str = Field(min_length=1, max_length=32)
    source_url: str = Field(min_length=1, max_length=2048)
    source_line: int | None = Field(default=None, ge=1)
    text: str = Field(min_length=1)


def import_passages(
    session: Session,
    records: list[CorpusRecord],
    *,
    embedder: EmbeddingClient | None = None,
) -> int:
    """Insert approved corpus records once, keyed by immutable external IDs."""
    if not records:
        return 0
    external_ids = [record.external_id for record in records]
    existing_ids = set(
        session.scalars(
            select(Passage.external_id).where(Passage.external_id.in_(external_ids))
        ).all()
    )
    new_records = []
    seen_ids: set[str] = set()
    for record in records:
        if record.external_id in existing_ids or record.external_id in seen_ids:
            continue
        seen_ids.add(record.external_id)
        new_records.append(record)

    embeddings = (
        embedder.encode([record.text for record in new_records])
        if embedder and new_records
        else []
    )
    if embedder and len(embeddings) != len(new_records):
        raise ValueError("embedding client returned an unexpected number of vectors")
    if embedder and any(len(vector) != DEFAULT_EMBEDDING_DIMENSION for vector in embeddings):
        raise ValueError(
            f"embedding vectors must have {DEFAULT_EMBEDDING_DIMENSION} dimensions"
        )

    for index, record in enumerate(new_records):
        session.add(
            Passage(
                external_id=record.external_id,
                work_title=record.work_title,
                author=record.author,
                language=record.language,
                source_url=record.source_url,
                source_line=record.source_line,
                text=record.text,
                embedding=embeddings[index] if embedder else None,
            )
        )
    session.commit()
    return len(new_records)
