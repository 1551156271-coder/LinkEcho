from app.embeddings import BGEEmbeddingClient
import pytest


class FakeModel:
    def encode(self, texts, **kwargs):
        assert kwargs["normalize_embeddings"] is True
        return [[3.0, 4.0] if text == "甲" else [4.0, 3.0] for text in texts]


def test_bge_client_encodes_and_normalizes_with_lazy_model():
    client = BGEEmbeddingClient(model_name="fake", model_factory=lambda _: FakeModel())

    assert client._model is None
    assert client.encode(["甲", "乙"]) == [[0.6, 0.8], [0.8, 0.6]]
    assert client._model is not None
    assert client.encode([]) == []


def test_bge_client_rejects_non_positive_batch_size():
    with pytest.raises(ValueError, match="positive"):
        BGEEmbeddingClient(model_factory=lambda _: FakeModel(), batch_size=0)
