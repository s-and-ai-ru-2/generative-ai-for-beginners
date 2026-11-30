# R40-T035 check evidence

## Expected versus actual

| Case | Expected | Actual |
| --- | --- | --- |
| Batch `[[[0,255],[128,64]]]` | shape `(1,2,2)` | shape `(1,2,2)` |
| Pixel 0 | 0.0 | 0.0 |
| Pixel 255 | 1.0 | 1.0 |
| Pixel -1 or 256 | reject | both rejected with `ValueError` |
| Callable adapter | receives normalized data | received normalized batch; returned `accepted: true` in test |
| Local adapter | deterministic shape and count | shape `(1,2,2)`, pixel count 4 |
| Deliberately wrong expected shape | contract checker rejects | `meets_contract` returned `False` |

## Commands and results

`python3 -m unittest discover -s 09-building-image-applications/applied-labs/r40-t035 -p 'test_*.py'` — 6 tests ran; exit 0.

`python3 09-building-image-applications/applied-labs/r40-t035/example.py` — reported the invalid-pixel error, then normalized the valid batch and passed it to the local adapter; exit 0.
