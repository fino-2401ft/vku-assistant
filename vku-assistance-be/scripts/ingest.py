"""Indexing pipeline CLI.

    python -m scripts.ingest --source local            # read data/normalized_en
    python -m scripts.ingest --source s3 --upload-snapshot

--dry-run only loads and chunks the documents and prints statistics.
"""

import argparse

from app.config import get_settings
from app.rag import indexer, loader
from app.rag.chunker import chunk_document
from app.rag.tuition import parse_records


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--source", choices=["local", "s3"], default="local")
    p.add_argument("--upload-snapshot", action="store_true")
    p.add_argument("--dry-run", action="store_true", help="only load + chunk, print stats")
    args = p.parse_args()

    s = get_settings()
    docs = loader.load_local() if args.source == "local" else loader.load_s3()
    print(f"Loaded {len(docs)} documents from {args.source}")

    chunks = [
        c
        for d in docs
        if d.metadata["category"] == "regulation"
        for c in chunk_document(d, s.chunk_max_chars, s.chunk_overlap_chars)
    ]
    sizes = sorted(len(c.text) for c in chunks)
    print(f"{len(chunks)} regulation chunks | {len(parse_records(docs))} tuition rows")
    if sizes:
        print(f"chunk chars: min={sizes[0]} median={sizes[len(sizes) // 2]} max={sizes[-1]}")

    if args.dry_run:
        return
    n = indexer.build_index(docs)
    print(f"Indexed {n} chunks")
    if args.upload_snapshot:
        indexer.upload_snapshot()


if __name__ == "__main__":
    main()
