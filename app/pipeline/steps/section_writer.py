from app.domain.outline import Outline, Section
from app.ports.llm_client import LLMClient


_SYSTEM = "Sei un editor enciclopedico italiano. Scrivi in italiano formale e chiaro. Rispondi solo con il contenuto markdown della sezione richiesta, senza titoli aggiuntivi o frontmatter."

_PROMPT_TMPL = """Stai scrivendo l'articolo enciclopedico italiano: "{article_title}"

Struttura completa dell'articolo:
{outline_summary}

Scrivi SOLO la sezione: "{section_title}"
Focus: {section_focus}
Punti chiave da coprire: {key_points}

Linee guida:
- 300-600 parole
- Tono enciclopedico, formale ma accessibile
- Non ripetere informazioni già coperte dalle altre sezioni
- Usa markdown per la formattazione (grassetto, corsivo, elenchi dove appropriato)
- Non includere il titolo della sezione nel testo (viene aggiunto separatamente)"""


class SectionWriterStep:
    def __init__(self, llm: LLMClient) -> None:
        self._llm = llm

    async def run(self, article_title: str, outline: Outline, section: Section) -> str:
        outline_summary = "\n".join(
            f"- {s.titolo}: {s.focus}" for s in outline.sezioni
        )
        key_points_str = ", ".join(section.key_points) if section.key_points else "Non specificati"
        prompt = _PROMPT_TMPL.format(
            article_title=article_title,
            outline_summary=outline_summary,
            section_title=section.titolo,
            section_focus=section.focus,
            key_points=key_points_str,
        )
        return await self._llm.generate(prompt, system=_SYSTEM)
