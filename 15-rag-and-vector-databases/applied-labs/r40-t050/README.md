# Retrieval with source attribution

This local lexical test double illustrates one small part of the lesson's retrieval stage: return matching source IDs with scores so a later answer can identify which documents supplied its context. It uses three tiny local documents and lowercase word-set overlap.

## Run it

Prerequisite: Python 3.9 or later. The example uses only the Python standard library and local documents; it does not build embeddings, call a vector database, or generate an answer.

From the repository root, run:

```bash
python3 15-rag-and-vector-databases/applied-labs/r40-t050/example.py --query "red apple"
```

The fixture is `A="red apple"`, `B="green apple"`, and `C="blue sky"`. The query `red apple` has overlap scores A=2 and B=1; C has no overlap and is omitted. Each returned match includes its `document_id` as a local source attribution.

Expected output:

```json
{
  "query": "red apple",
  "matches": [
    {
      "document_id": "A",
      "score": 2
    },
    {
      "document_id": "B",
      "score": 1
    }
  ],
  "retriever": "Lowercase word-set overlap (lexical test double)"
}
```

## Applied questions

1. **Predict:** What does the query `apple` return? A and B both score 1, so the ID tie-break returns A before B. The executable check is `test_predict_apple_tie_breaks_by_document_id`.
2. **Diagnose:** Why does `orchard` return no match even though a person might associate it with apples? The retriever compares exact lowercase words and sees no overlap with any fixture document. The executable check is `test_diagnose_lexical_gap_returns_no_semantic_guess`.
3. **Choose a boundary policy:** Should a zero-overlap document be returned when there are no positive matches? This example excludes zero-score documents, so `ocean` returns an empty list. The executable check is `test_zero_overlap_boundary_excludes_all_documents`.

## Scope and limitations

This is a lexical test double, not production vector search. It does not use embeddings, semantic similarity, chunking, a database, or an answer generator. Its source IDs identify only the local fixture records; they do not establish factual support for generated text.

Run the regression checks from the repository root:

```bash
python3 -m unittest discover -s 15-rag-and-vector-databases/applied-labs/r40-t050 -p "test_*.py"
```
