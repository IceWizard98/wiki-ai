from app.adapters.embedding.local_embedding import LocalEmbeddingClient
from app.adapters.embedding.openai_embedding import OpenAIEmbeddingClient
from app.config import Settings
from app.ports.embedding_client import EmbeddingClient


def create_embedding_client(settings: Settings) -> EmbeddingClient:
    """Factory function to create the appropriate embedding client."""
    match settings.embedding_provider:
        case "local":
            return LocalEmbeddingClient(settings.embedding_model)
        case "openai":
            return OpenAIEmbeddingClient(settings.embedding_model, settings.openai_api_key)
        case _:
            raise ValueError(f"Provider embedding non supportato: {settings.embedding_provider}")
