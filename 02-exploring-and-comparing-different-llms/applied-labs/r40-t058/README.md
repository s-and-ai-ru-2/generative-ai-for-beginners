# Applied Lab R40-T058: Whitespace-Token Budget Preflight Check (Teaching Approximation)

## Lesson Context & Scope

In Lesson 02 ([Exploring and comparing different LLMs](../../README.md)), selecting and deploying an LLM requires understanding context windows, prompt length limits, and cost/latency trade-offs before sending requests to a model or service. This local lab illustrates preflight token-budget checking and truncation reporting using a deterministic whitespace-splitting tokenizer. Its simplifications stop at whitespace splitting: it is explicitly a **teaching approximation, not the model's real tokenizer** (such as BPE or SentencePiece), and it makes no claims about real-world model accuracy, hardware, or cloud latency.

## Contract

- `budget`: non-negative integer (`budget < 0` is rejected with `BudgetValidationError`).
- `prompt`: string split on whitespace (`prompt.split()`).
- **Normal case (`"one two three four"`, `budget=3`)**: retains `["one", "two", "three"]`, reports `removed_count: 1`, `truncated: true`, `retention_ratio: 0.75`.
- **Empty input (`""`, `budget=3`)**: retains `[]`, reports `removed_count: 0`, `truncated: false`, `retention_ratio: 1.0`.
- **Disclaimer**: every output includes `"tokenizer_mode": "whitespace_teaching_approximation"` and `"tokenizer_disclaimer"`.

## Three-Configuration Controlled Comparison

Using `retention_ratio = retained_count / input_token_count` on `"one two three four"` (4 whitespace tokens):

| Config Name | Budget | Retained Tokens | Removed Count | Truncated | Retention Ratio |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `tight_budget_2` | `2` | `["one", "two"]` | `2` | `true` | `0.5` |
| `default_budget_3` | `3` | `["one", "two", "three"]` | `1` | `true` | `0.75` |
| `roomy_budget_6` | `6` | `["one", "two", "three", "four"]` | `0` | `false` | `1.0` |

**Observed trade-off**: Tighter budgets strictly cap preflight token count at the cost of dropping trailing tokens (`retention_ratio` drops from `1.0` to `0.5`), whereas a budget >= input length avoids truncation entirely.

## Prerequisites

- Python 3.9+ (standard library only; no model download, paid provider, GPU, or network required).

## Exact Invocation

Run the default fixture (`"one two three four"`, `budget=3`):

```bash
python3 02-exploring-and-comparing-different-llms/applied-labs/r40-t058/example.py
```

Run the three-configuration comparison:

```bash
python3 02-exploring-and-comparing-different-llms/applied-labs/r40-t058/example.py --compare
```

Run the unit tests:

```bash
python3 -m unittest discover -s 02-exploring-and-comparing-different-llms/applied-labs/r40-t058 -p "test_*.py" -v
```

Run the mutation proof:

```bash
python3 02-exploring-and-comparing-different-llms/applied-labs/r40-t058/check_mutation.py
```
