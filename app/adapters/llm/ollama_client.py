import json
import httpx
from pydantic import BaseModel
from typing import TypeVar

T = TypeVar("T", bound=BaseModel)


class OllamaClient:
    def __init__(self, model: str, base_url: str = "http://localhost:11434") -> None:
        self._model = model
        self._base_url = base_url.rstrip("/")

    async def generate(self, prompt: str, system: str | None = None) -> str:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        payload = {"model": self._model, "messages": messages, "stream": False}
        try:
            async with httpx.AsyncClient(timeout=600) as client:
                response = await client.post(f"{self._base_url}/api/chat", json=payload)
                response.raise_for_status()
                return response.json()["message"]["content"]
        except httpx.ConnectError as e:
            raise ConnectionError(
                f"Ollama non raggiungibile su {self._base_url}. Assicurati che Ollama sia in esecuzione."
            ) from e

    async def generate_structured(self, prompt: str, schema: type[T], system: str | None = None) -> T:
        # Build a simple field-list example instead of the full JSON schema,
        # which confuses models that try to replicate the schema structure.
        fields = list(schema.model_fields.keys())
        example = "{" + ", ".join(f'"{f}": "..."' for f in fields) + "}"
        full_prompt = (
            f"{prompt}\n\n"
            f"Rispondi SOLO con un oggetto JSON valido con questi campi: {fields}.\n"
            f"Esempio del formato atteso: {example}"
        )
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": full_prompt})
        payload = {
            "model": self._model,
            "messages": messages,
            "stream": False,
            "format": "json",
        }
        for attempt in range(2):
            try:
                async with httpx.AsyncClient(timeout=600) as client:
                    response = await client.post(f"{self._base_url}/api/chat", json=payload)
                    response.raise_for_status()
                    text = response.json()["message"]["content"].strip()
                    if text.startswith("```"):
                        lines = text.split("\n")
                        text = "\n".join(lines[1:-1])
                    return schema.model_validate_json(text)
            except Exception:
                if attempt == 1:
                    raise
        raise RuntimeError("unreachable")
