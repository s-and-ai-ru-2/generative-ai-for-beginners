"""Deliberate-wrong-result mutation check for Lesson 01 applied lab r40-t059.

Copies example.py and test_example.py into an isolated temporary directory,
deliberately changes one expected decision in the published table, runs
unittest in a fresh process, and verifies that the run fails (exit code != 0).
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent

TARGET_LINE = '        "expected_decision": "require_review_and_reduce_prompt",'
MUTATED_LINE = '        "expected_decision": "allow_with_educator_review",'


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="r40_t059_mutation_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        example_copy = tmp_path / "example.py"
        test_copy = tmp_path / "test_example.py"

        shutil.copy2(LAB_DIR / "example.py", example_copy)
        shutil.copy2(LAB_DIR / "test_example.py", test_copy)

        source = example_copy.read_text(encoding="utf-8")
        if TARGET_LINE not in source:
            print("Mutation target line not found in example.py", file=sys.stderr)
            return 2

        example_copy.write_text(
            source.replace(TARGET_LINE, MUTATED_LINE, 1),
            encoding="utf-8",
        )

        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "unittest",
                "discover",
                "-s",
                str(tmp_path),
                "-p",
                "test_*.py",
                "-v",
            ],
            capture_output=True,
            text=True,
            check=False,
        )

        print(f"Mutated unittest exit code: {proc.returncode}")
        if proc.stdout:
            print(proc.stdout)
        if proc.stderr:
            print(proc.stderr)

        if proc.returncode == 0:
            print(
                "ERROR: Mutation was NOT caught (tests unexpectedly passed).",
                file=sys.stderr,
            )
            return 1

        print("Mutation check PASSED: deliberate decision change caused non-zero failure.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
