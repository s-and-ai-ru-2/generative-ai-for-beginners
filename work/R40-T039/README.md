# R40-T039 evidence

Command from the issue:

```bash
python3 -m unittest discover -s 05-advanced-prompts/applied-labs/r40-t039 -p "test_*.py"
```

Full check (runs the command in a fresh process, asserts a non-zero test count and a pass, compares the CLI output with the documented output, then plants a deliberate bug (the validated renderer stops rejecting unknown keys) and asserts that the tests fail):

```bash
python3 work/R40-T039/check.py
```

Results, including inputs, expected vs actual output, the planted-bug run and tool versions: [`results.txt`](./results.txt).

Measured on 5 fixture cases: A `naive_replace` 2/5 (3 silent errors), B `format_map` 4/5 (1 silent error), C `validated` 5/5 (0 silent errors, but rejects 2 inputs).
