# langchain-srezai

LangChain tools for [srezAI](https://srezai.ru) web access: search, page
reading, schema-based extraction, cited answers and video transcripts.

```bash
pip install langchain-srezai
```

Get an API key in the [srezAI dashboard](https://srezai.ru/dashboard) and export it:

```bash
export SREZAI_API_KEY=srz_live_...
```

## Tools for an agent

```python
from langchain_srezai import get_srezai_tools

tools = get_srezai_tools()  # reads SREZAI_API_KEY
```

Pass the tools to your agent. With LangChain 1.x:

```python
from langchain.agents import create_agent
from langchain_srezai import get_srezai_tools

agent = create_agent(model="openai:gpt-4.1", tools=get_srezai_tools())
```

Or select only the tools you need:

```python
from langchain_srezai import get_srezai_tools

tools = get_srezai_tools(only=["srezai_search", "srezai_read_url"])
```

## A single tool

```python
from langchain_srezai import SrezAISearchTool

tool = SrezAISearchTool(api_key="srz_live_...")
tool.invoke({"query": "news about AI agents", "num": 5})
```

Every tool returns a JSON string. It can go straight into the model context
without additional conversion.

## Available tools

| Tool | Purpose |
|---|---|
| `srezai_search` | Web search with titles, URLs and snippets |
| `srezai_read_url` | Read one page as Markdown, including PDF and Office files |
| `srezai_read_urls` | Read up to 10 pages in one call |
| `srezai_extract` | Extract fields from a page using a JSON schema |
| `srezai_answer_search` | Get a cited answer to a question |
| `srezai_transcript` | Get a video transcript with timecodes |

The API key can be passed as `api_key` or read from `SREZAI_API_KEY`.
See [srezai.ru/docs](https://srezai.ru/docs) for API details and
[srezai.ru/pricing](https://srezai.ru/pricing) for current credit prices.

## License

MIT
