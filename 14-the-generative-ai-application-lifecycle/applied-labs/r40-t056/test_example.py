"""Unit tests for Lesson 14 applied lab r40-t056."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import example  # noqa: E402


class LaunchConfigValidationTests(unittest.TestCase):
    """Covers normal, boundary, failure, and before/after equivalence cases."""

    def test_valid_fixture_produces_redacted_summary_without_launch(self) -> None:
        with mock.patch("subprocess.Popen") as popen_mock, mock.patch(
            "subprocess.run"
        ) as run_mock, mock.patch("os.system") as system_mock:
            summary = example.validate_launch_config(example.DEFAULT_FIXTURE)

        popen_mock.assert_not_called()
        run_mock.assert_not_called()
        system_mock.assert_not_called()

        self.assertEqual(summary["status"], "valid")
        self.assertFalse(summary["launched"])
        self.assertEqual(summary["command"], "python3")
        self.assertEqual(summary["args"], ["-m", "http.server", "8080"])
        self.assertEqual(
            summary["env_keys"],
            ["LOCAL_MODEL_ENDPOINT", "MODEL_API_KEY"],
        )
        self.assertEqual(
            summary["env"],
            {
                "LOCAL_MODEL_ENDPOINT": "***REDACTED***",
                "MODEL_API_KEY": "***REDACTED***",
            },
        )
        serialized = json.dumps(summary)
        represented = repr(summary)
        for secret in ("demo-secret-key-not-real", "http://127.0.0.1:8080/v1"):
            self.assertNotIn(secret, serialized)
            self.assertNotIn(secret, represented)

    def test_boundary_empty_args_and_omitted_env_succeed(self) -> None:
        config = {"command": "uvicorn", "args": []}
        summary = example.validate_launch_config(config)
        self.assertEqual(summary["command"], "uvicorn")
        self.assertEqual(summary["args"], [])
        self.assertEqual(summary["env"], {})
        self.assertEqual(summary["env_keys"], [])
        self.assertFalse(summary["launched"])

    def test_missing_and_empty_command_fail(self) -> None:
        for bad_config in [
            {"args": ["--port", "8080"], "env_keys": [], "env": {}},
            {"command": "", "args": ["--port", "8080"], "env_keys": [], "env": {}},
            {"command": "   ", "args": ["--port", "8080"], "env_keys": [], "env": {}},
            {"command": None, "args": ["--port", "8080"], "env_keys": [], "env": {}},
        ]:
            with self.subTest(bad_config=bad_config):
                with self.assertRaises(example.ConfigValidationError):
                    example.validate_launch_config(bad_config)

    def test_single_string_args_fails(self) -> None:
        bad_config = {
            "command": "python3",
            "args": "-m http.server 8080",
            "env_keys": ["MODEL_API_KEY"],
            "env": {"MODEL_API_KEY": "super-secret-value"},
        }
        with self.assertRaisesRegex(
            example.ConfigValidationError, "not a single string"
        ) as ctx:
            example.validate_launch_config(bad_config)
        self.assertNotIn("super-secret-value", str(ctx.exception))

    def test_non_string_arg_item_or_bad_env_fails(self) -> None:
        with self.assertRaises(example.ConfigValidationError):
            example.validate_launch_config(
                {"command": "python3", "args": [8080], "env_keys": [], "env": {}}
            )
        with self.assertRaises(example.ConfigValidationError):
            example.validate_launch_config(
                {
                    "command": "python3",
                    "args": [],
                    "env_keys": ["KEY"],
                    "env": ["KEY=VAL"],
                }
            )

    def test_missing_env_key_fails_without_leaking_other_secrets(self) -> None:
        bad_config = {
            "command": "python3",
            "args": ["-m", "http.server"],
            "env_keys": ["LOCAL_MODEL_ENDPOINT", "MODEL_API_KEY"],
            "env": {"LOCAL_MODEL_ENDPOINT": "http://127.0.0.1:8080/v1"},
        }
        with self.assertRaisesRegex(
            example.ConfigValidationError, "Missing required environment variable"
        ) as ctx:
            example.validate_launch_config(bad_config)
        self.assertIn("MODEL_API_KEY", str(ctx.exception))
        self.assertNotIn("http://127.0.0.1:8080/v1", str(ctx.exception))

    def test_extra_unnamed_env_key_is_rejected_without_leaking_secret(self) -> None:
        bad_config = {
            "command": "python3",
            "args": [],
            "env_keys": ["LOCAL_MODEL_ENDPOINT"],
            "env": {
                "LOCAL_MODEL_ENDPOINT": "http://127.0.0.1:8080/v1",
                "UNDECLARED_SECRET": "top-secret-token-value",
            },
        }
        with self.assertRaisesRegex(
            example.ConfigValidationError, "Unexpected unnamed environment variable"
        ) as ctx:
            example.validate_launch_config(bad_config)
        self.assertIn("UNDECLARED_SECRET", str(ctx.exception))
        self.assertNotIn("top-secret-token-value", str(ctx.exception))
        self.assertNotIn("http://127.0.0.1:8080/v1", str(ctx.exception))

    def test_extracted_redact_env_responsibility(self) -> None:
        redacted, keys = example.redact_env(
            {"Z_KEY": "secret-z", "A_KEY": "secret-a"},
            ["Z_KEY", "A_KEY"],
        )
        self.assertEqual(keys, ["A_KEY", "Z_KEY"])
        self.assertEqual(
            redacted,
            {"A_KEY": "***REDACTED***", "Z_KEY": "***REDACTED***"},
        )
        serialized = json.dumps(redacted)
        self.assertNotIn("secret-z", serialized)
        self.assertNotIn("secret-a", serialized)

    def test_before_after_equivalence_on_shared_fixtures(self) -> None:
        valid_cases = [
            example.DEFAULT_FIXTURE,
            {"command": "  python3  ", "args": []},
            {
                "command": "llama-server",
                "args": ["--port", "8000"],
                "env_keys": ["K"],
                "env": {"K": "V"},
            },
        ]
        for case in valid_cases:
            with self.subTest(case=case):
                self.assertEqual(
                    example.validate_launch_config_baseline(case),
                    example.validate_launch_config(case),
                )

        invalid_cases = [
            {"args": ["-m", "http.server"]},
            {"command": "python3", "args": "-m http.server"},
            {
                "command": "python3",
                "args": [],
                "env_keys": ["REQUIRED_KEY"],
                "env": {},
            },
            {
                "command": "python3",
                "args": [],
                "env_keys": [],
                "env": {"EXTRA_KEY": "secret"},
            },
        ]
        for case in invalid_cases:
            with self.subTest(invalid_case=case):
                with self.assertRaises(example.ConfigValidationError) as base_ctx:
                    example.validate_launch_config_baseline(case)
                with self.assertRaises(example.ConfigValidationError) as ref_ctx:
                    example.validate_launch_config(case)
                self.assertEqual(str(base_ctx.exception), str(ref_ctx.exception))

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
        self.assertEqual(payload["status"], "valid")
        self.assertFalse(payload["launched"])
        self.assertEqual(payload["env"]["MODEL_API_KEY"], "***REDACTED***")

        bad_proc = subprocess.run(
            [
                sys.executable,
                script,
                "--json",
                json.dumps({"command": "python3", "args": "--port 8080"}),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(bad_proc.returncode, 0)
        err_payload = json.loads(bad_proc.stderr)
        self.assertEqual(err_payload["status"], "error")


if __name__ == "__main__":
    unittest.main()
