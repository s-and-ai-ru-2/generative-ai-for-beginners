# Verification Evidence: R40-T060

## Tool Versions

- Python: `Python 3.14.2`
- Git: `git version 2.54.0 (Apple Git-157)`
- OS: `Darwin 27.2.0 arm64`
- Test Runner: `python3 -m unittest discover -s 09-building-image-applications/applied-labs/r40-t060 -p "test_*.py" -v`

## Evidence Artifacts

- Input fixture: [fixture.json](./fixture.json)
- Expected output: [expected.json](./expected.json)
- Actual output: [actual.json](./actual.json)
- Applied questions check output: [questions_actual.json](./questions_actual.json)
- Unit test output: [test_output.txt](./test_output.txt)
- Mutation check output: [mutation_output.txt](./mutation_output.txt)
- Tool versions: [tool_versions.txt](./tool_versions.txt)
- Re-run script: [run_checks.sh](./run_checks.sh)

## Unit Test Suite

Command:
```bash
python3 -m unittest discover -s 09-building-image-applications/applied-labs/r40-t060 -p "test_*.py" -v
```

Result:
- Exit code: `0`
- Tests run: `6` (`OK`)
- Covers: `[[[0, 255], [128, 64]]]` preserving shape `(1, 2, 2)` and scaling `0 -> 0.0`, `255 -> 1.0`; multi-image boundary batch; negative and `> 255` pixel rejection; ragged/empty/non-numeric rejection; executable checks for all 3 applied questions; and fresh-process CLI exit codes.

## Mutation Proof (Deliberate Wrong Result)

Command:
```bash
python3 09-building-image-applications/applied-labs/r40-t060/check_mutation.py
```

Result:
- Mutated `unittest` exit code: `1` (`FAILED (failures=4)`)
- Script exit code: `0` (mutation caught in an isolated temporary directory without modifying repository files)
