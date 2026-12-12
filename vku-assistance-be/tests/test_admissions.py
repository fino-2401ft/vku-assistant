import pytest

from app.rag import admissions
from app.rag.loader import load_local


@pytest.fixture(scope="module")
def programs():
    return admissions.parse_programs(load_local("data/normalized_en"))


def test_table_is_complete(programs):
    assert len(programs) == 22
    assert len({p.code for p in programs}) == 22


def test_both_degrees_are_listed(programs):
    text, _ = admissions.answer("What is the cut-off score for IT in 2026?", [], programs)
    assert "610.4" in text and "597.2" in text and text.count("\n- ") == 2


def test_longest_program_name_wins(programs):
    found = admissions.match_programs("cut-off for IT project management", programs)
    assert [p.code for p in found] == ["7340101IM"]


def test_pronoun_it_is_not_a_program(programs):
    assert admissions.match_programs("is it hard to get in", programs) == []


def test_other_years_are_not_answered_with_2026(programs):
    text, sources = admissions.answer("IT cut-off score in 2024?", [], programs)
    assert "don't have" in text and "610.4" not in text and sources == []


def test_follow_up(programs):
    text, _ = admissions.answer(
        "What about Marketing?", ["What is the cut-off score for IT?"], programs
    )
    assert "Marketing" in text and "626.0" in text


@pytest.mark.parametrize(
    "question",
    [
        "I scored 72 on the English placement test. Which English class will I be placed in?",
        "How can I register for admission to VKU? Can I do it online?",
        "What score do I need to pass a course?",
        "What TOEIC score do I need to graduate?",
        "How much is tuition for Marketing?",
    ],
)
def test_other_questions_are_ignored(programs, question):
    assert admissions.answer(question, [], programs) is None
