"""Build the vector index: documents -> chunks -> embeddings -> ChromaDB (+ snapshot to S3).

SKELETON — to be implemented after the RAG design discussion.
"""

from app.rag.loader import Document


def build_index(docs: list[Document]) -> int:
    """Chunk + embed + write to Chroma. Return the number of chunks indexed."""
    raise NotImplementedError("TODO(RAG): implement indexing")


def upload_snapshot() -> None:
    """Tar CHROMA_DIR and upload to s3://S3_BUCKET/S3_INDEX_KEY."""
    raise NotImplementedError("TODO(RAG): implement snapshot upload")


def ensure_local_index() -> None:
    """On startup: if CHROMA_DIR is empty and S3 is configured, download the snapshot."""
    # TODO(RAG): implement snapshot download
    return None
