"""RAG pipeline entry point used by the chat router.

Tuition rates, cut-off scores -> exact table lookup, answer written by code.
Common questions              -> verified answer written from the regulations (faq.py).
Everything else               -> hybrid retrieval over the regulations, answer written by the LLM.
"""

import re
from collections.abc import AsyncIterator
from dataclasses import dataclass, field

import anyio

from app.history.models import Message
from app.rag import admissions, ollama_client, tuition
from app.rag.prompt import NO_ANSWER, build_messages
from app.rag.retriever import IndexNotReady, KnowledgeBase, RetrievedChunk, get_kb, retrieve

NOT_READY = "The university documents are still being prepared. Please try again in a few minutes."
_REFERS_BACK = re.compile(
    r"^\s*(?:and\b|but\b|what about|how about|why\b|so\b|then\b)"
    r"|\b(?:it|that|this|they|them|those|these)\b",
    re.I,
)


@dataclass
class RagResult:
    sources: list[dict] = field(default_factory=list)  # [{"source": ..., "section": ...}]
    llm: dict = field(default_factory=dict)  # Ollama timings; empty when no LLM was used


def retrieval_query(question: str, previous: list[str]) -> str:
    """Add the previous question to short follow-ups such as "What about the second time?"."""
    if previous and len(question.split()) <= 12 and _REFERS_BACK.search(question):
        return f"{previous[-1]} {question}"
    return question


class PlainTextFilter:
    """Clean the token stream for the plain-text chat bubble: drop "**" and stray "[1]" marks."""

    _PARTIAL = re.compile(r"(?:\s*\[[\d,\s]{0,12}|\*)$")

    def __init__(self):
        self.pending = ""

    def feed(self, text: str) -> str:
        self.pending += text
        self.pending = re.sub(r"\s*\[\d+(?:\s*,\s*\d+)*\]|\*\*", "", self.pending)
        # Hold back a tail that may still turn into a mark.
        m = self._PARTIAL.search(self.pending)
        cut = m.start() if m else len(self.pending)
        out, self.pending = self.pending[:cut], self.pending[cut:]
        return out

    def flush(self) -> str:
        out, self.pending = self.pending, ""
        return out


def _source(chunk: RetrievedChunk) -> dict:
    return {"source": chunk.metadata["source"], "section": chunk.metadata.get("section", "")}


def lookup(question: str, previous: list[str], kb: KnowledgeBase) -> tuple[str, list[dict]] | None:
    """Answer written by code or checked by people; None when the LLM has to read documents."""
    if found := admissions.answer(question, previous, kb.programs):
        return found
    slots = tuition.resolve(question, previous)
    if slots is not None:
        return tuition.answer(slots, kb.tuition)
    if entry := kb.verified_answer(question):
        return entry.answer_for(question), [{"source": entry.source, "section": entry.section}]
    return None


async def answer_stream(
    question: str, history: list[Message], result: RagResult
) -> AsyncIterator[str]:
    """Yield answer tokens. `result.sources` is complete when the stream ends."""
    previous = [m.content for m in history if m.role == "user"]
    try:
        kb = await anyio.to_thread.run_sync(get_kb)
    except IndexNotReady:
        yield NOT_READY
        return

    found = await anyio.to_thread.run_sync(lookup, question, previous, kb)
    if found is not None:
        text, result.sources = found
        for line in text.splitlines(keepends=True):
            yield line
        return

    chunks = await anyio.to_thread.run_sync(retrieve, retrieval_query(question, previous))
    clean = PlainTextFilter()
    answer = ""
    async for token in ollama_client.stream_chat(
        build_messages(question, chunks, history), stats=result.llm
    ):
        if text := clean.feed(token):
            answer += text
            yield text
    if text := clean.flush():
        answer += text
        yield text

    if NO_ANSWER[:40] in answer:
        return
    result.sources = [_source(c) for c in kb.supporting(answer, chunks)]
