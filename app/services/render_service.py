import re

from markdown_it import MarkdownIt

from app.ports.article_repository import ArticleRepository
from app.ports.article_storage import ArticleStorage

# Pattern wikilink: [[slug|anchor]] o [[slug]]
_WIKILINK_RE = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]")


def resolve_wikilinks(body_md: str, known_slugs: set[str]) -> str:
    """Sostituisce [[slug|anchor]] con <a> tag. Slug non noti → testo semplice."""

    def _replace(m: re.Match) -> str:
        slug = m.group(1).strip()
        anchor = (m.group(2) or slug).strip()
        if slug in known_slugs:
            return f'<a href="/wiki/{slug}" class="wiki-link">{anchor}</a>'
        return anchor  # slug non trovato → testo senza link

    return _WIKILINK_RE.sub(_replace, body_md)


def extract_wikilinks(body_md: str) -> list[tuple[str, str]]:
    """Estrai tutti i wikilink come lista (slug, anchor)."""
    results = []
    for m in _WIKILINK_RE.finditer(body_md):
        slug = m.group(1).strip()
        anchor = (m.group(2) or slug).strip()
        results.append((slug, anchor))
    return results


class RenderService:
    def __init__(self, storage: ArticleStorage, repo: ArticleRepository) -> None:
        self._storage = storage
        self._repo = repo
        self._md = MarkdownIt("commonmark")

    def render(self, slug: str) -> str:
        # 1. Prova cache
        cached = self._storage.read_html_cache(slug)
        if cached is not None:
            return cached

        # 2. Leggi sorgente markdown
        body_md = self._storage.read(slug)

        # 3. Risolvi wikilink con slug noti
        known_slugs = self._repo.list_slugs()
        resolved = resolve_wikilinks(body_md, known_slugs)

        # 4. Render markdown → HTML
        html = self._md.render(resolved)

        # 5. Scrivi cache
        self._storage.write_html_cache(slug, html)

        return html
