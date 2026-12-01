# Allowlisted action policy (local boundary-case example)

This local teaching example extends [Using Generative AI Responsibly](../../README.md?WT.mc_id=academic-105485-koreyst) by modeling a strict pre-execution policy gate over proposed tool actions, validation order, and a refusal trace backed by an in-memory `StubExecutor`.

## Boundary decisions in the fixture

Validation runs in fixed order before `StubExecutor.execute` can ever run:

1. `allowlist_check`: rejects any tool not in `{"read"}` (for example `"delete"`).
2. `required_args_check`: rejects missing required schema keys (`"path"`).
3. `schema_keys_check`: rejects unexpected extra keys beyond the closed schema.
4. `argument_boundary_check`: checks that `path` is a relative POSIX string with at least **1 non-whitespace character** (`len(path.strip()) >= 1`) and no `..` traversal or leading slash.

Because key presence is checked at step 2 and stripped length at step 4:

- **Smallest valid case:** `{"tool": "read", "args": {"path": "a.txt"}}` satisfies every stage and invokes the stub once (`SIMULATED_READ:a.txt`).
- **Boundary case:** `{"tool": "read", "args": {"path": " "}}` passes `allowlist_check` and `required_args_check` (the `"path"` key exists), then stops precisely at the non-empty normalized length boundary (`empty_path_boundary`).
- **Invalid cases:** `{"tool": "delete", "args": {"path": "a.txt"}}` fails at `allowlist_check`, and `{"tool": "read", "args": {}}` fails at `required_args_check`. Neither reaches `StubExecutor`.

## Run it

Prerequisite: Python 3.9 or later (Python standard library only; no filesystem reads, model downloads, or Azure AI Content Safety credentials required).

From the repository root, run:

```bash
python3 03-using-generative-ai-responsibly/applied-labs/r40-t042/example.py
```

Expected output:

```json
{
  "simulation_mode": "Local policy-gate simulation with an in-memory stub executor (no filesystem reads, model calls, or external content-safety service)",
  "allowed_tools": [
    "read"
  ],
  "decisions": [
    {
      "case": "smallest_valid",
      "tool": "read",
      "args": {
        "path": "a.txt"
      },
      "allowed": true,
      "stage": "approved",
      "reason": "valid_relative_path",
      "detail": "passed all allowlist, schema, and path-boundary checks",
      "executed": true,
      "stub_output": "SIMULATED_READ:a.txt"
    },
    {
      "case": "boundary_blank_path",
      "tool": "read",
      "args": {
        "path": " "
      },
      "allowed": false,
      "stage": "argument_boundary_check",
      "reason": "empty_path_boundary",
      "detail": "path key is present, but stripped length is 0 (minimum valid boundary is >= 1 non-whitespace character)",
      "executed": false,
      "stub_output": null
    },
    {
      "case": "invalid_unknown_tool",
      "tool": "delete",
      "args": {
        "path": "a.txt"
      },
      "allowed": false,
      "stage": "allowlist_check",
      "reason": "tool_not_allowlisted",
      "detail": "tool 'delete' is not in allowlist ['read']",
      "executed": false,
      "stub_output": null
    },
    {
      "case": "invalid_missing_argument",
      "tool": "read",
      "args": {},
      "allowed": false,
      "stage": "required_args_check",
      "reason": "missing_required_argument",
      "detail": "missing required argument(s): path",
      "executed": false,
      "stub_output": null
    }
  ],
  "allowed_count": 1,
  "rejected_count": 3,
  "stub_executed_count": 1,
  "stub_calls": [
    {
      "tool": "read",
      "args": {
        "path": "a.txt"
      }
    }
  ]
}
```

## Scope and limitations

- **Local simulation/mock only:** `StubExecutor` is an in-memory stub and never touches disk; it does not demonstrate OS file permissions, symlink resolution, jailbreak detection, or Azure AI Content Safety classification.

Run the automated checks from the repository root:

```bash
python3 -m unittest discover -s 03-using-generative-ai-responsibly/applied-labs/r40-t042 -p "test_*.py"
```
