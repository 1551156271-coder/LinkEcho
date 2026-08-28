from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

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


def import_passages(session: Session, records: list[CorpusRecord]) -> int:
    """Insert approved corpus records once, keyed by immutable external IDs."""
    inserted = 0
    for record in records:
        existing = session.scalar(
            select(Passage.id).where(Passage.external_id == record.external_id)
        )
        if existing is not None:
            continue
        session.add(
            Passage(
                external_id=record.external_id,
                work_title=record.work_title,
                author=record.author,
                language=record.language,
                source_url=record.source_url,
                source_line=record.source_line,
                text=record.text,
            )
        )
        inserted += 1
    session.commit()
    return inserted
