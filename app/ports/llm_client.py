from typing import Protocol, TypeVar, runtime_checkable
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


@runtime_checkable
class LLMClient(Protocol):
    async def generate(self, prompt: str, system: str | None = None) -> str: ...
    async def generate_structured(self, prompt: str, schema: type[T], system: str | None = None) -> T: ...
