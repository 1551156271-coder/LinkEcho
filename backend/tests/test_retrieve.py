from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.corpus import CorpusRecord, import_passages
from app.main import create_app
from app.models import Base, Passage


def test_retrieve_returns_attributed_candidates_without_storing_user_text():
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        import_passages(
            session,
            [
                CorpusRecord(
                    external_id="zhu-ziqing-beiying-001",
                    work_title="背影",
                    author="朱自清",
                    language="zh-Hans",
                    source_url="https://example.test/beiying",
                    source_line=1,
                    text="我最不能忘记的是他的背影。",
                )
            ],
        )

    user_text = "傍晚想起远方的父亲，心里有些难过。"
    response = TestClient(create_app(engine)).post("/api/retrieve", json={"text": user_text})

    assert response.status_code == 200
    candidate = response.json()["candidates"][0]
    assert candidate["workTitle"] == "背影"
    assert candidate["author"] == "朱自清"
    assert candidate["sourceUrl"] == "https://example.test/beiying"

    with Session(engine) as session:
        stored_text = session.scalars(select(Passage.text)).all()
    assert user_text not in stored_text
