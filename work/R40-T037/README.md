# R40-T037 evidence

Command from the issue:

```bash
python3 -m unittest discover -s 04-prompt-engineering-fundamentals/applied-labs/r40-t037 -p "test_*.py"
```

Full check (runs the command in a fresh process, asserts a non-zero test count and a pass, compares the CLI output with the documented output, then plants a deliberate bug that re-parses user values in a second pass, and asserts that the tests fail):

```bash
python3 work/R40-T037/check.py
```

Results, including inputs, expected vs actual output, the planted-bug run and tool versions: [`results.txt`](./results.txt).

Fixture: template `You are a tutor. Explain {topic} to {name} in two sentences.` with four value sets: normal, missing `topic`, braces in user data, and unknown key `role`.
