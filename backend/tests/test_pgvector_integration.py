import os

import pytest
from sqlalchemy import inspect, text

from app.db import create_db_engine


@pytest.mark.integration
def test_postgres_has_pgvector_512_dimension_column():
    if os.environ.get("LINKECHO_RUN_PGVECTOR_TESTS") != "1":
        pytest.skip("set LINKECHO_RUN_PGVECTOR_TESTS=1 to run the PostgreSQL smoke test")

    engine = create_db_engine()
    with engine.connect() as connection:
        extension = connection.scalar(
            text("SELECT 1 FROM pg_extension WHERE extname = 'vector'")
        )
    assert extension == 1

    embedding_column = next(
        column
        for column in inspect(engine).get_columns("passages")
        if column["name"] == "embedding"
    )
    assert "vector(512)" in str(embedding_column["type"]).lower()
