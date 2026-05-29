from pydantic import BaseModel

from app.domain.outline import Outline, Section
from app.ports.llm_client import LLMClient


class _SectionSchema(BaseModel):
    titolo: str
    focus: str
    key_points: list[str]


class _OutlineSchema(BaseModel):
    sezioni: list[_SectionSchema]


_SYSTEM = "Sei un editor enciclopedico italiano. Rispondi sempre in italiano."

_PROMPT_TMPL = """Crea la struttura (indice) per un articolo enciclopedico italiano su: {title}

Genera da 5 a 7 sezioni. La prima deve essere "Introduzione" (panoramica generale), l'ultima deve essere "Vedi anche" (argomenti correlati). Per ogni sezione specifica:
- titolo: nome della sezione
- focus: cosa deve coprire questa sezione (1 frase)
- key_points: 3-4 punti chiave da trattare

Evita sezioni troppo simili o ripetitive."""


class OutlineStep:
    def __init__(self, llm: LLMClient) -> None:
        self._llm = llm

    async def run(self, title: str) -> Outline:
        prompt = _PROMPT_TMPL.format(title=title)
        result = await self._llm.generate_structured(prompt, _OutlineSchema, system=_SYSTEM)
        return Outline(
            title=title,
            slug="",  # set by the orchestrator after slug resolution
            sezioni=[Section(titolo=s.titolo, focus=s.focus, key_points=s.key_points) for s in result.sezioni],
        )
