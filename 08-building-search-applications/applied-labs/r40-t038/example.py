"""R40-T038 - Ranked search with a score threshold and stable tie-breaking.

SIMULATION: this lab ranks a tiny in-memory corpus by *token overlap*
(how many distinct query words appear in a document). It does not use
embeddings, cosine similarity or any API. It isolates the parts of a search
application that stay the same whatever the scoring function is: scoring,
thresholding, tie-breaking and returning the source ID (provenance).

Contract
--------
search(corpus, query, min_score=1) -> list of {"id": str, "score": int}
    score      = number of distinct lowercase word tokens shared by the
                 query and the document text
    threshold  = a document is kept when score >= min_score (inclusive)
    order      = highest score first; equal scores are ordered by id
                 ascending, so the result never depends on corpus order
Invalid input raises ValueError:
    * query with no word tokens (e.g. "" or "!!!")
    * min_score that is not an int >= 1 (a score of 0 means "no shared
      word", which can never be a relevant match)
    * duplicate document ids (provenance would be ambiguous)
An empty corpus is valid and returns [].

Run:  python3 example.py
"""
import re

CORPUS = [  # deliberately NOT in id order, to show the tie-break is by id
    {"id": "doc-2", "text": "red berry"},
    {"id": "doc-1", "text": "red apple"},
    {"id": "doc-3", "text": "blue sky"},
]


def tokenize(text):
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def score(query_tokens, text):
    return len(query_tokens & tokenize(text))


def search(corpus, query, min_score=1):
    query_tokens = tokenize(query)
    if not query_tokens:
        raise ValueError("query must contain at least one word")
    if isinstance(min_score, bool) or not isinstance(min_score, int) or min_score < 1:
        raise ValueError("min_score must be an int >= 1")
    ids = [doc["id"] for doc in corpus]
    if len(ids) != len(set(ids)):
        raise ValueError("document ids must be unique")

    scored = [{"id": doc["id"], "score": score(query_tokens, doc["text"])}
              for doc in corpus]
    kept = [hit for hit in scored if hit["score"] >= min_score]
    return sorted(kept, key=lambda hit: (-hit["score"], hit["id"]))


def main():
    query_tokens = tokenize("red")
    print("corpus: " + ", ".join(f"{d['id']}={d['text']!r}" for d in CORPUS))
    print("scores for 'red': " + " ".join(
        f"{d['id']}={score(query_tokens, d['text'])}" for d in CORPUS))
    hits = search(CORPUS, "red", min_score=1)
    print("search('red', min_score=1):")
    for rank, hit in enumerate(hits, start=1):
        print(f"  {rank}. {hit['id']} score={hit['score']}")
    kept = {h["id"] for h in hits}
    print("  omitted: " + ", ".join(d["id"] for d in CORPUS if d["id"] not in kept))
    print("search('red apple', min_score=2):", search(CORPUS, "red apple", min_score=2))
    print("search('red', min_score=2):", search(CORPUS, "red", min_score=2))


if __name__ == "__main__":
    main()
