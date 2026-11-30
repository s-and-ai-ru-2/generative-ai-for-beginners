# R40-T034 check evidence

## Expected versus actual

| Scenario | Expected | Actual |
| --- | --- | --- |
| Complete invoice, 240.00 | `standard_approval` | `standard_approval` |
| Complete invoice, exactly 500.00 | `manager_approval` | `manager_approval` |
| Missing invoice ID | `hold_for_correction` | `hold_for_correction`; validation state lists `invoice_id` |
| Final decision altered after routing | invariant rejects it | `trace_matches_final` returned `False` |
| Published decision deliberately changed | decision-table checker rejects it | `verify_decision_table` returned `False` |

## Commands and results

`python3 -m unittest discover -s 10-building-low-code-ai-applications/applied-labs/r40-t034 -p 'test_*.py'` — 6 tests ran; exit 0.

`python3 10-building-low-code-ai-applications/applied-labs/r40-t034/example.py` — printed all three states, trace steps, rationales, and final decisions; exit 0.
