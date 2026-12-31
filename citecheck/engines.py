"""One function per AI engine: ask a question with web search on, return the answer text and its source URLs.

Each engine is used only when its API key is set in the environment. Request and response
shapes follow each provider's public API reference. Standard library only.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass


@dataclass
class Answer:
    text: str
    sources: list[str]


class EngineError(Exception):
    """The call failed. A failed call is reported as an error, never as 'not cited'."""


def _post(url: str, headers: dict[str, str], body: dict, timeout: int = 120) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise EngineError(f"HTTP {e.code}: {e.read().decode(errors='replace')[:300]}") from e
    except (urllib.error.URLError, TimeoutError) as e:
        raise EngineError(str(e)) from e


def _unique(urls: list[str]) -> list[str]:
    return list(dict.fromkeys(u for u in urls if u))


def parse_perplexity(data: dict) -> Answer:
    text = data["choices"][0]["message"]["content"]
    urls = [r.get("url", "") for r in data.get("search_results") or []] or list(data.get("citations") or [])
    return Answer(text, _unique(urls))


def parse_openai(data: dict) -> Answer:
    parts = [p for item in data["output"] if item["type"] == "message" for p in item["content"] if p["type"] == "output_text"]
    urls = [a["url"] for p in parts for a in p.get("annotations") or [] if a["type"] == "url_citation"]
    return Answer("\n".join(p["text"] for p in parts), _unique(urls))


def parse_anthropic(data: dict) -> Answer:
    blocks = data["content"]
    text = "".join(b["text"] for b in blocks if b["type"] == "text")
    cited = [c["url"] for b in blocks if b["type"] == "text" for c in b.get("citations") or [] if "url" in c]
    # Pages the model read but did not quote still shaped the answer, so they follow the quoted ones.
    read = [r["url"] for b in blocks if b["type"] == "web_search_tool_result" and isinstance(b["content"], list)
            for r in b["content"] if r.get("type") == "web_search_result"]
    return Answer(text, _unique(cited + read))


def ask_perplexity(question: str) -> Answer:
    return parse_perplexity(_post(
        "https://api.perplexity.ai/chat/completions",
        {"Authorization": "Bearer " + os.environ["PERPLEXITY_API_KEY"]},
        {"model": os.environ.get("PERPLEXITY_MODEL", "sonar"), "messages": [{"role": "user", "content": question}]}))


def ask_openai(question: str) -> Answer:
    return parse_openai(_post(
        "https://api.openai.com/v1/responses",
        {"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"]},
        {"model": os.environ.get("OPENAI_MODEL", "gpt-6.3-astra"), "tools": [{"type": "web_search"}], "input": question}))


def ask_anthropic(question: str) -> Answer:
    return parse_anthropic(_post(
        "https://api.anthropic.com/v1/messages",
        {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"},
        {"model": os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-6"), "max_tokens": 2048,
         "messages": [{"role": "user", "content": question}],
         "tools": [{"type": "web_search_20250305", "name": "web_search", "max_uses": 3}]}))


ENGINES = {
    "perplexity": ("PERPLEXITY_API_KEY", ask_perplexity),
    "openai": ("OPENAI_API_KEY", ask_openai),
    "anthropic": ("ANTHROPIC_API_KEY", ask_anthropic),
}


def available() -> list[str]:
    return [name for name, (key, _) in ENGINES.items() if os.environ.get(key)]
