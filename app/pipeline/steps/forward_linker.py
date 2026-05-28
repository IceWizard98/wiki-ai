from dataclasses import dataclass

from app.ports.llm_client import LLMClient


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
            return body_md  # Nessuna chiamata LLM se non ci sono candidati

        candidates_list = "\n".join(
            f"- slug: {c.slug} | titolo: {c.title} | descrizione: {c.description}"
            for c in candidates
        )
        prompt = _PROMPT_TMPL.format(candidates_list=candidates_list, body_md=body_md)
        return await self._llm.generate(prompt, system=_SYSTEM)
