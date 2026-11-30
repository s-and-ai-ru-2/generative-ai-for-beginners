#!/usr/bin/env bash
set -euo pipefail

WORK_DIR="work/R40-T058"
LAB_DIR="02-exploring-and-comparing-different-llms/applied-labs/r40-t058"

{
  echo "python3: $(python3 --version 2>&1)"
  echo "git: $(git --version 2>&1)"
  echo "os: $(uname -srm)"
} > "${WORK_DIR}/tool_versions.txt"

python3 "${LAB_DIR}/example.py" --fixture "${WORK_DIR}/fixture.json" > "${WORK_DIR}/actual.json"
diff -u "${WORK_DIR}/expected.json" "${WORK_DIR}/actual.json"

python3 "${LAB_DIR}/example.py" --compare > "${WORK_DIR}/comparison_actual.json"

python3 -m unittest discover -s "${LAB_DIR}" -p "test_*.py" -v 2>&1 | tee "${WORK_DIR}/test_output.txt"

python3 "${LAB_DIR}/check_mutation.py" 2>&1 | tee "${WORK_DIR}/mutation_output.txt"
