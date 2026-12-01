"""Deterministic local token-budget preflight teaching example.

Whitespace splitting is only a teaching approximation. It is not the tokenizer
used by any language model.
"""
from __future__ import annotations

import argparse
import json
from typing import Any

TOKENIZER_LABEL = (
    "Whitespace splitting (teaching approximation; not the model's real tokenizer)"
)


def truncate_tokens(tokens: list[str], budget: int) -> tuple[list[str], int]:
    """Apply the token budget and return retained tokens and the removed count."""
    if isinstance(budget, bool) or not isinstance(budget, int):
        raise TypeError("budget must be an integer")
    if budget < 0:
        raise ValueError("budget must be non-negative")

    retained = list(tokens[:budget])
    removed_count = len(tokens) - len(retained)
    return retained, removed_count


def preflight(prompt: str, budget: int) -> dict[str, Any]:
    """Return a stable report for the local whitespace-token fixture."""
    if not isinstance(prompt, str):
        raise TypeError("prompt must be a string")
    tokens = prompt.split()
    retained, removed_count = truncate_tokens(tokens, budget)
    return {
        "budget": budget,
        "retained_tokens": retained,
        "removed_token_count": removed_count,
        "truncated": removed_count > 0,
        "tokenizer": TOKENIZER_LABEL,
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
    except (TypeError, ValueError) as exc:
        parser.error(str(exc))

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
