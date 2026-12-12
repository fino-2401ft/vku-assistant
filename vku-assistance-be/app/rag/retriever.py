"""Hybrid retrieval over the regulations: vector search + BM25, merged by reciprocal rank."""

import json
import math
import re
import threading
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import chromadb

from app.config import get_settings
from app.rag import faq, indexer, ollama_client
from app.rag.admissions import Program
from app.rag.tuition import TuitionRecord, records_from_json

CANDIDATES = 20
RRF_K = 60
_STOP = set(
    "a an and are as at be been but by can could did do does for from had has have how i if in "
    "into is it its me my no not of on or our shall should so that the their them then there these "
    "they this to under was we were what when where which who will with would you your".split()
)


# Words students use -> words the regulations use.
_SYNONYMS = {
    r"\b(?:documents?|papers?|paperwork)\b": "application dossier",
    r"\bcheat": "examination violation disciplinary",
    r"\b(?:miss|missed|skip|skipped)\b": "absence",
    r"\bdrop(?:ping)?\b": "withdrawal",
    r"\bpostpone": "deferral",
    r"\b(?:expelled|kicked out)\b": "dismissal",
    r"\bfor me\b|\bfor (?:someone|my friend)\b": "for another person",
    r"\bpause\b|\bgap (?:year|semester)\b": "temporary leave",
    r"\bmajors?\b": "discipline",
    r"(?:\bnot|n['’]?t|\bwithout|\blate)\b.*\bpa(?:y|id|ying)\b|\bunpaid\b|\bowe\b": (
        "failing to pay tuition fees barred"
    ),
}


def expand(query: str) -> str:
    extra = [term for pattern, term in _SYNONYMS.items() if re.search(pattern, query, re.I)]
    return " ".join([query, *extra])


class IndexNotReady(RuntimeError):
    """The documents have not been ingested yet."""


@dataclass
class RetrievedChunk:
    text: str
    metadata: dict
    score: float


def tokenize(text: str) -> list[str]:
    """Lowercase words without stop words, with a light plural/-ed/-ing stemmer."""
    out = []
    for w in re.findall(r"[a-z0-9]+(?:\.[0-9]+)*", text.lower()):
        if w in _STOP:
            continue
        if len(w) > 4 and w.isalpha():
            w = re.sub(r"(?:ations?|ments?|ings?|ies|ied|ed|es|s|e|y)$", "", w)
        out.append(w)
    return out


def features(text: str) -> set[str]:
    """Words and word pairs: pairs tell apart passages that share common vocabulary."""
    words = tokenize(text)
    return {*words, *(f"{a} {b}" for a, b in zip(words, words[1:], strict=False))}


class BM25:
    def __init__(self, texts: list[str], k1: float = 1.4, b: float = 0.6):
        self.tf = [Counter(tokenize(t)) for t in texts]
        self.len = [sum(c.values()) for c in self.tf]
        self.avg = sum(self.len) / max(len(texts), 1)
        df = Counter(w for c in self.tf for w in c)
        self.idf = {w: math.log(1 + (len(texts) - n + 0.5) / (n + 0.5)) for w, n in df.items()}
        self.k1, self.b = k1, b

    def top(self, query: str, n: int) -> list[int]:
        words = set(tokenize(query))
        scores = []
        for i, tf in enumerate(self.tf):
            norm = self.k1 * (1 - self.b + self.b * self.len[i] / self.avg)
            s = sum(self.idf[w] * tf[w] * (self.k1 + 1) / (tf[w] + norm) for w in words if w in tf)
            if s > 0:
                scores.append((s, i))
        return [i for _, i in sorted(scores, key=lambda x: (-x[0], x[1]))[:n]]


class KnowledgeBase:
    """One published build, loaded in memory (a few hundred chunks)."""

    def __init__(self, build: Path):
        self.build = build
        client = chromadb.PersistentClient(path=str(build))
        self.collection = client.get_collection(get_settings().collection_name)
        data = self.collection.get(include=["documents", "metadatas"])
        self.ids: list[str] = data["ids"]
        self.texts: list[str] = data["documents"]
        self.metas: list[dict] = data["metadatas"]
        self.bm25 = BM25(self.texts)
        rows = json.loads((build / "tuition.json").read_text(encoding="utf-8"))
        self.tuition: list[TuitionRecord] = records_from_json(rows)
        rows = json.loads((build / "admissions.json").read_text(encoding="utf-8"))
        self.programs = [Program(**r) for r in rows]
        rows = json.loads((build / "faq.json").read_text(encoding="utf-8"))
        self.faq = [faq.FaqEntry(**r) for r in rows]

    def verified_answer(self, question: str) -> faq.FaqEntry | None:
        entries = faq.candidates(question, self.faq)
        if not entries:
            return None
        score, entry = faq.best(ollama_client.embed_query(question), entries)
        return entry if score >= faq.THRESHOLD else None

    def search(self, query: str, top_k: int) -> list[RetrievedChunk]:
        query = expand(query)
        n = min(CANDIDATES, len(self.ids))
        found = self.collection.query(
            query_embeddings=[ollama_client.embed_query(query)], n_results=n, include=[]
        )
        position = {id_: i for i, id_ in enumerate(self.ids)}
        rankings = [[position[i] for i in found["ids"][0]], self.bm25.top(query, n)]
        scores: Counter = Counter()
        for ranking in rankings:
            for rank, i in enumerate(ranking):
                scores[i] += 1 / (RRF_K + rank + 1)
        best = sorted(scores.items(), key=lambda x: (-x[1], x[0]))[:top_k]
        return [RetrievedChunk(self.texts[i], self.metas[i], s) for i, s in best]

    def supporting(self, answer: str, chunks: list[RetrievedChunk]) -> list[RetrievedChunk]:
        """The chunks an answer was taken from, judged by shared informative words.

        More dependable than asking a 3B model to cite: pick the chunk that covers most of the
        answer, then any other that covers a further sizeable part of it.
        """
        idf = self.bm25.idf
        weights = {f: sum(idf.get(w, 0.0) for w in f.split()) for f in features(answer)}
        total = sum(weights.values())
        left, picked = set(weights), []
        bags = [features(c.text) for c in chunks]
        while total and len(picked) < len(chunks):
            gains = [sum(weights[w] for w in bag & left) for bag in bags]
            best = max(range(len(chunks)), key=gains.__getitem__)
            if picked and gains[best] < 0.2 * total:
                break
            picked.append(best)
            left -= bags[best]
        return [chunks[i] for i in picked]


_lock = threading.Lock()
_kb: KnowledgeBase | None = None


def get_kb() -> KnowledgeBase:
    """The published build; reopened automatically after a re-index."""
    global _kb
    build = indexer.current_build()
    if build is None:
        raise IndexNotReady("No index found; run scripts.ingest")
    with _lock:
        if _kb is None or _kb.build != build:
            _kb = KnowledgeBase(build)
        return _kb


def retrieve(query: str, top_k: int | None = None) -> list[RetrievedChunk]:
    return get_kb().search(query, top_k or get_settings().top_k)
