# srezAI integrations

[![langchain-srezai on PyPI](https://img.shields.io/pypi/v/langchain-srezai.svg)](https://pypi.org/project/langchain-srezai/)
[![llamaindex-srezai on PyPI](https://img.shields.io/pypi/v/llamaindex-srezai.svg)](https://pypi.org/project/llamaindex-srezai/)
[![pydantic-ai-srezai on PyPI](https://img.shields.io/pypi/v/pydantic-ai-srezai.svg)](https://pypi.org/project/pydantic-ai-srezai/)
[![haystack-srezai on PyPI](https://img.shields.io/pypi/v/haystack-srezai.svg)](https://pypi.org/project/haystack-srezai/)

Python tools that connect [srezAI](https://srezai.ru) web access to LangChain,
LangGraph, LlamaIndex, Pydantic AI and Haystack agents: web search, page reading,
schema-based extraction, cited answers and video transcripts.

This repository is the source for four PyPI packages:

| Package | Framework | Install |
|---|---|---|
| `langchain-srezai` | LangChain / LangGraph | `pip install langchain-srezai` |
| `llamaindex-srezai` | LlamaIndex | `pip install llamaindex-srezai` |
| `pydantic-ai-srezai` | Pydantic AI | `pip install pydantic-ai-srezai` |
| `haystack-srezai` | Haystack | `pip install haystack-srezai` |

## What you get

| Tool | What it does | Credits per call |
|---|---|---|
| `srezai_search` | Search the web and return titles, URLs and snippets | 1 |
| `srezai_read_url` | Read one page as clean Markdown, including PDF and Office files | 1 |
| `srezai_read_urls` | Read up to 10 pages in one call | 1 per page |
| `srezai_extract` | Pull 2–5 fields from a page using a JSON schema | 2 per page |
| `srezai_answer_search` | Get a cited answer to a question | 3–10 |
| `srezai_transcript` | Get a video transcript with timecodes | 15 |

The tools are thin wrappers around the official [`srezai`](https://pypi.org/project/srezai/)
SDK. Prices are listed at [srezai.ru/pricing](https://srezai.ru/pricing); check the
current rates before using the tools in production.

## API key

Create a key in the [srezAI dashboard](https://srezai.ru/dashboard) and export it:

```bash
export SREZAI_API_KEY=srz_live_...
```

Every tool also accepts `api_key=` explicitly.

## LangChain

```bash
pip install langchain-srezai
```

```python
from langchain_srezai import get_srezai_tools

tools = get_srezai_tools()  # reads SREZAI_API_KEY
```

Pass the tools to a LangChain agent. For LangChain 1.x:

```python
from langchain.agents import create_agent
from langchain_srezai import get_srezai_tools

agent = create_agent(model="openai:gpt-4.1", tools=get_srezai_tools())
```

Use a single tool or a subset:

```python
from langchain_srezai import SrezAISearchTool, get_srezai_tools

search = SrezAISearchTool(api_key="srz_live_...")
result = search.invoke({"query": "MCP server for web search", "num": 5})

read_only = get_srezai_tools(only=["srezai_search", "srezai_read_url"])
```

All tools return a JSON string, so the result can go straight into the model
context. See [`packages/langchain-srezai/README.md`](packages/langchain-srezai/README.md)
for the full LangChain guide.

## LlamaIndex

```bash
pip install llamaindex-srezai
```

```python
from llama_index.core.agent.workflow import FunctionAgent
from llamaindex_srezai import get_srezai_tools

agent = FunctionAgent(tools=get_srezai_tools(), llm=llm)  # llm: your LlamaIndex LLM
response = await agent.run("Find the latest MCP specification changes")
```

Use a single tool or a subset:

```python
from llamaindex_srezai import srezai_search_tool

search = srezai_search_tool(api_key="srz_live_...")
result = search.call(query="MCP server for web search", num=5)
```

See [`packages/llamaindex-srezai/README.md`](packages/llamaindex-srezai/README.md)
for the full LlamaIndex guide.

## Pydantic AI

```bash
pip install pydantic-ai-srezai
```

```python
from pydantic_ai import Agent
from pydantic_ai_srezai import get_srezai_toolset

agent = Agent("openai:gpt-5", toolsets=[get_srezai_toolset()])
result = agent.run_sync("Find the latest MCP specification changes")
```

Limit the tool set:

```python
from pydantic_ai_srezai import get_srezai_toolset

tools = get_srezai_toolset(only=["srezai_search", "srezai_read_url"])
```

The toolset returns structured dictionaries. See
[`packages/pydantic-ai-srezai/README.md`](packages/pydantic-ai-srezai/README.md)
for the full Pydantic AI guide.

## Haystack

```bash
pip install haystack-srezai
```

```python
from haystack.components.agents import Agent
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage
from haystack_srezai import get_srezai_tools

agent = Agent(
    chat_generator=OpenAIChatGenerator(),
    tools=get_srezai_tools(),
)
result = agent.run(messages=[ChatMessage.from_user("Find the latest MCP specification changes")])
print(result["last_message"].text)
```

See [`packages/haystack-srezai/README.md`](packages/haystack-srezai/README.md)
for the full Haystack guide.

## Development

```bash
cd packages/langchain-srezai
pip install -e . pytest
pytest -q
```

```bash
cd packages/llamaindex-srezai
pip install -e . pytest
pytest -q
```

```bash
cd packages/pydantic-ai-srezai
pip install -e ".[test]"
pytest -q
```

```bash
cd packages/haystack-srezai
pip install -e ".[test]"
pytest -q
```

Tests use a stub client and do not call the network or spend credits.

## Links

- Product and docs: <https://srezai.ru>
- API documentation: <https://srezai.ru/docs>
- PyPI: [`langchain-srezai`](https://pypi.org/project/langchain-srezai/), [`llamaindex-srezai`](https://pypi.org/project/llamaindex-srezai/), [`pydantic-ai-srezai`](https://pypi.org/project/pydantic-ai-srezai/) and [`haystack-srezai`](https://pypi.org/project/haystack-srezai/)
- LangChain integration listing: [issue #9032](https://github.com/langchain-ai/docs/issues/9032)

## License

MIT. See [LICENSE](LICENSE).
