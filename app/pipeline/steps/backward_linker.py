import re


def _apply_backward_link(existing_body: str, new_slug: str, new_title: str) -> str | None:
    root = re.escape(new_title.lower()[:4])
    word_re = re.compile(r'\b(' + root + r'\w*)\b', re.IGNORECASE)
    wikilink_re = re.compile(r'\[\[.*?\]\]', re.DOTALL)

    # Skip positions already inside existing wikilinks
    in_wikilink: set[int] = set()
    for m in wikilink_re.finditer(existing_body):
        in_wikilink.update(range(m.start(), m.end()))

    for m in word_re.finditer(existing_body):
        if m.start() not in in_wikilink:
            replacement = f'[[{new_slug}|{m.group(1)}]]'
            return existing_body[:m.start()] + replacement + existing_body[m.end():]

    return None


class BackwardLinkerStep:
    def __init__(self, llm=None) -> None:
        pass

    async def run(
        self,
        existing_body_md: str,
        new_article_slug: str,
        new_article_title: str,
        new_article_description: str,
    ) -> str | None:
        return _apply_backward_link(existing_body_md, new_article_slug, new_article_title)
