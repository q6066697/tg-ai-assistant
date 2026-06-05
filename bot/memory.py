"""Простая память диалога в оперативной памяти процесса.

Для MVP этого достаточно. Для продакшена легко заменить на Redis/SQLite —
интерфейс (add / get / reset) останется тем же.
"""
from __future__ import annotations

from collections import defaultdict, deque
from typing import Deque, Dict, List


class DialogMemory:
    def __init__(self, max_history: int = 8) -> None:
        # храним пары "роль: текст". max_history — это кол-во сообщений (не пар)
        self.max_history = max_history
        self._store: Dict[int, Deque[dict]] = defaultdict(
            lambda: deque(maxlen=self.max_history)
        )

    def add(self, user_id: int, role: str, content: str) -> None:
        self._store[user_id].append({"role": role, "content": content})

    def get(self, user_id: int) -> List[dict]:
        return list(self._store[user_id])

    def reset(self, user_id: int) -> None:
        self._store.pop(user_id, None)
