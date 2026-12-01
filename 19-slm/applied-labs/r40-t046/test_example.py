"""Unit tests for the local token-budget preflight example."""
from __future__ import annotations

import unittest

from example import TOKENIZER_LABEL, preflight


def baseline_preflight(prompt: str, budget: int) -> dict[str, object]:
    """Test-only record of the original, single-function baseline contract."""
    if budget < 0:
        raise ValueError("budget must be non-negative")
    tokens = prompt.split()
    retained = tokens[:budget]
    removed_count = len(tokens) - len(retained)
    return {
        "budget": budget,
        "retained_tokens": retained,
        "removed_token_count": removed_count,
        "truncated": removed_count > 0,
        "tokenizer": TOKENIZER_LABEL,
    }


class PreflightTests(unittest.TestCase):
    def test_budget_three_retains_first_three_tokens_and_reports_truncation(self) -> None:
        self.assertEqual(
            preflight("one two three four", 3),
            {
                "budget": 3,
                "retained_tokens": ["one", "two", "three"],
                "removed_token_count": 1,
                "truncated": True,
                "tokenizer": TOKENIZER_LABEL,
            },
        )

    def test_empty_input_retains_no_tokens(self) -> None:
        self.assertEqual(
            preflight("", 3),
            {
                "budget": 3,
                "retained_tokens": [],
                "removed_token_count": 0,
                "truncated": False,
                "tokenizer": TOKENIZER_LABEL,
            },
        )

    def test_whitespace_separates_tokens(self) -> None:
        result = preflight("  one\ttwo\nthree  ", 3)
        self.assertEqual(result["retained_tokens"], ["one", "two", "three"])
        self.assertEqual(result["removed_token_count"], 0)

    def test_zero_budget_retains_none_and_reports_removed_count(self) -> None:
        result = preflight("one two", 0)
        self.assertEqual(result["retained_tokens"], [])
        self.assertEqual(result["removed_token_count"], 2)
        self.assertTrue(result["truncated"])

    def test_negative_budget_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "non-negative"):
            preflight("one", -1)

    def test_non_integer_budget_is_rejected(self) -> None:
        with self.assertRaisesRegex(TypeError, "integer"):
            preflight("one", 1.5)  # type: ignore[arg-type]

    def test_extracted_truncation_matches_baseline_on_fixtures(self) -> None:
        for prompt, budget in (
            ("one two three four", 3),
            ("", 3),
            ("  one\ttwo\nthree  ", 3),
            ("one two", 0),
        ):
            with self.subTest(prompt=prompt, budget=budget):
                self.assertEqual(preflight(prompt, budget), baseline_preflight(prompt, budget))

    def test_deliberately_wrong_result_is_rejected_by_test_assertion(self) -> None:
        expected = baseline_preflight("one two three four", 3)
        deliberately_wrong = dict(expected)
        deliberately_wrong["removed_token_count"] = 0
        with self.assertRaises(AssertionError):
            self.assertEqual(deliberately_wrong, expected)


if __name__ == "__main__":
    unittest.main()
