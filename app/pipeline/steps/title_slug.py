from pydantic import BaseModel, field_validator
from slugify import slugify

from app.ports.llm_client import LLMClient


class TitleSlugResult(BaseModel):
    title: str
    slug: str

    @field_validator("slug")
    @classmethod
    def normalize_slug(cls, v: str) -> str:
        return slugify(v, allow_unicode=False, separator="-", lowercase=True)


_SYSTEM = "Sei un editor enciclopedico italiano. Rispondi sempre in italiano."

_PROMPT_TMPL = """Dato il seguente argomento di ricerca, genera:
1. Un titolo enciclopedico appropriato in italiano (stile Wikipedia italiana)
2. Uno slug URL-safe in minuscolo con trattini

Argomento: {topic}"""


class TitleSlugStep:
    def __init__(self, llm: LLMClient) -> None:
        self._llm = llm

    async def run(self, topic: str) -> TitleSlugResult:
        prompt = _PROMPT_TMPL.format(topic=topic)
        return await self._llm.generate_structured(prompt, TitleSlugResult, system=_SYSTEM)
