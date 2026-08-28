from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.corpus import CorpusRecord, import_passages
from app.models import Base, Passage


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
