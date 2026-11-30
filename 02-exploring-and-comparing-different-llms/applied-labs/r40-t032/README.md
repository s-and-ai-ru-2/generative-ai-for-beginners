# R40-T032: Prompt-budget preflight

Run the local recovery demonstration and checks with Python 3:

```bash
python3 02-exploring-and-comparing-different-llms/applied-labs/r40-t032/example.py
python3 -m unittest discover -s 02-exploring-and-comparing-different-llms/applied-labs/r40-t032 -p "test_*.py"
```

The fixture splits text on whitespace. With budget `3`, `one two three four` retains `one`, `two`, `three` and reports one removed token. Empty text retains no tokens. A missing prompt raises a clear `ValueError`; the demonstration catches it, then processes the valid prompt successfully. A negative budget is rejected.

Whitespace splitting is only a teaching approximation; it is not any model's real tokenizer and must not be used to predict provider token counts. The example is local and makes no model or service request.
