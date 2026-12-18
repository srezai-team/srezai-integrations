"""Проверки без сети: подменяем клиент SDK заглушкой.

Тесты не требуют ключа и не тратят кредиты — проверяют контракт: имена,
описания, args_schema и то, что аргументы доходят до SDK.
"""

import json

from langchain_srezai import SrezAIExtractTool, SrezAIReadUrlTool, SrezAISearchTool, get_srezai_tools
from langchain_srezai import tools as tools_module


class FakeClient:
    def __init__(self):
        self.calls = []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def search(self, query, num=5, time_range="all"):
        self.calls.append(("search", query, num, time_range))
        return {"results": [{"title": "T", "url": "https://example.com"}]}

    def read_url(self, url, max_chars=8000):
        self.calls.append(("read_url", url, max_chars))
        return {"markdown": "# Hello"}

    def extract(self, schema, url=None, urls=None, instruction=None):
        self.calls.append(("extract", schema, url, urls))
        return {"title": "X"}


def test_names_and_descriptions():
    names = {t.name for t in get_srezai_tools()}
    assert names == {
        "srezai_search",
        "srezai_read_url",
        "srezai_read_urls",
        "srezai_extract",
        "srezai_answer_search",
        "srezai_transcript",
    }
    for t in get_srezai_tools():
        assert t.description and t.args_schema


def test_only_filter():
    assert [t.name for t in get_srezai_tools(only=["srezai_search"])] == ["srezai_search"]


def test_search_passes_args(monkeypatch):
    fake = FakeClient()
    monkeypatch.setattr(tools_module, "_client", lambda *a, **k: fake)
    out = SrezAISearchTool().invoke({"query": "новости", "num": 3, "time_range": "week"})
    assert json.loads(out)["results"][0]["url"] == "https://example.com"
    assert fake.calls[0] == ("search", "новости", 3, "week")


def test_read_url_returns_json(monkeypatch):
    monkeypatch.setattr(tools_module, "_client", lambda *a, **k: FakeClient())
    out = SrezAIReadUrlTool().invoke({"url": "https://example.com", "max_chars": 1000})
    assert json.loads(out)["markdown"] == "# Hello"


def test_extract_requires_url(monkeypatch):
    monkeypatch.setattr(tools_module, "_client", lambda *a, **k: FakeClient())
    try:
        SrezAIExtractTool().invoke({"schema_fields": {"title": "string"}})
    except Exception as exc:
        assert "url" in str(exc)
    else:
        raise AssertionError("ожидали ошибку без url/urls")
