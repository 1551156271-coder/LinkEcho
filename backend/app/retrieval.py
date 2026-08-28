from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Passage
from app.schemas import Candidate


def _cjk_characters(value: str) -> set[str]:
    return {character for character in value if "\u4e00" <= character <= "\u9fff"}


def retrieve_candidates(session: Session, text: str, limit: int = 5) -> list[Candidate]:
    """Rank approved passages locally without persisting the user's input."""
    query_characters = _cjk_characters(text)
    passages = session.scalars(select(Passage)).all()

    def score(passage: Passage) -> tuple[int, int]:
        overlap = _cjk_characters(passage.text) & query_characters
        return (sum(passage.text.count(character) for character in overlap), -passage.id)

    ranked = sorted(passages, key=score, reverse=True)[:limit]
    candidates: list[Candidate] = []
    for passage in ranked:
        overlap = "、".join(sorted(_cjk_characters(passage.text) & query_characters)[:3])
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
