"""Fresh-process checks and evidence capture for R40-T044."""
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
EXAMPLE_PATH = REPO_ROOT / "06-text-generation-apps/applied-labs/r40-t044/example.py"
EVIDENCE_PATH = Path(__file__).resolve().parent / "check-results.json"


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
        "06-text-generation-apps/applied-labs/r40-t044",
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
    decisions = (
        {
            item["scenario_id"]: item["actual_decision"]
            for item in normal_json.get("results", [])
        }
        if normal_json
        else {}
    )
    expected_decisions = {
        "normal_sampling_request": "dispatch_to_backend",
        "boundary_reasoning_model_temperature": "reject_unsupported_temperature",
        "missing_api_key_credential": "block_missing_credentials",
    }
    records.append(
        {
            "name": "three_scenario_decision_table_check",
            "input": {"scenarios": "DEFAULT_SCENARIOS", "command": normal_cmd},
            "expected": {
                "returncode": 0,
                "all_match": True,
                "backend_call_count": 1,
                "decisions": expected_decisions,
            },
            "actual": {
                "returncode": normal_res.returncode,
                "all_match": normal_json.get("all_match") if normal_json else None,
                "backend_call_count": (
                    normal_json.get("backend_call_count") if normal_json else None
                ),
                "decisions": decisions,
                "report": normal_json,
            },
        }
    )
    if (
        normal_res.returncode != 0
        or not normal_json
        or not normal_json.get("all_match")
        or decisions != expected_decisions
        or normal_json.get("backend_call_count") != 1
    ):
        failures.append("three-scenario checker output did not match expected decisions")

    tamper_cmd = [
        sys.executable,
        str(EXAMPLE_PATH),
        "--override-decision",
        "normal_sampling_request=block_missing_credentials",
        "--fail-on-mismatch",
    ]
    tamper_res = run_process(tamper_cmd)
    tamper_json = json.loads(tamper_res.stdout) if tamper_res.stdout.strip() else None
    records.append(
        {
            "name": "deliberate_changed_decision_fails_nonzero",
            "input": {
                "override": "normal_sampling_request=block_missing_credentials",
                "command": tamper_cmd,
            },
            "expected": {"nonzero_returncode": True, "all_match": False},
            "actual": {
                "returncode": tamper_res.returncode,
                "all_match": tamper_json.get("all_match") if tamper_json else None,
                "mismatches": tamper_json.get("mismatches") if tamper_json else None,
            },
        }
    )
    if (
        tamper_res.returncode == 0
        or not tamper_json
        or tamper_json.get("all_match") is not False
    ):
        failures.append("deliberate decision override did not fail with nonzero exit")

    invalid_flag_cmd = [
        sys.executable,
        str(EXAMPLE_PATH),
        "--override-decision",
        "bad-format",
    ]
    invalid_flag_res = run_process(invalid_flag_cmd)
    records.append(
        {
            "name": "failure_malformed_override_rejected",
            "input": {"override": "bad-format", "command": invalid_flag_cmd},
            "expected": {"nonzero_returncode": True, "stderr_contains": "SCENARIO_ID=DECISION"},
            "actual": {
                "returncode": invalid_flag_res.returncode,
                "stderr": invalid_flag_res.stderr.strip(),
            },
        }
    )
    if (
        invalid_flag_res.returncode == 0
        or "SCENARIO_ID=DECISION" not in invalid_flag_res.stderr
    ):
        failures.append("malformed override argument was not rejected with nonzero exit")

    wrong_probe = (
        "import sys, unittest\n"
        "sys.path.insert(0, '06-text-generation-apps/applied-labs/r40-t044')\n"
        "from example import DEFAULT_SCENARIOS, PUBLISHED_DECISION_TABLE, check_decision_table\n"
        "class DeliberateWrongCheck(unittest.TestCase):\n"
        "    def test_tampered_table(self):\n"
        "        tampered = dict(PUBLISHED_DECISION_TABLE)\n"
        "        tampered['missing_api_key_credential'] = 'dispatch_to_backend'\n"
        "        self.assertTrue(check_decision_table(DEFAULT_SCENARIOS, tampered)['all_match'])\n"
        "unittest.main()\n"
    )
    wrong_cmd = [sys.executable, "-c", wrong_probe]
    wrong_res = run_process(wrong_cmd)
    wrong_text = wrong_res.stdout + wrong_res.stderr
    wrong_match = re.search(r"Ran (\d+) tests?", wrong_text)
    wrong_count = int(wrong_match.group(1)) if wrong_match else 0
    records.append(
        {
            "name": "deliberate_wrong_result_fails_unittest",
            "input": {"tampered_scenario": "missing_api_key_credential", "command": wrong_cmd},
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
        failures.append("deliberate wrong result unittest did not fail in fresh process")

    lesson_text = (REPO_ROOT / "06-text-generation-apps/README.md").read_text(
        encoding="utf-8"
    )
    lab_text = (EXAMPLE_PATH.parent / "README.md").read_text(encoding="utf-8")
    json_match = re.search(r"```json\s*(.*?)\s*```", lab_text, flags=re.DOTALL)
    doc_json = json.loads(json_match.group(1)) if json_match else None
    invocation = "python3 06-text-generation-apps/applied-labs/r40-t044/example.py"
    docs_actual = {
        "lesson_has_tracked_link": (
            "./applied-labs/r40-t044/README.md?WT.mc_id=academic-105485-koreyst"
            in lesson_text
        ),
        "both_have_exact_invocation": invocation in lesson_text and invocation in lab_text,
        "both_name_python_prerequisite": (
            "Python 3.9 or later" in lesson_text and "Python 3.9 or later" in lab_text
        ),
        "lab_json_matches_example": doc_json == normal_json,
    }
    docs_expected = {k: True for k in docs_actual}
    records.append(
        {
            "name": "lesson_documentation_parity",
            "input": {
                "lesson_readme": "06-text-generation-apps/README.md",
                "lab_readme": "06-text-generation-apps/applied-labs/r40-t044/README.md",
            },
            "expected": docs_expected,
            "actual": docs_actual,
        }
    )
    if docs_actual != docs_expected:
        failures.append("lesson/lab documentation parity check failed")

    evidence = {
        "task_id": "R40-T044",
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
