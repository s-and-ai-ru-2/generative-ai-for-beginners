"""Minimal local ranked-search example illustrating retrieval score, ties, and provenance."""
from __future__ import annotations

import argparse
import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any


SCORING_MODE = (
    "Local token-overlap simulation (keyword overlap; not vector embeddings or cosine similarity)"
)

CONCEPT_MAPPING: dict[str, str] = {
    "query": "Search question/terms submitted by a learner (Lesson 08: input query text).",
    "corpus": "Indexed text records with provenance IDs (Lesson 08: embedding_index_3m.json segments).",
    "min_score": "Minimum relevance threshold omitting weak or zero-overlap hits.",
    "results[].score": "Deterministic token-overlap count (local teaching proxy for cosine similarity).",
    "results[].source_id": "Document provenance identifier (Lesson 08: source video URL and timestamp).",
    "omitted_count": "Count of corpus documents filtered out below min_score.",
}

DEFAULT_CORPUS: tuple[dict[str, str], ...] = (
    {"source_id": "doc-1", "text": "red apple"},
    {"source_id": "doc-2", "text": "red berry"},
    {"source_id": "doc-3", "text": "blue sky"},
)

_TOKEN_RE = re.compile(r"[a-z0-9]+")


@dataclass(frozen=True)
class SearchDocument:
    """One local searchable record with an explicit provenance identifier."""

    source_id: str
    text: str


def tokenize(text: str) -> list[str]:
    """Return sorted unique lowercase alphanumeric tokens for deterministic overlap scoring."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    return sorted(set(_TOKEN_RE.findall(text.lower())))


def _coerce_corpus(
    corpus: Sequence[SearchDocument | Mapping[str, Any]],
) -> list[SearchDocument]:
    if not isinstance(corpus, Sequence) or isinstance(corpus, (str, bytes)):
        raise TypeError("corpus must be a sequence of SearchDocument or mapping entries")
    if not corpus:
        raise ValueError("corpus must not be empty")

    normalized: list[SearchDocument] = []
    seen_ids: set[str] = set()
    for entry in corpus:
        if isinstance(entry, SearchDocument):
            source_id = entry.source_id
            text = entry.text
        elif isinstance(entry, Mapping):
            if "source_id" not in entry or "text" not in entry:
                raise ValueError("each corpus entry must provide 'source_id' and 'text'")
            source_id = entry["source_id"]
            text = entry["text"]
        else:
            raise TypeError("each corpus entry must be a SearchDocument or mapping")

        if not isinstance(source_id, str) or not source_id.strip():
            raise ValueError("source_id must be a non-empty string")
        if not isinstance(text, str):
            raise TypeError("document text must be a string")
        if source_id in seen_ids:
            raise ValueError(f"duplicate source_id: {source_id}")
        seen_ids.add(source_id)
        normalized.append(SearchDocument(source_id=source_id, text=text))
    return normalized


def rank_corpus(
    query: str,
    corpus: Sequence[SearchDocument | Mapping[str, Any]] = DEFAULT_CORPUS,
    min_score: int = 1,
) -> dict[str, Any]:
    """Rank local documents by token overlap, break ties by source_id, and apply min_score."""
    if not isinstance(query, str):
        raise TypeError("query must be a string")
    query_tokens = tokenize(query)
    if not query_tokens:
        raise ValueError("query must contain at least one alphanumeric token")
    if isinstance(min_score, bool) or not isinstance(min_score, int):
        raise TypeError("min_score must be an integer")
    if min_score < 1:
        raise ValueError("min_score must be at least 1")

    docs = _coerce_corpus(corpus)
    query_set = set(query_tokens)

    hits: list[dict[str, Any]] = []
    omitted_count = 0
    for doc in docs:
        doc_tokens = set(tokenize(doc.text))
        matched = sorted(query_set & doc_tokens)
        score = len(matched)
        if score >= min_score:
            hits.append(
                {
                    "source_id": doc.source_id,
                    "score": score,
                    "matched_tokens": matched,
                    "text": doc.text,
                }
            )
        else:
            omitted_count += 1

    # Descending score, then ascending source_id for deterministic tie-breaking.
    hits.sort(key=lambda item: (-item["score"], item["source_id"]))

    return {
        "query": query,
        "query_tokens": query_tokens,
        "min_score": min_score,
        "scoring_mode": SCORING_MODE,
        "results": hits,
        "omitted_count": omitted_count,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Rank a small local corpus by token overlap with stable ID tie-breaking."
    )
    parser.add_argument("--query", default="red", help="Search query string")
    parser.add_argument(
        "--min-score",
        type=int,
        default=1,
        help="Minimum overlap score required to keep a document (must be >= 1)",
    )
    args = parser.parse_args()

    try:
        report = rank_corpus(args.query, DEFAULT_CORPUS, min_score=args.min_score)
    except (TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
