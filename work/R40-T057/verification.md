# Verification Evidence: R40-T057

## Tool Versions

- Python: `Python 3.14.2`
- Git: `git version 2.54.0 (Apple Git-157)`
- OS: `Darwin 27.2.0 arm64`
- Test Runner: `python3 -m unittest discover -s 01-introduction-to-genai/applied-labs/r40-t057 -p "test_*.py" -v`

## Evidence Artifacts

- Input fixture: [fixture.json](./fixture.json)
- Expected output: [expected.json](./expected.json)
- Actual output: [actual.json](./actual.json)
- Unit test output: [test_output.txt](./test_output.txt)
- Mutation check output: [mutation_output.txt](./mutation_output.txt)
- Tool versions: [tool_versions.txt](./tool_versions.txt)
- Re-run script: [run_checks.sh](./run_checks.sh)

## Unit Test Suite

Command:
```bash
python3 -m unittest discover -s 01-introduction-to-genai/applied-labs/r40-t057 -p "test_*.py" -v
```

Result:
- Exit code: `0`
- Tests run: `5` (`OK`)
- Covers: exact 3-scenario decision table regression (`normal`, `boundary`, `missing_information`), deliberate decision-change failure, boundary no-human-review escalation, missing `task_type` blocking, and fresh-process CLI exit codes (`0` on pass, `1` on mismatch).

## Mutation Proof (Deliberate Wrong Result)

Command:
```bash
python3 01-introduction-to-genai/applied-labs/r40-t057/check_mutation.py
```

Result:
- Mutated `unittest` exit code: `1` (`FAILED (failures=2)`)
- Script exit code: `0` (mutation caught in an isolated temporary directory without modifying repository files)
