"""Unit tests for Lesson 02 applied lab r40-t058."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import example  # noqa: E402


class TokenBudgetTests(unittest.TestCase):
    """Covers normal truncation, empty/zero boundaries, negative budget, and comparison."""

    def test_budget_3_retains_three_tokens_and_reports_one_removed(self) -> None:
        report = example.check_token_budget("one two three four", 3)
        self.assertEqual(report["status"], "ok")
        self.assertTrue(report["simulated"])
        self.assertEqual(report["tokenizer_mode"], "whitespace_teaching_approximation")
        self.assertIn("not the model's real tokenizer", report["tokenizer_disclaimer"])
        self.assertEqual(report["retained_tokens"], ["one", "two", "three"])
        self.assertEqual(report["retained_count"], 3)
        self.assertEqual(report["removed_count"], 1)
        self.assertTrue(report["truncated"])
        self.assertEqual(report["retention_ratio"], 0.75)

    def test_empty_input_retains_none(self) -> None:
        for empty_prompt in ("", "   \t\n  "):
            with self.subTest(empty_prompt=repr(empty_prompt)):
                report = example.check_token_budget(empty_prompt, 3)
                self.assertEqual(report["retained_tokens"], [])
                self.assertEqual(report["retained_count"], 0)
                self.assertEqual(report["removed_count"], 0)
                self.assertFalse(report["truncated"])
                self.assertEqual(report["retention_ratio"], 1.0)

    def test_zero_budget_boundary_retains_none_and_reports_all_removed(self) -> None:
        report = example.check_token_budget("one two", 0)
        self.assertEqual(report["retained_tokens"], [])
        self.assertEqual(report["removed_count"], 2)
        self.assertTrue(report["truncated"])
        self.assertEqual(report["retention_ratio"], 0.0)

    def test_negative_budget_and_invalid_inputs_fail(self) -> None:
        with self.assertRaisesRegex(example.BudgetValidationError, "negative"):
            example.check_token_budget("one two", -1)
        with self.assertRaises(example.BudgetValidationError):
            example.check_token_budget("one two", True)  # type: ignore[arg-type]
        with self.assertRaises(example.BudgetValidationError):
            example.check_token_budget(123, 3)  # type: ignore[arg-type]

    def test_three_controlled_configurations_comparison(self) -> None:
        comparison = example.compare_controlled_configs(
            example.DEFAULT_COMPARISON_CONFIGS
        )
        self.assertEqual(comparison["status"], "ok")
        self.assertEqual(len(comparison["comparisons"]), 3)
        by_name = {item["name"]: item for item in comparison["comparisons"]}
        self.assertEqual(by_name["tight_budget_2"]["retention_ratio"], 0.5)
        self.assertEqual(by_name["default_budget_3"]["retention_ratio"], 0.75)
        self.assertEqual(by_name["roomy_budget_6"]["retention_ratio"], 1.0)
        self.assertFalse(by_name["roomy_budget_6"]["truncated"])

    def test_cli_fresh_process_normal_and_failure_exit_codes(self) -> None:
        script = str(LAB_DIR / "example.py")

        ok_proc = subprocess.run(
            [sys.executable, script],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(ok_proc.returncode, 0)
        payload = json.loads(ok_proc.stdout)
        self.assertEqual(payload["retained_tokens"], ["one", "two", "three"])
        self.assertEqual(payload["removed_count"], 1)

        bad_proc = subprocess.run(
            [sys.executable, script, "--prompt", "one two", "--budget", "-5"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(bad_proc.returncode, 0)
        err_payload = json.loads(bad_proc.stderr)
        self.assertEqual(err_payload["status"], "error")


if __name__ == "__main__":
    unittest.main()
