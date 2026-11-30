"""A deterministic local preflight for a small text generation app example.

This module does not call a language model. It demonstrates how an app can
check that it has a prompt and a valid output-token setting before making a
Responses API request.
"""

from __future__ import annotations

import json


SCENARIOS = [
    {
        "name": "normal",
        "facts": {"prompt": "Explain prompt engineering in two sentences.", "requested_output_tokens": 80, "max_output_tokens": 128},
        "expected_decision": "send_request",
        "rationale": "A clear natural-language prompt and a positive output limit are ready for a generation request.",
    },
    {
        "name": "boundary",
        "facts": {"prompt": "Summarize the lesson.", "requested_output_tokens": 128, "max_output_tokens": 128},
        "expected_decision": "send_request",
        "rationale": "A request exactly at the configured max_output_tokens limit is within this local policy.",
    },
    {
        "name": "missing_information",
        "facts": {"prompt": "   ", "requested_output_tokens": 80, "max_output_tokens": 128},
        "expected_decision": "ask_for_prompt",
        "rationale": "The app needs the user's prompt before it can prepare a text generation request.",
    },
]


def decide(facts: dict[str, object]) -> str:
    """Return a local preflight decision for the supplied request facts."""
    prompt = facts.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip():
        return "ask_for_prompt"

    requested = facts.get("requested_output_tokens")
    maximum = facts.get("max_output_tokens")
    for name, value in (("requested_output_tokens", requested), ("max_output_tokens", maximum)):
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValueError(f"{name} must be a positive integer")
    if requested > maximum:
        return "reduce_output_budget"
    return "send_request"


def evaluate_scenarios(scenarios: list[dict[str, object]] = SCENARIOS) -> list[dict[str, object]]:
    """Evaluate facts and include the published rationale for each case."""
    return [
        {
            "name": scenario["name"],
            "decision": decide(scenario["facts"]),
            "rationale": scenario["rationale"],
        }
        for scenario in scenarios
    ]


def verify_decision_table(scenarios: list[dict[str, object]] = SCENARIOS) -> bool:
    """Check each published expected decision against the implementation."""
    return all(decide(scenario["facts"]) == scenario["expected_decision"] for scenario in scenarios)


if __name__ == "__main__":
    print(json.dumps(evaluate_scenarios(), indent=2))
