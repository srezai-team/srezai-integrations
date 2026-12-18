"""Проверки без сети: контракт инструментов и разбор ответов."""

import json

from llamaindex_srezai import get_srezai_tools, srezai_search_tool
from llamaindex_srezai import tools as tools_module


class FakeClient:
    def __init__(self):
        self.calls = []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def search(self, query, num=5, time_range="all"):
        self.calls.append((query, num, time_range))
        return {"results": [{"title": "T", "url": "https://example.com"}]}


def test_tool_set_names():
    names = {t.metadata.name for t in get_srezai_tools()}
    assert names == {
        "srezai_search",
        "srezai_read_url",
        "srezai_read_urls",
        "srezai_extract",
        "srezai_answer_search",
        "srezai_transcript",
    }
    for t in get_srezai_tools():
        assert t.metadata.description


def test_search_call(monkeypatch):
    fake = FakeClient()
    monkeypatch.setattr(tools_module, "_client", lambda *a, **k: fake)
    out = srezai_search_tool().call(query="новости", num=2, time_range="day")
    assert json.loads(out.raw_output)["results"][0]["url"] == "https://example.com"
    assert fake.calls == [("новости", 2, "day")]
