"""Load Markdown documents from the local data dir or from S3, with metadata from the path."""

import re
from dataclasses import dataclass, field
from pathlib import Path

import boto3

from app.config import get_settings

_YEAR_RANGE = re.compile(r"(20\d{2})-(20\d{2})")
_SINGLE_YEAR = re.compile(r"(?<!\d)(20\d{2})(?!\d)")


@dataclass
class Document:
    path: str  # relative path, e.g. "tuition-fees/tuition-fees-semester-1-2025-2026-normalized.md"
    text: str
    metadata: dict = field(default_factory=dict)


def parse_metadata(rel_path: str) -> dict:
    """Derive filterable metadata from folder + file name.

    Chroma metadata values must be str/int/float/bool, so missing values are "" / 0.
    """
    p = Path(rel_path)
    name = p.stem.lower()
    folder = p.parent.name.lower()

    category = "tuition" if "tuition" in folder or name.startswith("tuition") else "regulation"

    academic_year, start_year = "", 0
    if m := _YEAR_RANGE.search(name):
        academic_year, start_year = f"{m.group(1)}-{m.group(2)}", int(m.group(1))
    elif m := _SINGLE_YEAR.search(name):
        academic_year, start_year = m.group(1), int(m.group(1))

    semester = ""
    if "summer" in name:
        semester = "summer"
    elif m := re.search(r"semester-(\d)", name):
        semester = m.group(1)

    if "master" in name:
        program = "masters"
    elif "national-defense" in name:
        program = "national-defense"
    elif "vocational" in name:
        program = "vocational-college"
    else:
        program = "undergraduate"

    title = re.sub(r"-normalized$", "", p.stem).replace("-", " ").strip().capitalize()

    return {
        "source": p.name,
        "category": category,
        "academic_year": academic_year,
        "start_year": start_year,
        "semester": semester,
        "program": program,
        "title": title,
    }


def load_local(data_dir: str | None = None) -> list[Document]:
    root = Path(data_dir or get_settings().data_dir)
    docs = []
    for f in sorted(root.rglob("*.md")):
        rel = f.relative_to(root).as_posix()
        docs.append(Document(rel, f.read_text(encoding="utf-8"), parse_metadata(rel)))
    return docs


def load_s3(bucket: str | None = None, prefix: str | None = None) -> list[Document]:
    s = get_settings()
    bucket, prefix = bucket or s.s3_bucket, prefix or s.s3_docs_prefix
    if not bucket:
        raise ValueError("S3_BUCKET is not configured")
    s3 = boto3.client("s3", region_name=s.aws_region)
    docs = []
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix=prefix):
        for obj in page.get("Contents", []):
            key = obj["Key"]
            if not key.endswith(".md"):
                continue
            rel = key[len(prefix) :]
            body = s3.get_object(Bucket=bucket, Key=key)["Body"].read().decode("utf-8")
            docs.append(Document(rel, body, parse_metadata(rel)))
    return sorted(docs, key=lambda d: d.path)
