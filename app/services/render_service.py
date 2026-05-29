import re

from markdown_it import MarkdownIt

from app.ports.article_repository import ArticleRepository
from app.ports.article_storage import ArticleStorage

# Wikilink pattern: [[slug|anchor]] or [[slug]]
_WIKILINK_RE = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]")


def resolve_wikilinks(body_md: str, known_slugs: set[str]) -> str:
    """Replace [[slug|anchor]] with <a> tags. Unknown slugs become plain text."""

    def _replace(m: re.Match) -> str:
        slug = m.group(1).strip()
        anchor = (m.group(2) or slug).strip()
        if slug in known_slugs:
            return f'<a href="/wiki/{slug}" class="wiki-link">{anchor}</a>'
        return anchor  # slug not found → plain text

    return _WIKILINK_RE.sub(_replace, body_md)


def extract_wikilinks(body_md: str) -> list[tuple[str, str]]:
    """Return all wikilinks as a list of (slug, anchor) tuples."""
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
        # 1. try cache
        cached = self._storage.read_html_cache(slug)
        if cached is not None:
            return cached

        # 2. read markdown source
        body_md = self._storage.read(slug)

        # 3. resolve wikilinks against known slugs
        known_slugs = self._repo.list_slugs()
        resolved = resolve_wikilinks(body_md, known_slugs)

        # 4. render markdown → HTML
        html = self._md.render(resolved)

        # 5. write cache
        self._storage.write_html_cache(slug, html)

        return html
