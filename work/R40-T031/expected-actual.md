# R40-T031 check evidence

## Inputs

See `inputs.json`: one normal request, one request exactly at its configured output limit, and one request with a blank prompt.

## Expected versus actual

| Scenario | Expected | Actual |
| --- | --- | --- |
| Normal prompt, requested 80 / limit 128 | `send_request` | `send_request` |
| Boundary prompt, requested 128 / limit 128 | `send_request` | `send_request` |
| Blank prompt, requested 80 / limit 128 | `ask_for_prompt` | `ask_for_prompt` |
| Maximum output set to 0 | `ValueError` | `ValueError: max_output_tokens must be a positive integer` |
| Published expected decision deliberately changed | checker returns `False` | checker returns `False` |

## Commands and results

`python3 -m unittest discover -s 06-text-generation-apps/applied-labs/r40-t031 -p 'test_*.py'` — 5 tests ran; exit 0.

`python3 06-text-generation-apps/applied-labs/r40-t031/example.py` — emitted the three decisions above as JSON; exit 0.
