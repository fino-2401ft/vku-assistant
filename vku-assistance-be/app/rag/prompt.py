"""Prompt construction.

SKELETON — the system prompt is a first draft; context formatting is TODO.
"""

from app.history.models import Message
from app.rag.retriever import RetrievedChunk

SYSTEM_PROMPT = (
    "You are VKU Assistant, helping students of Vietnam-Korea University of Information "
    "and Communication Technology. Answer in English using ONLY the provided context. "
    "If the answer is not in the context, say you don't know and suggest contacting the "
    "Office of Academic Affairs. Cite sources as [n]. Be concise."
)


def build_messages(
    question: str, chunks: list[RetrievedChunk], history: list[Message]
) -> list[dict]:
    raise NotImplementedError("TODO(RAG): implement prompt building")
