"""A deterministic lexical test double for retrieval with source IDs."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Document:
    document_id: str
    text: str


DOCUMENTS = [
    Document("A", "red apple"),
    Document("B", "green apple"),
    Document("C", "blue sky"),
]

# Explicit expected ranking table, independent from the scoring implementation.
REFERENCE_RESULTS = {
    "red apple": ["A", "B"],
    "ocean": [],
}


def words(text: str) -> set[str]:
    """Return lowercase word tokens for this deliberately simple fixture."""
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def retrieve(query: str, documents: list[Document] = DOCUMENTS) -> list[dict[str, object]]:
    """Rank matching documents by shared word count, then by document ID."""
    if not isinstance(query, str):
        raise ValueError("query must be a string")
    query_words = words(query)
    ranked = []
    for document in documents:
        matched_words = sorted(query_words & words(document.text))
        score = len(matched_words)
        if score:
            ranked.append(
                {
                    "document_id": document.document_id,
                    "score": score,
                    "matched_words": matched_words,
                    "text": document.text,
                }
            )
    return sorted(ranked, key=lambda result: (-result["score"], result["document_id"]))


def verify_reference(
    documents: list[Document] = DOCUMENTS,
    expected: dict[str, list[str]] = REFERENCE_RESULTS,
) -> bool:
    """Compare computed result IDs against the published expected table."""
    return all(
        [result["document_id"] for result in retrieve(query, documents)] == expected_ids
        for query, expected_ids in expected.items()
    )


def demonstration() -> list[dict[str, object]]:
    return [
        {"query": query, "results": retrieve(query)}
        for query in ("red apple", "ocean")
    ]


if __name__ == "__main__":
    print(json.dumps(demonstration(), indent=2))
