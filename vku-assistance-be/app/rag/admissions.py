"""Admission cut-off scores and program list: exact table lookup, like tuition rates."""

import re
from dataclasses import dataclass
from datetime import date

from app.rag.loader import Document


@dataclass
class Program:
    year: int
    code: str
    name: str
    degree: str
    combined: str  # method 407
    competency: str  # method 402
    keywords: list[str]
    source: str


def parse_programs(docs: list[Document]) -> list[Program]:
    out = []
    for doc in docs:
        if doc.metadata["category"] != "admission-scores":
            continue
        year = int(re.search(r"^- Admission year: `(\d{4})`", doc.text, re.M).group(1))
        for line in doc.text.splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) == 6 and re.match(r"\d{7}", cells[0]):
                code, name, degree, combined, competency, keywords = cells
                words = [k.strip() for k in keywords.split(",")]
                out.append(
                    Program(
                        year,
                        code,
                        name,
                        degree,
                        combined,
                        competency,
                        words,
                        doc.metadata["source"],
                    )
                )
    return out


_CUTOFF = re.compile(
    r"\bcut-?\s?offs?\b|\bbenchmark scores?\b|\badmission scores? (?:for|of|to|in)\b"
    r"|\b(?:what|which|how (?:many|high)|minimum|required)\b.*\b(?:scores?|points?)\b.*"
    r"\b(?:admission|admitted|get in(?:to)?|enter|enrol\w*|accepted|apply)\b",
    re.I,
)
_NOT_CUTOFF = re.compile(
    r"\bplacement\b|\benglish\b|\btransfer|\bconver[ts]|\bpriorit|\bpreference|\bsame score\b"
    r"|\bpart-?time\b|\bannounce|\bwho\b|\bthesis\b|\bexams?\b|\bchang(?:e|ing)\b",
    re.I,
)
_PROGRAM_LIST = re.compile(
    r"\b(?:what|which|list)\b.*\b(?:majors|programs|programmes|disciplines)\b.*"
    r"\b(?:offer|have|available|teach|there|vku|choose)\b",
    re.I,
)
_FOLLOW_UP = re.compile(r"^\s*(?:and\b|what about|how about|ok\b|then\b|so\b)", re.I)


def match_programs(question: str, programs: list[Program]) -> list[Program]:
    """Programs named in the question; longer names win ("IT project management" over "IT")."""
    text = re.sub(r"information and communications? technology", " ", question, flags=re.I)
    by_word: dict[str, list[Program]] = {}
    for p in programs:
        for word in {p.name.lower(), *p.keywords}:
            by_word.setdefault(word, []).append(p)
    found: list[Program] = []
    for word in sorted(by_word, key=len, reverse=True):
        # "it" and "ai" are only programs when written in capitals.
        pattern = rf"\b{word.upper()}\b" if len(word) == 2 else rf"(?i)\b{re.escape(word)}\b"
        if re.search(pattern, text):
            text = re.sub(pattern, " ", text)
            found += [p for p in by_word[word] if p not in found]
        # A full program name settles the question; "semiconductor" left over from
        # "Semiconductor IC Design" must not add its sibling program.
        if any(p.name.lower() == word for p in found):
            break
    low = question.lower()
    for degree in ("engineer", "bachelor"):
        if re.search(rf"\b{degree}(?:'s|’s|s)?\b", low):
            found = [p for p in found if p.degree == degree] or found
    return found


def _year(question: str) -> int | None:
    if m := re.search(r"\b(20\d{2})\b", question):
        return int(m.group(1))
    if re.search(r"\blast year\b", question, re.I):
        return date.today().year - 1
    if re.search(r"\bthis year\b", question, re.I):
        return date.today().year
    return None


def _is_cutoff(question: str) -> bool:
    return bool(_CUTOFF.search(question) and not _NOT_CUTOFF.search(question))


def answer(
    question: str, previous: list[str], programs: list[Program]
) -> tuple[str, list[dict]] | None:
    """(plain-text answer, sources), or None when the question is about something else."""
    if not programs:
        return None
    latest = max(p.year for p in programs)
    current = [p for p in programs if p.year == latest]

    if _PROGRAM_LIST.search(question) and not _is_cutoff(question):
        if not re.search(r"\btuition|\bfee|\bsecond\b|\bdual\b|\btwo\b", question, re.I):
            return _list_programs(current), _sources(current)
        return None

    named = match_programs(question, programs)
    follow_up = previous and _is_cutoff(previous[-1]) and len(question.split()) <= 12
    if not _is_cutoff(question) and not (follow_up and named and _FOLLOW_UP.search(question)):
        return None

    year = _year(question) or latest
    scope = [p for p in programs if p.year == year]
    if not scope:
        return (
            f"I don't have the admission cut-off scores for {year}. The scores I have are for "
            f"{latest}. Please check the University's admission website for other years.",
            [],
        )
    rows = [p for p in named if p.year == year] or scope
    lines = [f"VKU admission cut-off scores in {year}:"]
    lines += [
        f"- {p.name} ({p.degree}’s, {p.code}): {p.combined} by the combined method (407), "
        f"{p.competency} by the competency assessment test (402)"
        for p in rows
    ]
    lines.append("\nI only have the scores for these two admission methods.")
    return "\n".join(lines), _sources(rows)


def _list_programs(programs: list[Program]) -> str:
    lines = [f"Full-time undergraduate programs in VKU's {programs[0].year} admission list:"]
    for degree in ("engineer", "bachelor"):
        names = [p.name for p in programs if p.degree == degree]
        lines.append(f"\n{degree.capitalize()}’s programs:")
        lines += [f"- {n}" for n in names]
    return "\n".join(lines)


def _sources(rows: list[Program]) -> list[dict]:
    files = dict.fromkeys((p.source, p.year) for p in rows)
    return [{"source": s, "section": f"Admission cut-off scores {y}"} for s, y in files]
