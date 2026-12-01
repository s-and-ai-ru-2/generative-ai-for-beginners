"""Tests for the token-budget state trace and its output invariant."""
import unittest

from example import TOKENIZER_LABEL, preflight


class PreflightStateTraceTests(unittest.TestCase):
    def test_budget_three_records_each_state_and_final_output(self) -> None:
        report = preflight("one two three four", 3)

        self.assertEqual(report["retained_tokens"], ["one", "two", "three"])
        self.assertEqual(report["removed_token_count"], 1)
        self.assertTrue(report["truncated"])
        self.assertEqual(report["tokenizer"], TOKENIZER_LABEL)
        states = report["states"]
        self.assertEqual([state["step"] for state in states], ["tokenize", "apply_budget", "report"])
        self.assertEqual(states[0]["tokens"], ["one", "two", "three", "four"])
        self.assertEqual(states[1]["retained_tokens"], report["retained_tokens"])
        self.assertEqual(states[1]["removed_token_count"], report["removed_token_count"])
        self.assertEqual(states[2]["truncated"], report["truncated"])

    def test_state_trace_conserves_tokens_and_matches_final_report(self) -> None:
        for prompt, budget in (
            ("one two three four", 3),
            ("", 3),
            ("  one\ttwo\nthree  ", 3),
            ("one two", 0),
        ):
            with self.subTest(prompt=prompt, budget=budget):
                report = preflight(prompt, budget)
                tokenized, applied, reported = report["states"]
                self.assertEqual(
                    tokenized["tokens"],
                    applied["retained_tokens"] + applied["removed_tokens"],
                )
                self.assertEqual(
                    len(applied["removed_tokens"]), applied["removed_token_count"]
                )
                self.assertLessEqual(len(applied["retained_tokens"]), budget)
                self.assertEqual(report["retained_tokens"], applied["retained_tokens"])
                self.assertEqual(
                    report["removed_token_count"], applied["removed_token_count"]
                )
                self.assertEqual(report["truncated"], reported["truncated"])
                self.assertEqual(report["truncated"], report["removed_token_count"] > 0)

    def test_empty_prompt_keeps_nothing_without_truncation(self) -> None:
        report = preflight("", 3)

        self.assertEqual(report["retained_tokens"], [])
        self.assertEqual(report["removed_token_count"], 0)
        self.assertFalse(report["truncated"])

    def test_zero_budget_removes_all_tokens(self) -> None:
        report = preflight("one two", 0)

        self.assertEqual(report["retained_tokens"], [])
        self.assertEqual(report["removed_token_count"], 2)
        self.assertTrue(report["truncated"])

    def test_whitespace_only_prompt_has_no_tokens(self) -> None:
        report = preflight(" \t\n ", 1)

        self.assertEqual(report["states"][0]["tokens"], [])
        self.assertFalse(report["truncated"])

    def test_negative_budget_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "non-negative"):
            preflight("one", -1)

    def test_non_integer_budget_is_rejected(self) -> None:
        with self.assertRaisesRegex(TypeError, "integer"):
            preflight("one", 1.5)  # type: ignore[arg-type]

    def test_non_string_prompt_is_rejected(self) -> None:
        with self.assertRaisesRegex(TypeError, "prompt must be a string"):
            preflight(None, 1)  # type: ignore[arg-type]

    def test_deliberately_wrong_result_fails_an_assertion(self) -> None:
        report = preflight("one two three four", 3)
        deliberately_wrong = dict(report)
        deliberately_wrong["removed_token_count"] = 0

        with self.assertRaises(AssertionError):
            self.assertEqual(deliberately_wrong["removed_token_count"], report["removed_token_count"])


if __name__ == "__main__":
    unittest.main()
