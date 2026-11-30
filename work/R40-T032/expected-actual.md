# R40-T032 check evidence

## Expected versus actual

| Case | Expected | Actual |
| --- | --- | --- |
| `one two three four`, budget 3 | retained `one two three`; 1 removed; truncated | retained `one two three`; 1 removed; truncated = true |
| Empty input, budget 3 | no retained or removed tokens; not truncated | no retained or removed tokens; truncated = false |
| Missing (`None`) prompt | `ValueError`, then valid prompt succeeds | `ValueError: prompt must be a string; received None or another non-string value`; recovery returned `one two three` |
| Negative budget | `ValueError` | `ValueError: budget must be a non-negative integer` |
| Published expected result deliberately changed | checker rejects the table | `verify_scenarios` returned `False` |

## Commands and results

`python3 -m unittest discover -s 02-exploring-and-comparing-different-llms/applied-labs/r40-t032 -p 'test_*.py'` — 5 tests ran; exit 0.

`python3 02-exploring-and-comparing-different-llms/applied-labs/r40-t032/example.py` — displayed the missing-input error, successful recovery and empty-input result; exit 0.
