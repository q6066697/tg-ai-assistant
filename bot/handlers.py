"""Обработчики Telegram: команды и диалог с пользователем."""
from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from aiogram.utils.chat_action import ChatActionSender

from .config import Config
from .knowledge import KnowledgeBase
from .llm import LLMClient
from .memory import DialogMemory

logger = logging.getLogger(__name__)
router = Router()

# Эти объекты инициализируются в main.py и кладутся сюда через setup()
_cfg: Config
_llm: LLMClient
_kb: KnowledgeBase
_memory: DialogMemory


def setup(cfg: Config, llm: LLMClient, kb: KnowledgeBase, memory: DialogMemory) -> None:
    global _cfg, _llm, _kb, _memory
    _cfg, _llm, _kb, _memory = cfg, llm, kb, memory


def _system_prompt(context_blocks: list[str]) -> str:
    context = "\n\n---\n\n".join(context_blocks) if context_blocks else "Контекст не найден."
    return (
        f"Ты — вежливый ИИ-консультант компании «{_cfg.company_name}». "
        "Отвечай дружелюбно, кратко и по делу, на языке пользователя.\n"
        "Используй информацию из блока КОНТЕКСТ ниже. Если в контексте нет ответа — "
        "честно скажи об этом и предложи связаться с менеджером, не выдумывай факты.\n\n"
        f"КОНТЕКСТ:\n{context}"
    )


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    _memory.reset(message.from_user.id)
    await message.answer(
        f"Здравствуйте! Я ИИ-консультант компании «{_cfg.company_name}». 🤖\n\n"
        "Задайте любой вопрос — отвечу по нашей базе знаний 24/7.\n\n"
        "Команды:\n"
        "/faq — частые вопросы\n"
        "/reset — начать диалог заново\n"
        "/help — помощь"
    )


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(
        "Просто напишите вопрос обычным сообщением — я отвечу.\n\n"
        "/faq — список тем, по которым я знаю ответы\n"
        "/reset — очистить историю диалога\n"
        "/start — приветствие"
    )


@router.message(Command("reset"))
async def cmd_reset(message: Message) -> None:
    _memory.reset(message.from_user.id)
    await message.answer("Готово, начинаем диалог с чистого листа. ✨")


@router.message(Command("faq"))
async def cmd_faq(message: Message) -> None:
    if not _kb.chunks:
        await message.answer("База знаний пока пуста.")
        return
    # показываем первые строки каждого блока как список тем
    topics = []
    for chunk in _kb.chunks:
        first_line = chunk.splitlines()[0].lstrip("# ").strip()
        if first_line:
            topics.append(f"• {first_line}")
    text = "Я могу помочь по этим темам:\n\n" + "\n".join(topics[:20])
    await message.answer(text)


@router.message(F.text)
async def handle_text(message: Message) -> None:
    user_id = message.from_user.id
    question = message.text.strip()

    context_blocks = _kb.search(question, top_k=_cfg.knowledge_top_k)
    history = _memory.get(user_id)

    messages = [{"role": "system", "content": _system_prompt(context_blocks)}]
    messages.extend(history)
    messages.append({"role": "user", "content": question})

    try:
        async with ChatActionSender.typing(bot=message.bot, chat_id=message.chat.id):
            answer = await _llm.chat(messages)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Ошибка обращения к LLM: %s", exc)
        await message.answer(
            "Извините, сейчас не получается обработать запрос. "
            "Попробуйте чуть позже или напишите менеджеру."
        )
        return

    _memory.add(user_id, "user", question)
    _memory.add(user_id, "assistant", answer)
    await message.answer(answer)


@router.message()
async def fallback(message: Message) -> None:
    await message.answer("Пока я понимаю только текстовые сообщения. Напишите вопрос текстом 🙂")
