"""Local allowlisted action-policy validator with stub executor and refusal trace."""
from __future__ import annotations

import argparse
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any


SIMULATION_LABEL = (
    "Local policy-gate simulation with an in-memory stub executor "
    "(no filesystem reads, model calls, or external content-safety service)"
)

ALLOWED_TOOL_SCHEMAS: dict[str, dict[str, tuple[str, ...]]] = {
    "read": {
        "required_args": ("path",),
        "allowed_args": ("path",),
    }
}

DEFAULT_FIXTURE: tuple[dict[str, Any], ...] = (
    {"case": "smallest_valid", "tool": "read", "args": {"path": "a.txt"}},
    {"case": "boundary_blank_path", "tool": "read", "args": {"path": " "}},
    {"case": "invalid_unknown_tool", "tool": "delete", "args": {"path": "a.txt"}},
    {"case": "invalid_missing_argument", "tool": "read", "args": {}},
)


@dataclass
class StubExecutor:
    """In-memory stub executor that records only actions cleared by policy."""

    calls: list[dict[str, Any]] = field(default_factory=list)

    def execute(self, tool: str, args: Mapping[str, Any]) -> str:
        """Record an allowed action without touching the real filesystem."""
        recorded = {"tool": tool, "args": dict(args)}
        self.calls.append(recorded)
        if tool == "read":
            return f"SIMULATED_READ:{args['path']}"
        return f"SIMULATED_EXEC:{tool}"


def _validate_read_path(raw_path: Any) -> tuple[bool, str, str]:
    if not isinstance(raw_path, str):
        return (
            False,
            "invalid_argument_type",
            "path must be a string before execution",
        )
    if len(raw_path.strip()) < 1:
        return (
            False,
            "empty_path_boundary",
            "path key is present, but stripped length is 0 (minimum valid boundary is >= 1 non-whitespace character)",
        )
    if raw_path.startswith(("/", "\\")) or "\\" in raw_path:
        return (
            False,
            "unsafe_path_boundary",
            "path must be a relative POSIX-style path without leading slashes or backslashes",
        )
    parts = PurePosixPath(raw_path).parts
    if ".." in parts:
        return (
            False,
            "unsafe_path_boundary",
            "path traversal ('..') is outside the allowlisted workspace boundary",
        )
    return True, "valid_relative_path", "passed all allowlist, schema, and path-boundary checks"


def evaluate_action(action: Mapping[str, Any]) -> dict[str, Any]:
    """Evaluate a proposed action in strict order without executing it."""
    if not isinstance(action, Mapping):
        raise TypeError("action must be a mapping")
    if "tool" not in action or not isinstance(action["tool"], str) or not action["tool"].strip():
        raise ValueError("action must contain a non-empty string 'tool'")
    if "args" not in action or not isinstance(action["args"], Mapping):
        raise ValueError("action must contain a mapping 'args'")

    tool = action["tool"]
    args = dict(action["args"])

    # Stage 1: explicit tool allowlist check
    if tool not in ALLOWED_TOOL_SCHEMAS:
        return {
            "tool": tool,
            "args": args,
            "allowed": False,
            "stage": "allowlist_check",
            "reason": "tool_not_allowlisted",
            "detail": f"tool {tool!r} is not in allowlist {sorted(ALLOWED_TOOL_SCHEMAS)}",
        }

    schema = ALLOWED_TOOL_SCHEMAS[tool]

    # Stage 2: required arguments check
    missing = [key for key in schema["required_args"] if key not in args]
    if missing:
        return {
            "tool": tool,
            "args": args,
            "allowed": False,
            "stage": "required_args_check",
            "reason": "missing_required_argument",
            "detail": f"missing required argument(s): {', '.join(missing)}",
        }

    # Stage 3: unexpected argument rejection (closed schema)
    extra = sorted(key for key in args if key not in schema["allowed_args"])
    if extra:
        return {
            "tool": tool,
            "args": args,
            "allowed": False,
            "stage": "schema_keys_check",
            "reason": "unexpected_argument",
            "detail": f"unexpected argument(s): {', '.join(extra)}",
        }

    # Stage 4: per-tool argument boundary check
    ok, reason, detail = _validate_read_path(args["path"])
    if not ok:
        return {
            "tool": tool,
            "args": args,
            "allowed": False,
            "stage": "argument_boundary_check",
            "reason": reason,
            "detail": detail,
        }

    return {
        "tool": tool,
        "args": args,
        "allowed": True,
        "stage": "approved",
        "reason": reason,
        "detail": detail,
    }


def evaluate_and_execute(
    actions: Sequence[Mapping[str, Any]],
    executor: StubExecutor | None = None,
) -> dict[str, Any]:
    """Evaluate a sequence of proposed actions, dispatching only approved ones to StubExecutor."""
    if not isinstance(actions, Sequence) or isinstance(actions, (str, bytes)):
        raise TypeError("actions must be a sequence of action mappings")
    if not actions:
        raise ValueError("actions must not be empty")

    stub = executor if executor is not None else StubExecutor()
    initial_calls = len(stub.calls)
    decisions: list[dict[str, Any]] = []

    for index, action in enumerate(actions):
        decision = evaluate_action(action)
        entry: dict[str, Any] = {
            "case": str(action.get("case", f"action-{index + 1}"))
            if isinstance(action, Mapping)
            else f"action-{index + 1}",
            **decision,
            "executed": False,
            "stub_output": None,
        }
        if decision["allowed"]:
            entry["stub_output"] = stub.execute(decision["tool"], decision["args"])
            entry["executed"] = True
        decisions.append(entry)

    allowed_count = sum(1 for item in decisions if item["allowed"])
    return {
        "simulation_mode": SIMULATION_LABEL,
        "allowed_tools": sorted(ALLOWED_TOOL_SCHEMAS),
        "decisions": decisions,
        "allowed_count": allowed_count,
        "rejected_count": len(decisions) - allowed_count,
        "stub_executed_count": len(stub.calls) - initial_calls,
        "stub_calls": stub.calls[initial_calls:],
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate proposed tool actions against an allowlist and argument schema."
    )
    parser.add_argument(
        "--action-json",
        help="Optional single JSON action object {'tool': ..., 'args': {...}} to evaluate",
    )
    parser.add_argument(
        "--fail-on-reject",
        action="store_true",
        help="Exit non-zero if any evaluated action is rejected by policy",
    )
    args = parser.parse_args()

    try:
        if args.action_json is not None:
            parsed = json.loads(args.action_json)
            if not isinstance(parsed, Mapping):
                raise ValueError("--action-json must decode to a JSON object")
            report = evaluate_and_execute([parsed])
        else:
            report = evaluate_and_execute(DEFAULT_FIXTURE)
    except (json.JSONDecodeError, TypeError, ValueError) as error:
        parser.error(str(error))

    print(json.dumps(report, indent=2))
    if args.fail_on_reject and report["rejected_count"] > 0:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
