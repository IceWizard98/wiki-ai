from __future__ import annotations

from openai import AsyncOpenAI


class OpenAIEmbeddingClient:
    """Embedding client using OpenAI API."""

    def __init__(self, model_name: str, api_key: str) -> None:
        self._model = model_name
        self._client = AsyncOpenAI(api_key=api_key)

    @property
    def dimensions(self) -> int:
        """Get embedding dimensions based on model."""
        if "3-large" in self._model:
            return 3072
        return 1536  # text-embedding-3-small and others

    async def embed(self, text: str) -> list[float]:
        """Generate embedding for a single text."""
        response = await self._client.embeddings.create(model=self._model, input=text)
        return response.data[0].embedding

    async def embed_many(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts."""
        response = await self._client.embeddings.create(model=self._model, input=texts)
        return [item.embedding for item in sorted(response.data, key=lambda x: x.index)]
