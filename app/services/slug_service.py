import re
from collections.abc import Callable

from slugify import slugify


def normalize_topic(topic: str) -> str:
    """Strip whitespace e punteggiatura estrema."""
    topic = topic.strip()
    topic = re.sub(r"[!?.,;:]+$", "", topic)
    return topic


def slugify_topic(topic: str) -> str:
    """Converti topic italiano in slug URL-safe."""
    return slugify(topic, allow_unicode=False, separator="-", lowercase=True)


def ensure_unique(slug: str, exists_fn: Callable[[str], bool]) -> str:
    """Aggiunge suffisso numerico se lo slug esiste già."""
    if not exists_fn(slug):
        return slug
    counter = 2
    while True:
        candidate = f"{slug}-{counter}"
        if not exists_fn(candidate):
            return candidate
        counter += 1
