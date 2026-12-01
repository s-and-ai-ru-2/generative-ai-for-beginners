"""Fresh-process checks and evidence capture for R40-T043."""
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
EXAMPLE_PATH = (
    REPO_ROOT
    / "14-the-generative-ai-application-lifecycle/applied-labs/r40-t043/example.py"
)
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
        "14-the-generative-ai-application-lifecycle/applied-labs/r40-t043",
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
    secret_leaked = "sk-demo-secret" in normal_res.stdout
    records.append(
        {
            "name": "compare_direct_vs_expected_table",
            "input": {"fixture": "DEFAULT_FIXTURES", "command": normal_cmd},
            "expected": {
                "returncode": 0,
                "all_match": True,
                "comparison_count": 4,
                "secret_leaked": False,
            },
            "actual": {
                "returncode": normal_res.returncode,
                "all_match": normal_json.get("all_match") if normal_json else None,
                "comparison_count": (
                    len(normal_json.get("comparisons", [])) if normal_json else 0
                ),
                "secret_leaked": secret_leaked,
                "report": normal_json,
            },
        }
    )
    if (
        normal_res.returncode != 0
        or not normal_json
        or not normal_json.get("all_match")
        or secret_leaked
    ):
        failures.append("comparison report failed or leaked a secret value")

    boundary_cfg = json.dumps({"command": "uvicorn", "args": [], "env": {}})
    boundary_cmd = [
        sys.executable,
        str(EXAMPLE_PATH),
        "--config-json",
        boundary_cfg,
        "--fail-on-invalid",
    ]
    boundary_res = run_process(boundary_cmd)
    boundary_json = (
        json.loads(boundary_res.stdout) if boundary_res.stdout.strip() else None
    )
    records.append(
        {
            "name": "boundary_empty_args_and_env_valid",
            "input": {"config_json": boundary_cfg, "command": boundary_cmd},
            "expected": {"returncode": 0, "valid": True, "launched": False},
            "actual": {
                "returncode": boundary_res.returncode,
                "valid": boundary_json.get("valid") if boundary_json else None,
                "launched": boundary_json.get("launched") if boundary_json else None,
            },
        }
    )
    if (
        boundary_res.returncode != 0
        or not boundary_json
        or boundary_json.get("valid") is not True
        or boundary_json.get("launched") is not False
    ):
        failures.append("boundary empty args/env check failed")

    bad_args_cfg = json.dumps(
        {"command": "python3", "args": "-m http.server", "env": {}}
    )
    bad_args_cmd = [
        sys.executable,
        str(EXAMPLE_PATH),
        "--config-json",
        bad_args_cfg,
        "--fail-on-invalid",
    ]
    bad_args_res = run_process(bad_args_cmd)
    bad_args_json = (
        json.loads(bad_args_res.stdout) if bad_args_res.stdout.strip() else None
    )
    records.append(
        {
            "name": "failure_string_args_rejected_nonzero",
            "input": {"config_json": bad_args_cfg, "command": bad_args_cmd},
            "expected": {
                "nonzero_returncode": True,
                "reason": "args_must_be_array_not_string",
            },
            "actual": {
                "returncode": bad_args_res.returncode,
                "reason": bad_args_json.get("reason") if bad_args_json else None,
            },
        }
    )
    if (
        bad_args_res.returncode == 0
        or not bad_args_json
        or bad_args_json.get("reason") != "args_must_be_array_not_string"
    ):
        failures.append("single-string args was not rejected with nonzero exit")

    missing_cmd_cfg = json.dumps({"args": ["-m", "http.server"], "env": {}})
    missing_cmd_cmd = [
        sys.executable,
        str(EXAMPLE_PATH),
        "--config-json",
        missing_cmd_cfg,
        "--fail-on-invalid",
    ]
    missing_cmd_res = run_process(missing_cmd_cmd)
    missing_cmd_json = (
        json.loads(missing_cmd_res.stdout) if missing_cmd_res.stdout.strip() else None
    )
    records.append(
        {
            "name": "failure_missing_command_rejected_nonzero",
            "input": {"config_json": missing_cmd_cfg, "command": missing_cmd_cmd},
            "expected": {"nonzero_returncode": True, "reason": "missing_command"},
            "actual": {
                "returncode": missing_cmd_res.returncode,
                "reason": (
                    missing_cmd_json.get("reason") if missing_cmd_json else None
                ),
            },
        }
    )
    if (
        missing_cmd_res.returncode == 0
        or not missing_cmd_json
        or missing_cmd_json.get("reason") != "missing_command"
    ):
        failures.append("missing command was not rejected with nonzero exit")

    wrong_probe = (
        "import sys, unittest\n"
        "sys.path.insert(0, '14-the-generative-ai-application-lifecycle/applied-labs/r40-t043')\n"
        "from example import validate_launch_config\n"
        "class DeliberateWrongCheck(unittest.TestCase):\n"
        "    def test_wrong_valid(self):\n"
        "        res = validate_launch_config({'command': 'python3', 'args': '-m http.server', 'env': {}})\n"
        "        self.assertTrue(res['valid'])\n"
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
            "input": {"deliberate_assertion": "string args valid == True", "command": wrong_cmd},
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

    lesson_text = (
        REPO_ROOT / "14-the-generative-ai-application-lifecycle/README.md"
    ).read_text(encoding="utf-8")
    lab_text = (EXAMPLE_PATH.parent / "README.md").read_text(encoding="utf-8")
    json_match = re.search(r"```json\s*(.*?)\s*```", lab_text, flags=re.DOTALL)
    doc_json = json.loads(json_match.group(1)) if json_match else None
    invocation = (
        "python3 14-the-generative-ai-application-lifecycle/applied-labs/r40-t043/example.py"
    )
    docs_actual = {
        "lesson_has_tracked_link": (
            "./applied-labs/r40-t043/README.md?WT.mc_id=academic-105485-koreyst"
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
                "lesson_readme": "14-the-generative-ai-application-lifecycle/README.md",
                "lab_readme": "14-the-generative-ai-application-lifecycle/applied-labs/r40-t043/README.md",
            },
            "expected": docs_expected,
            "actual": docs_actual,
        }
    )
    if docs_actual != docs_expected:
        failures.append("lesson/lab documentation parity check failed")

    evidence = {
        "task_id": "R40-T043",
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
