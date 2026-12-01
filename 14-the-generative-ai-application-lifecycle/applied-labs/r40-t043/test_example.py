"""Unit tests for launch-configuration validation, redaction, and table comparison."""
from __future__ import annotations

import json
import unittest

from example import (
    DEFAULT_FIXTURES,
    EXPECTED_RESULT_TABLE,
    REDACTED_VALUE,
    SIMULATION_LABEL,
    compare_approaches,
    validate_launch_config,
)


class LaunchConfigValidationTests(unittest.TestCase):
    def test_valid_config_produces_redacted_summary_without_launching(self) -> None:
        secret = "sk-demo-secret-12345"
        summary = validate_launch_config(
            {
                "command": "python3",
                "args": ["-m", "http.server", "8000"],
                "env": {"AZURE_OPENAI_API_KEY": secret, "PORT": "8000"},
            }
        )

        self.assertTrue(summary["valid"])
        self.assertFalse(summary["launched"])
        self.assertEqual(summary["execution_mode"], SIMULATION_LABEL)
        self.assertEqual(summary["env_keys"], ["AZURE_OPENAI_API_KEY", "PORT"])
        self.assertEqual(
            summary["redacted_env"],
            {"AZURE_OPENAI_API_KEY": REDACTED_VALUE, "PORT": REDACTED_VALUE},
        )
        serialized = json.dumps(summary)
        self.assertNotIn(secret, serialized)
        self.assertNotIn("8000", json.dumps(summary["redacted_env"]))

    def test_missing_command_and_string_args_fail_explicitly(self) -> None:
        missing_cmd = validate_launch_config({"args": ["-m", "http.server"], "env": {}})
        self.assertFalse(missing_cmd["valid"])
        self.assertEqual(missing_cmd["reason"], "missing_command")
        self.assertFalse(missing_cmd["launched"])

        string_args = validate_launch_config(
            {"command": "python3", "args": "-m http.server", "env": {}}
        )
        self.assertFalse(string_args["valid"])
        self.assertEqual(string_args["reason"], "args_must_be_array_not_string")
        self.assertFalse(string_args["launched"])

    def test_invalid_env_key_or_non_string_env_value_fails(self) -> None:
        bad_key = validate_launch_config(
            {"command": "python3", "args": [], "env": {"123-BAD": "val"}}
        )
        self.assertFalse(bad_key["valid"])
        self.assertEqual(bad_key["reason"], "invalid_env_key")

        bad_val = validate_launch_config(
            {"command": "python3", "args": [], "env": {"PORT": 8000}}
        )
        self.assertFalse(bad_val["valid"])
        self.assertEqual(bad_val["reason"], "invalid_env_value")

    def test_direct_validation_matches_expected_result_table_for_all_fixtures(self) -> None:
        report = compare_approaches(DEFAULT_FIXTURES, EXPECTED_RESULT_TABLE)

        self.assertTrue(report["all_match"])
        self.assertEqual(len(report["comparisons"]), len(DEFAULT_FIXTURES))
        for item in report["comparisons"]:
            self.assertTrue(item["matches_table"], msg=f"mismatch for {item['case']}")

    def test_deliberate_wrong_table_entry_causes_mismatch_and_fails(self) -> None:
        altered_table = {
            key: dict(value) for key, value in EXPECTED_RESULT_TABLE.items()
        }
        altered_table["invalid_string_args"]["valid"] = True
        report = compare_approaches(DEFAULT_FIXTURES, altered_table)

        self.assertFalse(report["all_match"])
        with self.assertRaises(AssertionError):
            self.assertTrue(report["all_match"])

    def test_non_mapping_config_raises_type_error(self) -> None:
        with self.assertRaisesRegex(TypeError, "mapping"):
            validate_launch_config(["python3"])  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
