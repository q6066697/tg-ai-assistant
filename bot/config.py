"""Конфигурация бота. Все секреты берутся из переменных окружения (.env)."""
from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    # --- Telegram ---
    bot_token: str

    # --- LLM (OpenAI-совместимый эндпоинт: OpenAI, OpenRouter, DeepSeek, локальный Ollama и т.д.) ---
    llm_api_key: str
    llm_base_url: str
    llm_model: str

    # --- Поведение ассистента ---
    company_name: str
    max_history: int          # сколько последних сообщений хранить в контексте
    knowledge_top_k: int      # сколько фрагментов базы знаний подмешивать в промпт

    @staticmethod
    def load() -> "Config":
        token = os.getenv("BOT_TOKEN", "").strip()
        if not token:
            raise RuntimeError(
                "Не задан BOT_TOKEN. Скопируй .env.example в .env и впиши токен от @BotFather."
            )
        return Config(
            bot_token=token,
            llm_api_key=os.getenv("LLM_API_KEY", "").strip(),
            llm_base_url=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").strip().rstrip("/"),
            llm_model=os.getenv("LLM_MODEL", "gpt-4o-mini").strip(),
            company_name=os.getenv("COMPANY_NAME", "наша компания").strip(),
            max_history=int(os.getenv("MAX_HISTORY", "8")),
            knowledge_top_k=int(os.getenv("KNOWLEDGE_TOP_K", "3")),
        )
