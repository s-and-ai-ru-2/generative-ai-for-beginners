# Ranked search with stable ties (local example)

This local teaching example extends [Building a Search Applications](../../README.md?WT.mc_id=academic-105485-koreyst) by modeling retrieval scoring, minimum-score threshold filtering, deterministic tie-breaking, and source provenance (`source_id`) without external APIs or embeddings.

## How it connects to the lesson

| Public input / output | Lesson 08 concept |
| :--- | :--- |
| `query` | User search question/terms before embedding or keyword matching |
| `corpus` | Indexed transcript segments (`embedding_index_3m.json` in the full lesson) |
| `min_score` | Minimum relevance cutoff omitting zero- or low-similarity hits |
| `results[].score` | Token-overlap count acting as a local keyword proxy for cosine similarity |
| `results[].source_id` | Provenance identifier analogous to the video link and timestamp |
| `omitted_count` | Number of documents filtered out below `min_score` |

## Run it

Prerequisite: Python 3.9 or later (Python standard library only; no model download, GPU, or Azure OpenAI key required).

From the repository root, run:

```bash
python3 08-building-search-applications/applied-labs/r40-t041/example.py --query "red" --min-score 1
```

Fixture corpus:

- `doc-1`: `"red apple"`
- `doc-2`: `"red berry"`
- `doc-3`: `"blue sky"`

Expected output:

```json
{
  "query": "red",
  "query_tokens": [
    "red"
  ],
  "min_score": 1,
  "scoring_mode": "Local token-overlap simulation (keyword overlap; not vector embeddings or cosine similarity)",
  "results": [
    {
      "source_id": "doc-1",
      "score": 1,
      "matched_tokens": [
        "red"
      ],
      "text": "red apple"
    },
    {
      "source_id": "doc-2",
      "score": 1,
      "matched_tokens": [
        "red"
      ],
      "text": "red berry"
    }
  ],
  "omitted_count": 1
}
```

## Scope and limitations

- **Local keyword simulation:** Scoring counts exact lowercase alphanumeric token overlap, not semantic embeddings, cosine similarity, stemming, or synonym matching.
- **No external services:** This script makes no claim about real vector database latency, scaling, or Azure OpenAI embedding quality.

Run the automated checks from the repository root:

```bash
python3 -m unittest discover -s 08-building-search-applications/applied-labs/r40-t041 -p "test_*.py"
```
