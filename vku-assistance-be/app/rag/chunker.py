"""Markdown-aware chunking.

1. Split by headings (#..######) and keep the heading path as `section`.
2. Inside a section, split into blocks: paragraphs and whole tables.
3. Pack blocks into chunks of at most `max_chars`; never cut a table in the middle of a row.
   Tables that are too large are split by rows, repeating the header rows.
4. Prefix every chunk with document title + section so it stands alone.
"""

import re
from dataclasses import dataclass

from app.rag.loader import Document

_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")


@dataclass
class Chunk:
    id: str
    text: str
    metadata: dict


def _sections(text: str) -> list[tuple[str, str]]:
    """Return [(heading_path, body)]."""
    path: list[tuple[int, str]] = []
    out: list[tuple[str, list[str]]] = [("", [])]
    in_code = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
        m = None if in_code else _HEADING.match(line)
        if m:
            level, title = len(m.group(1)), m.group(2)
            path = [(lvl, t) for lvl, t in path if lvl < level] + [(level, title)]
            out.append((" > ".join(t for _, t in path), []))
        else:
            out[-1][1].append(line)
    return [(sec, "\n".join(lines).strip()) for sec, lines in out if "\n".join(lines).strip()]


def _blocks(body: str) -> list[str]:
    """Split a section body into paragraphs and tables (a table is one block)."""
    blocks, current, current_is_table = [], [], False
    for line in body.splitlines():
        is_table = line.lstrip().startswith("|")
        if not line.strip():
            if current and not current_is_table:
                blocks.append("\n".join(current))
                current = []
            continue
        if current and is_table != current_is_table:
            blocks.append("\n".join(current))
            current = []
        current.append(line)
        current_is_table = is_table
    if current:
        blocks.append("\n".join(current))
    return blocks


def _split_table(table: str, max_chars: int) -> list[str]:
    rows = table.splitlines()
    has_sep = len(rows) > 1 and re.match(r"^\s*\|?\s*:?-{2,}", rows[1])
    header = rows[:2] if has_sep else rows[:1]
    body = rows[len(header) :]
    parts, current = [], list(header)
    for row in body:
        if len(current) > len(header) and len("\n".join(current + [row])) > max_chars:
            parts.append("\n".join(current))
            current = list(header)
        current.append(row)
    parts.append("\n".join(current))
    return parts


def _split_long_text(block: str, max_chars: int) -> list[str]:
    sentences = re.split(r"(?<=[.;:])\s+|\n", block)
    parts, current = [], ""
    for s in sentences:
        if current and len(current) + len(s) + 1 > max_chars:
            parts.append(current)
            current = ""
        current = f"{current} {s}".strip() if current else s
    if current:
        parts.append(current)
    return parts


def chunk_document(doc: Document, max_chars: int = 3000, overlap_chars: int = 400) -> list[Chunk]:
    title = doc.metadata.get("title", doc.path)
    chunks: list[Chunk] = []

    for section, body in _sections(doc.text):
        pieces: list[str] = []
        for block in _blocks(body):
            if len(block) <= max_chars:
                pieces.append(block)
            elif block.lstrip().startswith("|"):
                pieces.extend(_split_table(block, max_chars))
            else:
                pieces.extend(_split_long_text(block, max_chars))

        current: list[str] = []
        for piece in pieces:
            if current and len("\n\n".join(current + [piece])) > max_chars:
                _emit(chunks, doc, title, section, current)
                # Overlap: carry the last piece if it is short and not a table.
                last = current[-1]
                keep = len(last) <= overlap_chars and not last.lstrip().startswith("|")
                current = [last] if keep else []
            current.append(piece)
        if current:
            _emit(chunks, doc, title, section, current)

    return chunks


def _emit(chunks: list[Chunk], doc: Document, title: str, section: str, pieces: list[str]):
    header = f"Document: {title}\n" + (f"Section: {section}\n" if section else "")
    if applies := doc.metadata.get("applies_to"):
        header += f"Applies to: {applies}\n"
    idx = len(chunks)
    chunks.append(
        Chunk(
            id=f"{doc.path}#{idx}",
            text=f"{header}\n" + "\n\n".join(pieces),
            metadata={**doc.metadata, "section": section, "chunk_index": idx},
        )
    )
