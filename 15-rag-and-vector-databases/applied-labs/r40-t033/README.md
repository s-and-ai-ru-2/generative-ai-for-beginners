# R40-T033: Local lexical retrieval with source IDs

Run the fixture and tests with Python 3:

```bash
python3 15-rag-and-vector-databases/applied-labs/r40-t033/example.py
python3 -m unittest discover -s 15-rag-and-vector-databases/applied-labs/r40-t033 -p "test_*.py"
```

The fixture contains A=`red apple`, B=`green apple`, and C=`blue sky`. Query `red apple` returns A (two shared words) before B (one shared word), with each result's source document ID; query `ocean` returns no matches. Ties are broken by document ID.

This is a lexical test double using lowercase word-set overlap. It is not an embedding model, vector database, semantic search, production retriever, or generator. Its purpose is to make ranking and source attribution visible with identical inputs and an explicit expected-results table.
