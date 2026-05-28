from pydantic import BaseModel, field_validator

from app.ports.llm_client import LLMClient


class MetadataResult(BaseModel):
    description: str
    tags: list[str]

    @field_validator("description")
    @classmethod
    def truncate_description(cls, v: str) -> str:
        return v[:160] if len(v) > 160 else v

    @field_validator("tags")
    @classmethod
    def limit_tags(cls, v: list[str]) -> list[str]:
        return v[:7]


_SYSTEM = "Sei un editor enciclopedico italiano."

_PROMPT_TMPL = """Dato il seguente articolo enciclopedico su "{title}", genera:
1. Una descrizione breve (massimo 160 caratteri) che riassuma l'argomento principale
2. Da 3 a 7 tag/categorie rilevanti in italiano (es. "Biologia", "Storia", "Scienza")

Articolo (inizio):
{body_preview}"""


class MetadataStep:
    def __init__(self, llm: LLMClient) -> None:
        self._llm = llm

    async def run(self, title: str, body_md: str) -> MetadataResult:
        prompt = _PROMPT_TMPL.format(title=title, body_preview=body_md[:2000])
        return await self._llm.generate_structured(prompt, MetadataResult, system=_SYSTEM)
