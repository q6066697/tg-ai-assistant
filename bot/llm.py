"""Асинхронный клиент к LLM (OpenAI-совместимый Chat Completions API).

Работает с любым провайдером, у которого есть эндпоинт /chat/completions:
OpenAI, OpenRouter, DeepSeek, Together, локальный Ollama (/v1) и др.
Менять провайдера = поменять три переменные в .env, код не трогаем.
"""
from __future__ import annotations

import httpx


class LLMClient:
    def __init__(self, api_key: str, base_url: str, model: str) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model

    async def chat(self, messages: list[dict], temperature: float = 0.4) -> str:
        url = f"{self.base_url}/chat/completions"
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()

        return data["choices"][0]["message"]["content"].strip()
