"""Verified answers for common questions, read from data/.../faq/*.md.

A 3B model misreads score ranges and drops conditions, so frequent questions get a checked answer.
An entry is used only when the question is close in meaning AND passes the entry's word rules;
everything else goes through normal retrieval.
"""

import math
import re
from dataclasses import dataclass, field

from app.rag.loader import Document

THRESHOLD = 0.70


_SCALE = re.compile(r"(?:\bout of |/ ?)(?:100|10|4)(?:\.0)?\b|\b\d+-?\s?point scale", re.I)
_SCORE = re.compile(r"(?<![\w.,-])\d+(?:[.,]\d+)?(?![\w%]|[.,]\d)")


@dataclass
class FaqEntry:
    questions: list[str]
    must: list[str]  # regexes, all required
    exclude: str  # regex, "" = none
    source: str
    section: str
    answer: str
    # [keyword or "", highest score, [[from score, sentence], ...]]
    verdicts: list = field(default_factory=list)
    vectors: list[list[float]] = field(default_factory=list)

    def answer_for(self, question: str) -> str:
        """The answer, led by the conclusion for the score in the question when there is one.

        The comparison is done here because the LLM often gets "is 3.9 below 4.0?" wrong.
        """
        text = _SCALE.sub(" ", question)
        numbers = _SCORE.findall(text)
        if len(numbers) != 1:
            return self.answer
        score = float(numbers[0].replace(",", "."))
        for keyword, highest, steps in self.verdicts:
            if score <= highest and re.search(keyword, question, re.I):
                sentence = [s for start, s in steps if score >= start][-1]
                return f"{sentence.format(x=numbers[0].replace(',', '.'))}\n\n{self.answer}"
        return self.answer


def _field(block: str, name: str) -> str:
    m = re.search(rf"^{name}: (.+)$", block, re.M)
    return m.group(1).strip() if m else ""


def _verdicts(block: str) -> list:
    out = []
    for m in re.finditer(r"^Verdicts ?(\w*): (.+)$", block, re.M):
        highest, *steps = m.group(2).split(" | ")
        pairs = [step.split(": ", 1) for step in steps]
        out.append([m.group(1), float(highest), [[float(a), b] for a, b in pairs]])
    return out


def parse_faq(docs: list[Document]) -> list[FaqEntry]:
    entries = []
    for doc in docs:
        if doc.metadata["category"] != "faq":
            continue
        for block in re.split(r"^## ", doc.text, flags=re.M)[1:]:
            head, _, body = block.partition("\n\n")
            source, _, section = _field(head, "Source").partition(" | ")
            also = [q.strip() for q in _field(head, "Also").split(" | ") if q.strip()]
            entries.append(
                FaqEntry(
                    questions=[head.splitlines()[0].strip(), *also],
                    must=[g.strip() for g in _field(head, "Must mention").split(";") if g.strip()],
                    exclude=_field(head, "Not about"),
                    source=source,
                    section=section,
                    answer=body.strip(),
                    verdicts=_verdicts(head),
                )
            )
    return entries


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    return dot / (math.hypot(*a) * math.hypot(*b) or 1.0)


def candidates(question: str, entries: list[FaqEntry]) -> list[FaqEntry]:
    """Entries whose word rules accept the question."""
    return [
        e
        for e in entries
        if all(re.search(rf"\b(?:{g})", question, re.I) for g in e.must)
        and not (e.exclude and re.search(e.exclude, question, re.I))
    ]


def best(vector: list[float], entries: list[FaqEntry]) -> tuple[float, FaqEntry | None]:
    scored = [(max(_cosine(vector, v) for v in e.vectors), e) for e in entries]
    return max(scored, key=lambda x: x[0], default=(0.0, None))
