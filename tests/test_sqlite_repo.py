import pytest
from pathlib import Path
from datetime import datetime

from app.adapters.persistence.sqlite_article_repo import SQLiteArticleRepo
from app.domain.article import Article


DIM = 4  # dimensione piccola per i test


@pytest.fixture
def repo(tmp_path: Path) -> SQLiteArticleRepo:
    db = tmp_path / "test.db"
    return SQLiteArticleRepo(db, embedding_dim=DIM)


def _make_article(slug: str, title: str) -> Article:
    return Article(
        slug=slug,
        title=title,
        description=f"Descrizione di {title}",
        tags=["Test"],
        body_md=f"# {title}\n\nContenuto.",
        created_at=datetime(2024, 1, 1),
        updated_at=datetime(2024, 1, 1),
    )


def _make_embedding(dim: int = DIM, value: float = 0.1) -> list[float]:
    return [value] * dim


def test_save_and_get(repo):
    article = _make_article("fotosintesi", "Fotosintesi")
    emb = _make_embedding()

    repo.save(article, emb)
    retrieved = repo.get("fotosintesi")

    assert retrieved is not None
    assert retrieved.slug == "fotosintesi"
    assert retrieved.title == "Fotosintesi"
    assert retrieved.description == "Descrizione di Fotosintesi"


def test_exists_true(repo):
    article = _make_article("fotosintesi", "Fotosintesi")
    repo.save(article, _make_embedding())
    assert repo.exists("fotosintesi") is True


def test_exists_false(repo):
    assert repo.exists("inesistente") is False


def test_list_recent(repo):
    for i, slug in enumerate(["a", "b", "c"]):
        art = _make_article(slug, slug.upper())
        art.created_at = datetime(2024, 1, i + 1)
        art.updated_at = datetime(2024, 1, i + 1)
        repo.save(art, _make_embedding())

    recent = repo.list_recent(limit=10)
    assert len(recent) == 3
    assert recent[0].slug == "c"  # più recente prima


def test_update_body(repo):
    article = _make_article("fotosintesi", "Fotosintesi")
    repo.save(article, _make_embedding())

    repo.update_body("fotosintesi", "Corpo aggiornato.")
    retrieved = repo.get("fotosintesi")

    assert retrieved.body_md == "Corpo aggiornato."


def test_list_slugs(repo):
    repo.save(_make_article("a", "A"), _make_embedding())
    repo.save(_make_article("b", "B"), _make_embedding())

    slugs = repo.list_slugs()
    assert "a" in slugs
    assert "b" in slugs


def test_update_links_and_backlinks(repo):
    repo.save(_make_article("pianta", "Pianta"), _make_embedding(value=0.1))
    repo.save(_make_article("clorofilla", "Clorofilla"), _make_embedding(value=0.2))

    # pianta linka clorofilla
    repo.update_links("pianta", [("clorofilla", "clorofilla")])

    backlinks = repo.get_backlinks("clorofilla")
    assert len(backlinks) == 1
    assert backlinks[0].slug == "pianta"
