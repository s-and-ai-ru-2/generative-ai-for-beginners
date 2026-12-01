"""Fresh-process checks and evidence capture for R40-T045."""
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
    REPO_ROOT / "07-building-chat-applications/applied-labs/r40-t045/example.py"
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
        "07-building-chat-applications/applied-labs/r40-t045",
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
    normal_final = (
        normal_json["normal_and_post_completion"]["final_state"] if normal_json else None
    )
    recovery_final = (
        normal_json["failure_and_recovery"]["final_state"] if normal_json else None
    )
    records.append(
        {
            "name": "fixture_streaming_failure_and_recovery",
            "input": {"fixture": "run_fixture()", "command": normal_cmd},
            "expected": {
                "returncode": 0,
                "msg1_content": "Hello, world!",
                "msg1_status": "complete",
                "msg2_content": "Partial answer: recovered!",
                "msg2_status": "complete",
            },
            "actual": {
                "returncode": normal_res.returncode,
                "msg1_content": normal_final.get("content") if normal_final else None,
                "msg1_status": normal_final.get("status") if normal_final else None,
                "msg2_content": (
                    recovery_final.get("content") if recovery_final else None
                ),
                "msg2_status": recovery_final.get("status") if recovery_final else None,
                "report": normal_json,
            },
        }
    )
    if (
        normal_res.returncode != 0
        or not normal_final
        or normal_final.get("content") != "Hello, world!"
        or normal_final.get("status") != "complete"
        or not recovery_final
        or recovery_final.get("content") != "Partial answer: recovered!"
        or recovery_final.get("status") != "complete"
    ):
        failures.append("fixture streaming/recovery output did not match expected states")

    boundary_cmd = [sys.executable, str(EXAMPLE_PATH), "--check-invalid-chunk", "x"]
    boundary_res = run_process(boundary_cmd)
    boundary_json = (
        json.loads(boundary_res.stdout) if boundary_res.returncode == 0 else None
    )
    records.append(
        {
            "name": "boundary_single_char_valid_chunk",
            "input": {"chunk": "x", "command": boundary_cmd},
            "expected": {"returncode": 0, "content": "Prefix x", "status": "streaming"},
            "actual": {
                "returncode": boundary_res.returncode,
                "content": boundary_json.get("content") if boundary_json else None,
                "status": boundary_json.get("status") if boundary_json else None,
            },
        }
    )
    if (
        boundary_res.returncode != 0
        or not boundary_json
        or boundary_json.get("content") != "Prefix x"
        or boundary_json.get("status") != "streaming"
    ):
        failures.append("boundary single-char valid chunk check failed")

    empty_cmd = [sys.executable, str(EXAMPLE_PATH), "--check-invalid-chunk", ""]
    empty_res = run_process(empty_cmd)
    records.append(
        {
            "name": "failure_empty_chunk_rejected_nonzero",
            "input": {"chunk": "", "command": empty_cmd},
            "expected": {"nonzero_returncode": True, "stderr_contains": "non-empty"},
            "actual": {
                "returncode": empty_res.returncode,
                "stderr": empty_res.stderr.strip(),
            },
        }
    )
    if empty_res.returncode == 0 or "non-empty" not in empty_res.stderr:
        failures.append("empty chunk was not rejected with nonzero exit")

    post_cmd = [sys.executable, str(EXAMPLE_PATH), "--reject-after-complete"]
    post_res = run_process(post_cmd)
    records.append(
        {
            "name": "failure_post_completion_chunk_rejected_nonzero",
            "input": {"action": "append_after_complete", "command": post_cmd},
            "expected": {"nonzero_returncode": True, "stderr_contains": "complete"},
            "actual": {
                "returncode": post_res.returncode,
                "stderr": post_res.stderr.strip(),
            },
        }
    )
    if post_res.returncode == 0 or "complete" not in post_res.stderr:
        failures.append("chunk after completion was not rejected with nonzero exit")

    wrong_probe = (
        "import sys, unittest\n"
        "sys.path.insert(0, '07-building-chat-applications/applied-labs/r40-t045')\n"
        "from example import ChatResponseState\n"
        "class DeliberateWrongCheck(unittest.TestCase):\n"
        "    def test_wrong_order(self):\n"
        "        s = ChatResponseState('msg-1')\n"
        "        s.append_chunk('Hello, ')\n"
        "        s.append_chunk('world!')\n"
        "        self.assertEqual(s.content, 'world!Hello, ')\n"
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
            "input": {"deliberate_expected": "world!Hello, ", "command": wrong_cmd},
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
        REPO_ROOT / "07-building-chat-applications/README.md"
    ).read_text(encoding="utf-8")
    lab_text = (EXAMPLE_PATH.parent / "README.md").read_text(encoding="utf-8")
    json_match = re.search(r"```json\s*(.*?)\s*```", lab_text, flags=re.DOTALL)
    doc_json = json.loads(json_match.group(1)) if json_match else None
    invocation = "python3 07-building-chat-applications/applied-labs/r40-t045/example.py"
    docs_actual = {
        "lesson_has_tracked_link": (
            "./applied-labs/r40-t045/README.md?WT.mc_id=academic-105485-koreyst"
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
                "lesson_readme": "07-building-chat-applications/README.md",
                "lab_readme": "07-building-chat-applications/applied-labs/r40-t045/README.md",
            },
            "expected": docs_expected,
            "actual": docs_actual,
        }
    )
    if docs_actual != docs_expected:
        failures.append("lesson/lab documentation parity check failed")

    evidence = {
        "task_id": "R40-T045",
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
