import asyncio
from anthropic import AsyncAnthropic, APIError
from pydantic import BaseModel
from typing import TypeVar

T = TypeVar("T", bound=BaseModel)


class AnthropicClient:
    def __init__(self, model: str, api_key: str) -> None:
        self._model = model
        self._client = AsyncAnthropic(api_key=api_key)

    async def generate(self, prompt: str, system: str | None = None) -> str:
        kwargs = {"model": self._model, "max_tokens": 4096, "messages": [{"role": "user", "content": prompt}]}
        if system:
            kwargs["system"] = system
        try:
            response = await self._client.messages.create(**kwargs)
            return response.content[0].text
        except APIError:
            await asyncio.sleep(2)
            response = await self._client.messages.create(**kwargs)
            return response.content[0].text

    async def generate_structured(self, prompt: str, schema: type[T], system: str | None = None) -> T:
        # Usa tool use per output strutturato garantito
        tool_def = {
            "name": "output",
            "description": "Output strutturato",
            "input_schema": schema.model_json_schema(),
        }
        kwargs = {
            "model": self._model,
            "max_tokens": 4096,
            "tools": [tool_def],
            "tool_choice": {"type": "tool", "name": "output"},
            "messages": [{"role": "user", "content": prompt}],
        }
        if system:
            kwargs["system"] = system
        try:
            response = await self._client.messages.create(**kwargs)
        except APIError:
            await asyncio.sleep(2)
            response = await self._client.messages.create(**kwargs)

        # Estrai tool use result
        for block in response.content:
            if block.type == "tool_use":
                return schema.model_validate(block.input)
        raise ValueError("No tool use in response")
