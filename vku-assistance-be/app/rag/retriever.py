"""Retrieve relevant chunks from ChromaDB (metadata filters + top-k).

SKELETON — to be implemented after the RAG design discussion.
"""

from dataclasses import dataclass


@dataclass
class RetrievedChunk:
    text: str
    metadata: dict
    score: float


def retrieve(query: str, top_k: int | None = None) -> list[RetrievedChunk]:
    raise NotImplementedError("TODO(RAG): implement retrieval")
