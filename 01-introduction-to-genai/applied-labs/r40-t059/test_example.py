"""Unit tests for Lesson 01 applied lab r40-t059."""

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


class StartupScenarioAndRecoveryTests(unittest.TestCase):
    """Covers decision table, deliberate mismatch, invalid error, and recovery."""

    def test_published_three_scenarios_match_decision_table(self) -> None:
        report = example.check_decision_table(example.PUBLISHED_SCENARIOS)
        self.assertEqual(report["status"], "passed")
        self.assertTrue(report["simulated"])
        self.assertEqual(report["checked_count"], 3)

        by_kind = {item["kind"]: item for item in report["results"]}
        self.assertEqual(
            by_kind["normal"]["actual_decision"],
            "allow_with_educator_review",
        )
        self.assertEqual(
            by_kind["boundary"]["actual_decision"],
            "require_review_and_reduce_prompt",
        )
        self.assertEqual(
            by_kind["missing_information"]["actual_decision"],
            "reject_missing_data",
        )

    def test_deliberate_decision_change_fails_checker(self) -> None:
        tampered = copy.deepcopy(example.PUBLISHED_SCENARIOS)
        tampered[2]["expected_decision"] = "allow_with_educator_review"
        with self.assertRaisesRegex(
            example.DecisionTableError,
            "missing_info_no_audience_or_review",
        ):
            example.check_decision_table(tampered)

    def test_invalid_input_error_and_recovery_on_next_valid_input(self) -> None:
        recovery = example.process_batch_with_recovery(
            example.INVALID_THEN_VALID_STREAM
        )
        self.assertEqual(recovery["status"], "recovered")
        self.assertEqual(recovery["error_count"], 1)
        self.assertEqual(recovery["recovered_count"], 1)
        self.assertEqual(len(recovery["outcomes"]), 2)

        first, second = recovery["outcomes"]
        self.assertEqual(first["status"], "error_handled")
        self.assertIn("prompt_tokens", first["error"])
        self.assertIn("-10", first["error"])

        self.assertEqual(second["status"], "ok")
        self.assertEqual(second["decision"], "allow_with_educator_review")

    def test_strict_evaluation_rejects_invalid_temperature(self) -> None:
        bad_facts = copy.deepcopy(example.PUBLISHED_SCENARIOS[0]["input_facts"])
        bad_facts["temperature"] = 3.5
        with self.assertRaisesRegex(example.InvalidScenarioError, "temperature"):
            example.evaluate_startup_request(bad_facts, strict=True) if hasattr(
                example, "evaluate_startup_request"
            ) else example.evaluate_startup_scenario(bad_facts, strict=True)

    def test_cli_fresh_process_normal_recovery_and_failure_exit_codes(self) -> None:
        script = str(LAB_DIR / "example.py")

        ok_proc = subprocess.run(
            [sys.executable, script],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(ok_proc.returncode, 0)
        self.assertEqual(json.loads(ok_proc.stdout)["status"], "passed")

        rec_proc = subprocess.run(
            [sys.executable, script, "--recovery-demo"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(rec_proc.returncode, 0)
        rec_payload = json.loads(rec_proc.stdout)
        self.assertEqual(rec_payload["status"], "recovered")
        self.assertEqual(rec_payload["recovered_count"], 1)

        tampered = copy.deepcopy(example.PUBLISHED_SCENARIOS)
        tampered[0]["expected_decision"] = "reject_missing_data"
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
        self.assertEqual(json.loads(bad_proc.stderr)["status"], "failed")


if __name__ == "__main__":
    unittest.main()
