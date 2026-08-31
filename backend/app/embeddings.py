from __future__ import annotations

import math
import os
from collections.abc import Callable, Sequence
from typing import Any, Protocol


DEFAULT_EMBEDDING_MODEL = "BAAI/bge-small-zh-v1.5"
DEFAULT_EMBEDDING_DIMENSION = 512


class EmbeddingClient(Protocol):
    def encode(self, texts: list[str]) -> list[list[float]]:
        """Return one embedding vector for every input text."""


def _normalise(vector: Sequence[float]) -> list[float]:
    values = [float(value) for value in vector]
    norm = math.sqrt(sum(value * value for value in values))
    if norm == 0:
        return values
    return [value / norm for value in values]


class BGEEmbeddingClient:
    """Lazy sentence-transformers adapter for the configured BGE model."""

    def __init__(
        self,
        model_name: str | None = None,
        *,
        device: str | None = None,
        batch_size: int | None = None,
        model_factory: Callable[[str], Any] | None = None,
    ) -> None:
        self.model_name = model_name or os.environ.get(
            "EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL
        )
        self.device = device or os.environ.get("EMBEDDING_DEVICE")
        self.batch_size = (
            batch_size
            if batch_size is not None
            else int(os.environ.get("EMBEDDING_BATCH_SIZE", "32"))
        )
        if self.batch_size < 1:
            raise ValueError("EMBEDDING_BATCH_SIZE must be positive")
        self._model: Any | None = None
        self._model_factory = model_factory

    def _load_model(self) -> Any:
        if self._model is not None:
            return self._model
        if self._model_factory is not None:
            self._model = self._model_factory(self.model_name)
            return self._model

        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(self.model_name, device=self.device)
        return self._model

    def encode(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        kwargs: dict[str, Any] = {
            "batch_size": self.batch_size,
            "normalize_embeddings": True,
            "convert_to_numpy": True,
            "show_progress_bar": False,
        }
        if self.device:
            kwargs["device"] = self.device
        encoded = self._load_model().encode(texts, **kwargs)
        rows = encoded.tolist() if hasattr(encoded, "tolist") else encoded
        return [_normalise(row) for row in rows]
