# Token-budget preflight

## Scope

This local fixture illustrates a small resource-budget preflight: split a prompt on whitespace, keep at most the configured number of fixture tokens, and explicitly report the retained tokens, removed-token count, and whether truncation occurred. The tokenizer is a teaching approximation, not a model's real tokenizer. Different model tokenizers can split the same text differently, and this example does not load or call a model.

The baseline performs whitespace splitting, budget slicing, and report assembly in one function. The refactor extracts one named responsibility, `truncate_tokens`, while keeping prompt splitting and report assembly in `preflight`. The test-only baseline and equivalence test show that the output contract is unchanged on the listed fixtures.

## Prerequisites and invocation

Only Python 3.9+ standard-library modules are used. From the repository root, run:

    python3 19-slm/applied-labs/r40-t046/example.py --budget 3 --prompt "one two three four"

Expected output:

    {
      "budget": 3,
      "retained_tokens": [
        "one",
        "two",
        "three"
      ],
      "removed_token_count": 1,
      "truncated": true,
      "tokenizer": "Whitespace splitting (teaching approximation; not the model's real tokenizer)"
    }

The empty-input boundary fixture is:

    python3 19-slm/applied-labs/r40-t046/example.py --budget 3 --prompt ""

It retains an empty list, reports zero removed tokens, and reports no truncation. A zero budget also retains no tokens. A negative budget is rejected with a nonzero process exit.

Run the unit tests from the repository root:

    python3 -m unittest discover -s 19-slm/applied-labs/r40-t046 -p "test_*.py"

The scenario checker runs the unit test command and normal, boundary, and failure CLI cases in separate processes, then records inputs, expected and actual results, and Python/platform versions under `work/R40-T046/`:

    python3 work/R40-T046/check_scenarios.py
