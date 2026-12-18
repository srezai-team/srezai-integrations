"""Tools that expose the srezai SDK to LangChain agents.

Каждый инструмент — тонкая обёртка над методом SDK: логику запроса не
переизобретаем, только приводим её к интерфейсу BaseTool. Ответ возвращаем
JSON-строкой: LangChain ждёт от инструмента строку, а модель разбирает JSON
лучше, чем repr словаря Python.
"""

from __future__ import annotations

import json
from typing import Any, Literal, Optional, Sequence, Type

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field
from srezai import SrezAI

DEFAULT_BASE_URL = "https://srezai.ru"


def _dump(data: Any) -> str:
    """JSON без сюрпризов: ensure_ascii=False, чтобы русский текст не был \\uXXXX."""
    return json.dumps(data, ensure_ascii=False)


def _client(api_key: Optional[str], base_url: Optional[str]) -> SrezAI:
    """Клиент на один вызов. Ключ из аргумента или из SREZAI_API_KEY."""
    kwargs: dict[str, Any] = {}
    if api_key:
        kwargs["api_key"] = api_key
    if base_url:
        kwargs["base_url"] = base_url
    return SrezAI(**kwargs)


class _Base(BaseTool):
    """Общие поля: ключ и адрес контура (стейджинг или закрытая сеть)."""

    api_key: Optional[str] = Field(default=None, description="API-ключ срезAI; по умолчанию из SREZAI_API_KEY")
    base_url: str = Field(default=DEFAULT_BASE_URL, description="Адрес API")


class SrezAISearchInput(BaseModel):
    query: str = Field(description="Поисковый запрос на естественном языке")
    num: int = Field(default=5, ge=1, le=10, description="Сколько результатов вернуть")
    time_range: Literal["day", "week", "month", "year", "all"] = Field(
        default="all", description="Ограничение свежести"
    )


class SrezAISearchTool(_Base):
    """Веб-поиск по Рунету и глобальному вебу с цитатами."""

    name: str = "srezai_search"
    description: str = (
        "Найти страницы в вебе по запросу. Возвращает результаты (title, url, snippet, date). "
        "Используй, когда нужны свежие данные или источники."
    )
    args_schema: Type[BaseModel] = SrezAISearchInput

    def _run(self, query: str, num: int = 5, time_range: str = "all") -> str:
        with _client(self.api_key, self.base_url) as client:
            return _dump(client.search(query, num=num, time_range=time_range))


class SrezAIReadUrlInput(BaseModel):
    url: str = Field(description="Адрес страницы (http/https)")
    max_chars: int = Field(default=8000, ge=500, le=50000, description="Сколько символов вернуть")


class SrezAIReadUrlTool(_Base):
    """Страница как плотный Markdown без навигации и рекламы."""

    name: str = "srezai_read_url"
    description: str = (
        "Открыть страницу по адресу и получить текст в Markdown. Понимает PDF и офисные файлы. "
        "Используй после поиска, чтобы прочитать первоисточник."
    )
    args_schema: Type[BaseModel] = SrezAIReadUrlInput

    def _run(self, url: str, max_chars: int = 8000) -> str:
        with _client(self.api_key, self.base_url) as client:
            return _dump(client.read_url(url, max_chars=max_chars))


class SrezAIReadUrlsInput(BaseModel):
    urls: Sequence[str] = Field(description="Адреса страниц (до 10 за вызов)")
    max_chars: int = Field(default=4000, ge=500, le=50000, description="Сколько символов на страницу")


class SrezAIReadUrlsTool(_Base):
    """Несколько страниц одним вызовом."""

    name: str = "srezai_read_urls"
    description: str = (
        "Прочитать несколько страниц за один вызов (до 10). Дешевле и быстрее, чем по одной."
    )
    args_schema: Type[BaseModel] = SrezAIReadUrlsInput

    def _run(self, urls: Sequence[str], max_chars: int = 4000) -> str:
        with _client(self.api_key, self.base_url) as client:
            return _dump(client.read_urls(list(urls), max_chars=max_chars))


class SrezAIExtractInput(BaseModel):
    schema_fields: dict[str, Any] = Field(
        description="Схема полей: {'title': 'string', 'price': 'number?', 'tags': 'string[]'}"
    )
    url: Optional[str] = Field(default=None, description="Адрес одной страницы")
    urls: Optional[Sequence[str]] = Field(default=None, description="Несколько адресов под одну схему (до 10)")
    instruction: Optional[str] = Field(default=None, description="Подсказка, что именно брать")


class SrezAIExtractTool(_Base):
    """Данные со страницы по JSON-схеме."""

    name: str = "srezai_extract"
    description: str = (
        "Взять со страницы 2–5 конкретных полей по схеме и вернуть JSON. "
        "Дешевле чтения всей страницы, когда нужны только значения."
    )
    args_schema: Type[BaseModel] = SrezAIExtractInput

    def _run(
        self,
        schema_fields: dict[str, Any],
        url: Optional[str] = None,
        urls: Optional[Sequence[str]] = None,
        instruction: Optional[str] = None,
    ) -> str:
        if url and urls:
            raise ValueError("Передайте либо url, либо urls, но не оба сразу")
        kwargs: dict[str, Any] = {"instruction": instruction} if instruction else {}
        with _client(self.api_key, self.base_url) as client:
            if url:
                return _dump(client.extract(schema_fields, url=url, **kwargs))
            if urls:
                return _dump(client.extract(schema_fields, urls=list(urls), **kwargs))
        raise ValueError("Нужен url или urls")


class SrezAIAnswerSearchInput(BaseModel):
    query: str = Field(description="Вопрос на естественном языке")
    depth: Literal["fast", "balanced", "deep"] = Field(
        default="balanced", description="Глубина: fast дешевле, deep дороже и полнее"
    )


class SrezAIAnswerSearchTool(_Base):
    """Готовый ответ по источникам."""

    name: str = "srezai_answer_search"
    description: str = (
        "Задать вопрос и получить готовый ответ со списком источников и релевантностью каждого. "
        "Используй, когда нужен связный ответ, а не ссылки."
    )
    args_schema: Type[BaseModel] = SrezAIAnswerSearchInput

    def _run(self, query: str, depth: str = "balanced") -> str:
        with _client(self.api_key, self.base_url) as client:
            return _dump(client.answer_search(query, depth=depth))


class SrezAITranscriptInput(BaseModel):
    url: str = Field(description="Ссылка на видео (YouTube, VK, Rutube и другие)")


class SrezAITranscriptTool(_Base):
    """Текст видео с таймкодами."""

    name: str = "srezai_transcript"
    description: str = (
        "Получить субтитры видео с таймкодами по ссылке. Используй, когда источник — видео."
    )
    args_schema: Type[BaseModel] = SrezAITranscriptInput

    def _run(self, url: str) -> str:
        with _client(self.api_key, self.base_url) as client:
            return _dump(client.transcript(url))


def get_srezai_tools(
    api_key: Optional[str] = None,
    base_url: str = DEFAULT_BASE_URL,
    *,
    only: Optional[Sequence[str]] = None,
) -> list[BaseTool]:
    """Готовый набор инструментов для агента.

    only — имена инструментов, если нужна часть набора:
    get_srezai_tools(only=["srezai_search", "srezai_read_url"]).
    """
    tools: list[BaseTool] = [
        SrezAISearchTool(api_key=api_key, base_url=base_url),
        SrezAIReadUrlTool(api_key=api_key, base_url=base_url),
        SrezAIReadUrlsTool(api_key=api_key, base_url=base_url),
        SrezAIExtractTool(api_key=api_key, base_url=base_url),
        SrezAIAnswerSearchTool(api_key=api_key, base_url=base_url),
        SrezAITranscriptTool(api_key=api_key, base_url=base_url),
    ]
    if only:
        wanted = set(only)
        tools = [t for t in tools if t.name in wanted]
    return tools
