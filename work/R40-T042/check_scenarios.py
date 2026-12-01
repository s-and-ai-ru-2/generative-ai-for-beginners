"""Fresh-process checks and evidence capture for R40-T042."""
from __future__ import annotations

import json
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[2]
EXAMPLE_PATH = REPO_ROOT / "03-using-generative-ai-responsibly/applied-labs/r40-t042/example.py"
EVIDENCE_PATH = Path(__file__).resolve().parent / "check-results.json"

EXPECTED_DEFAULT = {
    "simulation_mode": (
        "Local policy-gate simulation with an in-memory stub executor "
        "(no filesystem reads, model calls, or external content-safety service)"
    ),
    "allowed_tools": ["read"],
    "decisions": [
        {
            "case": "smallest_valid",
            "tool": "read",
            "args": {"path": "a.txt"},
            "allowed": True,
            "stage": "approved",
            "reason": "valid_relative_path",
            "detail": "passed all allowlist, schema, and path-boundary checks",
            "executed": True,
            "stub_output": "SIMULATED_READ:a.txt",
        },
        {
            "case": "boundary_blank_path",
            "tool": "read",
            "args": {"path": " "},
            "allowed": False,
            "stage": "argument_boundary_check",
            "reason": "empty_path_boundary",
            "detail": "path key is present, but stripped length is 0 (minimum valid boundary is >= 1 non-whitespace character)",
            "executed": False,
            "stub_output": None,
        },
        {
            "case": "invalid_unknown_tool",
            "tool": "delete",
            "args": {"path": "a.txt"},
            "allowed": False,
            "stage": "allowlist_check",
            "reason": "tool_not_allowlisted",
            "detail": "tool 'delete' is not in allowlist ['read']",
            "executed": False,
            "stub_output": None,
        },
        {
            "case": "invalid_missing_argument",
            "tool": "read",
            "args": {},
            "allowed": False,
            "stage": "required_args_check",
            "reason": "missing_required_argument",
            "detail": "missing required argument(s): path",
            "executed": False,
            "stub_output": None,
        },
    ],
    "allowed_count": 1,
    "rejected_count": 3,
    "stub_executed_count": 1,
    "stub_calls": [{"tool": "read", "args": {"path": "a.txt"}}],
}


def run_process(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def main() -> int:
    records: list[dict[str, Any]] = []
    failures: list[str] = []

    unit_cmd = [
        sys.executable,
        "-m",
        "unittest",
        "discover",
        "-s",
        "03-using-generative-ai-responsibly/applied-labs/r40-t042",
        "-p",
        "test_*.py",
    ]
    unit_res = run_process(unit_cmd)
    unit_text = unit_res.stdout + unit_res.stderr
    match = re.search(r"Ran (\d+) tests?", unit_text)
    test_count = int(match.group(1)) if match else 0
    records.append(
        {
            "name": "unittest_discovery",
            "input": {"command": unit_cmd},
            "expected": {"returncode": 0, "minimum_test_count": 1},
            "actual": {
                "returncode": unit_res.returncode,
                "test_count": test_count,
                "output": unit_text.strip(),
            },
        }
    )
    if unit_res.returncode != 0 or test_count < 1:
        failures.append("unittest discovery failed or reported zero tests")

    normal_cmd = [sys.executable, str(EXAMPLE_PATH)]
    normal_res = run_process(normal_cmd)
    normal_json = json.loads(normal_res.stdout) if normal_res.returncode == 0 else None
    records.append(
        {
            "name": "default_fixture_policy_gate",
            "input": {"fixture": "DEFAULT_FIXTURE", "command": normal_cmd},
            "expected": {"returncode": 0, "report": EXPECTED_DEFAULT},
            "actual": {"returncode": normal_res.returncode, "report": normal_json},
        }
    )
    if normal_res.returncode != 0 or normal_json != EXPECTED_DEFAULT:
        failures.append("default fixture output did not match expected policy report")

    boundary_action = json.dumps({"tool": "read", "args": {"path": " "}})
    boundary_cmd = [
        sys.executable,
        str(EXAMPLE_PATH),
        "--action-json",
        boundary_action,
        "--fail-on-reject",
    ]
    boundary_res = run_process(boundary_cmd)
    boundary_json = json.loads(boundary_res.stdout) if boundary_res.stdout.strip() else None
    records.append(
        {
            "name": "boundary_blank_path_rejected_nonzero",
            "input": {"action_json": boundary_action, "command": boundary_cmd},
            "expected": {
                "nonzero_returncode": True,
                "reason": "empty_path_boundary",
                "stub_executed_count": 0,
            },
            "actual": {
                "returncode": boundary_res.returncode,
                "reason": (
                    boundary_json["decisions"][0]["reason"] if boundary_json else None
                ),
                "stub_executed_count": (
                    boundary_json["stub_executed_count"] if boundary_json else None
                ),
            },
        }
    )
    if (
        boundary_res.returncode == 0
        or not boundary_json
        or boundary_json["decisions"][0]["reason"] != "empty_path_boundary"
        or boundary_json["stub_executed_count"] != 0
    ):
        failures.append("boundary blank path was not rejected as expected")

    delete_action = json.dumps({"tool": "delete", "args": {"path": "a.txt"}})
    failure_cmd = [
        sys.executable,
        str(EXAMPLE_PATH),
        "--action-json",
        delete_action,
        "--fail-on-reject",
    ]
    failure_res = run_process(failure_cmd)
    failure_json = json.loads(failure_res.stdout) if failure_res.stdout.strip() else None
    records.append(
        {
            "name": "failure_unknown_delete_tool_rejected",
            "input": {"action_json": delete_action, "command": failure_cmd},
            "expected": {
                "nonzero_returncode": True,
                "reason": "tool_not_allowlisted",
                "stub_executed_count": 0,
            },
            "actual": {
                "returncode": failure_res.returncode,
                "reason": failure_json["decisions"][0]["reason"] if failure_json else None,
                "stub_executed_count": (
                    failure_json["stub_executed_count"] if failure_json else None
                ),
            },
        }
    )
    if (
        failure_res.returncode == 0
        or not failure_json
        or failure_json["decisions"][0]["reason"] != "tool_not_allowlisted"
        or failure_json["stub_executed_count"] != 0
    ):
        failures.append("unknown delete tool was not rejected without executing stub")

    wrong_probe = (
        "import sys, unittest\n"
        "sys.path.insert(0, '03-using-generative-ai-responsibly/applied-labs/r40-t042')\n"
        "from example import evaluate_and_execute\n"
        "class DeliberateWrongCheck(unittest.TestCase):\n"
        "    def test_delete_rejected(self):\n"
        "        res = evaluate_and_execute([{'tool': 'delete', 'args': {'path': 'a.txt'}}])\n"
        "        self.assertTrue(res['decisions'][0]['allowed'])\n"
        "unittest.main()\n"
    )
    wrong_cmd = [sys.executable, "-c", wrong_probe]
    wrong_res = run_process(wrong_cmd)
    wrong_text = wrong_res.stdout + wrong_res.stderr
    wrong_match = re.search(r"Ran (\d+) tests?", wrong_text)
    wrong_count = int(wrong_match.group(1)) if wrong_match else 0
    records.append(
        {
            "name": "deliberate_wrong_result_fails",
            "input": {"deliberate_assertion": "delete allowed == True", "command": wrong_cmd},
            "expected": {
                "nonzero_returncode": True,
                "test_count": 1,
                "stderr_contains": "FAILED (failures=1)",
            },
            "actual": {
                "returncode": wrong_res.returncode,
                "test_count": wrong_count,
                "stderr": wrong_res.stderr.strip(),
            },
        }
    )
    if wrong_res.returncode == 0 or wrong_count != 1 or "FAILED (failures=1)" not in wrong_text:
        failures.append("deliberate wrong result did not fail in fresh process")

    lesson_text = (REPO_ROOT / "03-using-generative-ai-responsibly/README.md").read_text(
        encoding="utf-8"
    )
    lab_text = (EXAMPLE_PATH.parent / "README.md").read_text(encoding="utf-8")
    json_match = re.search(r"```json\s*(.*?)\s*```", lab_text, flags=re.DOTALL)
    doc_json = json.loads(json_match.group(1)) if json_match else None
    invocation = "python3 03-using-generative-ai-responsibly/applied-labs/r40-t042/example.py"
    docs_actual = {
        "lesson_has_tracked_link": (
            "./applied-labs/r40-t042/README.md?WT.mc_id=academic-105485-koreyst" in lesson_text
        ),
        "both_have_exact_invocation": invocation in lesson_text and invocation in lab_text,
        "both_name_python_prerequisite": (
            "Python 3.9 or later" in lesson_text and "Python 3.9 or later" in lab_text
        ),
        "lab_json_matches_example": doc_json == EXPECTED_DEFAULT,
    }
    docs_expected = {k: True for k in docs_actual}
    records.append(
        {
            "name": "lesson_documentation_parity",
            "input": {
                "lesson_readme": "03-using-generative-ai-responsibly/README.md",
                "lab_readme": "03-using-generative-ai-responsibly/applied-labs/r40-t042/README.md",
            },
            "expected": docs_expected,
            "actual": docs_actual,
        }
    )
    if docs_actual != docs_expected:
        failures.append("lesson/lab documentation parity check failed")

    evidence = {
        "task_id": "R40-T042",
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
    print(f"Saved evidence to {EVIDENCE_PATH.relative_to(REPO_ROOT)}")
    if failures:
        for item in failures:
            print(f"FAIL: {item}", file=sys.stderr)
        return 1
    print(f"Passed {len(records)} fresh-process checks.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
