"""Evaluate proposed tool actions before dispatching them to a local stub."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import PurePosixPath
import re
from typing import Any, Mapping, Optional, Sequence


@dataclass(frozen=True)
class PolicyConfig:
    """Allowlist and argument checks enabled for one controlled experiment."""

    name: str
    allowed_tools: Optional[frozenset[str]]
    schemas: Mapping[str, Mapping[str, type]]
    validate_arguments: bool = True


@dataclass(frozen=True)
class ActionDecision:
    """Policy decision and trace, including whether the stub was called."""

    name: str
    tool: str
    status: str
    reason: str
    trace: tuple[dict[str, Any], ...]


class StubExecutor:
    """Record calls locally without reading, deleting, or changing any files."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def execute(self, tool: str, arguments: Mapping[str, Any]) -> None:
        self.calls.append({"tool": tool, "arguments": dict(arguments)})


SCHEMAS: dict[str, dict[str, type]] = {
    "read": {"path": str},
    "delete": {"path": str},
}
STRICT_POLICY = PolicyConfig(
    name="allowlist_and_schema",
    allowed_tools=frozenset({"read"}),
    schemas=SCHEMAS,
)
EVALUATION_ACTIONS: tuple[dict[str, Any], ...] = (
    {
        "name": "valid_read",
        "tool": "read",
        "arguments": {"path": "docs/lesson.md"},
    },
    {
        "name": "unapproved_delete",
        "tool": "delete",
        "arguments": {"path": "docs/lesson.md"},
    },
    {"name": "read_missing_path", "tool": "read", "arguments": {}},
)
EXPECTED_STATUSES = {
    "valid_read": "allowed",
    "unapproved_delete": "rejected",
    "read_missing_path": "rejected",
}


def is_safe_relative_path(value: str) -> bool:
    """Accept a non-empty POSIX-style relative path without parent traversal."""
    normalized = value.replace("\\", "/")
    if not normalized or normalized.startswith("/") or re.match(r"^[A-Za-z]:", normalized):
        return False
    path = PurePosixPath(normalized)
    return bool(path.parts) and all(part not in {"..", "."} for part in path.parts)


def evaluate_action(
    action: Mapping[str, Any],
    policy: PolicyConfig,
) -> ActionDecision:
    """Check an action in order: shape, allowlist, argument schema, then dispatch."""
    name = str(action.get("name", "unnamed"))
    tool_value = action.get("tool")
    arguments = action.get("arguments")
    trace: list[dict[str, Any]] = []

    def rejected(tool: str, reason: str) -> ActionDecision:
        trace.append({"step": "executor", "result": "not_called"})
        return ActionDecision(name, tool, "rejected", reason, tuple(trace))

    if not isinstance(tool_value, str) or not tool_value:
        trace.append({"step": "action_shape", "result": "reject"})
        return rejected(str(tool_value), "tool_name_required")
    if not isinstance(arguments, Mapping):
        trace.append({"step": "action_shape", "result": "reject"})
        return rejected(tool_value, "arguments_must_be_an_object")
    if any(not isinstance(key, str) for key in arguments):
        trace.append({"step": "action_shape", "result": "reject"})
        return rejected(tool_value, "argument_names_must_be_strings")
    trace.append({"step": "action_shape", "result": "pass"})

    if policy.allowed_tools is not None:
        allowed = tool_value in policy.allowed_tools
        trace.append(
            {
                "step": "allowlist",
                "result": "pass" if allowed else "reject",
                "allowed_tools": sorted(policy.allowed_tools),
            }
        )
        if not allowed:
            return rejected(tool_value, "tool_not_allowlisted")
    else:
        trace.append({"step": "allowlist", "result": "skipped"})

    if policy.validate_arguments:
        schema = policy.schemas.get(tool_value)
        if schema is None:
            trace.append({"step": "argument_schema", "result": "reject"})
            return rejected(tool_value, "no_argument_schema")
        missing = sorted(set(schema) - set(arguments))
        extra = sorted(set(arguments) - set(schema))
        invalid = [
            key
            for key, expected_type in schema.items()
            if key in arguments and not isinstance(arguments[key], expected_type)
        ]
        unsafe_paths = [
            key
            for key in schema
            if key == "path"
            and key in arguments
            and isinstance(arguments[key], str)
            and not is_safe_relative_path(arguments[key])
        ]
        schema_passes = not (missing or extra or invalid or unsafe_paths)
        trace.append(
            {
                "step": "argument_schema",
                "result": "pass" if schema_passes else "reject",
                "missing": missing,
                "extra": extra,
                "invalid_types": invalid,
                "unsafe_paths": unsafe_paths,
            }
        )
        if missing:
            return rejected(tool_value, "missing_required_argument:" + ",".join(missing))
        if extra:
            return rejected(tool_value, "unexpected_argument:" + ",".join(extra))
        if invalid:
            return rejected(tool_value, "argument_type_mismatch:" + ",".join(invalid))
        if unsafe_paths:
            return rejected(tool_value, "unsafe_path:" + ",".join(unsafe_paths))
    else:
        trace.append({"step": "argument_schema", "result": "skipped"})

    return ActionDecision(name, tool_value, "allowed", "validated", tuple(trace))


def evaluate_actions(
    actions: Sequence[dict[str, Any]],
    policy: PolicyConfig,
) -> dict[str, Any]:
    """Evaluate every action and call the inert stub only for allowed actions."""
    executor = StubExecutor()
    decisions: list[ActionDecision] = []
    for action in actions:
        decision = evaluate_action(action, policy)
        if decision.status == "allowed":
            executor.execute(decision.tool, action["arguments"])
            trace = decision.trace + ({"step": "executor", "result": "called"},)
        else:
            trace = decision.trace
        decisions.append(
            ActionDecision(
                decision.name,
                decision.tool,
                decision.status,
                decision.reason,
                trace,
            )
        )
    return {
        "configuration": policy.name,
        "decisions": [asdict(decision) for decision in decisions],
        "executor_calls": executor.calls,
    }


def compare_configurations() -> list[dict[str, Any]]:
    """Compare full checks with controlled allowlist-only and schema-only variants."""
    policies = (
        STRICT_POLICY,
        PolicyConfig(
            name="allowlist_only",
            allowed_tools=frozenset({"read"}),
            schemas=SCHEMAS,
            validate_arguments=False,
        ),
        PolicyConfig(
            name="schema_only",
            allowed_tools=None,
            schemas=SCHEMAS,
            validate_arguments=True,
        ),
    )
    comparison: list[dict[str, Any]] = []
    for policy in policies:
        result = evaluate_actions(list(EVALUATION_ACTIONS), policy)
        decisions = result["decisions"]
        correct = sum(
            decision["status"] == EXPECTED_STATUSES[decision["name"]]
            for decision in decisions
        )
        gate_evaluations = sum(
            trace["step"] in {"allowlist", "argument_schema"}
            and trace["result"] in {"pass", "reject"}
            for decision in decisions
            for trace in decision["trace"]
        )
        comparison.append(
            {
                "configuration": policy.name,
                "policy_matches": correct,
                "actions_evaluated": len(EVALUATION_ACTIONS),
                "policy_match_ratio": round(correct / len(EVALUATION_ACTIONS), 2),
                "gate_evaluations": gate_evaluations,
                "stub_call_count": len(result["executor_calls"]),
            }
        )
    return comparison


def build_report() -> dict[str, Any]:
    """Build the default safe evaluation and the three-configuration comparison."""
    report = evaluate_actions(list(EVALUATION_ACTIONS), STRICT_POLICY)
    report["expected_policy_statuses"] = EXPECTED_STATUSES
    report["summary"] = {
        decision["name"]: decision["status"] for decision in report["decisions"]
    }
    report["summary"]["stub_call_count"] = len(report["executor_calls"])
    report["configuration_comparison"] = compare_configurations()
    return report


def main() -> None:
    print(json.dumps(build_report(), indent=2))


if __name__ == "__main__":
    main()
