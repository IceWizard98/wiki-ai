import os
from pathlib import Path


class FilesystemStorage:
    def __init__(self, pages_dir: Path) -> None:
        self._pages = pages_dir
        self._cache = pages_dir / ".cache"
        self._pages.mkdir(parents=True, exist_ok=True)
        self._cache.mkdir(parents=True, exist_ok=True)

    def _md_path(self, slug: str) -> Path:
        return self._pages / f"{slug}.md"

    def _html_path(self, slug: str) -> Path:
        return self._cache / f"{slug}.html"

    def write(self, slug: str, body_md: str) -> None:
        path = self._md_path(slug)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(body_md, encoding="utf-8")
        os.replace(tmp, path)

    def read(self, slug: str) -> str:
        return self._md_path(slug).read_text(encoding="utf-8")

    def exists(self, slug: str) -> bool:
        return self._md_path(slug).exists()

    def write_html_cache(self, slug: str, html: str) -> None:
        path = self._html_path(slug)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(html, encoding="utf-8")
        os.replace(tmp, path)

    def read_html_cache(self, slug: str) -> str | None:
        md = self._md_path(slug)
        html = self._html_path(slug)
        if not html.exists():
            return None
        if not md.exists():
            return None
        # Cache is valid only if newer than the markdown source
        if html.stat().st_mtime < md.stat().st_mtime:
            return None
        return html.read_text(encoding="utf-8")

    def invalidate_cache(self, slug: str) -> None:
        html = self._html_path(slug)
        if html.exists():
            html.unlink()
