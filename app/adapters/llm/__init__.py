from app.adapters.llm.anthropic_client import AnthropicClient
from app.adapters.llm.openai_client import OpenAIClient
from app.adapters.llm.ollama_client import OllamaClient
from app.config import Settings
from app.ports.llm_client import LLMClient


def create_llm_client(settings: Settings, model_override: str | None = None) -> LLMClient:
    model = model_override or settings.llm_model
    match settings.llm_provider:
        case "anthropic":
            return AnthropicClient(model, settings.anthropic_api_key)
        case "openai":
            return OpenAIClient(model, settings.openai_api_key)
        case "ollama":
            return OllamaClient(model, settings.ollama_base_url)
        case _:
            raise ValueError(f"Provider LLM non supportato: {settings.llm_provider}")
