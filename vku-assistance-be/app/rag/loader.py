"""Load Markdown documents from the local data dir or from S3, with metadata from the path."""

import re
from dataclasses import dataclass, field
from pathlib import Path

import boto3

from app.config import get_settings
from app.rag.cleaner import clean_regulation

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

    if folder == "admissions":
        category = "admission-scores"
    elif folder == "faq":
        category = "faq"
    elif folder == "tuition-fees":
        category = "tuition"
    else:
        category = "regulation"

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
    title = re.sub(r"\bit\b", "IT", title)

    return {
        "source": p.name,
        "category": category,
        "academic_year": academic_year,
        "start_year": start_year,
        "semester": semester,
        "program": program,
        "title": title,
    }


_CONTENT_YEAR = re.compile(r"^- Academic year: `(20\d{2})-(20\d{2})`", re.M)
_CONTENT_SEMESTER = re.compile(r"^- Semester: `(\w+)`", re.M)


def make_document(rel_path: str, text: str) -> Document:
    """Build a Document; facts written inside the file win over the file name."""
    text = text.replace("\r\n", "\n")
    meta = parse_metadata(rel_path)
    if meta["category"] == "tuition":
        if m := _CONTENT_YEAR.search(text):
            meta["academic_year"], meta["start_year"] = (
                f"{m.group(1)}-{m.group(2)}",
                int(m.group(1)),
            )
        if m := _CONTENT_SEMESTER.search(text):
            meta["semester"] = "summer" if m.group(1) == "he" else m.group(1)
    elif meta["category"] == "regulation":
        text, extra = clean_regulation(text)
        meta.update(extra)
    return Document(rel_path, text, meta)


def load_local(data_dir: str | None = None) -> list[Document]:
    root = Path(data_dir or get_settings().data_dir)
    docs = []
    for f in sorted(root.rglob("*.md")):
        rel = f.relative_to(root).as_posix()
        docs.append(make_document(rel, f.read_text(encoding="utf-8")))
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
            docs.append(make_document(rel, body))
    return sorted(docs, key=lambda d: d.path)
