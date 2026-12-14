"""Measure answer speed on this machine, for the report.

Run on EC2 inside the API container (same CPU, models and index as production):

    docker exec vku-api python -m scripts.bench
    docker exec vku-api python -m scripts.bench --users 1,2,4 --out /tmp/bench.json

Measures, without the network or the website, using the questions of eval_questions.json:
1. Cold start: first answer after the models were unloaded (as after the instance starts).
2. Each answer path: time to first token and total time; for LLM answers, prompt and output
   tokens and Ollama's speed in tokens per second.
3. Several students asking at the same time.

Every LLM question is asked only once: Ollama reuses the work of an identical prompt, which
would make a repeated question look faster than a new one.
"""

import argparse
import asyncio
import json
import os
import platform
import statistics
import time
from pathlib import Path

import httpx

from app.config import get_settings
from app.rag.pipeline import RagResult, answer_stream, lookup
from app.rag.retriever import get_kb

QUESTIONS = Path(__file__).with_name("eval_questions.json")


def questions_by_path() -> dict[str, list[str]]:
    """Group the evaluation questions by the way they are answered."""
    kb = get_kb()
    paths: dict[str, list[str]] = {"table lookup": [], "verified answer": [], "retrieval + LLM": []}
    for q in json.loads(QUESTIONS.read_text(encoding="utf-8")):
        found = lookup(q["question"], [], kb)
        if found is None:
            paths["retrieval + LLM"].append(q["question"])
        elif any(
            s["source"].startswith("tuition-fees") or "cut-off" in s["source"] for s in found[1]
        ):
            paths["table lookup"].append(q["question"])
        else:
            paths["verified answer"].append(q["question"])
    return paths


async def ask(question: str) -> dict:
    result, parts, started, first = RagResult(), [], time.perf_counter(), None
    async for token in answer_stream(question, [], result):
        if first is None:
            first = time.perf_counter() - started
        parts.append(token)
    total = time.perf_counter() - started
    llm = result.llm
    row = {"question": question, "first_token_s": first or total, "total_s": total}
    if llm:
        ns = 1e9
        row.update(
            load_s=llm.get("load_duration", 0) / ns,
            prompt_tokens=llm.get("prompt_eval_count", 0),
            output_tokens=llm.get("eval_count", 0),
            prompt_tok_s=_rate(llm.get("prompt_eval_count"), llm.get("prompt_eval_duration")),
            output_tok_s=_rate(llm.get("eval_count"), llm.get("eval_duration")),
        )
    return row


def _rate(count, duration_ns):
    return count / (duration_ns / 1e9) if count and duration_ns else 0.0


def unload_models() -> None:
    """Free both models from memory so the next answer has to load them again."""
    s = get_settings()
    with httpx.Client(base_url=s.ollama_base_url, timeout=60) as client:
        client.post("/api/generate", json={"model": s.llm_model, "keep_alive": 0})
        client.post("/api/embed", json={"model": s.embed_model, "input": "x", "keep_alive": 0})
    time.sleep(2)


def _stats(values: list[float]) -> str:
    if not values:
        return "-"
    return f"{statistics.median(values):.2f} ({min(values):.2f}-{max(values):.2f})"


async def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--llm-questions", type=int, default=10, help="LLM questions, one student")
    p.add_argument("--users", default="1,2,4", help="simultaneous students to try")
    p.add_argument("--no-cold", action="store_true", help="skip the cold-start measurement")
    p.add_argument("--out", help="write all measurements to this JSON file")
    args = p.parse_args()
    s = get_settings()
    report: dict = {
        "machine": {
            "cpu_count": os.cpu_count(),
            "arch": platform.machine(),
            "llm": s.llm_model,
            "embed": s.embed_model,
            "top_k": s.top_k,
            "num_ctx": s.llm_num_ctx,
        }
    }
    print(f"Machine: {report['machine']}\n")

    paths = questions_by_path()
    users = [int(x) for x in args.users.split(",") if x.strip()]
    llm = paths["retrieval + LLM"]
    needed = 1 + args.llm_questions + sum(users)
    if len(llm) < needed:
        raise SystemExit(f"Need {needed} LLM questions, eval_questions.json has {len(llm)}")
    cold_q, llm = llm[0], llm[1:]
    single, together = llm[: args.llm_questions], llm[args.llm_questions :]
    print("Questions per path: " + ", ".join(f"{k} {len(v)}" for k, v in paths.items()) + "\n")

    if not args.no_cold:
        print("1. Cold start (models unloaded first)")
        unload_models()
        row = await ask(cold_q)
        report["cold_start"] = row
        print(
            f"   first token {row['first_token_s']:.1f} s, total {row['total_s']:.1f} s, "
            f"of which loading the LLM {row.get('load_s', 0):.1f} s\n"
        )
    else:
        await ask(cold_q)  # warm up

    print("2. One student at a time (median, min-max)")
    print("| Answer path | Questions | First token (s) | Total (s) |")
    print("|---|---|---|---|")
    report["paths"] = {}
    for name, questions in paths.items():
        questions = single if name == "retrieval + LLM" else questions
        rows = [await ask(q) for q in questions]
        report["paths"][name] = rows
        print(
            f"| {name} | {len(questions)} | {_stats([r['first_token_s'] for r in rows])} "
            f"| {_stats([r['total_s'] for r in rows])} |"
        )

    llm_rows = report["paths"]["retrieval + LLM"]
    print("\n   LLM details (median, min-max)")
    print("| Prompt tokens | Output tokens | Prompt speed (tok/s) | Output speed (tok/s) |")
    print("|---|---|---|---|")
    print(
        "| "
        + " | ".join(
            _stats([float(r[k]) for r in llm_rows])
            for k in ("prompt_tokens", "output_tokens", "prompt_tok_s", "output_tok_s")
        )
        + " |"
    )

    print("\n3. Several students at the same time (retrieval + LLM questions)")
    print("| Students | Wall time (s) | First token (s) | Total per answer (s) | Answers/min |")
    print("|---|---|---|---|---|")
    report["concurrency"] = {}
    for n in users:
        batch, together = together[:n], together[n:]
        started = time.perf_counter()
        rows = await asyncio.gather(*(ask(q) for q in batch))
        wall = time.perf_counter() - started
        report["concurrency"][n] = {"wall_s": wall, "answers": rows}
        print(
            f"| {n} | {wall:.1f} | {_stats([r['first_token_s'] for r in rows])} "
            f"| {_stats([r['total_s'] for r in rows])} | {60 * n / wall:.1f} |"
        )

    if args.out:
        Path(args.out).write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"\nSaved {args.out}")


if __name__ == "__main__":
    asyncio.run(main())
