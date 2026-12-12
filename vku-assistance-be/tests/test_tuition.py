import pytest

from app.rag import tuition
from app.rag.loader import load_local, make_document


@pytest.fixture(scope="module")
def records():
    return tuition.parse_records(load_local("data/normalized_en"))


def ask(records, question, previous=()):
    slots = tuition.resolve(question, list(previous))
    assert slots is not None, "not recognised as a tuition question"
    return tuition.answer(slots, records)


def test_file_content_wins_over_file_name():
    doc = make_document(
        "tuition-fees/tuition-fees-national-defense-education-2023-normalized.md",
        "- Academic year: `2022-2023`\n- Semester: `he`\n",
    )
    assert doc.metadata["academic_year"] == "2022-2023"
    assert doc.metadata["semester"] == "summer"


def test_duplicate_notices_are_merged(records):
    keys = [
        (r.academic_year, r.semester, r.program, r.group, r.system, r.cohort, r.amount)
        for r in records
    ]
    assert len(keys) == len(set(keys))


def test_exact_rate_and_source(records):
    text, sources = ask(
        records, "How much is tuition for IT engineer cohort 2023 in semester 1 of 2026-2027?"
    )
    assert "567,300 VND" in text
    assert [s["source"] for s in sources] == ["tuition-fees-semester-1-2026-2027-normalized.md"]


def test_total_is_computed(records):
    text, _ = ask(
        records, "Computing engineer cohort 2023, 18 credits, semester 1 2026-2027: how much?"
    )
    assert "10,211,400 VND" in text


def test_unknown_cohort_never_reuses_another_rate(records):
    text, _ = ask(records, "What is the tuition fee for cohort 2026?")
    assert "do not list a rate for cohort 2026" in text
    assert "VND" not in text


def test_missing_details_are_asked_for(records):
    text, _ = ask(records, "How much is my tuition this semester?")
    assert "semester 1 of 2026-2027" in text and "Tell me your cohort" in text


def test_follow_up_changes_only_the_semester(records):
    text, _ = ask(
        records,
        "What about semester 2?",
        ["How much is tuition for IT engineer cohort 2023 in semester 1 of 2025-2026?"],
    )
    assert "semester 2 of 2025-2026" in text and "495,400 VND" in text


@pytest.mark.parametrize(
    "question",
    [
        "What happens if I do not pay my tuition fees?",
        "What is the deadline to pay tuition this semester?",
        "How much does a dormitory room cost?",
        "How many credits can I register per semester?",
        "When is the final exam timetable announced?",
    ],
)
def test_other_questions_are_left_to_the_regulations(question):
    assert tuition.resolve(question, []) is None


@pytest.mark.parametrize(
    "question",
    [
        "what if i dont pay tuition",
        "I forgot to pay my fees, can I sit the exam?",
        "I haven't paid tuition yet, will I be banned from the exam",
        "What happens if I pay my tuition late?",
        "I cannot afford tuition this semester. Can I get more time to pay?",
        "Do international students pay higher tuition?",
        "Who do I contact about tuition problems?",
    ],
)
def test_tuition_question_that_is_not_about_the_rate(question):
    assert tuition.resolve(question, []) is None
