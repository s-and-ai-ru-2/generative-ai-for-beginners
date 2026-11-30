import copy
import unittest

from example import SCENARIOS, decide, evaluate_scenarios, verify_decision_table


class TextGenerationPreflightTests(unittest.TestCase):
    def test_published_normal_boundary_and_missing_cases(self):
        self.assertTrue(verify_decision_table())
        self.assertEqual(
            [row["decision"] for row in evaluate_scenarios()],
            ["send_request", "send_request", "ask_for_prompt"],
        )

    def test_boundary_at_output_limit_is_allowed(self):
        self.assertEqual(
            decide({"prompt": "Summarize.", "requested_output_tokens": 128, "max_output_tokens": 128}),
            "send_request",
        )

    def test_missing_prompt_requests_information(self):
        self.assertEqual(
            decide({"prompt": " ", "requested_output_tokens": 8, "max_output_tokens": 8}),
            "ask_for_prompt",
        )

    def test_invalid_output_limit_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "max_output_tokens"):
            decide({"prompt": "Hello", "requested_output_tokens": 2, "max_output_tokens": 0})

    def test_checker_rejects_a_deliberately_wrong_published_decision(self):
        changed = copy.deepcopy(SCENARIOS)
        changed[0]["expected_decision"] = "ask_for_prompt"
        self.assertFalse(verify_decision_table(changed))


if __name__ == "__main__":
    unittest.main()
