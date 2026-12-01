"""Unit tests for the allowlisted action policy and boundary decisions."""
from __future__ import annotations

import unittest

from example import (
    DEFAULT_FIXTURE,
    SIMULATION_LABEL,
    StubExecutor,
    evaluate_action,
    evaluate_and_execute,
)


class AllowlistedActionPolicyTests(unittest.TestCase):
    def test_default_fixture_executes_only_smallest_valid_read(self) -> None:
        stub = StubExecutor()
        report = evaluate_and_execute(DEFAULT_FIXTURE, executor=stub)

        self.assertEqual(report["simulation_mode"], SIMULATION_LABEL)
        self.assertEqual(report["allowed_count"], 1)
        self.assertEqual(report["rejected_count"], 3)
        self.assertEqual(report["stub_executed_count"], 1)
        self.assertEqual(stub.calls, [{"tool": "read", "args": {"path": "a.txt"}}])

        by_case = {item["case"]: item for item in report["decisions"]}
        self.assertTrue(by_case["smallest_valid"]["allowed"])
        self.assertTrue(by_case["smallest_valid"]["executed"])
        self.assertEqual(by_case["smallest_valid"]["stub_output"], "SIMULATED_READ:a.txt")

        self.assertFalse(by_case["boundary_blank_path"]["allowed"])
        self.assertEqual(by_case["boundary_blank_path"]["reason"], "empty_path_boundary")
        self.assertFalse(by_case["boundary_blank_path"]["executed"])

        self.assertFalse(by_case["invalid_unknown_tool"]["allowed"])
        self.assertEqual(by_case["invalid_unknown_tool"]["reason"], "tool_not_allowlisted")
        self.assertFalse(by_case["invalid_unknown_tool"]["executed"])

        self.assertFalse(by_case["invalid_missing_argument"]["allowed"])
        self.assertEqual(
            by_case["invalid_missing_argument"]["reason"], "missing_required_argument"
        )
        self.assertFalse(by_case["invalid_missing_argument"]["executed"])

    def test_boundary_between_one_char_path_and_empty_or_traversal_paths(self) -> None:
        stub = StubExecutor()
        cases = [
            {"case": "min_valid_single_char", "tool": "read", "args": {"path": "a"}},
            {"case": "empty_string", "tool": "read", "args": {"path": ""}},
            {"case": "parent_traversal", "tool": "read", "args": {"path": "../secret.txt"}},
            {"case": "absolute_path", "tool": "read", "args": {"path": "/etc/passwd"}},
            {"case": "extra_arg", "tool": "read", "args": {"path": "a", "force": True}},
        ]
        report = evaluate_and_execute(cases, executor=stub)

        self.assertEqual(report["allowed_count"], 1)
        self.assertEqual(report["rejected_count"], 4)
        self.assertEqual(stub.calls, [{"tool": "read", "args": {"path": "a"}}])
        reasons = {item["case"]: item["reason"] for item in report["decisions"]}
        self.assertEqual(reasons["min_valid_single_char"], "valid_relative_path")
        self.assertEqual(reasons["empty_string"], "empty_path_boundary")
        self.assertEqual(reasons["parent_traversal"], "unsafe_path_boundary")
        self.assertEqual(reasons["absolute_path"], "unsafe_path_boundary")
        self.assertEqual(reasons["extra_arg"], "unexpected_argument")

    def test_malformed_action_inputs_raise_explicit_errors(self) -> None:
        with self.assertRaisesRegex(TypeError, "mapping"):
            evaluate_action("read a.txt")  # type: ignore[arg-type]
        with self.assertRaisesRegex(ValueError, "non-empty string"):
            evaluate_action({"tool": "", "args": {"path": "a.txt"}})
        with self.assertRaisesRegex(ValueError, "mapping 'args'"):
            evaluate_action({"tool": "read", "args": "a.txt"})
        with self.assertRaisesRegex(ValueError, "must not be empty"):
            evaluate_and_execute([])

    def test_deliberate_wrong_decision_fails_assertion(self) -> None:
        stub = StubExecutor()
        report = evaluate_and_execute(
            [{"tool": "delete", "args": {"path": "a.txt"}}], executor=stub
        )
        deliberate_wrong_allowed = True

        with self.assertRaises(AssertionError):
            self.assertEqual(report["decisions"][0]["allowed"], deliberate_wrong_allowed)
        self.assertEqual(stub.calls, [])


if __name__ == "__main__":
    unittest.main()
