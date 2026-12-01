"""Local server-launch configuration validator comparing direct logic with an expected-result table."""
from __future__ import annotations

import argparse
import json
import re
from collections.abc import Mapping, Sequence
from typing import Any


SIMULATION_LABEL = (
    "Local validation-only dry run (no subprocess is launched and no external service is called)"
)
REDACTED_VALUE = "***REDACTED***"
_ENV_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

DEFAULT_FIXTURES: tuple[dict[str, Any], ...] = (
    {
        "case": "valid_server_config",
        "config": {
            "command": "python3",
            "args": ["-m", "http.server", "8000"],
            "env": {"AZURE_OPENAI_API_KEY": "sk-demo-secret", "PORT": "8000"},
        },
    },
    {
        "case": "boundary_empty_args_and_env",
        "config": {
            "command": "uvicorn",
            "args": [],
            "env": {},
        },
    },
    {
        "case": "invalid_missing_command",
        "config": {
            "args": ["-m", "http.server"],
            "env": {"OPENAI_API_KEY": "sk-demo-secret"},
        },
    },
    {
        "case": "invalid_string_args",
        "config": {
            "command": "python3",
            "args": "-m http.server",
            "env": {"OPENAI_API_KEY": "sk-demo-secret"},
        },
    },
)

EXPECTED_RESULT_TABLE: dict[str, dict[str, Any]] = {
    "valid_server_config": {
        "valid": True,
        "reason": "valid_launch_config",
        "command": "python3",
        "args": ["-m", "http.server", "8000"],
        "env_keys": ["AZURE_OPENAI_API_KEY", "PORT"],
        "redacted_env": {
            "AZURE_OPENAI_API_KEY": REDACTED_VALUE,
            "PORT": REDACTED_VALUE,
        },
        "launched": False,
    },
    "boundary_empty_args_and_env": {
        "valid": True,
        "reason": "valid_launch_config",
        "command": "uvicorn",
        "args": [],
        "env_keys": [],
        "redacted_env": {},
        "launched": False,
    },
    "invalid_missing_command": {
        "valid": False,
        "reason": "missing_command",
        "command": None,
        "args": None,
        "env_keys": [],
        "redacted_env": {},
        "launched": False,
    },
    "invalid_string_args": {
        "valid": False,
        "reason": "args_must_be_array_not_string",
        "command": None,
        "args": None,
        "env_keys": [],
        "redacted_env": {},
        "launched": False,
    },
}


def _failure_summary(reason: str, detail: str) -> dict[str, Any]:
    return {
        "valid": False,
        "reason": reason,
        "detail": detail,
        "command": None,
        "args": None,
        "env_keys": [],
        "redacted_env": {},
        "launched": False,
        "execution_mode": SIMULATION_LABEL,
    }


def validate_launch_config(config: Mapping[str, Any]) -> dict[str, Any]:
    """Validate a launch configuration directly and return a redacted summary without launching."""
    if not isinstance(config, Mapping):
        raise TypeError("config must be a mapping")

    if "command" not in config:
        return _failure_summary("missing_command", "missing required 'command' field")
    command = config["command"]
    if not isinstance(command, str) or not command.strip():
        return _failure_summary(
            "invalid_command", "'command' must be a non-empty string"
        )

    if "args" not in config:
        return _failure_summary("missing_args", "missing required 'args' list")
    raw_args = config["args"]
    if isinstance(raw_args, (str, bytes)):
        return _failure_summary(
            "args_must_be_array_not_string",
            "'args' must be an argument array of strings, not a single string",
        )
    if not isinstance(raw_args, Sequence):
        return _failure_summary(
            "invalid_args_type", "'args' must be an array/sequence of strings"
        )
    if any(not isinstance(item, str) for item in raw_args):
        return _failure_summary(
            "invalid_arg_element", "every entry in 'args' must be a string"
        )

    if "env" not in config:
        return _failure_summary("missing_env", "missing required 'env' mapping")
    raw_env = config["env"]
    if not isinstance(raw_env, Mapping):
        return _failure_summary("invalid_env_type", "'env' must be a key-value mapping")

    env_keys = sorted(raw_env.keys(), key=str)
    for key in env_keys:
        if not isinstance(key, str) or not _ENV_KEY_RE.match(key):
            return _failure_summary(
                "invalid_env_key",
                f"environment key {key!r} must match [A-Za-z_][A-Za-z0-9_]*",
            )
        if not isinstance(raw_env[key], str):
            return _failure_summary(
                "invalid_env_value",
                f"environment value for {key!r} must be a string",
            )

    redacted_env = {key: REDACTED_VALUE for key in env_keys}
    return {
        "valid": True,
        "reason": "valid_launch_config",
        "detail": "configuration validated; environment values redacted without launching process",
        "command": command.strip(),
        "args": list(raw_args),
        "env_keys": env_keys,
        "redacted_env": redacted_env,
        "launched": False,
        "execution_mode": SIMULATION_LABEL,
    }


def _comparable_fields(summary: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "valid": summary["valid"],
        "reason": summary["reason"],
        "command": summary["command"],
        "args": summary["args"],
        "env_keys": summary["env_keys"],
        "redacted_env": summary["redacted_env"],
        "launched": summary["launched"],
    }


def compare_approaches(
    fixtures: Sequence[Mapping[str, Any]] = DEFAULT_FIXTURES,
    expected_table: Mapping[str, Mapping[str, Any]] = EXPECTED_RESULT_TABLE,
) -> dict[str, Any]:
    """Compare direct launch-config validation against the explicit expected-result table."""
    if not isinstance(fixtures, Sequence) or isinstance(fixtures, (str, bytes)):
        raise TypeError("fixtures must be a sequence")
    if not fixtures:
        raise ValueError("fixtures must not be empty")

    comparisons: list[dict[str, Any]] = []
    for item in fixtures:
        case_name = str(item["case"])
        if case_name not in expected_table:
            raise KeyError(f"missing expected-result table entry for {case_name!r}")
        direct = validate_launch_config(item["config"])
        direct_core = _comparable_fields(direct)
        table_core = dict(expected_table[case_name])
        comparisons.append(
            {
                "case": case_name,
                "direct": direct,
                "table_expected": table_core,
                "matches_table": direct_core == table_core,
            }
        )

    return {
        "execution_mode": SIMULATION_LABEL,
        "all_match": all(row["matches_table"] for row in comparisons),
        "comparisons": comparisons,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate server launch configurations and redact environment values."
    )
    parser.add_argument(
        "--config-json",
        help="Optional JSON config object to validate instead of the fixture comparison",
    )
    parser.add_argument(
        "--fail-on-invalid",
        action="store_true",
        help="Exit non-zero when --config-json produces an invalid validation result",
    )
    args = parser.parse_args()

    try:
        if args.config_json is not None:
            parsed = json.loads(args.config_json)
            if not isinstance(parsed, Mapping):
                raise ValueError("--config-json must decode to a JSON object")
            result = validate_launch_config(parsed)
            print(json.dumps(result, indent=2))
            if args.fail_on_invalid and not result["valid"]:
                raise SystemExit(1)
            return
        report = compare_approaches()
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
