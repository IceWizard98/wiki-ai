from pydantic import BaseModel, field_validator
from slugify import slugify

from app.ports.llm_client import LLMClient


class TitleSlugResult(BaseModel):
    title: str
    slug: str = ""

    @field_validator("title")
    @classmethod
    def ensure_italian(cls, v: str) -> str:
        return v.strip()


_SYSTEM = "Sei un editor enciclopedico italiano. Rispondi SOLO in italiano."

_PROMPT_TMPL = """Genera il titolo enciclopedico italiano per questo argomento.
Il titolo deve essere in ITALIANO (non in inglese né in altre lingue).
Esempi: "Fotosintesi" non "Photosynthesis", "Clorofilla" non "Chlorophyll".

Argomento: {topic}"""


class TitleSlugStep:
    def __init__(self, llm: LLMClient) -> None:
        self._llm = llm

    async def run(self, topic: str) -> TitleSlugResult:
        prompt = _PROMPT_TMPL.format(topic=topic)
        result = await self._llm.generate_structured(prompt, TitleSlugResult, system=_SYSTEM)
        # Derive slug from the Italian title (never trust model for slug language)
        result.slug = slugify(result.title, allow_unicode=False, separator="-", lowercase=True)
        return result
