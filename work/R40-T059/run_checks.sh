#!/usr/bin/env bash
set -euo pipefail

WORK_DIR="work/R40-T059"
LAB_DIR="01-introduction-to-genai/applied-labs/r40-t059"

{
  echo "python3: $(python3 --version 2>&1)"
  echo "git: $(git --version 2>&1)"
  echo "os: $(uname -srm)"
} > "${WORK_DIR}/tool_versions.txt"

python3 -c "import json, sys; sys.path.insert(0, '${LAB_DIR}'); import example; print(json.dumps(example.PUBLISHED_SCENARIOS, indent=2))" > "${WORK_DIR}/fixture.json"

python3 "${LAB_DIR}/example.py" --fixture "${WORK_DIR}/fixture.json" > "${WORK_DIR}/actual.json"
diff -u "${WORK_DIR}/expected.json" "${WORK_DIR}/actual.json"

python3 "${LAB_DIR}/example.py" --recovery-demo > "${WORK_DIR}/recovery_actual.json"

python3 -m unittest discover -s "${LAB_DIR}" -p "test_*.py" -v 2>&1 | tee "${WORK_DIR}/test_output.txt"

python3 "${LAB_DIR}/check_mutation.py" 2>&1 | tee "${WORK_DIR}/mutation_output.txt"
