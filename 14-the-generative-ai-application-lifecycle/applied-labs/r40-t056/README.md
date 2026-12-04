# Applied Lab R40-T056: Local Server-Launch Configuration Validation & Redaction

## Lesson Context & Scope

In Lesson 14 ([The Generative AI Application Lifecycle](../../README.md)), the **Operationalizing** and **Management** stages require teams to enforce strict configuration boundaries and protect credentials before starting any model server. This local example illustrates those lifecycle controls by validating a server-launch record (`command`, `args` as an explicit array of strings, and explicitly named `env_keys` matched against `env`) and redacting all environment values (`"***REDACTED***"`) in the resulting report. Its simplifications stop at in-memory JSON schema validation and key redaction: it never spawns a subprocess (`"launched": false`), does not integrate with a real secrets manager, and is not a substitute for production runtime security guarantees.

## Contract

- `command`: required, non-empty string. Missing or empty values fail with `ConfigValidationError`.
- `args`: required list/array of strings. A single string (for example `"-m http.server 8080"`) is rejected rather than split on spaces. An empty list `[]` is allowed.
- `env_keys`: list of explicitly named environment variable keys (defaults to `[]` if omitted). Every named key must be present in `env`.
- `env`: mapping of environment variable names to string values (defaults to `{}` if omitted). Extra unnamed keys not listed in `env_keys` are **rejected** with `ConfigValidationError`.
- **Redaction & Dry-Run**: Valid records return a JSON summary with `"launched": false` and all `env` values replaced by `"***REDACTED***"`. Secret values never appear in summaries, `repr`, or error messages, and no process is ever launched.

## Prerequisites

- Python 3.9+ (standard library only; no network access, model download, GPU, or paid service required).

## Files

- [example.py](./example.py) — Baseline (`validate_launch_config_baseline`), refactored validator (`validate_launch_config`), extracted `redact_env(env, env_keys)` helper, and CLI entrypoint.
- [test_example.py](./test_example.py) — `unittest` suite covering normal, boundary, failure, non-launch, secret-non-leakage, and before/after equivalence cases.
- [check_mutation.py](./check_mutation.py) — Fresh-process mutation check proving that breaking redaction causes the test suite to fail with a non-zero exit code.

## Exact Invocation

Run the default fixture:

```bash
python3 14-the-generative-ai-application-lifecycle/applied-labs/r40-t056/example.py
```

Run the unit tests:

```bash
python3 -m unittest discover -s 14-the-generative-ai-application-lifecycle/applied-labs/r40-t056 -p "test_*.py" -v
```

Run the mutation proof:

```bash
python3 14-the-generative-ai-application-lifecycle/applied-labs/r40-t056/check_mutation.py
```

## Default Fixture & Expected Output

> **Simulation Notice**: All values below are local mock fixtures; no server process is started.

Input fixture:

```json
{
  "command": "python3",
  "args": ["-m", "http.server", "8080"],
  "env_keys": ["LOCAL_MODEL_ENDPOINT", "MODEL_API_KEY"],
  "env": {
    "LOCAL_MODEL_ENDPOINT": "http://127.0.0.1:8080/v1",
    "MODEL_API_KEY": "demo-secret-key-not-real"
  }
}
```

Expected output:

```json
{
  "status": "valid",
  "launched": false,
  "command": "python3",
  "args": [
    "-m",
    "http.server",
    "8080"
  ],
  "env": {
    "LOCAL_MODEL_ENDPOINT": "***REDACTED***",
    "MODEL_API_KEY": "***REDACTED***"
  },
  "env_keys": [
    "LOCAL_MODEL_ENDPOINT",
    "MODEL_API_KEY"
  ]
}
```
