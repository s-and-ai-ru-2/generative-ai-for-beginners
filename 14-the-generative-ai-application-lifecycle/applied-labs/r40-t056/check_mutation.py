"""Deliberate-wrong-result mutation check for Lesson 14 applied lab r40-t056.

Copies example.py and test_example.py into an isolated temporary directory,
breaks secret redaction in the copy, runs unittest in a fresh process, and
verifies that the test suite fails with a non-zero exit code.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent

TARGET_LINE = "    redacted_env = {key: REDACTED_PLACEHOLDER for key in sorted_keys}"
MUTATED_LINE = "    redacted_env = {key: env[key] for key in sorted_keys}"


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="r40_t056_mutation_") as tmp_dir:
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
            source.replace(TARGET_LINE, MUTATED_LINE),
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

        print("Mutation check PASSED: deliberate wrong result caused non-zero test failure.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
