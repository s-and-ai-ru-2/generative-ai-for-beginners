# R40-T036 evidence

Command from the issue:

```bash
python3 -m unittest discover -s 18-fine-tuning/applied-labs/r40-t036 -p "test_*.py"
```

Full check (runs the command above in a fresh process, asserts a non-zero test count and a pass, compares the CLI output with the documented output, then plants a deliberate bug and asserts that the tests fail):

```bash
python3 work/R40-T036/check.py
```

Results, including the fixture, expected vs actual output, the planted-bug run and tool versions: [`results.txt`](./results.txt).

Inputs: `{"encoder": 100, "head": 20}` with freeze `["encoder"]` → `total=120 trainable=20`. With `["encoder", "decoder"]`, `decoder` is reported as unmatched.
