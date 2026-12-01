"""Trace a local token-budget preflight using a whitespace-token fixture."""
from __future__ import annotations

import argparse
import json
from typing import Any


TOKENIZER_LABEL = (
    "Whitespace splitting (teaching approximation; not the model's real tokenizer)"
)


def preflight(prompt: str, budget: int) -> dict[str, Any]:
    """Tokenize, apply a non-negative budget, and report each intermediate state."""
    if not isinstance(prompt, str):
        raise TypeError("prompt must be a string")
    if isinstance(budget, bool) or not isinstance(budget, int):
        raise TypeError("budget must be an integer")
    if budget < 0:
        raise ValueError("budget must be non-negative")

    tokens = prompt.split()
    states: list[dict[str, Any]] = [
        {
            "step": "tokenize",
            "tokens": tokens,
            "token_count": len(tokens),
        }
    ]

    retained_tokens = tokens[:budget]
    removed_tokens = tokens[budget:]
    removed_token_count = len(removed_tokens)
    states.append(
        {
            "step": "apply_budget",
            "budget": budget,
            "retained_tokens": retained_tokens,
            "removed_tokens": removed_tokens,
            "removed_token_count": removed_token_count,
        }
    )

    truncated = removed_token_count > 0
    states.append({"step": "report", "truncated": truncated})
    return {
        "budget": budget,
        "retained_tokens": retained_tokens,
        "removed_token_count": removed_token_count,
        "truncated": truncated,
        "tokenizer": TOKENIZER_LABEL,
        "states": states,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Check a prompt against a local whitespace-token budget."
    )
    parser.add_argument("--prompt", required=True, help="Prompt text for the fixture")
    parser.add_argument("--budget", required=True, type=int, help="Maximum token count")
    args = parser.parse_args()

    try:
        report = preflight(args.prompt, args.budget)
    except (TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
