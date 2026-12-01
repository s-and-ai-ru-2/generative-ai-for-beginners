"""Retrieve local documents with a deterministic lexical overlap score."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from collections.abc import Iterable
from typing import Any


@dataclass(frozen=True)
class Document:
    """One local fixture document with a stable source identifier."""

    document_id: str
    text: str


DOCUMENTS = (
    Document("A", "red apple"),
    Document("B", "green apple"),
    Document("C", "blue sky"),
)


def retrieve(query: str, documents: Iterable[Document] = DOCUMENTS) -> list[dict[str, Any]]:
    """Rank positive lowercase word-set overlaps, breaking ties by document ID."""
    if not isinstance(query, str):
        raise TypeError("query must be a string")

    query_terms = set(query.lower().split())
    seen_ids: set[str] = set()
    hits: list[dict[str, Any]] = []
    for document in documents:
        if not isinstance(document, Document):
            raise TypeError("documents must contain Document values")
        if not document.document_id:
            raise ValueError("document IDs must be non-empty")
        if document.document_id in seen_ids:
            raise ValueError(f"duplicate document ID: {document.document_id}")
        if not isinstance(document.text, str):
            raise TypeError("document text must be a string")
        seen_ids.add(document.document_id)
        score = len(query_terms & set(document.text.lower().split()))
        if score > 0:
            hits.append({"document_id": document.document_id, "score": score})

    return sorted(hits, key=lambda hit: (-hit["score"], hit["document_id"]))


def build_report(query: str) -> dict[str, Any]:
    """Return the query and retrieved source IDs for the local fixture."""
    return {
        "query": query,
        "matches": retrieve(query),
        "retriever": "Lowercase word-set overlap (lexical test double)",
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Retrieve matching local documents with a lexical test double."
    )
    parser.add_argument("--query", required=True, help="Query text for the local fixture")
    args = parser.parse_args()
    try:
        report = build_report(args.query)
    except (TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
