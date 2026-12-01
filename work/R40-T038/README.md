# R40-T038 evidence

Command from the issue:

```bash
python3 -m unittest discover -s 08-building-search-applications/applied-labs/r40-t038 -p "test_*.py"
```

Full check (runs the command in a fresh process, asserts a non-zero test count and a pass, compares the CLI output with the documented output, then removes the id tie-break as a deliberate bug and asserts that the tests fail):

```bash
python3 work/R40-T038/check.py
```

Results, including the fixture, expected vs actual output, the planted-bug run and tool versions: [`results.txt`](./results.txt).

Fixture: `doc-2="red berry"`, `doc-1="red apple"`, `doc-3="blue sky"`, query `red`, `min_score=1` → `doc-1 (1)`, `doc-2 (1)`, with `doc-3` omitted.
