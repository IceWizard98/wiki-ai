import pytest
import sqlite3
from pathlib import Path
from datetime import datetime

import sqlite_vec

from app.domain.article import Article


class MockLLMClient:
    """Mock LLMClient configurabile per i test."""

    def __init__(self, response: str = "risposta mock"):
        self._response = response
        self._structured_response = None
        self.call_count = 0

    def set_response(self, response: str) -> None:
        self._response = response

    def set_structured_response(self, obj) -> None:
        self._structured_response = obj

    async def generate(self, prompt: str, system: str | None = None) -> str:
        self.call_count += 1
        return self._response

    async def generate_structured(self, prompt: str, schema, system: str | None = None):
        self.call_count += 1
        if self._structured_response is not None:
            return self._structured_response
        return schema.model_validate({})


@pytest.fixture
def mock_llm():
    return MockLLMClient()


@pytest.fixture
def tmp_pages_dir(tmp_path: Path) -> Path:
    pages = tmp_path / "pages"
    pages.mkdir()
    (pages / ".cache").mkdir()
    return pages


@pytest.fixture
def test_article() -> Article:
    return Article(
        slug="fotosintesi",
        title="Fotosintesi",
        description="Processo biologico delle piante",
        tags=["Biologia", "Botanica"],
        body_md="La **fotosintesi** è un processo biologico.",
        created_at=datetime(2024, 1, 1),
        updated_at=datetime(2024, 1, 1),
    )
