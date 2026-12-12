"""Evaluate retrieval and answers on scripts/eval_questions.json.

    python -m scripts.eval --retrieval     # hit rate only, fast
    python -m scripts.eval                 # full answers with the LLM
    python -m scripts.eval --out report.json

Automatic checks are strict string checks: read the report as well, they do not judge wording.
"""

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

from app.rag.pipeline import RagResult, answer_stream, lookup
from app.rag.prompt import NO_ANSWER
from app.rag.retriever import get_kb, retrieve

QUESTIONS = Path(__file__).with_name("eval_questions.json")


def _hit(sources: list[dict], q: dict) -> bool:
    section = q.get("expected_section", "").lower()
    return any(
        s["source"] in q["expected_sources"] and section in s["section"].lower() for s in sources
    )


def retrieved_sources(question: str) -> list[dict]:
    if found := lookup(question, [], get_kb()):
        return found[1]
    return [
        {"source": c.metadata["source"], "section": c.metadata["section"]}
        for c in retrieve(question)
    ]


async def run_answer(question: str) -> tuple[str, list[dict], float, float]:
    result, parts, started, first = RagResult(), [], time.monotonic(), 0.0
    async for token in answer_stream(question, [], result):
        first = first or time.monotonic() - started
        parts.append(token)
    return "".join(parts), result.sources, first, time.monotonic() - started


def check(q: dict, answer: str) -> bool:
    low = answer.lower()
    if q.get("behavior") == "refuse":
        return (
            NO_ANSWER[:40].lower() in low
            or "do not list a rate" in low
            or "i don't have the" in low
        )
    if NO_ANSWER[:40].lower() in low:
        return False
    if any(wrong.lower() in low for wrong in q.get("must_not_include", [])):
        return False
    return all(fact.lower() in low for fact in q["must_include"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--retrieval", action="store_true")
    p.add_argument("--out")
    p.add_argument("--only", help="comma-separated question ids")
    args = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    questions = json.loads(QUESTIONS.read_text(encoding="utf-8"))

    if args.only:
        questions = [q for q in questions if q["id"] in args.only.split(",")]

    with_source = [q for q in questions if q["expected_sources"]]
    misses = [q["id"] for q in with_source if not _hit(retrieved_sources(q["question"]), q)]
    hits = len(with_source) - len(misses)
    print(f"Retrieval hit rate: {hits}/{len(with_source)} | missed: {misses}")
    if args.retrieval:
        return

    report = []
    for q in questions:
        answer, sources, first, total = asyncio.run(run_answer(q["question"]))
        ok = check(q, answer)
        report.append(
            {
                **q,
                "answer": answer,
                "sources": sources,
                "ok": ok,
                "first_token_s": round(first, 2),
                "total_s": round(total, 2),
            }
        )
        print(f"\n[{'PASS' if ok else 'FAIL'}] {q['id']} ({total:.1f}s) {q['question']}\n{answer}")
        print("sources:", [f"{s['source']} | {s['section']}" for s in sources])

    passed = sum(r["ok"] for r in report)
    print(f"\nAnswers passed: {passed}/{len(report)}")
    print(f"Average time: {sum(r['total_s'] for r in report) / len(report):.1f}s")
    if args.out:
        Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), "utf-8")


if __name__ == "__main__":
    main()
