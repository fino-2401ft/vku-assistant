"""Build and publish the knowledge index.

Regulations: chunks -> embeddings -> ChromaDB.  Tuition rates
and admission scores: tables -> tuition.json, admissions.json (exact lookup).

Every build goes to its own folder, CHROMA_DIR/builds/<id>, and the CURRENT file is switched only
when the build is complete. Ingestion runs in a separate process from the API (docker exec), so
the API keeps serving the old build and reopens the new one when CURRENT changes.
"""

import json
import logging
import os
import shutil
import tarfile
import tempfile
import time
from dataclasses import asdict
from pathlib import Path

import boto3
import chromadb

from app.config import get_settings
from app.rag import ollama_client
from app.rag.admissions import parse_programs
from app.rag.chunker import chunk_document
from app.rag.faq import parse_faq
from app.rag.loader import Document
from app.rag.tuition import parse_records

log = logging.getLogger(__name__)
KEEP_BUILDS = 2


def _root() -> Path:
    return Path(get_settings().chroma_dir)


def current_build() -> Path | None:
    """Folder of the published build, or None when nothing has been indexed."""
    pointer = _root() / "CURRENT"
    if not pointer.exists():
        return None
    build = _root() / "builds" / pointer.read_text(encoding="utf-8").strip()
    return build if build.is_dir() else None


def _publish(build_id: str) -> None:
    tmp = _root() / "CURRENT.tmp"
    tmp.write_text(build_id, encoding="utf-8")
    os.replace(tmp, _root() / "CURRENT")
    builds = sorted(p for p in (_root() / "builds").iterdir() if p.is_dir())
    for old in builds[:-KEEP_BUILDS]:
        if old.name != build_id:
            shutil.rmtree(old, ignore_errors=True)


def _new_build() -> Path:
    build = _root() / "builds" / time.strftime("%Y%m%d-%H%M%S")
    build.mkdir(parents=True)
    return build


def build_index(docs: list[Document]) -> int:
    """Chunk + embed + write to Chroma. Return the number of chunks indexed."""
    s = get_settings()
    chunks = [
        c
        for d in docs
        if d.metadata["category"] == "regulation"
        for c in chunk_document(d, s.chunk_max_chars, s.chunk_overlap_chars)
    ]
    records = parse_records(docs)
    if not chunks or not records:
        raise ValueError(f"Refusing to publish: {len(chunks)} chunks, {len(records)} tuition rows")

    vectors = ollama_client.embed_documents([c.text for c in chunks])
    entries = parse_faq(docs)
    for e in entries:
        e.vectors = ollama_client.embed_queries(e.questions)
    build = _new_build()
    client = chromadb.PersistentClient(path=str(build))
    collection = client.create_collection(s.collection_name, metadata={"hnsw:space": "cosine"})
    for i in range(0, len(chunks), 100):
        part = chunks[i : i + 100]
        collection.add(
            ids=[c.id for c in part],
            documents=[c.text for c in part],
            metadatas=[c.metadata for c in part],
            embeddings=vectors[i : i + 100],
        )
    (build / "tuition.json").write_text(
        json.dumps([asdict(r) for r in records], ensure_ascii=False), encoding="utf-8"
    )
    (build / "admissions.json").write_text(
        json.dumps([asdict(p) for p in parse_programs(docs)], ensure_ascii=False), encoding="utf-8"
    )
    (build / "faq.json").write_text(
        json.dumps([asdict(e) for e in entries], ensure_ascii=False), encoding="utf-8"
    )
    _publish(build.name)
    log.info(
        "published build %s: %d chunks, %d tuition rows", build.name, len(chunks), len(records)
    )
    return len(chunks)


def upload_snapshot() -> None:
    """Tar the published build and upload it to s3://S3_BUCKET/S3_INDEX_KEY."""
    s = get_settings()
    build = current_build()
    if not s.s3_bucket or build is None:
        raise ValueError("Nothing to upload: S3_BUCKET is empty or there is no index")
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "index.tar.gz"
        with tarfile.open(archive, "w:gz") as tar:
            tar.add(build, arcname=".")
        boto3.client("s3", region_name=s.aws_region).upload_file(
            str(archive), s.s3_bucket, s.s3_index_key
        )


def ensure_local_index() -> None:
    """On startup: download the snapshot when there is no local index. Never blocks startup."""
    s = get_settings()
    if current_build() is not None or not s.s3_bucket:
        return
    try:
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "index.tar.gz"
            boto3.client("s3", region_name=s.aws_region).download_file(
                s.s3_bucket, s.s3_index_key, str(archive)
            )
            build = _new_build()
            with tarfile.open(archive) as tar:
                tar.extractall(build, filter="data")
        _publish(build.name)
        log.info("restored index snapshot from S3")
    except Exception:
        log.warning("no index snapshot restored; run scripts.ingest", exc_info=True)
