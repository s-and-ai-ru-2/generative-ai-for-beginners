"""Deterministic whitespace-token budget preflight checker (teaching approximation).

Illustrates Lesson 02 (Exploring and comparing different LLMs) by checking
prompt length against a configured token budget using a whitespace-splitting
teaching approximation (not a real model's BPE/SentencePiece tokenizer) and
comparing three small controlled budget/input configurations.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

TOKENIZER_MODE = "whitespace_teaching_approximation"
TOKENIZER_DISCLAIMER = (
    "Teaching approximation only (whitespace split), not the model's real tokenizer."
)

DEFAULT_FIXTURE: dict[str, Any] = {
    "prompt": "one two three four",
    "budget": 3,
}

DEFAULT_COMPARISON_CONFIGS: list[dict[str, Any]] = [
    {"name": "tight_budget_2", "prompt": "one two three four", "budget": 2},
    {"name": "default_budget_3", "prompt": "one two three four", "budget": 3},
    {"name": "roomy_budget_6", "prompt": "one two three four", "budget": 6},
]


class BudgetValidationError(ValueError):
    """Raised when the token budget or prompt input violates the contract."""


def check_token_budget(prompt: str, budget: int) -> dict[str, Any]:
    """Check prompt against a token budget using whitespace tokenization."""
    if not isinstance(prompt, str):
        raise BudgetValidationError("Invalid 'prompt': expected a string.")
    if isinstance(budget, bool) or not isinstance(budget, int):
        raise BudgetValidationError("Invalid 'budget': expected an integer.")
    if budget < 0:
        raise BudgetValidationError(
            "Invalid 'budget': negative token budget is not allowed."
        )

    tokens = prompt.split()
    total_tokens = len(tokens)
    retained_tokens = tokens[:budget]
    removed_count = max(0, total_tokens - len(retained_tokens))
    truncated = removed_count > 0
    retention_ratio = (
        round(len(retained_tokens) / total_tokens, 4) if total_tokens > 0 else 1.0
    )

    return {
        "status": "ok",
        "simulated": True,
        "tokenizer_mode": TOKENIZER_MODE,
        "tokenizer_disclaimer": TOKENIZER_DISCLAIMER,
        "budget": budget,
        "input_token_count": total_tokens,
        "retained_tokens": retained_tokens,
        "retained_count": len(retained_tokens),
        "removed_count": removed_count,
        "truncated": truncated,
        "retention_ratio": retention_ratio,
    }


def compare_controlled_configs(
    configs: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compare three small controlled configurations by token retention & truncation."""
    if not isinstance(configs, list) or not configs:
        raise BudgetValidationError("Comparison configs must be a non-empty list.")

    comparisons: list[dict[str, Any]] = []
    for entry in configs:
        name = entry["name"]
        report = check_token_budget(entry["prompt"], entry["budget"])
        comparisons.append(
            {
                "name": name,
                "budget": report["budget"],
                "input_token_count": report["input_token_count"],
                "retained_tokens": report["retained_tokens"],
                "retained_count": report["retained_count"],
                "removed_count": report["removed_count"],
                "truncated": report["truncated"],
                "retention_ratio": report["retention_ratio"],
            }
        )

    return {
        "status": "ok",
        "simulated": True,
        "tokenizer_mode": TOKENIZER_MODE,
        "tokenizer_disclaimer": TOKENIZER_DISCLAIMER,
        "trade_off_summary": (
            "Smaller budgets cap preflight token count at the cost of higher "
            "truncation (lower retention_ratio); larger budgets retain all "
            "tokens without truncation. No real-world model accuracy is claimed."
        ),
        "comparisons": comparisons,
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for single-fixture budget check or 3-config comparison."""
    parser = argparse.ArgumentParser(
        description="Check whitespace-token prompt budget (teaching approximation)."
    )
    parser.add_argument(
        "--prompt",
        help="Prompt text to tokenize on whitespace.",
    )
    parser.add_argument(
        "--budget",
        type=int,
        help="Non-negative integer token budget.",
    )
    parser.add_argument(
        "--fixture",
        type=Path,
        help="Optional path to a JSON file with 'prompt' and 'budget'.",
    )
    parser.add_argument(
        "--compare",
        action="store_true",
        help="Run the three-configuration controlled comparison.",
    )
    parsed = parser.parse_args(argv)

    try:
        if parsed.compare:
            output = compare_controlled_configs(DEFAULT_COMPARISON_CONFIGS)
        elif parsed.fixture is not None:
            data = json.loads(parsed.fixture.read_text(encoding="utf-8"))
            output = check_token_budget(data["prompt"], data["budget"])
        elif parsed.prompt is not None or parsed.budget is not None:
            prompt_val = (
                parsed.prompt if parsed.prompt is not None else DEFAULT_FIXTURE["prompt"]
            )
            budget_val = (
                parsed.budget if parsed.budget is not None else DEFAULT_FIXTURE["budget"]
            )
            output = check_token_budget(prompt_val, budget_val)
        else:
            output = check_token_budget(
                DEFAULT_FIXTURE["prompt"], DEFAULT_FIXTURE["budget"]
            )
    except (BudgetValidationError, KeyError, json.JSONDecodeError, OSError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}), file=sys.stderr)
        return 1

    print(json.dumps(output, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
