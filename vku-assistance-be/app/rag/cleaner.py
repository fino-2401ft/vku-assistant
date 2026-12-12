"""Normalise regulation Markdown before chunking.

- Drop the promulgation preamble ("Pursuant to ..."): it repeats across files, and its own
  "Article 1-3" compete with the real articles.
- Keep what matters from it as metadata: document title, number, and the cohorts it applies to.
- Drop YAML copies of tables; turn tables, LaTeX and "15 (fifteen)" into plain text that a small
  LLM reads well.
"""

import re

_REGULATIONS = re.compile(r"^# REGULATIONS\s*$", re.M)
_DECISION = re.compile(r"^# DECISION\s*$", re.M)
_TITLE = re.compile(r"^#{1,3} Promulgating the (.+?)\s*$", re.M)
_NUMBER = re.compile(r"^\*\*(?:No\.|Document number):\s*\**\s*([^*\n]+)", re.M)
_APPLIES = re.compile(r"(cohorts?|admissions) from \**(\d{4}) onwards|(\d{4}) (cohort) onwards")
_UNIVERSITY = re.compile(
    r",? (?:of|at) (?:the )?Vietnam ?[-–] ?Korea University of Information and Communication "
    r"Technology.*$"
)

_NUMBER_WORDS = (
    "zero|one|two|three|four|five|fifth|six|seven|eight|nine|ten|fifteen|twenty|thirty|forty-five"
)


def _lower_first(text: str) -> str:
    return text[:1].lower() + text[1:]


def _cert_range(cell: str) -> str:
    """ "5.5 / 5.0" -> "5.0 to 5.5"; ">= 9.0" -> "at least 9.0"; "< 450" -> "below 450"."""
    parts = cell.replace(">=", "at least").replace("<", "below").split(" / ")
    return f"{parts[-1]} to {parts[0]}" if len(parts) > 1 else parts[0]


def _row_to_sentence(row: dict[str, str]) -> str | None:
    """Score tables as full sentences: a small model reads them better than "column: value"."""
    if grade := row.get("Letter grade"):
        verb = "FAIL" if grade == "F" else "PASS"
        return (
            f"You {verb} the course with grade {grade} if your score is "
            f"{_lower_first(row['10-point scale'])} out of 10 "
            f"({row['4-point scale']} on the 4-point scale)."
        )
    if rank := row.get("Academic classification"):
        gpa = _lower_first(row["Cumulative grade point average (4-point scale)"])
        return (
            f"Your academic classification is {rank} if your cumulative GPA is {gpa} "
            "on the 4-point scale."
        )
    if placed := row.get("Registration/Class placement"):
        score = row["Test result (100-point scale)"].replace(" - ", " to ")
        return (
            f"If you score {score} on the English placement test, you are placed in {placed} "
            f"({row['Number of credits']} credits). {row['Exemption rules & Course registration']}"
        )
    if "CEFR level" in row:
        tests = ("IELTS", "TOEIC", "TOEFL iBT", "TOEFL PBT", "TOEFL CBT")
        certs = [f"{t} {_cert_range(row[t])}" for t in tests if row[t] != "-"]
        if row["Cambridge"] != "-":
            certs.append(f"Cambridge {row['Cambridge']}")
        effect = row["Course exemptions at the University of Danang"]
        return f"If your certificate is {' or '.join(certs)} (level {row['CEFR level']}): {effect}"
    return None


def _table_to_lines(match: re.Match) -> str:
    """One line per row: a sentence for score tables, otherwise "- A: x; B: y"."""
    rows = [
        [c.strip().replace("**", "") for c in line.strip().strip("|").split("|")]
        for line in match.group("table").strip().splitlines()
    ]
    header, body = rows[0], rows[2:]
    # "* **Passing grades (...):**" above a table belongs on every row of it.
    caption = re.sub(r"\s*\(.*\)", "", (match.group("caption") or "").strip(" *:\n"))
    prefix = f"{caption} - " if caption else ""
    out = []
    for row in body:
        if sentence := _row_to_sentence(dict(zip(header, row, strict=False))):
            out.append(f"- {sentence}")
            continue
        pairs = [
            f"{h}: {v}"
            for h, v in zip(header, row, strict=False)
            if v and v != "-" and h.lower() != "no."
        ]
        if pairs:
            out.append("- " + prefix + "; ".join(pairs))
    return "\n".join(out) + "\n"


def _latex_to_text(match: re.Match) -> str:
    t = re.sub(r"\\frac\{(\w+)\}\{(\w+)\}", r"\1/\2", match.group(1))
    for tex, plain in {r"\ge": ">=", r"\le": "<=", r"\times": "x"}.items():
        t = t.replace(tex, plain)
    return match.group(0) if "\\" in t else t


def _plain(text: str) -> str:
    text = re.sub(r"\$([^$\n]+)\$", _latex_to_text, text)
    text = re.sub(
        r"(?:^\* \*\*(?P<caption>[^*\n]+)\*\*\s*\n)?"
        r"(?P<table>^\|.*\|[ \t]*\n\|[ :|-]+\|[ \t]*\n(?:\|.*\|[ \t]*(?:\n|\Z))+)",
        _table_to_lines,
        text,
        flags=re.M,
    )
    text = re.sub(rf"\b0?(\d+) \((?:{_NUMBER_WORDS})\)", r"\1", text)
    # Vietnamese office abbreviation used throughout the examination regulations.
    text = text.replace(" (abbreviated as KT&ĐBCLGD Office)", "")
    return text.replace("KT&ĐBCLGD Office", "Testing and Educational Quality Assurance Office")


def clean_regulation(text: str) -> tuple[str, dict]:
    """Return (text without boilerplate, extra metadata)."""
    meta: dict = {}
    if m := _TITLE.search(text):
        meta["title"] = _UNIVERSITY.sub("", m.group(1)).strip()
    if m := _NUMBER.search(text):
        meta["doc_number"] = m.group(1).strip()
    if m := _APPLIES.search(text):
        what = m.group(1) or m.group(4)
        year = m.group(2) or m.group(3)
        noun = "admissions" if what == "admissions" else "cohorts"
        meta["applies_to"] = f"{noun} from {year} onwards"

    body = _REGULATIONS.search(text)
    if body and _DECISION.search(text):
        text = text[body.end() :]
        # The first "### ..." only repeats the title; the content starts after it.
        text = re.sub(r"\A\s*### .+\n", "", text)
    elif text.lstrip().startswith("# "):
        text = re.sub(r"\A\s*# .+\n", "", text)

    # The YAML blocks repeat the tables above them.
    text = re.sub(r"```yaml\n.*?```", "", text, flags=re.S)
    text = re.sub(
        r"^(#{1,6}) \d+\. (?:Markdown Table|Key-Value Chunk) Format.*$", "", text, flags=re.M
    )
    text = re.sub(r"^\s*---\s*$", "", text, flags=re.M)
    return _plain(text).strip() + "\n", meta
