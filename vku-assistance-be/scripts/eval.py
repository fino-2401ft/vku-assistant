"""Evaluate retrieval quality (hit rate@k) and latency on scripts/eval_questions.json.

SKELETON — implemented together with the retriever.
"""

import json
from pathlib import Path

QUESTIONS = Path(__file__).with_name("eval_questions.json")


def main():
    questions = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    print(f"{len(questions)} questions loaded")
    raise NotImplementedError("TODO(RAG): run retriever on each question and compute hit rate@k")


if __name__ == "__main__":
    main()
