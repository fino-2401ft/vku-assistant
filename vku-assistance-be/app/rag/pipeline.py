"""RAG pipeline entry point used by the chat router.

SKELETON: returns a mock streamed answer so the frontend can be built and tested
before the real RAG design is agreed. Replace `answer_stream` with:
    build retrieval query -> retriever.retrieve -> prompt.build_messages
    -> ollama_client.stream_chat
"""

import asyncio
from collections.abc import AsyncIterator
from dataclasses import dataclass, field

from app.history.models import Message


@dataclass
class RagResult:
    sources: list[dict] = field(default_factory=list)  # [{"source": ..., "section": ...}]


async def answer_stream(
    question: str, history: list[Message], result: RagResult
) -> AsyncIterator[str]:
    """Yield answer tokens. Fill `result.sources` before/while streaming."""
    # TODO(RAG): replace the mock below with the real pipeline.
    result.sources = [{"source": "mock.md", "section": "Mock section"}]
    text = (
        "This is a placeholder answer from VKU Assistant. "
        f'You asked: "{question}". '
        "The RAG pipeline is not connected yet."
    )
    for word in text.split(" "):
        await asyncio.sleep(0.03)
        yield word + " "
