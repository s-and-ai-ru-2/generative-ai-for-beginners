"""Run retrieval scenarios in fresh processes and save evidence."""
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
    "15-rag-and-vector-databases/applied-labs/r40-t050/example.py"
)
EVIDENCE_PATH = Path(__file__).resolve().parent / "check-results.json"
UNIT_COMMAND = [
    sys.executable,
    "-m",
    "unittest",
    "discover",
    "-s",
    "15-rag-and-vector-databases/applied-labs/r40-t050",
    "-p",
    "test_*.py",
]
EXPECTED_NORMAL = {
    "query": "red apple",
    "matches": [
        {"document_id": "A", "score": 2},
        {"document_id": "B", "score": 1},
    ],
    "retriever": "Lowercase word-set overlap (lexical test double)",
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

    example_path = str(EXAMPLE_RELATIVE)
    normal_command = [sys.executable, example_path, "--query", "red apple"]
    normal_result = capture(normal_command)
    normal_report = parse_json(normal_result.stdout)
    records.append(
        {
            "name": "normal_red_apple_query",
            "input": {
                "documents": [
                    ["A", "red apple"],
                    ["B", "green apple"],
                    ["C", "blue sky"],
                ],
                "query": "red apple",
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
        failures.append("red apple query did not match expected ranked source IDs")

    boundary_command = [sys.executable, example_path, "--query", "ocean"]
    boundary_result = capture(boundary_command)
    boundary_report = parse_json(boundary_result.stdout)
    expected_boundary = {
        "query": "ocean",
        "matches": [],
        "retriever": "Lowercase word-set overlap (lexical test double)",
    }
    records.append(
        {
            "name": "zero_overlap_boundary",
            "input": {"query": "ocean", "command": boundary_command},
            "expected": {"returncode": 0, "report": expected_boundary},
            "actual": {
                "returncode": boundary_result.returncode,
                "report": boundary_report,
                "stdout": boundary_result.stdout.strip(),
                "stderr": boundary_result.stderr.strip(),
            },
        }
    )
    if boundary_result.returncode != 0 or boundary_report != expected_boundary:
        failures.append("zero-overlap query did not return an empty match list")

    gap_command = [sys.executable, example_path, "--query", "orchard"]
    gap_result = capture(gap_command)
    gap_report = parse_json(gap_result.stdout)
    expected_gap = {
        "query": "orchard",
        "matches": [],
        "retriever": "Lowercase word-set overlap (lexical test double)",
    }
    records.append(
        {
            "name": "lexical_gap_diagnosis",
            "input": {"query": "orchard", "command": gap_command},
            "expected": {"returncode": 0, "report": expected_gap},
            "actual": {
                "returncode": gap_result.returncode,
                "report": gap_report,
                "stdout": gap_result.stdout.strip(),
                "stderr": gap_result.stderr.strip(),
            },
        }
    )
    if gap_result.returncode != 0 or gap_report != expected_gap:
        failures.append("lexical-gap diagnosis did not report no matches")

    invalid_program = (
        "import runpy\n"
        f"module = runpy.run_path({example_path!r})\n"
        "module['retrieve'](None)\n"
    )
    invalid_command = [sys.executable, "-c", invalid_program]
    invalid_result = capture(invalid_command)
    invalid_stderr = invalid_result.stderr.strip()
    records.append(
        {
            "name": "invalid_query_rejected",
            "input": {"query": None, "command": invalid_command},
            "expected": {"nonzero_returncode": True, "stderr_contains": "query must be a string"},
            "actual": {
                "returncode": invalid_result.returncode,
                "stdout": invalid_result.stdout.strip(),
                "stderr": invalid_stderr,
            },
        }
    )
    if invalid_result.returncode == 0 or "query must be a string" not in invalid_stderr:
        failures.append("invalid query was not rejected in a fresh process")

    wrong_test = (
        "import unittest\n"
        "class DeliberatelyWrongPrediction(unittest.TestCase):\n"
        "    def test_tie_order(self):\n"
        "        expected = ['A', 'B']\n"
        "        actual = ['B', 'A']\n"
        "        self.assertEqual(expected, actual)\n"
        "unittest.main()\n"
    )
    wrong_command = [sys.executable, "-c", wrong_test]
    wrong_result = capture(wrong_command)
    wrong_text = wrong_result.stdout + wrong_result.stderr
    wrong_match = re.search(r"Ran (\d+) tests?", wrong_text)
    wrong_test_count = int(wrong_match.group(1)) if wrong_match else 0
    records.append(
        {
            "name": "deliberately_wrong_prediction_fails",
            "input": {"expected_ids": ["A", "B"], "deliberate_actual_ids": ["B", "A"], "command": wrong_command},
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
        failures.append("deliberately wrong prediction did not fail the fresh-process test")

    lesson_text = (REPO_ROOT / "15-rag-and-vector-databases/README.md").read_text(
        encoding="utf-8"
    )
    lab_text = (REPO_ROOT / EXAMPLE_RELATIVE.parent / "README.md").read_text(encoding="utf-8")
    json_match = re.search(r"```json\s*(.*?)\s*```", lab_text, flags=re.DOTALL)
    documented_report = parse_json(json_match.group(1)) if json_match else None
    docs_actual = {
        "lab_output_matches_example": documented_report == EXPECTED_NORMAL,
        "lesson_has_tracked_link": (
            "./applied-labs/r40-t050/README.md?WT.mc_id=academic-105485-koreyst"
            in lesson_text
        ),
        "both_have_exact_invocation": (
            "python3 15-rag-and-vector-databases/applied-labs/r40-t050/example.py --query \"red apple\""
            in lesson_text
            and "python3 15-rag-and-vector-databases/applied-labs/r40-t050/example.py --query \"red apple\""
            in lab_text
        ),
        "both_name_python_prerequisite": (
            "Python 3.9 or later" in lesson_text and "Python 3.9 or later" in lab_text
        ),
        "applied_questions_name_executable_checks": all(
            test_name in lab_text
            for test_name in (
                "test_predict_apple_tie_breaks_by_document_id",
                "test_diagnose_lexical_gap_returns_no_semantic_guess",
                "test_zero_overlap_boundary_excludes_all_documents",
            )
        ),
    }
    docs_expected = {
        "lab_output_matches_example": True,
        "lesson_has_tracked_link": True,
        "both_have_exact_invocation": True,
        "both_name_python_prerequisite": True,
        "applied_questions_name_executable_checks": True,
    }
    records.append(
        {
            "name": "lesson_and_applied_questions_match_example",
            "input": {
                "lesson_readme": "15-rag-and-vector-databases/README.md",
                "lab_readme": str(EXAMPLE_RELATIVE.parent / "README.md"),
            },
            "expected": docs_expected,
            "actual": docs_actual,
        }
    )
    if docs_actual != docs_expected:
        failures.append("lesson documentation or applied-question checks do not match the example")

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
