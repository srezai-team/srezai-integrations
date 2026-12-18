"""LlamaIndex tools over the srezai SDK.

В LlamaIndex инструмент — функция с описанием, поэтому вместо класса на каждый
метод собираем FunctionTool.from_defaults. Имена те же, что в пакете для
LangChain: агент видит одинаковый набор независимо от фреймворка.
"""

from __future__ import annotations

import json
from typing import Any, Optional, Sequence

from llama_index.core.tools import FunctionTool
from srezai import SrezAI

DEFAULT_BASE_URL = "https://srezai.ru"


def _dump(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False)


def _client(api_key: Optional[str], base_url: str) -> SrezAI:
    kwargs: dict[str, Any] = {}
    if api_key:
        kwargs["api_key"] = api_key
    if base_url:
        kwargs["base_url"] = base_url
    return SrezAI(**kwargs)


def srezai_search_tool(api_key: Optional[str] = None, base_url: str = DEFAULT_BASE_URL) -> FunctionTool:
    """Поиск в вебе."""

    def _search(query: str, num: int = 5, time_range: str = "all") -> str:
        with _client(api_key, base_url) as client:
            return _dump(client.search(query, num=num, time_range=time_range))

    return FunctionTool.from_defaults(
        fn=_search,
        name="srezai_search",
        description=(
            "Найти страницы в вебе по запросу. Возвращает JSON: results[] с title, url, snippet, date."
        ),
    )


def srezai_read_url_tool(api_key: Optional[str] = None, base_url: str = DEFAULT_BASE_URL) -> FunctionTool:
    """Чтение одной страницы в Markdown."""

    def _read(url: str, max_chars: int = 8000) -> str:
        with _client(api_key, base_url) as client:
            return _dump(client.read_url(url, max_chars=max_chars))

    return FunctionTool.from_defaults(
        fn=_read,
        name="srezai_read_url",
        description=(
            "Открыть страницу и получить текст в Markdown. Понимает PDF и офисные файлы."
        ),
    )


def srezai_read_urls_tool(api_key: Optional[str] = None, base_url: str = DEFAULT_BASE_URL) -> FunctionTool:
    """Чтение нескольких страниц за один вызов."""

    def _read_many(urls: Sequence[str], max_chars: int = 4000) -> str:
        with _client(api_key, base_url) as client:
            return _dump(client.read_urls(list(urls), max_chars=max_chars))

    return FunctionTool.from_defaults(
        fn=_read_many,
        name="srezai_read_urls",
        description="Прочитать несколько страниц за один вызов (до 10). Дешевле, чем по одной.",
    )


def srezai_extract_tool(api_key: Optional[str] = None, base_url: str = DEFAULT_BASE_URL) -> FunctionTool:
    """Извлечение полей по схеме."""

    def _extract(fields: dict[str, Any], url: str, instruction: Optional[str] = None) -> str:
        kwargs: dict[str, Any] = {"instruction": instruction} if instruction else {}
        with _client(api_key, base_url) as client:
            return _dump(client.extract(fields, url=url, **kwargs))

    return FunctionTool.from_defaults(
        fn=_extract,
        name="srezai_extract",
        description=(
            "Взять со страницы 2–5 полей по схеме и вернуть JSON. "
            "Схема: {'title': 'string', 'price': 'number?'}."
        ),
    )


def srezai_answer_search_tool(api_key: Optional[str] = None, base_url: str = DEFAULT_BASE_URL) -> FunctionTool:
    """Готовый ответ по источникам."""

    def _answer(query: str, depth: str = "balanced") -> str:
        with _client(api_key, base_url) as client:
            return _dump(client.answer_search(query, depth=depth))

    return FunctionTool.from_defaults(
        fn=_answer,
        name="srezai_answer_search",
        description="Задать вопрос и получить готовый ответ со списком источников и релевантностью.",
    )


def srezai_transcript_tool(api_key: Optional[str] = None, base_url: str = DEFAULT_BASE_URL) -> FunctionTool:
    """Текст видео с таймкодами."""

    def _transcript(url: str) -> str:
        with _client(api_key, base_url) as client:
            return _dump(client.transcript(url))

    return FunctionTool.from_defaults(
        fn=_transcript,
        name="srezai_transcript",
        description="Получить субтитры видео с таймкодами по ссылке.",
    )


def get_srezai_tools(
    api_key: Optional[str] = None,
    base_url: str = DEFAULT_BASE_URL,
    *,
    only: Optional[Sequence[str]] = None,
) -> list[FunctionTool]:
    """Готовый набор инструментов для агента LlamaIndex."""
    tools = [
        srezai_search_tool(api_key, base_url),
        srezai_read_url_tool(api_key, base_url),
        srezai_read_urls_tool(api_key, base_url),
        srezai_extract_tool(api_key, base_url),
        srezai_answer_search_tool(api_key, base_url),
        srezai_transcript_tool(api_key, base_url),
    ]
    if only:
        wanted = set(only)
        tools = [t for t in tools if t.metadata.name in wanted]
    return tools
