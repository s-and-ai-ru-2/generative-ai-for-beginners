# Client/launch configuration validation and redaction (compare two approaches)

This local teaching example extends [The Generative AI Application Lifecycle](../../README.md?WT.mc_id=academic-105485-koreyst) by modeling pre-launch configuration validation, argument-boundary checks, and secret redaction—and cross-checking the direct validator (`validate_launch_config`) against an independent explicit `EXPECTED_RESULT_TABLE` using identical inputs.

## Direct validator vs. expected-result table

Using the four identical fixtures in `DEFAULT_FIXTURES`:

| Case | Input summary | Expected `valid` | Expected `reason` |
| :--- | :--- | :--- | :--- |
| `valid_server_config` | `command="python3"`, `args=["-m", "http.server", "8000"]`, `env={"AZURE_OPENAI_API_KEY": "sk-demo-secret", "PORT": "8000"}` | `true` | `valid_launch_config` |
| `boundary_empty_args_and_env` | `command="uvicorn"`, `args=[]`, `env={}` | `true` | `valid_launch_config` |
| `invalid_missing_command` | omitted `command`, `args=["-m", "http.server"]`, `env={"OPENAI_API_KEY": "sk-demo-secret"}` | `false` | `missing_command` |
| `invalid_string_args` | `command="python3"`, `args="-m http.server"` (single string instead of array), `env={"OPENAI_API_KEY": "sk-demo-secret"}` | `false` | `args_must_be_array_not_string` |

## Run it

Prerequisite: Python 3.9 or later (Python standard library only; no subprocess is started and no Azure AI Platform or PromptFlow credentials are required).

From the repository root, run:

```bash
python3 14-the-generative-ai-application-lifecycle/applied-labs/r40-t043/example.py
```

Expected output:

```json
{
  "execution_mode": "Local validation-only dry run (no subprocess is launched and no external service is called)",
  "all_match": true,
  "comparisons": [
    {
      "case": "valid_server_config",
      "direct": {
        "valid": true,
        "reason": "valid_launch_config",
        "detail": "configuration validated; environment values redacted without launching process",
        "command": "python3",
        "args": [
          "-m",
          "http.server",
          "8000"
        ],
        "env_keys": [
          "AZURE_OPENAI_API_KEY",
          "PORT"
        ],
        "redacted_env": {
          "AZURE_OPENAI_API_KEY": "***REDACTED***",
          "PORT": "***REDACTED***"
        },
        "launched": false,
        "execution_mode": "Local validation-only dry run (no subprocess is launched and no external service is called)"
      },
      "table_expected": {
        "valid": true,
        "reason": "valid_launch_config",
        "command": "python3",
        "args": [
          "-m",
          "http.server",
          "8000"
        ],
        "env_keys": [
          "AZURE_OPENAI_API_KEY",
          "PORT"
        ],
        "redacted_env": {
          "AZURE_OPENAI_API_KEY": "***REDACTED***",
          "PORT": "***REDACTED***"
        },
        "launched": false
      },
      "matches_table": true
    },
    {
      "case": "boundary_empty_args_and_env",
      "direct": {
        "valid": true,
        "reason": "valid_launch_config",
        "detail": "configuration validated; environment values redacted without launching process",
        "command": "uvicorn",
        "args": [],
        "env_keys": [],
        "redacted_env": {},
        "launched": false,
        "execution_mode": "Local validation-only dry run (no subprocess is launched and no external service is called)"
      },
      "table_expected": {
        "valid": true,
        "reason": "valid_launch_config",
        "command": "uvicorn",
        "args": [],
        "env_keys": [],
        "redacted_env": {},
        "launched": false
      },
      "matches_table": true
    },
    {
      "case": "invalid_missing_command",
      "direct": {
        "valid": false,
        "reason": "missing_command",
        "detail": "missing required 'command' field",
        "command": null,
        "args": null,
        "env_keys": [],
        "redacted_env": {},
        "launched": false,
        "execution_mode": "Local validation-only dry run (no subprocess is launched and no external service is called)"
      },
      "table_expected": {
        "valid": false,
        "reason": "missing_command",
        "command": null,
        "args": null,
        "env_keys": [],
        "redacted_env": {},
        "launched": false
      },
      "matches_table": true
    },
    {
      "case": "invalid_string_args",
      "direct": {
        "valid": false,
        "reason": "args_must_be_array_not_string",
        "detail": "'args' must be an argument array of strings, not a single string",
        "command": null,
        "args": null,
        "env_keys": [],
        "redacted_env": {},
        "launched": false,
        "execution_mode": "Local validation-only dry run (no subprocess is launched and no external service is called)"
      },
      "table_expected": {
        "valid": false,
        "reason": "args_must_be_array_not_string",
        "command": null,
        "args": null,
        "env_keys": [],
        "redacted_env": {},
        "launched": false
      },
      "matches_table": true
    }
  ]
}
```

## Scope and limitations

- **Local dry-run simulation only:** Validation never spawns an OS process (`launched: false`) and never verifies whether `command` exists on `$PATH`, whether secrets are accepted by an API, or how production secret vaults behave.

Run the automated checks from the repository root:

```bash
python3 -m unittest discover -s 14-the-generative-ai-application-lifecycle/applied-labs/r40-t043 -p "test_*.py"
```
