import copy
import unittest

from example import SCENARIOS, preflight, verify_scenarios


class PromptBudgetPreflightTests(unittest.TestCase):
    def test_three_token_budget_reports_retention_and_truncation(self):
        result = preflight("one two three four", 3)
        self.assertEqual(result["retained_tokens"], ["one", "two", "three"])
        self.assertEqual(result["removed_token_count"], 1)
        self.assertTrue(result["truncated"])

    def test_empty_input_retains_no_tokens(self):
        result = preflight("", 3)
        self.assertEqual(result["retained_tokens"], [])
        self.assertEqual(result["removed_token_count"], 0)
        self.assertFalse(result["truncated"])

    def test_negative_budget_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "non-negative integer"):
            preflight("one", -1)

    def test_missing_prompt_is_reported_and_valid_input_recovers(self):
        with self.assertRaisesRegex(ValueError, "prompt must be a string"):
            preflight(None, 3)
        self.assertEqual(preflight("one two", 3)["retained_tokens"], ["one", "two"])

    def test_published_table_and_deliberately_wrong_result(self):
        self.assertTrue(verify_scenarios())
        changed = copy.deepcopy(SCENARIOS)
        changed[0]["expected_retained_tokens"] = ["one", "two", "four"]
        self.assertFalse(verify_scenarios(changed))


if __name__ == "__main__":
    unittest.main()
