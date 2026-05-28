from app.ports.llm_client import LLMClient

_NO_CHANGE_SENTINEL = "NESSUNA_MODIFICA"

_SYSTEM = "Sei un editor enciclopedico italiano. Rispondi SOLO con il testo modificato o con la parola NESSUNA_MODIFICA."

_PROMPT_TMPL = """Hai il seguente testo di un articolo enciclopedico italiano.

Nuovo articolo appena creato nell'enciclopedia:
- Titolo: {new_title}
- Slug: {new_slug}
- Descrizione: {new_description}

Il tuo compito: verifica se nel testo esistente ci sono menzioni (anche morfologicamente variate, es. plurali, forme flesse in italiano) del concetto "{new_title}".

Se SÌ: sostituisci le menzioni con link wiki usando la sintassi [[{new_slug}|testo originale]] e restituisci il testo completo modificato.
Se NO: rispondi esattamente con la parola: {sentinel}

Testo da analizzare:
{existing_body}"""


class BackwardLinkerStep:
    def __init__(self, llm: LLMClient) -> None:
        self._llm = llm

    async def run(
        self,
        existing_body_md: str,
        new_article_slug: str,
        new_article_title: str,
        new_article_description: str,
    ) -> str | None:
        prompt = _PROMPT_TMPL.format(
            new_title=new_article_title,
            new_slug=new_article_slug,
            new_description=new_article_description,
            sentinel=_NO_CHANGE_SENTINEL,
            existing_body=existing_body_md,
        )
        result = await self._llm.generate(prompt, system=_SYSTEM)
        result = result.strip()
        if result == _NO_CHANGE_SENTINEL:
            return None
        return result
