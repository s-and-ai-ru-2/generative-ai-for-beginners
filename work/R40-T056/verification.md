# Verification Evidence: R40-T056

## Tool Versions

- Python: `Python 3.14.2`
- Git: `git version 2.54.0 (Apple Git-157)`
- OS: `Darwin 27.2.0 arm64`
- Test Runner: `python3 -m unittest discover -s 14-the-generative-ai-application-lifecycle/applied-labs/r40-t056 -p "test_*.py" -v`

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
python3 -m unittest discover -s 14-the-generative-ai-application-lifecycle/applied-labs/r40-t056 -p "test_*.py" -v
```

Result:
- Exit code: `0`
- Tests run: `10` (`OK`)
- Covers: normal redacted summary without launch (`subprocess.Popen`, `subprocess.run`, `os.system` patched and asserted uncalled), boundary empty `args` and omitted `env_keys`/`env`, missing/empty `command` failure, single-string `args` failure, non-string arg / invalid `env` failure, missing `env_keys` key failure, extra unnamed `env` key rejection, secret non-leakage in `json.dumps`/`repr`/errors, extracted `redact_env(env, env_keys)` responsibility, before/after equivalence between `validate_launch_config_baseline` and `validate_launch_config`, and fresh-process CLI exit-code checks.

## Mutation Proof (Deliberate Wrong Result)

Command:
```bash
python3 14-the-generative-ai-application-lifecycle/applied-labs/r40-t056/check_mutation.py
```

Result:
- Mutated `unittest` exit code: `1` (`FAILED (failures=3)`)
- Script exit code: `0` (mutation caught in an isolated temporary directory without modifying repository files)
