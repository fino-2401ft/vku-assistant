from app.rag.chunker import chunk_document
from app.rag.loader import Document, parse_metadata


def test_parse_metadata_tuition():
    m = parse_metadata("tuition-fees/tuition-fees-semester-1-2025-2026-masters-normalized.md")
    assert m["category"] == "tuition"
    assert m["academic_year"] == "2025-2026"
    assert m["start_year"] == 2025
    assert m["semester"] == "1"
    assert m["program"] == "masters"


def test_parse_metadata_summer_and_regulation():
    assert (
        parse_metadata("tuition-fees/tuition-fees-summer-semester-2023-2024-normalized.md")[
            "semester"
        ]
        == "summer"
    )
    reg = parse_metadata("regulations/undergraduate-academic-regulations.md")
    assert reg["category"] == "regulation" and reg["academic_year"] == ""


def test_chunker_keeps_heading_path_and_tables():
    table = "| Item | Fee |\n|---|---|\n" + "\n".join(f"| row{i} | {i} |" for i in range(200))
    text = f"# Title\n\nIntro text.\n\n## Fees\n\n{table}\n"
    doc = Document(
        "tuition-fees/x-2025-2026.md", text, parse_metadata("tuition-fees/x-2025-2026.md")
    )
    chunks = chunk_document(doc, max_chars=800, overlap_chars=100)

    assert len(chunks) > 2
    fee_chunks = [c for c in chunks if c.metadata["section"] == "Title > Fees"]
    assert fee_chunks
    for c in fee_chunks:
        assert "| Item | Fee |" in c.text  # header repeated in every table part
        assert c.text.startswith("Document:")
