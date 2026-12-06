"""Local, dependency-free retrieval over project sources.

Chunks are embedded nowhere: retrieval uses BM25, which is a real lexical
retriever and works offline. The same interfaces can later be swapped for
dense embeddings plus a vector store without touching the agents.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

WORD_RE = re.compile(r"[a-z0-9][a-z0-9_\-]+")

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "their", "they",
    "will", "must", "should", "have", "has", "are", "was", "were", "our", "your",
    "can", "need", "needs", "using", "use", "used", "all", "any", "but", "not",
    "you", "we", "it", "its", "of", "to", "in", "on", "by", "as", "at", "or",
    "be", "is", "an", "a", "per", "via", "each", "more", "than", "also",
}


def tokenize(text: str) -> list[str]:
    return [word for word in WORD_RE.findall(text.lower()) if word not in STOPWORDS]


def chunk_text(text: str, size: int = 600, overlap: int = 90) -> list[str]:
    """Paragraph-aware chunking with a word-level sliding window fallback."""
    text = text.strip()
    if not text:
        return []
    words = text.split()
    if len(words) <= size:
        return [text]
    chunks: list[str] = []
    step = max(1, size - overlap)
    for start in range(0, len(words), step):
        window = words[start : start + size]
        if not window:
            break
        chunks.append(" ".join(window))
        if start + size >= len(words):
            break
    return chunks


@dataclass
class Chunk:
    id: str
    source_label: str
    source_kind: str
    text: str
    position: int
    tokens: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "source_label": self.source_label,
            "source_kind": self.source_kind,
            "text": self.text,
            "position": self.position,
        }


class BM25Index:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75) -> None:
        self.chunks = chunks
        self.k1 = k1
        self.b = b
        self.doc_tokens = [chunk.tokens or tokenize(chunk.text) for chunk in chunks]
        self.avg_len = (sum(len(tokens) for tokens in self.doc_tokens) / len(self.doc_tokens)) if chunks else 0.0
        doc_freq: Counter[str] = Counter()
        for tokens in self.doc_tokens:
            doc_freq.update(set(tokens))
        total = max(1, len(chunks))
        self.idf = {
            term: math.log(1 + (total - freq + 0.5) / (freq + 0.5))
            for term, freq in doc_freq.items()
        }
        self.term_freqs = [Counter(tokens) for tokens in self.doc_tokens]

    def search(self, query: str, limit: int = 6) -> list[dict[str, Any]]:
        query_terms = tokenize(query)
        if not query_terms:
            return []
        scored: list[tuple[float, int]] = []
        for index, freqs in enumerate(self.term_freqs):
            score = 0.0
            doc_len = len(self.doc_tokens[index]) or 1
            for term in query_terms:
                if term not in freqs:
                    continue
                tf = freqs[term]
                denom = tf + self.k1 * (1 - self.b + self.b * doc_len / (self.avg_len or 1))
                score += self.idf.get(term, 0.0) * (tf * (self.k1 + 1)) / denom
            if score > 0:
                scored.append((score, index))
        scored.sort(reverse=True)
        results: list[dict[str, Any]] = []
        seen_sources: Counter[str] = Counter()
        for score, index in scored:
            chunk = self.chunks[index]
            if seen_sources[chunk.source_label] >= 2:
                continue
            seen_sources[chunk.source_label] += 1
            results.append({**chunk.to_dict(), "score": round(score, 3)})
            if len(results) >= limit:
                break
        return results


def build_index(sources: list[dict[str, Any]]) -> tuple[list[Chunk], BM25Index]:
    chunks: list[Chunk] = []
    for source in sources:
        for position, piece in enumerate(chunk_text(source["content"])):
            chunks.append(
                Chunk(
                    id=f"{source['id']}-{position}",
                    source_label=source["label"],
                    source_kind=source["kind"],
                    text=piece,
                    position=position,
                    tokens=tokenize(piece),
                )
            )
    return chunks, BM25Index(chunks)
