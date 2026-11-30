"""Regression and decision-table tests for Lesson 01 applied lab r40-t057."""

from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import example  # noqa: E402


class StartupScenarioDecisionTests(unittest.TestCase):
    """Tests normal, boundary, missing-info, and deliberate-mismatch cases."""

    def test_published_three_scenarios_match_decision_table(self) -> None:
        report = example.check_decision_table(example.PUBLISHED_SCENARIOS)
        self.assertEqual(report["status"], "passed")
        self.assertTrue(report["simulated"])
        self.assertEqual(report["checked_count"], 3)

        by_kind = {item["kind"]: item for item in report["results"]}
        self.assertEqual(
            by_kind["normal"]["actual_decision"],
            "approve_with_human_oversight",
        )
        self.assertEqual(
            by_kind["boundary"]["actual_decision"],
            "escalate_do_not_auto_grade",
        )
        self.assertEqual(
            by_kind["missing_information"]["actual_decision"],
            "block_missing_information",
        )
        for item in report["results"]:
            self.assertTrue(item["matched"])
            self.assertTrue(item["rationale"].strip())

    def test_deliberate_decision_change_fails_checker(self) -> None:
        tampered = copy.deepcopy(example.PUBLISHED_SCENARIOS)
        tampered[1]["expected_decision"] = "approve_with_human_oversight"
        with self.assertRaisesRegex(
            example.DecisionTableError,
            "boundary_exact_grading_at_context_limit",
        ):
            example.check_decision_table(tampered)

    def test_boundary_no_human_review_on_non_math_escalates(self) -> None:
        facts = copy.deepcopy(example.PUBLISHED_SCENARIOS[0]["input_facts"])
        facts["human_review_available"] = False
        result = example.evaluate_startup_scenario(facts)
        self.assertEqual(result["decision"], "escalate_do_not_auto_grade")

    def test_missing_information_empty_task_type_blocks(self) -> None:
        facts = copy.deepcopy(example.PUBLISHED_SCENARIOS[0]["input_facts"])
        facts["task_type"] = "   "
        result = example.evaluate_startup_scenario(facts)
        self.assertEqual(result["decision"], "block_missing_information")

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
        self.assertEqual(payload["status"], "passed")
        self.assertEqual(payload["checked_count"], 3)

        tampered = copy.deepcopy(example.PUBLISHED_SCENARIOS)
        tampered[0]["expected_decision"] = "block_missing_information"
        with tempfile.TemporaryDirectory() as tmp_dir:
            bad_fixture = Path(tmp_dir) / "tampered.json"
            bad_fixture.write_text(json.dumps(tampered), encoding="utf-8")
            bad_proc = subprocess.run(
                [sys.executable, script, "--fixture", str(bad_fixture)],
                capture_output=True,
                text=True,
                check=False,
            )

        self.assertNotEqual(bad_proc.returncode, 0)
        err_payload = json.loads(bad_proc.stderr)
        self.assertEqual(err_payload["status"], "failed")


if __name__ == "__main__":
    unittest.main()
