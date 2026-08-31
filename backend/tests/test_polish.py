from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.corpus import CorpusRecord, import_passages
from app.main import create_app
from app.models import Base


class FakeDeepSeekClient:
    def __init__(self) -> None:
        self.passages = []
        self.mode = None

    def polish(self, text, passages, style_profile, *, mode):
        self.passages = passages
        self.mode = mode
        return {
            "polishedText": "傍晚的风慢慢落下来，我想起远方的父亲。",
            "changeNotes": ["补入了可感知的环境细节。"],
        }


def test_polish_resolves_passage_ids_on_server_and_returns_attribution():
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

    client = FakeDeepSeekClient()
    app = create_app(engine)
    app.state.deepseek_client = client
    response = TestClient(app).post(
        "/api/polish",
        json={"text": "我想父亲。", "passageIds": [1], "mode": "deep"},
    )

    assert response.status_code == 200
    assert response.json()["polishedText"] == "傍晚的风慢慢落下来，我想起远方的父亲。"
    assert response.json()["sources"][0]["id"] == 1
    assert client.passages[0].external_id == "zhu-ziqing-beiying-001"
    assert client.mode == "deep"


def test_polish_rejects_duplicate_passage_ids():
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    app = create_app(engine)

    response = TestClient(app).post(
        "/api/polish",
        json={"text": "我想父亲。", "passageIds": [1, 1]},
    )

    assert response.status_code == 422


def test_polish_rejects_unknown_rewrite_mode():
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    app = create_app(engine)

    response = TestClient(app).post(
        "/api/polish",
        json={"text": "我想父亲。", "passageIds": [1], "mode": "strongest"},
    )

    assert response.status_code == 422


class VerboseFakeDeepSeekClient:
    def polish(self, text, passages, style_profile, *, mode):
        return {
            "polishedText": "润色后的文字。",
            "changeNotes": [
                "保留原文，未作改动。",
                "调整了开头的叙述节奏。",
                "删去重复表述，使语意更凝练。",
                "重组了转折句，增强上下文衔接。",
                "收束语气，使情绪表达更克制。",
            ],
        }


def test_polish_removes_redundant_notes_and_limits_the_response_to_three():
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
                    external_id="zhu-ziqing-hehua-001",
                    work_title="荷塘月色",
                    author="朱自清",
                    language="zh-Hans",
                    source_url="https://example.test/hehua",
                    source_line=1,
                    text="曲曲折折的荷塘上面，弥望的是田田的叶子。",
                )
            ],
        )

    app = create_app(engine)
    app.state.deepseek_client = VerboseFakeDeepSeekClient()
    response = TestClient(app).post(
        "/api/polish",
        json={"text": "我想起了从前。", "passageIds": [1]},
    )

    assert response.status_code == 200
    assert response.json()["changeNotes"] == [
        "调整了开头的叙述节奏。",
        "删去重复表述，使语意更凝练。",
        "重组了转折句，增强上下文衔接。",
    ]
