"""Run fresh-process checks and save reproducible task evidence."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
EXAMPLE = REPO_ROOT / "19-slm/applied-labs/r40-t046/example.py"
EVIDENCE_PATH = Path(__file__).resolve().parent / "check-results.json"
UNIT_COMMAND = [
    sys.executable,
    "-m",
    "unittest",
    "discover",
    "-s",
    "19-slm/applied-labs/r40-t046",
    "-p",
    "test_*.py",
]


def capture(command: list[str], cwd: Path = REPO_ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=cwd, text=True, capture_output=True, check=False)


def ensure(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    records: list[dict[str, Any]] = []
    failures: list[str] = []
    evidence: dict[str, Any] = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "tool_versions": {
            "python": sys.version,
            "implementation": platform.python_implementation(),
            "platform": platform.platform(),
        },
        "records": records,
    }

    unit_result = capture(UNIT_COMMAND)
    match = re.search(r"Ran (\d+) tests?", unit_result.stderr + unit_result.stdout)
    test_count = int(match.group(1)) if match else 0
    unit_actual = {
        "returncode": unit_result.returncode,
        "test_count": test_count,
        "stdout": unit_result.stdout.strip(),
        "stderr": unit_result.stderr.strip(),
    }
    unit_expected = {"returncode": 0, "minimum_test_count": 1}
    records.append(
        {
            "name": "unit_test_discovery",
            "input": {"command": UNIT_COMMAND},
            "expected": unit_expected,
            "actual": unit_actual,
        }
    )
    ensure(unit_result.returncode == 0, "unit test command returned nonzero", failures)
    ensure(test_count > 0, "unittest reported no tests", failures)

    fixtures = [
        {
            "name": "normal_budget_three",
            "prompt": "one two three four",
            "budget": 3,
            "expected_returncode": 0,
            "expected_report": {
                "budget": 3,
                "retained_tokens": ["one", "two", "three"],
                "removed_token_count": 1,
                "truncated": True,
                "tokenizer": "Whitespace splitting (teaching approximation; not the model's real tokenizer)",
            },
        },
        {
            "name": "empty_prompt",
            "prompt": "",
            "budget": 3,
            "expected_returncode": 0,
            "expected_report": {
                "budget": 3,
                "retained_tokens": [],
                "removed_token_count": 0,
                "truncated": False,
                "tokenizer": "Whitespace splitting (teaching approximation; not the model's real tokenizer)",
            },
        },
        {
            "name": "zero_budget_boundary",
            "prompt": "one two",
            "budget": 0,
            "expected_returncode": 0,
            "expected_report": {
                "budget": 0,
                "retained_tokens": [],
                "removed_token_count": 2,
                "truncated": True,
                "tokenizer": "Whitespace splitting (teaching approximation; not the model's real tokenizer)",
            },
        },
    ]

    for fixture in fixtures:
        result = capture(
            [
                sys.executable,
                str(EXAMPLE),
                "--budget",
                str(fixture["budget"]),
                "--prompt",
                fixture["prompt"],
            ]
        )
        try:
            actual_report = json.loads(result.stdout)
        except json.JSONDecodeError:
            actual_report = None
        actual = {
            "returncode": result.returncode,
            "report": actual_report,
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip(),
        }
        expected = {
            "returncode": fixture["expected_returncode"],
            "report": fixture["expected_report"],
        }
        records.append(
            {
                "name": fixture["name"],
                "input": {
                    "prompt": fixture["prompt"],
                    "budget": fixture["budget"],
                    "command": [
                        sys.executable,
                        str(EXAMPLE),
                        "--budget",
                        str(fixture["budget"]),
                        "--prompt",
                        fixture["prompt"],
                    ],
                },
                "expected": expected,
                "actual": actual,
            }
        )
        ensure(result.returncode == fixture["expected_returncode"], f"{fixture['name']}: wrong exit code", failures)
        ensure(actual_report == fixture["expected_report"], f"{fixture['name']}: report mismatch", failures)

    negative_result = capture(
        [sys.executable, str(EXAMPLE), "--budget", "-1", "--prompt", "one"]
    )
    negative_actual = {
        "returncode": negative_result.returncode,
        "stdout": negative_result.stdout.strip(),
        "stderr": negative_result.stderr.strip(),
    }
    records.append(
        {
            "name": "negative_budget_rejected",
            "input": {
                "prompt": "one",
                "budget": -1,
                "command": [
                    sys.executable,
                    str(EXAMPLE),
                    "--budget",
                    "-1",
                    "--prompt",
                    "one",
                ],
            },
            "expected": {"nonzero_returncode": True, "stderr_contains": "non-negative"},
            "actual": negative_actual,
        }
    )
    ensure(negative_result.returncode != 0, "negative budget unexpectedly succeeded", failures)
    ensure(
        "non-negative" in negative_result.stderr,
        "negative budget did not explain the validation error",
        failures,
    )

    mutation_code = """import unittest

class DeliberateWrongResult(unittest.TestCase):
    def test_removed_token_count(self):
        expected = {"removed_token_count": 1}
        actual = {"removed_token_count": 0}
        self.assertEqual(expected, actual)

unittest.main()
"""
    mutation_result = capture([sys.executable, "-c", mutation_code])
    mutation_actual = {
        "returncode": mutation_result.returncode,
        "stderr": mutation_result.stderr.strip(),
    }
    records.append(
        {
            "name": "deliberately_wrong_result_fails_assertion",
            "input": {"expected_removed_token_count": 1, "deliberate_actual_removed_token_count": 0},
            "expected": {
                "nonzero_returncode": True,
                "test_count": 1,
                "stderr_contains": "FAILED (failures=1)",
            },
            "actual": mutation_actual,
        }
    )
    ensure(mutation_result.returncode != 0, "deliberately wrong result passed the assertion", failures)
    ensure("Ran 1 test" in mutation_result.stderr, "wrong-result probe did not run a unittest", failures)
    ensure(
        "FAILED (failures=1)" in mutation_result.stderr,
        "wrong-result probe was not reported as a test failure",
        failures,
    )

    evidence["failures"] = failures
    EVIDENCE_PATH.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    if failures:
        for failure in failures:
            print(f"FAIL: {failure}", file=sys.stderr)
        print(f"Evidence written to {EVIDENCE_PATH}", file=sys.stderr)
        return 1

    print(f"All checks passed; evidence written to {EVIDENCE_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
