"""Tests for the allowlist and argument-schema policy example."""
import unittest

from example import (
    EVALUATION_ACTIONS,
    STRICT_POLICY,
    compare_configurations,
    evaluate_actions,
    is_safe_relative_path,
)


class AllowlistedActionPolicyTests(unittest.TestCase):
    def test_valid_read_passes_and_is_recorded_by_stub(self) -> None:
        result = evaluate_actions([EVALUATION_ACTIONS[0]], STRICT_POLICY)

        self.assertEqual(result["decisions"][0]["status"], "allowed")
        self.assertEqual(
            result["executor_calls"],
            [{"tool": "read", "arguments": {"path": "docs/lesson.md"}}],
        )

    def test_unapproved_delete_is_rejected_before_schema_check(self) -> None:
        result = evaluate_actions([EVALUATION_ACTIONS[1]], STRICT_POLICY)
        decision = result["decisions"][0]

        self.assertEqual(decision["status"], "rejected")
        self.assertEqual(decision["reason"], "tool_not_allowlisted")
        self.assertEqual(decision["trace"][1]["step"], "allowlist")
        self.assertEqual(decision["trace"][1]["result"], "reject")
        self.assertEqual(decision["trace"][-1], {"step": "executor", "result": "not_called"})
        self.assertEqual(result["executor_calls"], [])

    def test_missing_required_path_is_rejected_before_execution(self) -> None:
        result = evaluate_actions([EVALUATION_ACTIONS[2]], STRICT_POLICY)
        decision = result["decisions"][0]

        self.assertEqual(decision["status"], "rejected")
        self.assertEqual(decision["reason"], "missing_required_argument:path")
        self.assertEqual(decision["trace"][-1], {"step": "executor", "result": "not_called"})
        self.assertEqual(result["executor_calls"], [])

    def test_unsafe_relative_paths_are_rejected(self) -> None:
        self.assertTrue(is_safe_relative_path("docs/lesson.md"))
        self.assertFalse(is_safe_relative_path("../outside.md"))
        self.assertFalse(is_safe_relative_path(r"..\outside.md"))
        self.assertFalse(is_safe_relative_path("/etc/passwd"))

    def test_strict_policy_never_dispatches_a_rejected_action(self) -> None:
        result = evaluate_actions(list(EVALUATION_ACTIONS), STRICT_POLICY)
        allowed_names = {
            decision["name"]
            for decision in result["decisions"]
            if decision["status"] == "allowed"
        }
        self.assertEqual(allowed_names, {"valid_read"})
        self.assertEqual(len(result["executor_calls"]), 1)

    def test_three_policy_configurations_show_gate_tradeoff(self) -> None:
        comparison = compare_configurations()

        self.assertEqual(
            comparison,
            [
                {
                    "configuration": "allowlist_and_schema",
                    "policy_matches": 3,
                    "actions_evaluated": 3,
                    "policy_match_ratio": 1.0,
                    "gate_evaluations": 5,
                    "stub_call_count": 1,
                },
                {
                    "configuration": "allowlist_only",
                    "policy_matches": 2,
                    "actions_evaluated": 3,
                    "policy_match_ratio": 0.67,
                    "gate_evaluations": 3,
                    "stub_call_count": 2,
                },
                {
                    "configuration": "schema_only",
                    "policy_matches": 2,
                    "actions_evaluated": 3,
                    "policy_match_ratio": 0.67,
                    "gate_evaluations": 3,
                    "stub_call_count": 2,
                },
            ],
        )

    def test_deliberately_wrong_result_fails_an_assertion(self) -> None:
        actual = compare_configurations()[0]["policy_matches"]
        deliberately_wrong = actual - 1

        with self.assertRaises(AssertionError):
            self.assertEqual(deliberately_wrong, actual)


if __name__ == "__main__":
    unittest.main()
