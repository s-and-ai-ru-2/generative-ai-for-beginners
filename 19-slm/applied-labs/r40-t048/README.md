# Token-budget preflight state trace

This local example connects the lesson's inference examples to a prompt-budget preflight. It records the whitespace-token list, the retained and removed slices, and the final truncation flag so the intermediate state can be checked against the output invariant.

## Run it

Prerequisite: Python 3.9 or later. The example uses only the Python standard library and a local prompt fixture. It does not load a model or use a model's tokenizer.

From the repository root, run:

```bash
python3 19-slm/applied-labs/r40-t048/example.py --prompt "one two three four" --budget 3
```

The fixture splits the prompt on whitespace and applies a budget of three. The tokenizer is a teaching approximation, not the model's real tokenizer.

Expected output:

```json
{
  "budget": 3,
  "retained_tokens": [
    "one",
    "two",
    "three"
  ],
  "removed_token_count": 1,
  "truncated": true,
  "tokenizer": "Whitespace splitting (teaching approximation; not the model's real tokenizer)",
  "states": [
    {
      "step": "tokenize",
      "tokens": [
        "one",
        "two",
        "three",
        "four"
      ],
      "token_count": 4
    },
    {
      "step": "apply_budget",
      "budget": 3,
      "retained_tokens": [
        "one",
        "two",
        "three"
      ],
      "removed_tokens": [
        "four"
      ],
      "removed_token_count": 1
    },
    {
      "step": "report",
      "truncated": true
    }
  ]
}
```

The trace invariant is `tokenize.tokens == apply_budget.retained_tokens + apply_budget.removed_tokens`. The final retained list and removed count equal the values in the `apply_budget` state, and `truncated` is true exactly when the removed count is positive.

## Scope and limitations

This is a deterministic bookkeeping simulation over whitespace-delimited words. Real tokenizers can split text differently, and this example does not measure any model's context window, memory use, latency, or generation quality.

Run the regression checks from the repository root:

```bash
python3 -m unittest discover -s 19-slm/applied-labs/r40-t048 -p "test_*.py"
```
