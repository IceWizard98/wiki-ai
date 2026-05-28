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
            async with httpx.AsyncClient(timeout=120) as client:
                response = await client.post(f"{self._base_url}/api/chat", json=payload)
                response.raise_for_status()
                return response.json()["message"]["content"]
        except httpx.ConnectError as e:
            raise ConnectionError(
                f"Ollama non raggiungibile su {self._base_url}. Assicurati che Ollama sia in esecuzione."
            ) from e

    async def generate_structured(self, prompt: str, schema: type[T], system: str | None = None) -> T:
        schema_str = json.dumps(schema.model_json_schema(), ensure_ascii=False)
        full_prompt = f"{prompt}\n\nRispondi SOLO con JSON valido che rispetta questo schema:\n{schema_str}"
        result = await self.generate(full_prompt, system)
        # Estrai JSON dal testo (il modello potrebbe aggiungere markdown fences)
        text = result.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            text = "\n".join(lines[1:-1])
        return schema.model_validate_json(text)
