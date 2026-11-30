"""Local prompt-budget fixture using whitespace-separated teaching tokens."""

from __future__ import annotations

import json
from typing import Any


def preflight(prompt: str, budget: int) -> dict[str, Any]:
    """Retain at most ``budget`` whitespace tokens and report the truncation."""
    if not isinstance(prompt, str):
        raise ValueError("prompt must be a string; received None or another non-string value")
    if isinstance(budget, bool) or not isinstance(budget, int):
        raise ValueError("budget must be a non-negative integer")
    if budget < 0:
        raise ValueError("budget must be a non-negative integer")

    tokens = prompt.split()
    retained = tokens[:budget]
    return {
        "tokenizer": "whitespace teaching approximation",
        "budget": budget,
        "retained_tokens": retained,
        "original_token_count": len(tokens),
        "removed_token_count": len(tokens) - len(retained),
        "truncated": len(tokens) > len(retained),
    }


SCENARIOS = [
    {
        "name": "budget_boundary",
        "prompt": "one two three four",
        "budget": 3,
        "expected_retained_tokens": ["one", "two", "three"],
        "expected_removed_token_count": 1,
    },
    {
        "name": "empty_input",
        "prompt": "",
        "budget": 3,
        "expected_retained_tokens": [],
        "expected_removed_token_count": 0,
    },
]


def verify_scenarios(scenarios: list[dict[str, Any]] = SCENARIOS) -> bool:
    """Compare computed fixture results with the published expected results."""
    for scenario in scenarios:
        actual = preflight(scenario["prompt"], scenario["budget"])
        if actual["retained_tokens"] != scenario["expected_retained_tokens"]:
            return False
        if actual["removed_token_count"] != scenario["expected_removed_token_count"]:
            return False
    return True


def demonstration() -> dict[str, Any]:
    """Show a documented invalid input followed by a successful recovery."""
    try:
        preflight(None, 3)  # type: ignore[arg-type]
    except ValueError as error:
        invalid_input_error = str(error)
    else:  # pragma: no cover - protects the example if validation is removed
        raise AssertionError("missing prompt should be rejected")

    return {
        "invalid_input_error": invalid_input_error,
        "recovered_result": preflight("one two three four", 3),
        "empty_input_result": preflight("", 3),
    }


if __name__ == "__main__":
    print(json.dumps(demonstration(), indent=2))
