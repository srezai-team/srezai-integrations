import pytest

import haystack_srezai.tools as tools_module
from haystack_srezai import get_srezai_tools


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


def test_tools_expose_names_and_schemas(fake_client):
    tools = get_srezai_tools(api_key="test-key")
    names = {tool.name for tool in tools}
    assert names == {
        "srezai_search",
        "srezai_read_url",
        "srezai_read_urls",
        "srezai_extract",
        "srezai_answer_search",
        "srezai_transcript",
    }
    by_name = {tool.name: tool for tool in tools}
    assert "query" in by_name["srezai_search"].parameters["properties"]
    assert by_name["srezai_search"].parameters["required"] == ["query"]
    assert by_name["srezai_search"].description


def test_search_passes_key_and_options(fake_client):
    tools = {tool.name: tool for tool in get_srezai_tools(api_key="test-key", base_url="https://proxy.example")}
    result = tools["srezai_search"].function("hello", 3)
    client = fake_client.instances[-1]
    assert client.kwargs == {"api_key": "test-key", "base_url": "https://proxy.example"}
    assert client.calls == [("search", "hello", {"num": 3})]
    assert client.closed is True
    assert result["results"][0]["url"] == "https://example.com"


def test_read_and_read_urls(fake_client):
    tools = {tool.name: tool for tool in get_srezai_tools(api_key="test-key")}
    assert tools["srezai_read_url"].function("https://example.com", 1_000)["markdown"] == "# Example"
    batch = tools["srezai_read_urls"].function(["https://example.com/a", "https://example.com/b"], 2_000)
    assert len(batch["results"]) == 2
    with pytest.raises(ValueError, match="between 1 and 10"):
        tools["srezai_read_urls"].function([], 2_000)


def test_extract_validates_url_or_urls(fake_client):
    tools = {tool.name: tool for tool in get_srezai_tools(api_key="test-key")}
    with pytest.raises(ValueError, match="either url or urls"):
        tools["srezai_extract"].function({"title": "string"}, url="https://example.com", urls=["https://example.com"])
    with pytest.raises(ValueError, match="Pass url or urls"):
        tools["srezai_extract"].function({"title": "string"})
    result = tools["srezai_extract"].function({"title": "string"}, url="https://example.com")
    assert result["data"]["title"] == "Example"


def test_answer_and_transcript(fake_client):
    tools = {tool.name: tool for tool in get_srezai_tools(api_key="test-key")}
    assert tools["srezai_answer_search"].function("what?", "fast")["answer"] == "Example answer"
    assert tools["srezai_transcript"].function("https://example.com/video")["text"] == "Example transcript"


def test_only_filters_tools(fake_client):
    tools = get_srezai_tools(api_key="test-key", only=["srezai_search", "srezai_read_url"])
    assert {tool.name for tool in tools} == {"srezai_search", "srezai_read_url"}
