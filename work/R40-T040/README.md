# R40-T040 evidence

Command from the issue:

```bash
python3 -m unittest discover -s 16-open-source-models/applied-labs/r40-t040 -p "test_*.py"
```

Full check (runs the command in a fresh process, asserts a non-zero test count and a pass, compares the CLI output with the documented output, then plants a deliberate bug where a known-missing item no longer leads to OPEN MODEL, and asserts that the tests fail):

```bash
python3 work/R40-T040/check.py
```

Results, including inputs, expected vs actual output, the planted-bug run and tool versions: [`results.txt`](./results.txt).

Scenarios (fictional): Model Alpha → OPEN SOURCE (normal), Model Beta → OPEN MODEL (boundary: training data not public), Model Gamma → NEEDS MORE INFORMATION (weights unknown). The tests also change one published decision on purpose and confirm that the checker reports it. Each rationale still needs human review.
