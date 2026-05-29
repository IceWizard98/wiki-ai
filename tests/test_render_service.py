import pytest
from app.services.render_service import resolve_wikilinks, extract_wikilinks


def test_resolve_wikilinks_known():
    body = "La [[fotosintesi|Fotosintesi]] è fondamentale."
    result = resolve_wikilinks(body, known_slugs={"fotosintesi"})
    assert '<a href="/wiki/fotosintesi" class="wiki-link">Fotosintesi</a>' in result


def test_resolve_wikilinks_unknown():
    body = "La [[slug-inesistente|testo]] appare."
    result = resolve_wikilinks(body, known_slugs=set())
    assert "<a" not in result
    assert "testo" in result


def test_resolve_wikilinks_simple_syntax():
    body = "Vedi [[fotosintesi]] per dettagli."
    result = resolve_wikilinks(body, known_slugs={"fotosintesi"})
    assert '<a href="/wiki/fotosintesi" class="wiki-link">fotosintesi</a>' in result


def test_resolve_wikilinks_mixed():
    body = "[[fotosintesi|Fotosintesi]] e [[inesistente|qualcosa]]."
    result = resolve_wikilinks(body, known_slugs={"fotosintesi"})
    assert '<a href="/wiki/fotosintesi"' in result
    assert "qualcosa" in result
    assert 'href="/wiki/inesistente"' not in result


def test_extract_wikilinks():
    body = "[[fotosintesi|Fotosintesi]] e [[clorofilla|clorofilla]]."
    links = extract_wikilinks(body)
    assert ("fotosintesi", "Fotosintesi") in links
    assert ("clorofilla", "clorofilla") in links


def test_extract_wikilinks_empty():
    body = "Testo senza link wiki."
    assert extract_wikilinks(body) == []


def test_extract_wikilinks_simple_syntax():
    body = "Vedi [[fotosintesi]]."
    links = extract_wikilinks(body)
    assert ("fotosintesi", "fotosintesi") in links
