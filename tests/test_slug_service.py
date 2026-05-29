import pytest
from app.services.slug_service import slugify_topic, ensure_unique, normalize_topic


def test_slugify_accents():
    assert slugify_topic("Àlbero") == "albero"
    assert slugify_topic("Clorofìlla") == "clorofilla"


def test_slugify_spaces():
    assert slugify_topic("Rivoluzione Francese") == "rivoluzione-francese"


def test_slugify_special_chars():
    assert slugify_topic("L'Acqua H₂O") == "l-acqua-h2o"


def test_ensure_unique_no_collision():
    result = ensure_unique("fotosintesi", exists_fn=lambda s: False)
    assert result == "fotosintesi"


def test_ensure_unique_collision():
    existing = {"fotosintesi"}
    result = ensure_unique("fotosintesi", exists_fn=lambda s: s in existing)
    assert result == "fotosintesi-2"


def test_ensure_unique_multiple_collisions():
    existing = {"fotosintesi", "fotosintesi-2"}
    result = ensure_unique("fotosintesi", exists_fn=lambda s: s in existing)
    assert result == "fotosintesi-3"


def test_normalize_topic():
    assert normalize_topic("  fotosintesi  ") == "fotosintesi"
    assert normalize_topic("fotosintesi!") == "fotosintesi"
    assert normalize_topic("fotosintesi.") == "fotosintesi"
