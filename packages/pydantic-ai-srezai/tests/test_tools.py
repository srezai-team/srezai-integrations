import pytest
from pydantic_ai import Agent
from pydantic_ai.models.test import TestModel

import pydantic_ai_srezai.tools as tools_module
from pydantic_ai_srezai import get_srezai_toolset


class FakeSrezAI:
    instances = []

    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.calls = []
        self.closed = False
        FakeSrezAI.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.closed = True
        return False

    def search(self, query, **kwargs):
        self.calls.append(("search", query, kwargs))
        return {"query": query, "results": [{"url": "https://example.com", "title": "Example"}]}

    def read_url(self, url, **kwargs):
        self.calls.append(("read_url", url, kwargs))
        return {"url": url, "markdown": "# Example"}

    def read_urls(self, urls, **kwargs):
        self.calls.append(("read_urls", list(urls), kwargs))
        return {"results": [{"url": url, "markdown": "x"} for url in urls]}

    def extract(self, schema, **kwargs):
        self.calls.append(("extract", schema, kwargs))
        return {"data": {"title": "Example"}}

    def answer_search(self, query, **kwargs):
        self.calls.append(("answer_search", query, kwargs))
        return {"answer": "Example answer", "sources": []}

    def transcript(self, url, **kwargs):
        self.calls.append(("transcript", url, kwargs))
        return {"text": "Example transcript"}


@pytest.fixture(autouse=True)
def fake_client(monkeypatch):
    FakeSrezAI.instances.clear()
    monkeypatch.setattr(tools_module, "SrezAI", FakeSrezAI)
    return FakeSrezAI


def test_toolset_exposes_all_tools(fake_client):
    toolset = get_srezai_toolset(api_key="test-key")
    assert set(toolset.tools) == {
        "srezai_search",
        "srezai_read_url",
        "srezai_read_urls",
        "srezai_extract",
        "srezai_answer_search",
        "srezai_transcript",
    }
    for tool in toolset.tools.values():
        assert tool.function_schema.json_schema["type"] == "object"
        assert tool.description


def test_search_passes_key_and_options(fake_client):
    toolset = get_srezai_toolset(api_key="test-key", base_url="https://proxy.example")
    result = toolset.tools["srezai_search"].function("hello", 3)
    client = fake_client.instances[-1]
    assert client.kwargs == {"api_key": "test-key", "base_url": "https://proxy.example"}
    assert client.calls == [("search", "hello", {"num": 3})]
    assert client.closed is True
    assert result["results"][0]["url"] == "https://example.com"


def test_read_and_read_urls(fake_client):
    toolset = get_srezai_toolset(api_key="test-key")
    assert toolset.tools["srezai_read_url"].function("https://example.com", 1_000)["markdown"] == "# Example"
    batch = toolset.tools["srezai_read_urls"].function(["https://example.com/a", "https://example.com/b"], 2_000)
    assert len(batch["results"]) == 2


def test_extract_validates_url_or_urls(fake_client):
    toolset = get_srezai_toolset(api_key="test-key")
    with pytest.raises(ValueError, match="either url or urls"):
        toolset.tools["srezai_extract"].function({"title": "string"}, url="https://example.com", urls=["https://example.com"])
    with pytest.raises(ValueError, match="Pass url or urls"):
        toolset.tools["srezai_extract"].function({"title": "string"})
    result = toolset.tools["srezai_extract"].function({"title": "string"}, url="https://example.com")
    assert result["data"]["title"] == "Example"


def test_answer_and_transcript(fake_client):
    toolset = get_srezai_toolset(api_key="test-key")
    assert toolset.tools["srezai_answer_search"].function("what?", "fast")["answer"] == "Example answer"
    assert toolset.tools["srezai_transcript"].function("https://example.com/video")["text"] == "Example transcript"


def test_only_filters_tools(fake_client):
    toolset = get_srezai_toolset(api_key="test-key", only=["srezai_search", "srezai_read_url"])
    assert set(toolset.tools) == {"srezai_search", "srezai_read_url"}


def test_agent_can_call_the_toolset(fake_client):
    agent = Agent(
        TestModel(call_tools=["srezai_search"]),
        toolsets=[get_srezai_toolset(api_key="test-key")],
    )
    result = agent.run_sync("Find an example page")
    assert "example.com" in str(result.output)
