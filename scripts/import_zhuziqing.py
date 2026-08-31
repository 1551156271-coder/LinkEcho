"""Load the approved Zhu Ziqing JSONL corpus into LinkEcho's database."""

from __future__ import annotations

import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy.orm import Session  # noqa: E402

from app.corpus import CorpusRecord, import_passages  # noqa: E402
from app.db import create_db_engine, ensure_pgvector_extension  # noqa: E402
from app.embeddings import BGEEmbeddingClient  # noqa: E402
from app.models import Base  # noqa: E402


CORPUS_PATH = Path(__file__).resolve().parents[1] / "data" / "zhuziqing" / "passages.jsonl"


def load_records(path: Path) -> list[CorpusRecord]:
    records: list[CorpusRecord] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            records.append(CorpusRecord.model_validate_json(line))
        except ValueError as error:
            raise ValueError(f"Invalid corpus record at line {line_number}: {error}") from error
    return records


def main() -> None:
    engine = create_db_engine()
    ensure_pgvector_extension(engine)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        inserted = import_passages(
            session, load_records(CORPUS_PATH), embedder=BGEEmbeddingClient()
        )
    print(f"Imported {inserted} Zhu Ziqing passages.")


if __name__ == "__main__":
    main()
