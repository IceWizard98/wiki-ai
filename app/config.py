from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # LLM principale
    llm_provider: Literal["anthropic", "openai", "ollama"] = "anthropic"
    llm_model: str = "claude-sonnet-4-6"
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"

    # Embedding
    embedding_provider: Literal["local", "openai"] = "local"
    embedding_model: str = "paraphrase-multilingual-mpnet-base-v2"
    embedding_dim: int = 768

    # Paths
    pages_dir: Path = Path("./pages")
    db_path: Path = Path("./data/wiki.db")
    sitemap_path: Path = Path("./data/sitemap.xml")
    site_base_url: str = "http://localhost:8000"

    # Pipeline tuning
    section_parallelism: int = 4
    forward_linker_topk: int = 15
    backlink_topk: int = 10

    # Step-specific model overrides (empty = use llm_model)
    llm_model_writer: str = ""
    llm_model_fast: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()


def get_writer_model(settings: Settings) -> str:
    return settings.llm_model_writer or settings.llm_model


def get_fast_model(settings: Settings) -> str:
    return settings.llm_model_fast or settings.llm_model
