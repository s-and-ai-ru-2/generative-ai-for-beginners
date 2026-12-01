# Applied lab R40-T038: ranked search with stable ties

> **Simulation.** This lab scores documents by **token overlap** (how many distinct query words a document contains) over a three-document in-memory corpus. It does not use embeddings, cosine similarity, Azure OpenAI or any network call, so it makes no claim about real search quality.

## How this connects to the lesson

The lesson builds a search app that turns a query into an embedding, scores every video transcript with **cosine similarity**, and returns the best matches **with a link to the source**. Whatever the scoring function, every search app has to make the same three decisions. This lab isolates them:

1. **Retrieval score.** How relevant is each document? Here: the number of shared words.
2. **Threshold and tie-breaking.** Which scores are good enough, and what order do equal scores come in?
3. **Provenance.** Every hit returns the `id` of the document it came from.

Where the simplification stops: token overlap ignores meaning. `crimson` would not match `red`, which is exactly the problem embeddings solve. Real cosine scores are floats, so exact ties are rarer, but they still happen (for example with duplicate documents), and an explicit tie-break keeps results reproducible.

## Contract and boundary decisions

| Decision | Rule | Why |
|----------|------|-----|
| Score | distinct lowercase word tokens shared by query and text | Repeated words or capital letters should not inflate the score. |
| Threshold | keep when `score >= min_score` (**inclusive**) | `min_score=2` means "at least two shared words", so a score of exactly 2 is kept. |
| `min_score` range | must be an `int >= 1` | A score of 0 means *no* shared word. Allowing 0 would return every document, including `blue sky`. |
| Ties | `score` descending, then `id` ascending | The order no longer depends on how the corpus happens to be stored. |
| Invalid input | empty or punctuation-only query, bad `min_score`, duplicate ids → `ValueError` | Duplicate ids would make provenance ambiguous. |
| Smallest valid input | empty corpus → `[]` | Not an error. There is simply nothing to return. |

## Run it

Prerequisites: Python 3.8+ (standard library only).

```bash
python3 08-building-search-applications/applied-labs/r40-t038/example.py
```

Fixture (stored deliberately out of id order): `doc-2 = "red berry"`, `doc-1 = "red apple"`, `doc-3 = "blue sky"`.

Expected output:

```text
corpus: doc-2='red berry', doc-1='red apple', doc-3='blue sky'
scores for 'red': doc-2=1 doc-1=1 doc-3=0
search('red', min_score=1):
  1. doc-1 score=1
  2. doc-2 score=1
  omitted: doc-3
search('red apple', min_score=2): [{'id': 'doc-1', 'score': 2}]
search('red', min_score=2): []
```

Reading it: `red` appears once in both `red berry` and `red apple`, so they tie at score 1. The tie is broken by id, so `doc-1` comes before `doc-2` even though `doc-2` is stored first. `blue sky` shares no word (score 0 < 1) and is omitted. With `min_score=2`, the query `red apple` keeps `doc-1` because its score of exactly 2 meets the inclusive threshold. The query `red` returns nothing because no document reaches 2.

## Tests

```bash
python3 -m unittest discover -s 08-building-search-applications/applied-labs/r40-t038 -p "test_*.py"
```

The tests cover:
- **Normal:** the `red` result, all 6 corpus orderings giving the same ranking, and provenance on every hit.
- **Boundary:** an empty corpus, a single document, the inclusive threshold, and case/punctuation handling.
- **Invalid:** bad queries, bad `min_score` values, duplicate ids, and a deliberately wrong expected order.
- **Regression:** the CLI output must match this README and the lesson README.
