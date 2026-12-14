"""Minimal Ollama client: embeddings (sync) and chat streaming (async)."""

import json
from collections.abc import AsyncIterator

import httpx

from app.config import get_settings

# nomic-embed-text expects task prefixes.
DOC_PREFIX = "search_document: "
QUERY_PREFIX = "search_query: "


def embed(texts: list[str], batch_size: int = 32) -> list[list[float]]:
    s = get_settings()
    out: list[list[float]] = []
    with httpx.Client(base_url=s.ollama_base_url, timeout=300) as client:
        for i in range(0, len(texts), batch_size):
            resp = client.post(
                "/api/embed",
                json={"model": s.embed_model, "input": texts[i : i + batch_size], "keep_alive": -1},
            )
            resp.raise_for_status()
            out.extend(resp.json()["embeddings"])
    return out


def embed_documents(texts: list[str]) -> list[list[float]]:
    return embed([DOC_PREFIX + t for t in texts])


def embed_queries(texts: list[str]) -> list[list[float]]:
    return embed([QUERY_PREFIX + t for t in texts])


def embed_query(text: str) -> list[float]:
    return embed([QUERY_PREFIX + text])[0]


# Timings Ollama reports in its last message (durations in nanoseconds).
STAT_KEYS = (
    "load_duration",
    "prompt_eval_count",
    "prompt_eval_duration",
    "eval_count",
    "eval_duration",
    "total_duration",
)


async def stream_chat(messages: list[dict], stats: dict | None = None) -> AsyncIterator[str]:
    """Yield answer tokens. `stats`, when given, receives Ollama's timings at the end."""
    s = get_settings()
    payload = {
        "model": s.llm_model,
        "messages": messages,
        "stream": True,
        "keep_alive": -1,
        "options": {"temperature": s.llm_temperature, "num_ctx": s.llm_num_ctx},
    }
    timeout = httpx.Timeout(connect=10, read=300, write=30, pool=10)
    async with httpx.AsyncClient(base_url=s.ollama_base_url, timeout=timeout) as client:
        async with client.stream("POST", "/api/chat", json=payload) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line:
                    continue
                data = json.loads(line)
                if err := data.get("error"):
                    raise RuntimeError(err)
                if token := data.get("message", {}).get("content"):
                    yield token
                if data.get("done"):
                    if stats is not None:
                        stats.update({k: data[k] for k in STAT_KEYS if k in data})
                    break


def warm_up() -> None:
    """Load both models into memory, so the first student does not wait for it (~40 s on EC2)."""
    s = get_settings()
    embed(["warm-up"])
    payload = {
        "model": s.llm_model,
        "messages": [{"role": "user", "content": "Hi"}],
        "stream": False,
        "keep_alive": -1,
        "options": {"num_predict": 1, "num_ctx": s.llm_num_ctx},
    }
    httpx.post(f"{s.ollama_base_url}/api/chat", json=payload, timeout=300).raise_for_status()


def ping() -> bool:
    s = get_settings()
    resp = httpx.get(f"{s.ollama_base_url}/api/tags", timeout=5)
    resp.raise_for_status()
    names = {m["name"] for m in resp.json().get("models", [])}
    return any(n.startswith(s.llm_model) for n in names)
