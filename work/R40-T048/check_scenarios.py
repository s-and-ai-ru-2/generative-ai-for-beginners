"""Run fresh-process checks and save expected-versus-actual evidence."""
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
EXAMPLE_RELATIVE = Path("19-slm/applied-labs/r40-t048/example.py")
EXAMPLE = REPO_ROOT / EXAMPLE_RELATIVE
EVIDENCE_PATH = Path(__file__).resolve().parent / "check-results.json"
UNIT_COMMAND = [
    sys.executable,
    "-m",
    "unittest",
    "discover",
    "-s",
    "19-slm/applied-labs/r40-t048",
    "-p",
    "test_*.py",
]
EXPECTED_NORMAL: dict[str, Any] = {
    "budget": 3,
    "retained_tokens": ["one", "two", "three"],
    "removed_token_count": 1,
    "truncated": True,
    "tokenizer": "Whitespace splitting (teaching approximation; not the model's real tokenizer)",
    "states": [
        {
            "step": "tokenize",
            "tokens": ["one", "two", "three", "four"],
            "token_count": 4,
        },
        {
            "step": "apply_budget",
            "budget": 3,
            "retained_tokens": ["one", "two", "three"],
            "removed_tokens": ["four"],
            "removed_token_count": 1,
        },
        {"step": "report", "truncated": True},
    ],
}


def capture(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=REPO_ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


def parse_json(stdout: str) -> Any:
    try:
        return json.loads(stdout)
    except json.JSONDecodeError:
        return None


def main() -> int:
    records: list[dict[str, Any]] = []
    failures: list[str] = []

    unit_result = capture(UNIT_COMMAND)
    unit_text = unit_result.stdout + unit_result.stderr
    count_match = re.search(r"Ran (\d+) tests?", unit_text)
    test_count = int(count_match.group(1)) if count_match else 0
    records.append(
        {
            "name": "unittest_discovery",
            "input": {"command": UNIT_COMMAND},
            "expected": {"returncode": 0, "minimum_test_count": 1},
            "actual": {
                "returncode": unit_result.returncode,
                "test_count": test_count,
                "stdout": unit_result.stdout.strip(),
                "stderr": unit_result.stderr.strip(),
            },
        }
    )
    if unit_result.returncode != 0 or test_count < 1:
        failures.append("unit test discovery failed or found no tests")

    normal_command = [
        sys.executable,
        str(EXAMPLE_RELATIVE),
        "--prompt",
        "one two three four",
        "--budget",
        "3",
    ]
    normal_result = capture(normal_command)
    normal_report = parse_json(normal_result.stdout)
    records.append(
        {
            "name": "normal_budget_three",
            "input": {
                "prompt": "one two three four",
                "budget": 3,
                "command": normal_command,
            },
            "expected": {"returncode": 0, "report": EXPECTED_NORMAL},
            "actual": {
                "returncode": normal_result.returncode,
                "report": normal_report,
                "stdout": normal_result.stdout.strip(),
                "stderr": normal_result.stderr.strip(),
            },
        }
    )
    if normal_result.returncode != 0 or normal_report != EXPECTED_NORMAL:
        failures.append("normal budget fixture did not match its expected state trace")

    empty_command = [
        sys.executable,
        str(EXAMPLE_RELATIVE),
        "--prompt",
        "",
        "--budget",
        "3",
    ]
    empty_result = capture(empty_command)
    empty_report = parse_json(empty_result.stdout)
    expected_empty = {
        "budget": 3,
        "retained_tokens": [],
        "removed_token_count": 0,
        "truncated": False,
        "tokenizer": EXPECTED_NORMAL["tokenizer"],
        "states": [
            {"step": "tokenize", "tokens": [], "token_count": 0},
            {
                "step": "apply_budget",
                "budget": 3,
                "retained_tokens": [],
                "removed_tokens": [],
                "removed_token_count": 0,
            },
            {"step": "report", "truncated": False},
        ],
    }
    records.append(
        {
            "name": "empty_prompt_boundary",
            "input": {"prompt": "", "budget": 3, "command": empty_command},
            "expected": {"returncode": 0, "report": expected_empty},
            "actual": {
                "returncode": empty_result.returncode,
                "report": empty_report,
                "stdout": empty_result.stdout.strip(),
                "stderr": empty_result.stderr.strip(),
            },
        }
    )
    if empty_result.returncode != 0 or empty_report != expected_empty:
        failures.append("empty prompt did not match its expected boundary report")

    negative_command = [
        sys.executable,
        str(EXAMPLE_RELATIVE),
        "--prompt",
        "one",
        "--budget",
        "-1",
    ]
    negative_result = capture(negative_command)
    negative_stderr = negative_result.stderr.strip()
    records.append(
        {
            "name": "negative_budget_rejected",
            "input": {"prompt": "one", "budget": -1, "command": negative_command},
            "expected": {"nonzero_returncode": True, "stderr_contains": "non-negative"},
            "actual": {
                "returncode": negative_result.returncode,
                "stdout": negative_result.stdout.strip(),
                "stderr": negative_stderr,
            },
        }
    )
    if negative_result.returncode == 0 or "non-negative" not in negative_stderr:
        failures.append("negative budget was not rejected in a fresh process")

    wrong_test = (
        "import unittest\n"
        "class DeliberatelyWrongResult(unittest.TestCase):\n"
        "    def test_removed_count(self):\n"
        "        expected = 1\n"
        "        actual = 0\n"
        "        self.assertEqual(expected, actual)\n"
        "unittest.main()\n"
    )
    wrong_command = [sys.executable, "-c", wrong_test]
    wrong_result = capture(wrong_command)
    wrong_text = wrong_result.stdout + wrong_result.stderr
    wrong_count = re.search(r"Ran (\d+) tests?", wrong_text)
    wrong_test_count = int(wrong_count.group(1)) if wrong_count else 0
    records.append(
        {
            "name": "deliberately_wrong_result_fails",
            "input": {
                "expected_removed_token_count": 1,
                "deliberate_actual_removed_token_count": 0,
                "command": wrong_command,
            },
            "expected": {
                "nonzero_returncode": True,
                "test_count": 1,
                "stderr_contains": "FAILED (failures=1)",
            },
            "actual": {
                "returncode": wrong_result.returncode,
                "test_count": wrong_test_count,
                "stdout": wrong_result.stdout.strip(),
                "stderr": wrong_result.stderr.strip(),
            },
        }
    )
    if wrong_result.returncode == 0 or wrong_test_count != 1 or "FAILED (failures=1)" not in wrong_text:
        failures.append("deliberately wrong result did not fail the fresh-process test")

    lesson_text = (REPO_ROOT / "19-slm/README.md").read_text(encoding="utf-8")
    lab_text = (EXAMPLE.parent / "README.md").read_text(encoding="utf-8")
    match = re.search(r"```json\s*(.*?)\s*```", lab_text, flags=re.DOTALL)
    documented_report = parse_json(match.group(1)) if match else None
    docs_actual = {
        "lab_report_matches_example": documented_report == EXPECTED_NORMAL,
        "lesson_has_tracked_link": (
            "./applied-labs/r40-t048/README.md?WT.mc_id=academic-105485-koreyst"
            in lesson_text
        ),
        "both_have_exact_invocation": (
            "python3 19-slm/applied-labs/r40-t048/example.py --prompt \"one two three four\" --budget 3"
            in lesson_text
            and "python3 19-slm/applied-labs/r40-t048/example.py --prompt \"one two three four\" --budget 3"
            in lab_text
        ),
        "both_name_python_prerequisite": (
            "Python 3.9 or later" in lesson_text and "Python 3.9 or later" in lab_text
        ),
    }
    docs_expected = {
        "lab_report_matches_example": True,
        "lesson_has_tracked_link": True,
        "both_have_exact_invocation": True,
        "both_name_python_prerequisite": True,
    }
    records.append(
        {
            "name": "lesson_documentation_matches_example",
            "input": {
                "lesson_readme": "19-slm/README.md",
                "lab_readme": "19-slm/applied-labs/r40-t048/README.md",
            },
            "expected": docs_expected,
            "actual": docs_actual,
        }
    )
    if docs_actual != docs_expected:
        failures.append("lesson documentation does not match the example")

    evidence = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "tool_versions": {
            "python": sys.version,
            "implementation": platform.python_implementation(),
            "platform": platform.platform(),
        },
        "records": records,
        "failures": failures,
    }
    EVIDENCE_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(f"Saved scenario evidence to {EVIDENCE_PATH.relative_to(REPO_ROOT)}")
    if failures:
        for failure in failures:
            print(f"FAIL: {failure}", file=sys.stderr)
        return 1
    print(f"Passed {len(records)} fresh-process scenarios.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
