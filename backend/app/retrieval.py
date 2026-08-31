from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.embeddings import DEFAULT_EMBEDDING_DIMENSION, EmbeddingClient
from app.models import Passage
from app.schemas import Candidate


def _cjk_characters(value: str) -> set[str]:
    return {character for character in value if "\u4e00" <= character <= "\u9fff"}


def _passages_by_vector(
    session: Session, text: str, embedder: EmbeddingClient, limit: int
) -> list[Passage]:
    vectors = embedder.encode([text])
    if len(vectors) != 1 or len(vectors[0]) != DEFAULT_EMBEDDING_DIMENSION:
        raise ValueError(
            f"query embedding must have {DEFAULT_EMBEDDING_DIMENSION} dimensions"
        )
    query = select(Passage).where(Passage.embedding.is_not(None))
    query = query.order_by(Passage.embedding.cosine_distance(vectors[0])).limit(limit)
    return list(session.scalars(query).all())


def retrieve_candidates(
    session: Session,
    text: str,
    embedder: EmbeddingClient | None = None,
    limit: int = 5,
) -> list[Candidate]:
    """Rank approved passages locally without persisting the user's input."""
    if embedder and session.get_bind().dialect.name == "postgresql":
        passages = _passages_by_vector(session, text, embedder, limit)
    else:
        query_characters = _cjk_characters(text)
        passages = session.scalars(select(Passage)).all()

        def score(passage: Passage) -> tuple[int, int]:
            overlap = _cjk_characters(passage.text) & query_characters
            return (sum(passage.text.count(character) for character in overlap), -passage.id)

        passages = sorted(passages, key=score, reverse=True)[:limit]
    candidates: list[Candidate] = []
    for passage in passages:
        overlap = "、".join(
            sorted(_cjk_characters(passage.text) & _cjk_characters(text))[:3]
        )
        reason = f"与原文共享意象或情绪线索：{overlap}" if overlap else "可作节制叙述的参考"
        candidates.append(
            Candidate(
                id=passage.id,
                workTitle=passage.work_title,
                author=passage.author,
                excerpt=passage.text,
                sourceUrl=passage.source_url,
                sourceLine=passage.source_line,
                reason=reason,
            )
        )
    return candidates
