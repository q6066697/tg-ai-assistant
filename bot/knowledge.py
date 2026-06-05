"""База знаний + поиск релевантных фрагментов (RAG-lite), устойчивый к морфологии.

Знания клиента лежат в data/knowledge.md, блоки разделены строкой '---'.
На вопрос пользователя находим наиболее релевантные блоки и подмешиваем их в промпт.

Сопоставление слов идёт по общему корню (длина общего префикса >= 4 символов),
поэтому 'гарантия' и 'гарантии', 'сроки' и 'сроков' считаются совпадением.
Без эмбеддингов и внешних API — работает «из коробки».

Для большой базы знаний модуль легко заменить на векторный поиск
(embeddings + FAISS), не трогая остальной код.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import List

_WORD_RE = re.compile(r"[\w']+", re.UNICODE)
_MIN_PREFIX = 4  # минимальная длина общего префикса для «совпадения» по корню

_STOPWORDS = {
    "и", "в", "во", "не", "что", "он", "на", "я", "с", "со", "как", "а", "то",
    "все", "она", "так", "его", "но", "да", "ты", "к", "у", "же", "вы", "за",
    "бы", "по", "ее", "мне", "было", "вот", "от", "меня", "о", "из", "ему",
    "ли", "или", "это", "для", "при", "есть", "быть", "ваш", "наш", "мой",
    "какие", "какой", "какая", "когда", "где", "чем", "том", "этом",
    "the", "a", "an", "is", "are", "to", "of", "and", "or", "in", "on", "for",
    "this", "that", "it", "you", "i", "we", "do", "how", "what", "can",
}


def _tokenize(text: str) -> List[str]:
    return [
        w.lower()
        for w in _WORD_RE.findall(text)
        if len(w) > 1 and w.lower() not in _STOPWORDS
    ]


def _common_prefix_len(a: str, b: str) -> int:
    n = min(len(a), len(b))
    i = 0
    while i < n and a[i] == b[i]:
        i += 1
    return i


def _token_matches(q_tok: str, chunk_tokens: List[str]) -> bool:
    """Слово из вопроса считается найденным, если совпадает по корню с любым словом блока."""
    for c_tok in chunk_tokens:
        if q_tok == c_tok:
            return True
        # короткие слова сравниваем только целиком
        if min(len(q_tok), len(c_tok)) < _MIN_PREFIX:
            continue
        if _common_prefix_len(q_tok, c_tok) >= _MIN_PREFIX:
            return True
    return False


class KnowledgeBase:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.chunks: List[str] = []
        self._chunk_tokens: List[List[str]] = []
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            self.chunks = []
            self._chunk_tokens = []
            return
        raw = self.path.read_text(encoding="utf-8")
        blocks = [b.strip() for b in re.split(r"^\s*---\s*$", raw, flags=re.MULTILINE)]
        self.chunks = [b for b in blocks if b]
        self._chunk_tokens = [_tokenize(c) for c in self.chunks]

    def search(self, query: str, top_k: int = 3) -> List[str]:
        """Вернуть top_k наиболее релевантных фрагментов базы знаний."""
        if not self.chunks:
            return []
        q_tokens = _tokenize(query)
        if not q_tokens:
            return []

        scored: list[tuple[float, int]] = []
        for idx, c_tokens in enumerate(self._chunk_tokens):
            if not c_tokens:
                continue
            matched = sum(1 for qt in q_tokens if _token_matches(qt, c_tokens))
            if matched == 0:
                continue
            # доля найденных слов вопроса — чем выше, тем релевантнее блок
            score = matched / len(q_tokens)
            scored.append((score, idx))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [self.chunks[idx] for _, idx in scored[:top_k]]