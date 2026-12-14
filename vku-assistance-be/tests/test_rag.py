import pytest

from app.config import get_settings
from app.rag import faq, indexer, ollama_client, retriever
from app.rag.chunker import chunk_document
from app.rag.loader import load_local
from app.rag.pipeline import PlainTextFilter, RagResult, answer_stream, retrieval_query
from app.rag.prompt import NO_ANSWER


def _fake_embed(texts):
    """Deterministic vectors; ranking quality then comes from BM25."""
    return [[float(len(t) % 7 + 1), float(len(t) % 11 + 1), 1.0] for t in texts]


@pytest.fixture
def index(tmp_path, monkeypatch):
    monkeypatch.setattr(get_settings(), "chroma_dir", str(tmp_path))
    monkeypatch.setattr(ollama_client, "embed_documents", _fake_embed)
    monkeypatch.setattr(ollama_client, "embed_query", lambda t: _fake_embed([t])[0])
    monkeypatch.setattr(ollama_client, "embed_queries", _fake_embed)
    monkeypatch.setattr(retriever, "_kb", None)
    docs = load_local("data/normalized_en")
    assert indexer.build_index(docs) > 100
    return docs


def _llm(*tokens):
    async def stream(messages, stats=None):
        for t in tokens:
            yield t

    return stream


async def _answer(question, history=()):
    result = RagResult()
    text = "".join([t async for t in answer_stream(question, list(history), result)])
    return text, result.sources


def test_preamble_is_removed_and_applicability_kept():
    doc = next(d for d in load_local("data/normalized_en") if "academic-regulations" in d.path)
    chunks = chunk_document(doc, 1500, 200)
    assert not any("Pursuant to the Law" in c.text for c in chunks)
    assert all("Applies to: cohorts from 2021 onwards" in c.text for c in chunks)


def test_sources_are_the_chunks_behind_the_answer(index):
    # BM25 candidates only: the fake vectors used in tests carry no meaning.
    kb = retriever.get_kb()
    ids = kb.bm25.top("When can I withdraw from registered courses?", 8)
    chunks = [retriever.RetrievedChunk(kb.texts[i], kb.metas[i], 0) for i in ids]
    used = kb.supporting("You may withdraw during the first 2 weeks of a main semester.", chunks)
    assert "Article 8. Withdrawal from registered courses" in used[0].metadata["section"]


async def test_stray_citation_marks_are_removed(index, monkeypatch):
    monkeypatch.setattr(
        ollama_client, "stream_chat", _llm("The **first 2", "** weeks of a semester [", "2", "].")
    )
    text, sources = await _answer("When can I withdraw from registered courses?")
    assert text == "The first 2 weeks of a semester." and sources


async def test_no_answer_has_no_sources(index, monkeypatch):
    monkeypatch.setattr(ollama_client, "stream_chat", _llm(NO_ANSWER))
    _, sources = await _answer("How much does a dormitory room cost?")
    assert sources == []


async def test_tuition_does_not_call_the_llm(index, monkeypatch):
    def fail(messages, stats=None):
        raise AssertionError("LLM must not be called")

    monkeypatch.setattr(ollama_client, "stream_chat", fail)
    text, _ = await _answer("How much is tuition for IT engineer cohort 2023?")
    assert "VND" in text


async def test_missing_index_gives_a_message(tmp_path, monkeypatch):
    monkeypatch.setattr(get_settings(), "chroma_dir", str(tmp_path))
    text, sources = await _answer("Hello?")
    assert "still being prepared" in text and sources == []


def test_new_build_is_picked_up_without_restart(index, monkeypatch):
    first = retriever.get_kb()
    monkeypatch.setattr(indexer.time, "strftime", lambda fmt: "99999999-000000")
    indexer.build_index(index)
    assert retriever.get_kb().build != first.build


def test_empty_corpus_is_not_published(index):
    before = indexer.current_build()
    with pytest.raises(ValueError):
        indexer.build_index([])
    assert indexer.current_build() == before


def test_plain_text_filter_keeps_other_brackets():
    f = PlainTextFilter()
    assert f.feed("A [4]. B [2, 4]. C [see") + f.feed(" note].") + f.flush() == (
        "A. B. C [see note]."
    )


def test_tables_numbers_and_abbreviations_become_plain_text():
    texts = {d.metadata["source"]: d.text for d in load_local("data/normalized_en")}
    academic = texts["undergraduate-academic-regulations.md"]
    assert "PASS the course with grade D if your score is from 4.0 to below 5.5" in academic
    assert "Outstanding if your cumulative GPA is from 3.60 to 4.00" in academic
    english = texts["english-entry-placement-and-exemption-requirements.md"]
    assert "IELTS at least 9.0" in english and "IELTS 5.0 to 5.5" in english
    assert "```" not in english
    exams = texts["end-of-course-examination-regulations.md"]
    assert "Arrival more than 15 minutes late" in exams and "KT&ĐBCLGD" not in exams


def test_follow_up_query_includes_previous_question():
    prev = ["What is the penalty for cheating?"]
    assert retrieval_query("What about the second time?", prev).startswith(prev[0])
    assert retrieval_query("How do I register for courses?", prev) == (
        "How do I register for courses?"
    )


def test_every_verified_answer_is_well_formed():
    docs = load_local("data/normalized_en")
    files = {d.metadata["source"]: d.text for d in docs}
    entries = faq.parse_faq(docs)
    assert len(entries) >= 14
    for e in entries:
        assert e.answer and e.must and e.section, e.questions[0]
        assert e.section.replace("'", "’") in files[e.source], e.section
        for q in e.questions:
            assert e in faq.candidates(q, entries), q


@pytest.mark.parametrize(
    ("question", "start"),
    [
        ("I got 3.9 in maths. Did I fail?", "With 3.9 out of 10, you fail"),
        (
            "What letter grade is a score of 8.4?",
            "With 8.4 out of 10, you pass the course with grade B",
        ),
        ("I got 4/10, did I pass?", "With 4 out of 10, you pass the course with grade D"),
        ("Did I pass with 8.4 out of 10?", "With 8.4 out of 10, you pass the course with grade B"),
        ("What score do I need to pass a course?", "You pass a course"),
        (
            "I scored 72 on the English placement test. Which class?",
            "With 72 points, you are placed in AV A2.2",
        ),
        (
            "I have TOEIC 380. Am I exempt from English courses?",
            "With TOEIC 380, you are not exempt",
        ),
        (
            "I have IELTS 5.5, am I exempt from English class?",
            "With IELTS 5.5, you are exempt from all",
        ),
        ("I have TOEFL 60, am I exempt from English class?", "It depends on your certificate"),
        (
            "My CPA is 2.4, what is my classification?",
            "A cumulative average of 2.4 is classified as Average",
        ),
    ],
)
def test_score_in_the_question_gets_a_conclusion(question, start):
    entries = faq.candidates(question, faq.parse_faq(load_local("data/normalized_en")))
    assert len(entries) == 1
    assert entries[0].answer_for(question).startswith(start)


def test_models_are_warmed_up_with_retries(monkeypatch):
    from app import main

    calls = []

    def warm_up():
        calls.append(1)
        if len(calls) < 3:
            raise ConnectionError("ollama is starting")

    monkeypatch.setattr(ollama_client, "warm_up", warm_up)
    main._warm_up_models(attempts=5, wait_s=0)
    assert len(calls) == 3
