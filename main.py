"""Точка входа. Запуск: python main.py"""
from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from bot import handlers
from bot.config import Config
from bot.knowledge import KnowledgeBase
from bot.llm import LLMClient
from bot.memory import DialogMemory

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("tg-ai-assistant")


async def main() -> None:
    cfg = Config.load()

    bot = Bot(
        token=cfg.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    llm = LLMClient(cfg.llm_api_key, cfg.llm_base_url, cfg.llm_model)
    kb = KnowledgeBase("data/knowledge.md")
    memory = DialogMemory(max_history=cfg.max_history)

    handlers.setup(cfg, llm, kb, memory)
    dp.include_router(handlers.router)

    logger.info("Бот запущен. Модель: %s, фрагментов в базе знаний: %d", cfg.llm_model, len(kb.chunks))
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Бот остановлен.")
