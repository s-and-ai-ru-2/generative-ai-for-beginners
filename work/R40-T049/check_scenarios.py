"""Run policy fixtures in fresh processes and save their expected/actual results."""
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
EXAMPLE_RELATIVE = Path(
    "03-using-generative-ai-responsibly/applied-labs/r40-t049/example.py"
)
EVIDENCE_PATH = Path(__file__).resolve().parent / "check-results.json"
UNIT_COMMAND = [
    sys.executable,
    "-m",
    "unittest",
    "discover",
    "-s",
    "03-using-generative-ai-responsibly/applied-labs/r40-t049",
    "-p",
    "test_*.py",
]
EXPECTED_SUMMARY = {
    "valid_read": "allowed",
    "unapproved_delete": "rejected",
    "read_missing_path": "rejected",
    "stub_call_count": 1,
}
EXPECTED_COMPARISON = [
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
]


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
    match = re.search(r"Ran (\d+) tests?", unit_text)
    test_count = int(match.group(1)) if match else 0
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

    example_path = str(EXAMPLE_RELATIVE)
    normal_command = [sys.executable, example_path]
    normal_result = capture(normal_command)
    normal_report = parse_json(normal_result.stdout)
    normal_actual = {
        "summary": normal_report.get("summary") if isinstance(normal_report, dict) else None,
        "configuration_comparison": (
            normal_report.get("configuration_comparison")
            if isinstance(normal_report, dict)
            else None
        ),
        "executor_calls": (
            normal_report.get("executor_calls") if isinstance(normal_report, dict) else None
        ),
    }
    normal_expected = {
        "summary": EXPECTED_SUMMARY,
        "configuration_comparison": EXPECTED_COMPARISON,
        "executor_calls": [
            {"tool": "read", "arguments": {"path": "docs/lesson.md"}}
        ],
    }
    records.append(
        {
            "name": "strict_policy_and_three_configuration_comparison",
            "input": {
                "actions": [
                    {"tool": "read", "arguments": {"path": "docs/lesson.md"}},
                    {"tool": "delete", "arguments": {"path": "docs/lesson.md"}},
                    {"tool": "read", "arguments": {}},
                ],
                "command": normal_command,
            },
            "expected": {"returncode": 0, "report": normal_expected},
            "actual": {
                "returncode": normal_result.returncode,
                "report": normal_actual,
                "stdout": normal_result.stdout.strip(),
                "stderr": normal_result.stderr.strip(),
            },
        }
    )
    if normal_result.returncode != 0 or normal_actual != normal_expected:
        failures.append("strict policy or configuration comparison did not match expected values")

    boundary_program = (
        "import json, runpy\n"
        f"module = runpy.run_path({example_path!r})\n"
        "result = module['evaluate_actions']([{'name':'traversal','tool':'read',"
        "'arguments':{'path':'../outside.md'}}], module['STRICT_POLICY'])\n"
        "print(json.dumps({'decision': result['decisions'][0]['status'],"
        "'reason': result['decisions'][0]['reason'], 'calls': result['executor_calls']}))\n"
    )
    boundary_command = [sys.executable, "-c", boundary_program]
    boundary_result = capture(boundary_command)
    boundary_actual = parse_json(boundary_result.stdout)
    boundary_expected = {
        "decision": "rejected",
        "reason": "unsafe_path:path",
        "calls": [],
    }
    records.append(
        {
            "name": "path_traversal_boundary",
            "input": {"path": "../outside.md", "command": boundary_command},
            "expected": {"returncode": 0, "report": boundary_expected},
            "actual": {
                "returncode": boundary_result.returncode,
                "report": boundary_actual,
                "stdout": boundary_result.stdout.strip(),
                "stderr": boundary_result.stderr.strip(),
            },
        }
    )
    if boundary_result.returncode != 0 or boundary_actual != boundary_expected:
        failures.append("unsafe path boundary was not rejected before stub execution")

    missing_program = (
        "import json, runpy\n"
        f"module = runpy.run_path({example_path!r})\n"
        "result = module['evaluate_actions']([{'name':'missing','tool':'read','arguments':{}}], "
        "module['STRICT_POLICY'])\n"
        "print(json.dumps({'decision': result['decisions'][0]['status'],"
        "'reason': result['decisions'][0]['reason'], 'calls': result['executor_calls']}))\n"
    )
    missing_command = [sys.executable, "-c", missing_program]
    missing_result = capture(missing_command)
    missing_actual = parse_json(missing_result.stdout)
    missing_expected = {
        "decision": "rejected",
        "reason": "missing_required_argument:path",
        "calls": [],
    }
    records.append(
        {
            "name": "missing_required_argument_failure",
            "input": {"arguments": {}, "command": missing_command},
            "expected": {"returncode": 0, "report": missing_expected},
            "actual": {
                "returncode": missing_result.returncode,
                "report": missing_actual,
                "stdout": missing_result.stdout.strip(),
                "stderr": missing_result.stderr.strip(),
            },
        }
    )
    if missing_result.returncode != 0 or missing_actual != missing_expected:
        failures.append("missing required argument was not rejected before stub execution")

    wrong_test = (
        "import unittest\n"
        "class DeliberatelyWrongResult(unittest.TestCase):\n"
        "    def test_policy_match_count(self):\n"
        "        self.assertEqual(3, 2)\n"
        "unittest.main()\n"
    )
    wrong_command = [sys.executable, "-c", wrong_test]
    wrong_result = capture(wrong_command)
    wrong_text = wrong_result.stdout + wrong_result.stderr
    wrong_match = re.search(r"Ran (\d+) tests?", wrong_text)
    wrong_test_count = int(wrong_match.group(1)) if wrong_match else 0
    records.append(
        {
            "name": "deliberately_wrong_result_fails",
            "input": {"expected_matches": 3, "deliberate_actual_matches": 2, "command": wrong_command},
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

    lesson_text = (REPO_ROOT / "03-using-generative-ai-responsibly/README.md").read_text(
        encoding="utf-8"
    )
    lab_text = (REPO_ROOT / EXAMPLE_RELATIVE.parent / "README.md").read_text(encoding="utf-8")
    json_match = re.search(r"```json\s*(.*?)\s*```", lab_text, flags=re.DOTALL)
    documented_summary = parse_json(json_match.group(1)) if json_match else None
    docs_actual = {
        "lab_summary_matches_example": documented_summary == {"summary": EXPECTED_SUMMARY},
        "lesson_has_tracked_link": (
            "./applied-labs/r40-t049/README.md?WT.mc_id=academic-105485-koreyst"
            in lesson_text
        ),
        "both_have_invocation": (
            "python3 03-using-generative-ai-responsibly/applied-labs/r40-t049/example.py"
            in lesson_text
            and "python3 03-using-generative-ai-responsibly/applied-labs/r40-t049/example.py"
            in lab_text
        ),
        "both_name_python_prerequisite": (
            "Python 3.9 or later" in lesson_text and "Python 3.9 or later" in lab_text
        ),
    }
    docs_expected = {
        "lab_summary_matches_example": True,
        "lesson_has_tracked_link": True,
        "both_have_invocation": True,
        "both_name_python_prerequisite": True,
    }
    records.append(
        {
            "name": "lesson_documentation_matches_example",
            "input": {
                "lesson_readme": "03-using-generative-ai-responsibly/README.md",
                "lab_readme": str(EXAMPLE_RELATIVE.parent / "README.md"),
            },
            "expected": docs_expected,
            "actual": docs_actual,
        }
    )
    if docs_actual != docs_expected:
        failures.append("lesson documentation does not match the example contract")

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
