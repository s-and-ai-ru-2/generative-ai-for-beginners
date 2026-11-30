# R40-T031: Text generation request preflight

Run the local example with Python 3:

```bash
python3 06-text-generation-apps/applied-labs/r40-t031/example.py
python3 -m unittest discover -s 06-text-generation-apps/applied-labs/r40-t031 -p "test_*.py"
```

The fixture covers a normal prompt with an 80-token requested output, the boundary where the request equals its 128-token `max_output_tokens` limit, and a missing prompt. The expected decisions are `send_request`, `send_request`, and `ask_for_prompt`.

This is a deterministic local preflight, not a tokenizer, model, or API call. The token values are configuration facts supplied to the example; it does not estimate a model's tokenization or prove how a provider will handle a request. The lesson describes prompts, the Responses API, and controlling generated output with `max_output_tokens`.
