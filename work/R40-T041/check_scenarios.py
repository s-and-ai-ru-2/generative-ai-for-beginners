"""Fresh-process checks and evidence capture for R40-T041."""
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
EXAMPLE_PATH = REPO_ROOT / "08-building-search-applications/applied-labs/r40-t041/example.py"
EVIDENCE_PATH = Path(__file__).resolve().parent / "check-results.json"

EXPECTED_RED = {
    "query": "red",
    "query_tokens": ["red"],
    "min_score": 1,
    "scoring_mode": (
        "Local token-overlap simulation (keyword overlap; not vector embeddings or cosine similarity)"
    ),
    "results": [
        {
            "source_id": "doc-1",
            "score": 1,
            "matched_tokens": ["red"],
            "text": "red apple",
        },
        {
            "source_id": "doc-2",
            "score": 1,
            "matched_tokens": ["red"],
            "text": "red berry",
        },
    ],
    "omitted_count": 1,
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
        "08-building-search-applications/applied-labs/r40-t041",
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

    normal_cmd = [sys.executable, str(EXAMPLE_PATH), "--query", "red", "--min-score", "1"]
    normal_res = run_process(normal_cmd)
    normal_json = json.loads(normal_res.stdout) if normal_res.returncode == 0 else None
    records.append(
        {
            "name": "normal_red_query_tie_break",
            "input": {"query": "red", "min_score": 1, "command": normal_cmd},
            "expected": {"returncode": 0, "report": EXPECTED_RED},
            "actual": {"returncode": normal_res.returncode, "report": normal_json},
        }
    )
    if normal_res.returncode != 0 or normal_json != EXPECTED_RED:
        failures.append("normal red query output did not match expected report")

    boundary_cmd = [sys.executable, str(EXAMPLE_PATH), "--query", "red apple", "--min-score", "2"]
    boundary_res = run_process(boundary_cmd)
    boundary_json = json.loads(boundary_res.stdout) if boundary_res.returncode == 0 else None
    boundary_actual_ids = (
        [item["source_id"] for item in boundary_json["results"]] if boundary_json else []
    )
    records.append(
        {
            "name": "boundary_min_score_two",
            "input": {"query": "red apple", "min_score": 2, "command": boundary_cmd},
            "expected": {"returncode": 0, "result_ids": ["doc-1"], "omitted_count": 2},
            "actual": {
                "returncode": boundary_res.returncode,
                "result_ids": boundary_actual_ids,
                "omitted_count": boundary_json["omitted_count"] if boundary_json else None,
            },
        }
    )
    if (
        boundary_res.returncode != 0
        or boundary_actual_ids != ["doc-1"]
        or (boundary_json or {}).get("omitted_count") != 2
    ):
        failures.append("boundary min_score=2 check failed")

    failure_cmd = [sys.executable, str(EXAMPLE_PATH), "--query", " ", "--min-score", "1"]
    failure_res = run_process(failure_cmd)
    records.append(
        {
            "name": "failure_blank_query_rejected",
            "input": {"query": " ", "min_score": 1, "command": failure_cmd},
            "expected": {"nonzero_returncode": True, "stderr_contains": "alphanumeric"},
            "actual": {
                "returncode": failure_res.returncode,
                "stderr": failure_res.stderr.strip(),
            },
        }
    )
    if failure_res.returncode == 0 or "alphanumeric" not in failure_res.stderr:
        failures.append("blank query was not rejected with nonzero exit")

    wrong_probe = (
        "import sys, unittest\n"
        "sys.path.insert(0, '08-building-search-applications/applied-labs/r40-t041')\n"
        "from example import rank_corpus\n"
        "class DeliberateWrongCheck(unittest.TestCase):\n"
        "    def test_wrong_order(self):\n"
        "        res = rank_corpus('red')\n"
        "        self.assertEqual([r['source_id'] for r in res['results']], ['doc-2', 'doc-1'])\n"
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
            "input": {"expected_ids": ["doc-2", "doc-1"], "command": wrong_cmd},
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

    lesson_text = (REPO_ROOT / "08-building-search-applications/README.md").read_text(
        encoding="utf-8"
    )
    lab_text = (EXAMPLE_PATH.parent / "README.md").read_text(encoding="utf-8")
    json_match = re.search(r"```json\s*(.*?)\s*```", lab_text, flags=re.DOTALL)
    doc_json = json.loads(json_match.group(1)) if json_match else None
    invocation = (
        "python3 08-building-search-applications/applied-labs/r40-t041/example.py "
        '--query "red" --min-score 1'
    )
    docs_actual = {
        "lesson_has_tracked_link": (
            "./applied-labs/r40-t041/README.md?WT.mc_id=academic-105485-koreyst" in lesson_text
        ),
        "both_have_exact_invocation": invocation in lesson_text and invocation in lab_text,
        "both_name_python_prerequisite": (
            "Python 3.9 or later" in lesson_text and "Python 3.9 or later" in lab_text
        ),
        "lab_json_matches_example": doc_json == EXPECTED_RED,
    }
    docs_expected = {k: True for k in docs_actual}
    records.append(
        {
            "name": "lesson_documentation_parity",
            "input": {
                "lesson_readme": "08-building-search-applications/README.md",
                "lab_readme": "08-building-search-applications/applied-labs/r40-t041/README.md",
            },
            "expected": docs_expected,
            "actual": docs_actual,
        }
    )
    if docs_actual != docs_expected:
        failures.append("lesson/lab documentation parity check failed")

    evidence = {
        "task_id": "R40-T041",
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
