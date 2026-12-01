"""Run fresh-process regression scenarios and save their expected and actual results."""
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
EXAMPLE = REPO_ROOT / "18-fine-tuning/applied-labs/r40-t047/example.py"
EVIDENCE_PATH = Path(__file__).resolve().parent / "check-results.json"
UNIT_COMMAND = [
    sys.executable,
    "-m",
    "unittest",
    "discover",
    "-s",
    "18-fine-tuning/applied-labs/r40-t047",
    "-p",
    "test_*.py",
]
EXPECTED_REPORT = {
    "total_parameters": 120,
    "trainable_parameters": 20,
    "freeze_prefixes": ["encoder.", "decoder."],
    "matched_freeze_prefixes": ["encoder."],
    "unmatched_freeze_prefixes": ["decoder."],
}


def capture(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=REPO_ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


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
    if unit_result.returncode != 0:
        failures.append("unittest discovery returned a nonzero exit code")
    if test_count < 1:
        failures.append("unittest discovery did not report a nonzero test count")

    example_relative_path = EXAMPLE.relative_to(REPO_ROOT)
    normal_command = [sys.executable, str(example_relative_path)]
    normal_result = capture(normal_command)
    try:
        normal_report = json.loads(normal_result.stdout)
    except json.JSONDecodeError:
        normal_report = None
    records.append(
        {
            "name": "normal_worked_example",
            "input": {
                "manifest": [["encoder.weight", 100], ["head.weight", 20]],
                "freeze_prefixes": ["encoder.", "decoder."],
                "command": normal_command,
            },
            "expected": {"returncode": 0, "report": EXPECTED_REPORT},
            "actual": {
                "returncode": normal_result.returncode,
                "report": normal_report,
                "stdout": normal_result.stdout.strip(),
                "stderr": normal_result.stderr.strip(),
            },
        }
    )
    if normal_result.returncode != 0 or normal_report != EXPECTED_REPORT:
        failures.append("normal worked example did not match its expected report")

    lesson_readme = (REPO_ROOT / "18-fine-tuning/README.md").read_text(encoding="utf-8")
    lab_readme = (EXAMPLE.parent / "README.md").read_text(encoding="utf-8")

    def read_first_json_block(markdown: str) -> Any:
        match = re.search(r"```json\s*(.*?)\s*```", markdown, flags=re.DOTALL)
        if match is None:
            return None
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            return None

    documented_lesson_report = read_first_json_block(lesson_readme)
    documented_lab_report = read_first_json_block(lab_readme)
    documentation_actual = {
        "lesson_report": documented_lesson_report,
        "lab_report": documented_lab_report,
        "has_tracked_lesson_link": (
            "./applied-labs/r40-t047/README.md?WT.mc_id=academic-105485-koreyst"
            in lesson_readme
        ),
        "has_exact_invocation": (
            "python3 18-fine-tuning/applied-labs/r40-t047/example.py" in lesson_readme
            and "python3 18-fine-tuning/applied-labs/r40-t047/example.py" in lab_readme
        ),
        "states_standard_library_prerequisite": (
            "standard library" in lesson_readme and "standard library" in lab_readme
        ),
    }
    documentation_expected = {
        "lesson_report": EXPECTED_REPORT,
        "lab_report": EXPECTED_REPORT,
        "has_tracked_lesson_link": True,
        "has_exact_invocation": True,
        "states_standard_library_prerequisite": True,
    }
    records.append(
        {
            "name": "lesson_documentation_matches_example",
            "input": {
                "lesson_readme": "18-fine-tuning/README.md",
                "lab_readme": "18-fine-tuning/applied-labs/r40-t047/README.md",
            },
            "expected": documentation_expected,
            "actual": documentation_actual,
        }
    )
    if documentation_actual != documentation_expected:
        failures.append("lesson documentation does not match the example contract")

    boundary_program = (
        "import json, runpy\n"
        f"module = runpy.run_path({str(example_relative_path)!r})\n"
        "report = module['account_parameters']([], [])\n"
        "print(json.dumps({\n"
        "  'total_parameters': report.total_parameters,\n"
        "  'trainable_parameters': report.trainable_parameters,\n"
        "  'freeze_prefixes': list(report.freeze_prefixes),\n"
        "  'matched_freeze_prefixes': list(report.matched_freeze_prefixes),\n"
        "  'unmatched_freeze_prefixes': list(report.unmatched_freeze_prefixes),\n"
        "}))\n"
    )
    boundary_command = [sys.executable, "-c", boundary_program]
    boundary_result = capture(boundary_command)
    try:
        boundary_report = json.loads(boundary_result.stdout)
    except json.JSONDecodeError:
        boundary_report = None
    empty_report = {
        "total_parameters": 0,
        "trainable_parameters": 0,
        "freeze_prefixes": [],
        "matched_freeze_prefixes": [],
        "unmatched_freeze_prefixes": [],
    }
    records.append(
        {
            "name": "empty_manifest_boundary",
            "input": {"manifest": [], "freeze_prefixes": [], "command": boundary_command},
            "expected": {"returncode": 0, "report": empty_report},
            "actual": {
                "returncode": boundary_result.returncode,
                "report": boundary_report,
                "stdout": boundary_result.stdout.strip(),
                "stderr": boundary_result.stderr.strip(),
            },
        }
    )
    if boundary_result.returncode != 0 or boundary_report != empty_report:
        failures.append("empty-manifest boundary scenario did not match its expected report")

    invalid_program = (
        "import runpy\n"
        f"module = runpy.run_path({str(example_relative_path)!r})\n"
        "module['account_parameters']([('head.weight', -1)], [])\n"
    )
    invalid_command = [sys.executable, "-c", invalid_program]
    invalid_result = capture(invalid_command)
    invalid_stderr = invalid_result.stderr.strip()
    records.append(
        {
            "name": "negative_count_rejected",
            "input": {
                "manifest": [["head.weight", -1]],
                "freeze_prefixes": [],
                "command": invalid_command,
            },
            "expected": {"nonzero_returncode": True, "stderr_contains": "non-negative"},
            "actual": {
                "returncode": invalid_result.returncode,
                "stdout": invalid_result.stdout.strip(),
                "stderr": invalid_stderr,
            },
        }
    )
    if invalid_result.returncode == 0 or "non-negative" not in invalid_stderr:
        failures.append("invalid negative count was not rejected in a fresh process")

    wrong_result_program = (
        "import unittest\n"
        "class DeliberatelyWrongResult(unittest.TestCase):\n"
        "    def test_parameter_total_mismatch_fails(self):\n"
        "        expected = {'total_parameters': 120}\n"
        "        actual = {'total_parameters': 119}\n"
        "        self.assertEqual(expected, actual)\n"
        "unittest.main()\n"
    )
    wrong_result_command = [sys.executable, "-c", wrong_result_program]
    wrong_result = capture(wrong_result_command)
    wrong_result_text = wrong_result.stdout + wrong_result.stderr
    wrong_count_match = re.search(r"Ran (\d+) tests?", wrong_result_text)
    wrong_test_count = int(wrong_count_match.group(1)) if wrong_count_match else 0
    records.append(
        {
            "name": "deliberately_wrong_result_fails",
            "input": {
                "expected": {"total_parameters": 120},
                "deliberate_actual": {"total_parameters": 119},
                "command": wrong_result_command,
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
    if wrong_result.returncode == 0 or wrong_test_count != 1:
        failures.append("deliberately wrong result did not produce one failing test")
    if "FAILED (failures=1)" not in wrong_result_text:
        failures.append("deliberately wrong result did not report a test failure")

    evidence = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "tool_versions": {
            "python": sys.version,
            "implementation": platform.python_implementation(),
            "platform": platform.platform(),
            "unittest": f"standard library (Python {sys.version_info.major}.{sys.version_info.minor})",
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
