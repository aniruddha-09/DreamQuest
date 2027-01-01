import httpx
import json
from typing import AsyncGenerator
from backend.app.core.config import settings
from backend.app.utils.logger import logger


class LLMProvider:
    """Abstract LLM provider for narrative generation."""

    async def generate(self, messages: list, max_tokens: int = 1024, temperature: float = 0.9) -> str:
        raise NotImplementedError

    async def stream(self, messages: list, max_tokens: int = 1024, temperature: float = 0.9) -> AsyncGenerator[str, None]:
        raise NotImplementedError
        yield  # pragma: no cover


class OpenAIProvider(LLMProvider):
    def __init__(self):
        self.api_key = settings.openai_api_key
        self.base_url = "https://api.openai.com/v1"

    async def generate(self, messages: list, max_tokens: int = 1024, temperature: float = 0.9) -> str:
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={"model": settings.default_model, "messages": messages, "max_tokens": max_tokens, "temperature": temperature},
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]

    async def stream(self, messages: list, max_tokens: int = 1024, temperature: float = 0.9) -> AsyncGenerator[str, None]:
        async with httpx.AsyncClient(timeout=120) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={"model": settings.default_model, "messages": messages, "max_tokens": max_tokens, "temperature": temperature, "stream": True},
            ) as resp:
                async for line in resp.aiter_lines():
                    if line.startswith("data: ") and line != "data: [DONE]":
                        chunk = json.loads(line[6:])
                        delta = chunk["choices"][0].get("delta", {}).get("content", "")
                        if delta:
                            yield delta


class AnthropicProvider(LLMProvider):
    def __init__(self):
        self.api_key = settings.anthropic_api_key
        self.base_url = "https://api.anthropic.com/v1"

    async def generate(self, messages: list, max_tokens: int = 1024, temperature: float = 0.9) -> str:
        system_msg = ""
        user_msgs = []
        for m in messages:
            if m["role"] == "system":
                system_msg = m["content"]
            else:
                user_msgs.append(m)

        async with httpx.AsyncClient(timeout=60) as client:
            body = {
                "model": settings.default_model,
                "max_tokens": max_tokens,
                "temperature": temperature,
                "messages": user_msgs,
            }
            if system_msg:
                body["system"] = system_msg

            resp = await client.post(
                f"{self.base_url}/messages",
                headers={"x-api-key": self.api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                json=body,
            )
            resp.raise_for_status()
            return resp.json()["content"][0]["text"]

    async def stream(self, messages: list, max_tokens: int = 1024, temperature: float = 0.9) -> AsyncGenerator[str, None]:
        system_msg = ""
        user_msgs = []
        for m in messages:
            if m["role"] == "system":
                system_msg = m["content"]
            else:
                user_msgs.append(m)

        async with httpx.AsyncClient(timeout=120) as client:
            body = {
                "model": settings.default_model,
                "max_tokens": max_tokens,
                "temperature": temperature,
                "messages": user_msgs,
                "stream": True,
            }
            if system_msg:
                body["system"] = system_msg

            async with client.stream(
                "POST",
                f"{self.base_url}/messages",
                headers={"x-api-key": self.api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                json=body,
            ) as resp:
                async for line in resp.aiter_lines():
                    if line.startswith("data: "):
                        chunk = json.loads(line[6:])
                        if chunk.get("type") == "content_block_delta":
                            yield chunk["delta"].get("text", "")


class GoogleProvider(LLMProvider):
    def __init__(self):
        self.api_key = settings.google_api_key
        self.base_url = "https://generativelanguage.googleapis.com/v1beta"

    async def generate(self, messages: list, max_tokens: int = 1024, temperature: float = 0.9) -> str:
        contents = []
        system_instruction = None
        for m in messages:
            if m["role"] == "system":
                system_instruction = m["content"]
            else:
                role = "model" if m["role"] == "assistant" else "user"
                contents.append({"role": role, "parts": [{"text": m["content"]}]})

        body = {
            "contents": contents,
            "generationConfig": {"maxOutputTokens": max_tokens, "temperature": temperature},
        }
        if system_instruction:
            body["systemInstruction"] = {"parts": [{"text": system_instruction}]}

        model = settings.default_model
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(
                f"{self.base_url}/models/{model}:generateContent?key={self.api_key}",
                json=body,
            )
            resp.raise_for_status()
            return resp.json()["candidates"][0]["content"]["parts"][0]["text"]

    async def stream(self, messages: list, max_tokens: int = 1024, temperature: float = 0.9) -> AsyncGenerator[str, None]:
        # Google streaming uses SSE
        contents = []
        system_instruction = None
        for m in messages:
            if m["role"] == "system":
                system_instruction = m["content"]
            else:
                role = "model" if m["role"] == "assistant" else "user"
                contents.append({"role": role, "parts": [{"text": m["content"]}]})

        body = {
            "contents": contents,
            "generationConfig": {"maxOutputTokens": max_tokens, "temperature": temperature},
        }
        if system_instruction:
            body["systemInstruction"] = {"parts": [{"text": system_instruction}]}

        model = settings.default_model
        async with httpx.AsyncClient(timeout=120) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/models/{model}:streamGenerateContent?alt=sse&key={self.api_key}",
                json=body,
            ) as resp:
                async for line in resp.aiter_lines():
                    if line.startswith("data: "):
                        chunk = json.loads(line[6:])
                        candidates = chunk.get("candidates", [])
                        if candidates:
                            parts = candidates[0].get("content", {}).get("parts", [])
                            for part in parts:
                                yield part.get("text", "")


def get_provider(name: str = None) -> LLMProvider:
    """Factory: get the configured LLM provider."""
    provider = name or settings.default_provider
    if provider == "openai":
        return OpenAIProvider()
    elif provider == "anthropic":
        return AnthropicProvider()
    elif provider == "google":
        return GoogleProvider()
    else:
        raise ValueError(f"Unknown provider: {provider}")
