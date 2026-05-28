from __future__ import annotations

import asyncio


class LocalEmbeddingClient:
    """Embedding client using sentence_transformers for local inference."""

    def __init__(self, model_name: str) -> None:
        self._model_name = model_name
        self._model = None  # lazy init

    def _get_model(self):
        """Lazily load the sentence_transformers model."""
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self._model_name)
        return self._model

    @property
    def dimensions(self) -> int:
        """Get embedding dimensions from the model."""
        return self._get_model().get_sentence_embedding_dimension()

    async def embed(self, text: str) -> list[float]:
        """Generate embedding for a single text."""
        model = self._get_model()
        # sentence_transformers is sync, use run_in_executor to avoid blocking event loop
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, lambda: model.encode(text))
        return result.tolist()

    async def embed_many(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts."""
        model = self._get_model()
        loop = asyncio.get_event_loop()
        results = await loop.run_in_executor(None, lambda: model.encode(texts))
        return [r.tolist() for r in results]
