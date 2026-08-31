from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.corpus import CorpusRecord, import_passages
from app.models import Base, Passage


class FakeEmbedder:
    def __init__(self):
        self.calls = []

    def encode(self, texts):
        self.calls.append(texts)
        return [[float(index)] + [1.0] * 511 for index, _ in enumerate(texts, start=1)]


def test_import_passages_is_idempotent_by_external_id():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    record = CorpusRecord(
        external_id="zhu-ziqing-beiying-001",
        work_title="背影",
        author="朱自清",
        language="zh-Hans",
        source_url="https://example.test/beiying",
        source_line=1,
        text="我最不能忘记的是他的背影。",
    )

    with Session(engine) as session:
        assert import_passages(session, [record]) == 1
        assert import_passages(session, [record]) == 0

        passages = session.scalars(select(Passage)).all()

    assert len(passages) == 1
    assert passages[0].external_id == record.external_id
    assert passages[0].text == record.text


def test_import_passages_embeds_only_new_records():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    record = CorpusRecord(
        external_id="zhu-ziqing-beiying-002",
        work_title="背影",
        author="朱自清",
        language="zh-Hans",
        source_url="https://example.test/beiying",
        source_line=2,
        text="我看见他的背影。",
    )
    embedder = FakeEmbedder()

    with Session(engine) as session:
        assert import_passages(session, [record], embedder=embedder) == 1
        assert import_passages(session, [record], embedder=embedder) == 0
        passage = session.scalar(select(Passage).where(Passage.external_id == record.external_id))

    assert embedder.calls == [[record.text]]
    assert len(passage.embedding) == 512
    assert passage.embedding[0] == 1.0
