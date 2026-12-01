# Allowlisted action policy evaluation

This local evaluation connects the lesson's mitigation and responsible-operation guidance to a small policy gate. It checks a tool allowlist first, validates the tool's exact argument schema next, and records whether an inert stub executor was called.

## Run it

Prerequisite: Python 3.9 or later. The example uses only the standard library and local action fixtures. Its `StubExecutor` records a call in memory; it does not read or delete files or contact a service.

From the repository root, run:

```bash
python3 03-using-generative-ai-responsibly/applied-labs/r40-t049/example.py
```

The fixture proposes an approved `read` of `docs/lesson.md`, a `delete` action outside the allowlist, and a `read` missing its required `path`. Under the default policy, only the valid read is allowed and reaches the stub. The trace shows the delete is refused at the allowlist gate and the incomplete read at the schema gate.

Expected `summary` field in the CLI report:

```json
{
  "summary": {
    "valid_read": "allowed",
    "unapproved_delete": "rejected",
    "read_missing_path": "rejected",
    "stub_call_count": 1
  }
}
```

## Controlled policy comparison

The example compares three configurations over those same three actions. `policy_matches` counts agreement with the explicit expected decisions; `gate_evaluations` counts allowlist and schema checks; `stub_call_count` counts in-memory dispatches.

| Configuration | Correct policy decisions | Gate checks | Stub calls |
| --- | ---: | ---: | ---: |
| Allowlist and schema | 3 / 3 | 5 | 1 |
| Allowlist only | 2 / 3 | 3 | 2 |
| Schema only | 2 / 3 | 3 | 2 |

The full policy performs two more gate checks on this fixture and avoids one incorrect dispatch made by either reduced configuration. These are deterministic fixture counts, not real-world model-accuracy or latency measurements.

## Scope and limitations

This is a policy simulation, not an agent framework or a complete security boundary. The stub has no file-system behavior, and the path rule only demonstrates a small local relative-path check. A real application needs controls appropriate to its tools, data, identity model, and execution environment.

Run the regression checks from the repository root:

```bash
python3 -m unittest discover -s 03-using-generative-ai-responsibly/applied-labs/r40-t049 -p "test_*.py"
```
