"""Tuition questions: exact table lookup instead of vector search.

The 28 tuition files are nearly identical texts that differ only in year, semester, cohort and
amount, which embeddings cannot tell apart. So the tables are parsed into records, the question is
parsed into slots, and the answer (including totals) is written by code, never by the LLM.
"""

import re
from dataclasses import asdict, dataclass, field, fields

from app.rag.loader import Document

SEMESTER_ORDER = {"1": 1, "2": 2, "summer": 3}
DISCIPLINE_LABEL = {
    "business": "Business and Management",
    "computing": "Computing and Information Technology",
    "information": "Journalism and Information",
}


@dataclass
class TuitionRecord:
    academic_year: str
    start_year: int
    semester: str
    program: str  # undergraduate | masters | national-defense | vocational-college
    discipline: str  # business | computing | information | ""
    degree: str  # bachelor | engineer | ""
    group: str
    system: str
    cohort: int
    amount: int | None  # VND; None = the notice has no rate for this combination
    unit: str  # credit | course
    sources: list[str] = field(default_factory=list)

    @property
    def period(self) -> tuple[int, int]:
        return self.start_year, SEMESTER_ORDER[self.semester]


# --- Parsing the tables -------------------------------------------------------------------------


def _discipline(group: str) -> str:
    g = group.lower()
    if "business" in g or "economics" in g:
        return "business"
    if "computing" in g or "engineering" in g:
        return "computing"
    return "information" if "information" in g else ""


def parse_records(docs: list[Document]) -> list[TuitionRecord]:
    merged: dict[tuple, TuitionRecord] = {}
    for doc in docs:
        m = doc.metadata
        if m["category"] != "tuition":
            continue
        unit = "credit" if re.search(r"^- Unit: `[^`]*credit`", doc.text, re.M) else "course"
        for line in doc.text.splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not line.startswith("|") or len(cells) != 6 or not cells[2].isdigit():
                continue
            group, system, cohort, amount, status, _ = cells
            group = re.sub(r"\s*\(Rounds? [\d, ]+\)", "", group).replace(" )", ")")
            sys_low = system.lower()
            degree = next((d for d in ("bachelor", "engineer") if d in sys_low), "")
            rec = TuitionRecord(
                academic_year=m["academic_year"],
                start_year=m["start_year"],
                semester=m["semester"],
                program=m["program"],
                discipline=_discipline(group) if m["program"] != "national-defense" else "",
                degree=degree,
                group=group,
                system=system,
                cohort=int(cohort),
                amount=int(re.sub(r"\D", "", amount)) if status == "available" else None,
                unit=unit,
            )
            key = tuple(v for k, v in asdict(rec).items() if k != "sources")
            kept = merged.setdefault(key, rec)
            if m["source"] not in kept.sources:
                kept.sources.append(m["source"])
    return list(merged.values())


def records_from_json(rows: list[dict]) -> list[TuitionRecord]:
    return [TuitionRecord(**r) for r in rows]


# --- Understanding the question -----------------------------------------------------------------


@dataclass
class Slots:
    start_year: int | None = None
    semester: str | None = None
    cohort: int | None = None
    degree: str | None = None
    discipline: str | None = None
    program: str | None = None
    fintech: bool | None = None
    credits: int | None = None

    def merged_over(self, older: "Slots") -> "Slots":
        values = {}
        for f in fields(self):
            new = getattr(self, f.name)
            values[f.name] = new if new is not None else getattr(older, f.name)
        if self.discipline and self.fintech is None:
            values["fintech"] = None
        return Slots(**values)

    def any(self) -> bool:
        return any(getattr(self, f.name) is not None for f in fields(self))


_YEAR_RANGE = re.compile(r"\b(20\d{2})\s*[-–/]\s*(20\d{2}|\d{2})\b")
_COHORT = re.compile(
    r"\b(?:cohorts?|class of|intake(?: of)?|enrolled in|admitted in|entered in|started in|k)\s*"
    r"(20\d{2}|\d{2})\b|\b(20\d{2})\s+(?:cohort|intake|student)",
    re.I,
)
_AMOUNT_WORDS = re.compile(
    r"\bhow much\b|\bcosts?\b|\brates?\b|\bprices?\b|\bamount\b|\btotal\b|\bper credit\b"
    r"|\bexpensive\b"
    r"|\bwhat(?:['’]?s| is| are| was| were)\b.*\b(?:tuition|fees?)\b",
    re.I,
)
_FEE_TOPIC = re.compile(
    r"\btuition\b|\bfees?\b|\bper credit\b|\b\d+ credits?\b|\bnational defen[cs]e\b|\bsemester\b",
    re.I,
)
# Fee-related questions that the rate tables cannot answer: leave them to the regulations.
# "I haven't paid", "what if I pay late": about consequences, not about the rate.
_UNPAID = re.compile(
    r"\b(?:not|never|without|forg[eo]t|(?:do|did|have|has|can|could)n['’]?t)\W+(?:\w+\W+){0,3}pa(?:y|id)"
    r"|\bunpaid\b|\boverdue\b|\bpa(?:y|id|ying)\b.*\blate\b|\blate\b.*\bpay",
    re.I,
)
_NOT_RATE = re.compile(
    r"\bwhat happens\b|\bconsequence|\b(?:not|n't|fail(?:ed|ing)? to|without|unable to) pay"
    r"|\blate\b|\bdeadline|\bdue\b|\bwhen\b|\bwhere\b|\bhow (?:can|do|should) i pay\b|\bbank\b"
    r"|\baccount\b|\brefund|\bexten(?:d|sion)|\barrears|\boverdue|\bbarred\b|\bexempt|\bdorm|\bhostel"
    r"|\bapplication fee|\badmissions? fee|\bre-?mark|\binsurance|\bscholarship|\bloan|\bunpaid"
    r"|\binstal|\bcontact\b|\binternational\b|\bforeign\b|\bafford|\bmore time\b"
    r"|\binvoice|\breceipt|\bdiscount|\breduc(?:e|tion)|\bregistration fee",
    re.I,
)
_FOLLOW_UP = re.compile(r"^\s*(?:and\b|what about|how about|ok\b|then\b|so\b)", re.I)


def parse_slots(question: str) -> Slots:
    q = re.sub(r"information and communications? technology", " ", question, flags=re.I)
    low = q.lower()
    s = Slots()

    if m := _YEAR_RANGE.search(q):
        s.start_year = int(m.group(1))
    if m := _COHORT.search(_YEAR_RANGE.sub(" ", q)):
        value = int(m.group(1) or m.group(2))
        s.cohort = value if value > 100 else 2000 + value
    if s.start_year is None:
        rest = _COHORT.sub(" ", _YEAR_RANGE.sub(" ", q))
        if m := re.search(r"\b(20\d{2})\b", rest):
            s.start_year = int(m.group(1))

    if "summer" in low:
        s.semester = "summer"
    elif m := re.search(
        r"\b(?:semester|term)\s*(1|2|i{1,2}|one|two)\b|\b(first|second|1st|2nd)\s+(?:semester|term)",
        low,
    ):
        s.semester = (
            "2" if (m.group(1) or m.group(2)) in {"2", "ii", "two", "second", "2nd"} else "1"
        )

    if re.search(r"\bengineer(?:'s|’s|s)?\b|\bengineering (?:student|program|degree|major)", low):
        s.degree = "engineer"
    elif "bachelor" in low:
        s.degree = "bachelor"

    if re.search(r"\bmaster|\bgraduate student|\bpostgraduate", low):
        s.program = "masters"
    elif re.search(r"national defen[cs]e|defen[cs]e (?:and|-|–) security|\bnde\b|\bgdqp", low):
        s.program = "national-defense"
    elif re.search(r"vocational", low):
        s.program = "vocational-college"

    if re.search(r"fin(?:ancial )?-?tech", low):
        s.discipline, s.fintech = "business", True
    elif re.search(
        r"business|management|marketing|economics|logistics|supply chain|touris|travel"
        r"|entertainment",
        low,
    ):
        s.discipline = "business"
    elif re.search(
        r"journalism|\bmedia\b|multimedia|communications? technology|digital arts?\b", low
    ):
        s.discipline = "information"
    elif re.search(
        r"comput|information technology|software|artificial intelligence|cyber ?security"
        r"|data scien|data analy|engineering technology|semiconductor|\bchip|robot|\bgames?\b|\buav"
        r"|\bdrones?\b|information security|automotive",
        low,
    ) or re.search(r"\b(?:IT|AI|ICT)\b", q):
        s.discipline = "computing"

    if m := re.search(r"\b(\d{1,3})\s*credits?\b", low):
        s.credits = int(m.group(1))
    return s


def is_rate_question(question: str) -> bool:
    return bool(
        # "tuition cohort 2023" also asks for the rate; "who do I contact about tuition" does not.
        (_AMOUNT_WORDS.search(question) or parse_slots(question).any())
        and _FEE_TOPIC.search(question)
        and not _NOT_RATE.search(question)
        and not _UNPAID.search(question)
        and (
            re.search(r"tuition|\bfees?\b|national defen|per credit", question, re.I)
            or re.search(r"how much|\bcost|\bpay\b", question, re.I)
        )
    )


def resolve(question: str, previous: list[str]) -> Slots | None:
    """Slots for a tuition-rate question, or None when the question is about something else.

    `previous` holds the user's earlier questions, oldest first, so that short follow-ups such as
    "What about semester 2?" or "cohort 2023, engineer" complete the question before them.
    """
    context: Slots | None = None
    for i, q in enumerate([*previous, question]):
        slots = parse_slots(q)
        short = len(q.split()) <= 12 and not (_NOT_RATE.search(q) or _UNPAID.search(q))
        follow_up = short and slots.any() and (_FOLLOW_UP.search(q) or not q.strip().endswith("?"))
        if context and (follow_up or (short and is_rate_question(q) and not _is_complete(slots))):
            context = slots.merged_over(context)
        elif is_rate_question(q):
            context = slots
        elif i < len(previous) or not follow_up:
            context = None
    return context


def _is_complete(s: Slots) -> bool:
    return bool(s.cohort and (s.degree or s.program or s.fintech))


# --- Writing the answer -------------------------------------------------------------------------


def _vnd(n: int) -> str:
    return f"{n:,} VND"


def _period_name(year: str, semester: str) -> str:
    return (
        f"the summer semester of {year}"
        if semester == "summer"
        else f"semester {semester} of {year}"
    )


def _name(r: TuitionRecord) -> str:
    if r.program == "national-defense":
        return "National Defense and Security Education"
    if r.program == "masters":
        return "Master’s program"
    if r.program == "vocational-college":
        return "Vocational college program"
    name = DISCIPLINE_LABEL.get(r.discipline, r.group)
    if "Financial Technology" in r.system:
        return "Financial Technology, bachelor’s program"
    if "all other" in r.system:
        return f"{name} (other than Financial Technology), bachelor’s program"
    return f"{name}, {r.degree}’s program" if r.degree else f"{name}, full-time undergraduate"


def _cohorts(records: list[TuitionRecord]) -> str:
    return ", ".join(str(c) for c in sorted({r.cohort for r in records if r.amount}))


def answer(slots: Slots, records: list[TuitionRecord]) -> tuple[str, list[dict]]:
    """Return (plain-text answer, sources)."""
    program = slots.program or "undergraduate"
    pool = [r for r in records if r.program == program]
    notes: list[str] = []

    # 1. Period
    wanted = [
        r
        for r in pool
        if (slots.start_year is None or r.start_year == slots.start_year)
        and (slots.semester is None or r.semester == slots.semester)
    ]
    if not wanted:
        periods = sorted({r.period + (r.academic_year, r.semester) for r in pool})
        latest = periods[-1]
        asked = " ".join(
            x
            for x in (
                "the summer semester"
                if slots.semester == "summer"
                else f"semester {slots.semester}"
                if slots.semester
                else "",
                f"{slots.start_year}-{slots.start_year + 1}" if slots.start_year else "",
            )
            if x
        )
        return (
            f"I don't have tuition rates for {asked} in the official notices. The latest rates "
            f"I have are for {_period_name(latest[2], latest[3])}. For other periods, please "
            "contact the Planning and Finance Office.",
            [],
        )

    # 2. Cohort
    if slots.cohort and not any(r.cohort == slots.cohort and r.amount for r in wanted):
        where = ""
        if slots.start_year or slots.semester:
            latest = max(r.period for r in wanted)
            scope = [r for r in wanted if r.period == latest]
            where = f" for {_period_name(scope[0].academic_year, scope[0].semester)}"
        else:
            scope = wanted
        return (
            f"The official tuition notices I have do not list a rate for cohort {slots.cohort}"
            f"{where}. They list cohorts {_cohorts(scope)}. Please contact the Planning and "
            "Finance Office for the correct rate.",
            _sources(scope) if where else [],
        )
    if slots.cohort:
        wanted = [r for r in wanted if r.cohort == slots.cohort and r.amount]

    # 3. Without an explicit year and semester, use the latest matching period
    if slots.start_year is None:
        latest = max(r.period for r in wanted)
        wanted = [r for r in wanted if r.period == latest]
        if program == "undergraduate" or slots.semester is None:
            notes.append("This is the most recent notice I have that matches your question.")

    # 4. Discipline and degree
    before = wanted
    if slots.discipline:
        wanted = [r for r in wanted if r.discipline == slots.discipline]
    if slots.degree and any(r.degree for r in wanted):
        wanted = [r for r in wanted if r.degree == slots.degree]
    if slots.fintech:
        wanted = [r for r in wanted if "Financial Technology" in r.system] or wanted
    wanted_available = [r for r in wanted if r.amount]
    if not wanted_available:
        r0 = before[0]
        available = sorted({_name(r) for r in before if r.amount})
        return (
            f"The notice for {_period_name(r0.academic_year, r0.semester)} does not list a rate "
            "for that combination"
            + (f" for cohort {slots.cohort}" if slots.cohort else "")
            + ". It lists:\n"
            + "\n".join(f"- {a}" for a in available),
            _sources(before),
        )
    wanted = sorted(wanted_available, key=lambda r: (r.period, _name(r), r.cohort))

    return _render(slots, program, wanted, notes), _sources(wanted)


def _render(slots: Slots, program: str, rows: list[TuitionRecord], notes: list[str]) -> str:
    lines: list[str] = []
    periods = list(dict.fromkeys((r.academic_year, r.semester) for r in rows))
    for year, semester in periods:
        in_period = [r for r in rows if (r.academic_year, r.semester) == (year, semester)]
        unit = in_period[0].unit
        lines.append(f"Tuition for {_period_name(year, semester)}, per {unit}:")
        for name in dict.fromkeys(_name(r) for r in in_period):
            same = [r for r in in_period if _name(r) == name]
            if len(same) == 1 or slots.cohort:
                for r in same:
                    text = f"- {name}, cohort {r.cohort}: {_vnd(r.amount)}"
                    if slots.credits and unit == "credit":
                        text += f" x {slots.credits} credits = {_vnd(r.amount * slots.credits)}"
                    lines.append(text)
            else:
                rates = "; ".join(f"{r.cohort}: {_vnd(r.amount)}" for r in same)
                lines.append(f"- {name}. By cohort: {rates}")
        lines.append("")

    missing = []
    if program == "undergraduate":
        if not slots.cohort:
            missing.append("cohort (admission year)")
        if not slots.discipline and len({r.discipline for r in rows}) > 1:
            missing.append("discipline")
        if not slots.degree and len({r.degree for r in rows}) > 1:
            missing.append("degree program (bachelor’s or engineer’s)")
    if missing:
        *head, last = missing
        listing = f"{', '.join(head)} and {last}" if head else last
        goal = "total" if slots.credits else "exact rate"
        notes.append(f"Tell me your {listing} and I can give you the {goal}.")
    return "\n".join(lines).strip() + ("\n\n" + " ".join(notes) if notes else "")


def _sources(rows: list[TuitionRecord]) -> list[dict]:
    seen: dict[str, dict] = {}
    for r in rows:
        for s in r.sources[:1]:
            period = _period_name(r.academic_year, r.semester)
            seen.setdefault(s, {"source": s, "section": f"Tuition rates, {period}"})
    return list(seen.values())
