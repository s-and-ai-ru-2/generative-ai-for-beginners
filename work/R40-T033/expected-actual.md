# R40-T033 check evidence

## Expected versus actual

| Query | Expected IDs / scores | Actual IDs / scores |
| --- | --- | --- |
| `red apple` | A / 2, B / 1 | A / 2, B / 1 |
| `ocean` | no matches | no matches |
| `apple` | A / 1, B / 1 by ID tie-break | A / 1, B / 1 |
| Deliberately reversed expected IDs | reference checker rejects table | `verify_reference` returned `False` |
| Non-text query | `ValueError` | `ValueError: query must be a string` |

## Commands and results

`python3 -m unittest discover -s 15-rag-and-vector-databases/applied-labs/r40-t033 -p 'test_*.py'` — 6 tests ran; exit 0.

`python3 15-rag-and-vector-databases/applied-labs/r40-t033/example.py` — A then B for `red apple`; empty results for `ocean`; exit 0.
