# Verification Evidence: R40-T058

## Tool Versions

- Python: `Python 3.14.2`
- Git: `git version 2.54.0 (Apple Git-157)`
- OS: `Darwin 27.2.0 arm64`
- Test Runner: `python3 -m unittest discover -s 02-exploring-and-comparing-different-llms/applied-labs/r40-t058 -p "test_*.py" -v`

## Evidence Artifacts

- Input fixture: [fixture.json](./fixture.json)
- Expected output: [expected.json](./expected.json)
- Actual output: [actual.json](./actual.json)
- 3-config comparison output: [comparison_actual.json](./comparison_actual.json)
- Unit test output: [test_output.txt](./test_output.txt)
- Mutation check output: [mutation_output.txt](./mutation_output.txt)
- Tool versions: [tool_versions.txt](./tool_versions.txt)
- Re-run script: [run_checks.sh](./run_checks.sh)

## Unit Test Suite

Command:
```bash
python3 -m unittest discover -s 02-exploring-and-comparing-different-llms/applied-labs/r40-t058 -p "test_*.py" -v
```

Result:
- Exit code: `0`
- Tests run: `6` (`OK`)
- Covers: budget 3 retaining `["one", "two", "three"]` with `1` removed token, empty/whitespace input retaining none, zero-budget boundary, negative-budget & invalid-type rejection, 3-configuration controlled comparison, and fresh-process CLI exit codes (`0` on pass, `1` on error).

## Mutation Proof (Deliberate Wrong Result)

Command:
```bash
python3 02-exploring-and-comparing-different-llms/applied-labs/r40-t058/check_mutation.py
```

Result:
- Mutated `unittest` exit code: `1` (`FAILED (failures=3)`)
- Script exit code: `0` (mutation caught in an isolated temporary directory without modifying repository files)
