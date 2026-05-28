from datetime import datetime
from typing import Protocol, runtime_checkable


@runtime_checkable
class SitemapWriter(Protocol):
    def add(self, slug: str, title: str, last_mod: datetime) -> None: ...
    def remove(self, slug: str) -> None: ...
