from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Article:
    slug: str
    title: str
    description: str
    tags: list[str]
    body_md: str  # markdown source with [[slug|anchor]] wikilinks
    created_at: datetime
    updated_at: datetime
