from app.retrieval import retrieve_candidates
from app.models import Passage


class FakeEmbedder:
    def encode(self, texts):
        assert texts == ["父亲离家以后，我常常想起他"]
        return [[1.0] + [0.0] * 511]


class FakeSession:
    class Bind:
        class Dialect:
            name = "postgresql"

        dialect = Dialect()

    def __init__(self):
        self.query = None

    def get_bind(self):
        return self.Bind()

    def scalars(self, query):
        self.query = query
        passage = Passage(
            id=7,
            external_id="beiying-007",
            work_title="背影",
            author="朱自清",
            language="zh-Hans",
            source_url="https://example.test/beiying",
            text="我想起父亲。",
            embedding=[1.0] + [0.0] * 511,
        )
        class Result:
            def all(self):
                return [passage]

        return Result()


def test_postgres_retrieval_builds_cosine_distance_query():
    session = FakeSession()

    candidates = retrieve_candidates(
        session,
        "父亲离家以后，我常常想起他",
        embedder=FakeEmbedder(),
    )

    assert candidates[0].id == 7
    assert "<=>" in str(session.query)
