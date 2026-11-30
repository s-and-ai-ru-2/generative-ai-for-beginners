# Verification Evidence: R40-T059

## Tool Versions

- Python: `Python 3.14.2`
- Git: `git version 2.54.0 (Apple Git-157)`
- OS: `Darwin 27.2.0 arm64`
- Test Runner: `python3 -m unittest discover -s 01-introduction-to-genai/applied-labs/r40-t059 -p "test_*.py" -v`

## Evidence Artifacts

- Input fixture: [fixture.json](./fixture.json)
- Expected output: [expected.json](./expected.json)
- Actual output: [actual.json](./actual.json)
- Recovery demo output: [recovery_actual.json](./recovery_actual.json)
- Unit test output: [test_output.txt](./test_output.txt)
- Mutation check output: [mutation_output.txt](./mutation_output.txt)
- Tool versions: [tool_versions.txt](./tool_versions.txt)
- Re-run script: [run_checks.sh](./run_checks.sh)

## Unit Test Suite

Command:
```bash
python3 -m unittest discover -s 01-introduction-to-genai/applied-labs/r40-t059 -p "test_*.py" -v
```

Result:
- Exit code: `0`
- Tests run: `5` (`OK`)
- Covers: 3-scenario decision table (`normal`, `boundary`, `missing_information`), deliberate decision-change failure, documented invalid-input error (`prompt_tokens=-10`) + recovery on next valid input, strict temperature validation, and fresh-process CLI exit codes.

## Mutation Proof (Deliberate Wrong Result)

Command:
```bash
python3 01-introduction-to-genai/applied-labs/r40-t059/check_mutation.py
```

Result:
- Mutated `unittest` exit code: `1` (`FAILED (failures=2)`)
- Script exit code: `0` (mutation caught in an isolated temporary directory without modifying repository files)
