import re
from dataclasses import dataclass

from app.ports.llm_client import LLMClient

_WIKILINK_RE = re.compile(r'\[\[([^\]|]+)(\|[^\]]+)?\]\]')


def _normalize_slugs(text: str, valid_slugs: set[str]) -> str:
    """Force wikilink slugs to lowercase and strip any not in valid_slugs."""
    def _fix(m: re.Match) -> str:
        raw = m.group(1).strip()
        rest = m.group(2) or ''
        lower = raw.lower()
        if lower in valid_slugs:
            return f'[[{lower}{rest}]]'
        return m.group(0)
    return _WIKILINK_RE.sub(_fix, text)


@dataclass
class CandidateArticle:
    slug: str
    title: str
    description: str


_SYSTEM = "Sei un editor enciclopedico italiano. Segui rigorosamente le istruzioni."

_PROMPT_TMPL = """Hai il seguente testo di un articolo enciclopedico italiano e una lista di articoli esistenti nella stessa enciclopedia.

Il tuo compito: inserire link wiki nel testo dove è appropriato, usando la sintassi [[slug|testo]], SOLO per gli articoli nella lista fornita.

REGOLA ASSOLUTA: usa ESCLUSIVAMENTE gli slug presenti nella lista qui sotto. Non inventare slug.

Articoli disponibili per il collegamento:
{candidates_list}

Testo da processare:
{body_md}

Restituisci il testo completo con i link wiki inseriti dove appropriato. Se nessun collegamento è appropriato, restituisci il testo invariato. Non aggiungere spiegazioni."""


class ForwardLinkerStep:
    def __init__(self, llm: LLMClient) -> None:
        self._llm = llm

    async def run(self, body_md: str, candidates: list[CandidateArticle]) -> str:
        if not candidates:
            return body_md  # no candidates → skip LLM call

        candidates_list = "\n".join(
            f"- slug: {c.slug} | titolo: {c.title} | descrizione: {c.description}"
            for c in candidates
        )
        prompt = _PROMPT_TMPL.format(candidates_list=candidates_list, body_md=body_md)
        result = await self._llm.generate(prompt, system=_SYSTEM)
        valid_slugs = {c.slug for c in candidates}
        return _normalize_slugs(result, valid_slugs)
